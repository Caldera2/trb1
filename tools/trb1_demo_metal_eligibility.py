"""Record current Headway-Demo metal fixture eligibility without sending orders."""

import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import time

from trb1_demo_maintenance import Halt, RISK, account_inventory, atomic, connect, limits, mt5


METALS = ("XAUUSD", "XAGUSD")
MAX_DEVIATION_POINTS = 5


def protected_prices(spec, tick, point_risk_limit, point_reward_limit, long):
    """Use the current companion market fixture distance and express the short mirror."""
    spread = tick.ask - tick.bid
    step = spec.trade_tick_size
    clearance = max(spec.trade_stops_level, spec.trade_freeze_level) * spec.point + step
    components = {
        "spread_to_risk": spread / point_risk_limit + step,
        "spread_to_two_r_reward": spread / (2 * point_reward_limit) + step,
        "broker_clearance": clearance + spread + step,
    }
    distance = max(components.values())
    direction = 1 if long else -1
    entry = tick.ask if long else tick.bid
    stop_raw = entry - direction * distance
    if long:
        stop = round(math.floor(stop_raw / step + 1e-9) * step, spec.digits)
    else:
        stop = round(math.ceil(stop_raw / step - 1e-9) * step, spec.digits)
    target_raw = entry + direction * max(2 * abs(entry - stop), clearance + spread + step)
    if long:
        target = round(math.ceil(target_raw / step - 1e-9) * step, spec.digits)
    else:
        target = round(math.floor(target_raw / step + 1e-9) * step, spec.digits)
    return entry, stop, target, max(components, key=components.get), components


def side_diagnostics(symbol, spec, tick, account, long):
    spread = tick.ask - tick.bid
    absolute_cap, stop_ratio, reward_ratio, portfolio, currency, metal, _ = limits(symbol)
    entry, stop, target, binding, components = protected_prices(spec, tick, stop_ratio, reward_ratio, long)
    side = mt5.ORDER_TYPE_BUY if long else mt5.ORDER_TYPE_SELL
    direction = 1 if long else -1
    volume = spec.volume_min
    loss = mt5.order_calc_profit(side, symbol, volume, entry, stop)
    stressed = mt5.order_calc_profit(side, symbol, volume, entry + direction * MAX_DEVIATION_POINTS * spec.point, stop)
    margin = mt5.order_calc_margin(side, symbol, volume, entry)
    # OrderCheck checks broker request validity and funds. It never submits the request.
    filling = mt5.ORDER_FILLING_FOK if spec.filling_mode & 1 else mt5.ORDER_FILLING_IOC
    request = dict(action=mt5.TRADE_ACTION_DEAL, symbol=symbol, type=side, volume=volume,
                   price=entry, sl=stop, tp=target, deviation=MAX_DEVIATION_POINTS,
                   type_filling=filling, type_time=mt5.ORDER_TIME_GTC)
    check = mt5.order_check(request)
    cap = account.equity * RISK
    reasons = []
    if spec.trade_mode != mt5.SYMBOL_TRADE_MODE_FULL:
        reasons.append("full_symbol_trading_unavailable")
    if spread / spec.point > absolute_cap + 1e-7:
        reasons.append("absolute_spread_limit")
    if loss is None or loss >= 0:
        reasons.append("order_calc_profit_unavailable_or_nonpositive_risk")
    elif -loss > cap:
        reasons.append("minimum_protected_risk_exceeds_fixture_cap")
    if stressed is None or stressed >= 0:
        reasons.append("deviation_risk_unavailable_or_nonpositive_risk")
    elif -stressed > cap:
        reasons.append("maximum_deviation_risk_exceeds_fixture_cap")
    if margin is None:
        reasons.append("order_calc_margin_unavailable")
    elif margin > account.margin_free:
        reasons.append("required_margin_exceeds_free_margin")
    if loss is not None and -loss > account.equity * min(portfolio, currency, metal) / 100:
        reasons.append("minimum_position_exceeds_portfolio_risk_limit")
    if check is None:
        reasons.append("order_check_unavailable")
    elif check.retcode != 0:
        reasons.append("order_check_rejected")
    return dict(side="buy" if long else "sell_mirror", entry=entry, stop=stop, target=target,
                stop_distance=round(abs(entry - stop), spec.digits), binding_distance=binding,
                minimum_distances=components, permitted_deviation_points=MAX_DEVIATION_POINTS,
                protected_risk=-loss if loss is not None else None,
                protected_risk_at_deviation=-stressed if stressed is not None else None,
                required_margin=margin, fixture_risk_cap=cap,
                order_check=dict(retcode=check.retcode, comment=check.comment, margin=check.margin,
                                 remaining_free_margin=check.margin_free) if check is not None else None,
                eligible_at_snapshot=not reasons, reasons=reasons)


def specifications(spec):
    return {key: getattr(spec, key) for key in (
        "point", "digits", "volume_min", "volume_step", "trade_contract_size", "trade_tick_size",
        "trade_tick_value", "trade_tick_value_profit", "trade_tick_value_loss", "trade_stops_level",
        "trade_freeze_level", "trade_mode", "filling_mode", "expiration_mode",
    )}


def snapshot(account, symbols, tick_ids, rows, sample_limit):
    for symbol in METALS:
        if len(rows[symbol]) >= sample_limit:
            continue
        spec, tick = symbols[symbol], mt5.symbol_info_tick(symbol)
        if not tick or tick.time_msc <= tick_ids[symbol] or not 0 < tick.bid < tick.ask:
            continue
        tick_ids[symbol] = tick.time_msc
        current = mt5.account_info()
        if (current is None or current.login != account.login or current.server != account.server
                or current.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO):
            raise Halt("Headway-Demo account identity changed during the eligibility probe.")
        if any(account_inventory()):
            raise Halt("The demo acquired exposure during the flat-account eligibility probe.")
        rows[symbol].append(dict(observed_utc=datetime.now(timezone.utc).isoformat(),
                                 broker_tick_time_msc=tick.time_msc, bid=tick.bid, ask=tick.ask,
                                 spread=round(tick.ask-tick.bid, spec.digits),
                                 spread_points=round((tick.ask-tick.bid)/spec.point, 6),
                                 account_equity=current.equity, account_free_margin=current.margin_free,
                                 sides=[side_diagnostics(symbol, spec, tick, current, long) for long in (True, False)]))


def run(output, samples, seconds):
    with connect() as (terminal, account):
        if not terminal.connected or any(account_inventory()):
            raise Halt("The metal audit requires a connected, flat Headway-Demo account.")
        symbols = {symbol: mt5.symbol_info(symbol) for symbol in METALS}
        if any(spec is None or spec.point <= 0 or spec.trade_tick_size <= 0 or spec.volume_min <= 0
               for spec in symbols.values()):
            raise Halt("A metal contract specification is unavailable.")
        tick_ids = {symbol: getattr(mt5.symbol_info_tick(symbol), "time_msc", 0) for symbol in METALS}
        rows = {symbol: [] for symbol in METALS}
        start = datetime.now(timezone.utc).isoformat()
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and min(map(len, rows.values())) < samples:
            snapshot(account, symbols, tick_ids, rows, samples)
            time.sleep(.35)
        results = dict(start_utc=start, end_utc=datetime.now(timezone.utc).isoformat(), server="Headway-Demo",
                       demo=True, order_submission=False, currency=account.currency, equity=account.equity,
                       free_margin=account.margin_free, fixture_risk_fraction=RISK,
                       instruments={symbol: dict(specifications=specifications(spec), quotes=rows[symbol],
                                                 limits=dict(zip(("max_spread_points", "max_spread_risk",
                                                                  "max_spread_reward", "portfolio_pct", "currency_pct",
                                                                  "metal_pct", "positions"), limits(symbol))))
                                    for symbol, spec in symbols.items()})
        atomic(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--seconds", type=float, default=24)
    args = parser.parse_args()
    if not 1 <= args.samples <= 60 or not 1 <= args.seconds <= 90:
        parser.error("Use 1–60 samples in a 1–90 second observation window.")
    run(args.report, args.samples, args.seconds)
