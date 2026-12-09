"""Read-only forward-experiment metal risk and minimum-geometry diagnostic."""

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path

from trb1_demo_maintenance import Halt, account_inventory, atomic, connect, mt5
from trb1_forward_plan import (EXECUTION_COST_RESERVE, MAX_SPREAD_POINTS_BY_SYMBOL,
                               TRADE_RISK_PERCENT)

METALS=("XAUUSD","XAGUSD")
MAX_DEVIATION_POINTS=EXECUTION_COST_RESERVE["maximum_adverse_deviation_points"]
COMMISSION_USD_PER_LOT=EXECUTION_COST_RESERVE["round_trip_commission_usd_per_lot"]


def side_check(symbol,spec,tick,account,buy):
    side=mt5.ORDER_TYPE_BUY if buy else mt5.ORDER_TYPE_SELL
    direction=1 if buy else -1
    volume=spec.volume_min
    point=spec.point
    spread=tick.ask-tick.bid
    spread_reserve=max(spread,MAX_SPREAD_POINTS_BY_SYMBOL[symbol]*point)
    clearance=max(spec.trade_stops_level,spec.trade_freeze_level)*point+spec.trade_tick_size
    entry=tick.ask if buy else tick.bid
    # This is only a mathematical lower-bound check at broker minimum distance.
    # It does not claim that a real strategy signal has this stop geometry.
    stop=(tick.bid-clearance) if buy else (tick.ask+clearance)
    structural_distance=abs(entry-stop)
    target=entry+direction*max(2*structural_distance,clearance+spread_reserve)
    stressed_entry=entry+direction*MAX_DEVIATION_POINTS*point
    stressed_stop=stop-direction*spread_reserve
    profit=mt5.order_calc_profit(side,symbol,volume,stressed_entry,stressed_stop)
    margin=mt5.order_calc_margin(side,symbol,volume,stressed_entry)
    cap=account.equity*TRADE_RISK_PERCENT[symbol]/100.0
    risk=(max(0.0,-profit)+volume*COMMISSION_USD_PER_LOT) if profit is not None else None
    check_request=dict(action=mt5.TRADE_ACTION_DEAL,symbol=symbol,type=side,volume=volume,
                       price=entry,sl=stop,tp=target,deviation=MAX_DEVIATION_POINTS,
                       type_filling=mt5.ORDER_FILLING_FOK if spec.filling_mode & 1 else mt5.ORDER_FILLING_IOC,
                       type_time=mt5.ORDER_TIME_GTC)
    check=mt5.order_check(check_request)
    reasons=[]
    if spec.trade_mode!=mt5.SYMBOL_TRADE_MODE_FULL:
        reasons.append("full_symbol_trading_unavailable")
    if spread/point>MAX_SPREAD_POINTS_BY_SYMBOL[symbol]+1e-9:
        reasons.append("configured_spread_limit")
    if profit is None or risk is None:
        reasons.append("OrderCalcProfit_unavailable")
    elif risk>cap:
        reasons.append("minimum_volume_broker_distance_risk_exceeds_0_40_percent")
    if margin is None or margin>account.margin_free:
        reasons.append("OrderCalcMargin_unavailable_or_free_margin_insufficient")
    if check is None or check.retcode!=0:
        reasons.append("OrderCheck_rejected_or_unavailable")
    return dict(side="buy" if buy else "sell",minimum_volume=volume,entry=entry,stop=stop,target=target,
                stop_distance=clearance,observed_spread_points=spread/point,
                reserved_spread_points=spread_reserve/point,adverse_deviation_points=MAX_DEVIATION_POINTS,
                estimated_cash_risk_with_all_reserves=risk,per_trade_cash_cap=cap,
                order_calc_profit=profit,order_calc_margin=margin,
                order_check=(dict(retcode=check.retcode,comment=check.comment,margin=check.margin,
                                  free_margin=check.margin_free) if check else None),
                lower_bound_geometry_only=True,eligible_at_snapshot=not reasons,reasons=reasons)


def run(output):
    with connect() as (terminal,account):
        positions,orders=account_inventory()
        if not terminal.connected or account.currency!="USD" or positions or orders:
            raise Halt("Forward metal eligibility requires a connected USD Headway-Demo account with flat inventory.")
        instruments={}
        for symbol in METALS:
            spec=mt5.symbol_info(symbol)
            tick=mt5.symbol_info_tick(symbol)
            if spec is None or tick is None or spec.point<=0 or spec.trade_tick_size<=0 or spec.volume_min<=0:
                raise Halt(f"Current quote or contract specification is unavailable for {symbol}.")
            instruments[symbol]=dict(
                contract=dict(volume_min=spec.volume_min,volume_step=spec.volume_step,
                    contract_size=spec.trade_contract_size,point=spec.point,digits=spec.digits,
                    tick_size=spec.trade_tick_size,tick_value_loss=spec.trade_tick_value_loss,
                    stop_level_points=spec.trade_stops_level,freeze_level_points=spec.trade_freeze_level,
                    trade_mode=spec.trade_mode,expiration_mode=spec.expiration_mode),
                quote=dict(bid=tick.bid,ask=tick.ask,spread_points=(tick.ask-tick.bid)/spec.point,
                           broker_tick_time=datetime.fromtimestamp(tick.time,timezone.utc).isoformat()),
                directions=[side_check(symbol,spec,tick,account,buy) for buy in (True,False)])
        atomic(output,dict(observed_utc=datetime.now(timezone.utc).isoformat(),server="Headway-Demo",
                           demo=True,currency=account.currency,equity=account.equity,
                           free_margin=account.margin_free,positions=0,pending_orders=0,
                           risk_percent_by_symbol={symbol:TRADE_RISK_PERCENT[symbol] for symbol in METALS},
                           cost_reserve=EXECUTION_COST_RESERVE,order_submission=False,
                           purpose="minimum broker-distance lower-bound only; actual strategy stops and signal eligibility remain required",
                           instruments=instruments))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    run(args.report)
