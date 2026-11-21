"""Descriptive audit of saved frozen trades using read-only isolated MT5 ticks.

This program never places/modifies orders, never invokes a tester and never edits
an EA or preset. Python UTC datetime objects carry broker wall-clock labels for
this broker's tick API; the independently saved probe demonstrates that mapping.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import MetaTrader5 as mt5
import numpy as np

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parents[2]
BASE = PROJECT / "checks/logging_build/attempt_2"
RESEARCH = PROJECT / "checks/risk_study/research_terminal"
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
EXPECTED = {"EURUSD": (47, Decimal("50.15")), "GBPUSD": (49, Decimal("-27.16")), "USDJPY": (41, Decimal("61.24"))}
HASHES = {
    "EURUSD": "bcbd0f02b33e484f7465d19e46185fa612a5ce06cfe0ac3280659bbe937ee7b8",
    "GBPUSD": "a524fad58fc41570548e8fd8ea76fdb9c5f0806e1a55a78d24e1432fd999f256",
    "USDJPY": "40554f1adee60a2122ef72a952a6c24cbb478aa438e6de61d8547bcf196aa32f",
}
BINARY_HASH = "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse(value):
    return datetime.strptime(value, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)


def label(milliseconds):
    return datetime.fromtimestamp(milliseconds / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def export(name, rows):
    rows = list(rows)
    if not rows:
        return
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with (OUT / name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def load_trades():
    manifest, trades = {}, []
    for symbol in SYMBOLS:
        preset = PROJECT / f"checks/demo_package/settings/ORB_{symbol}_DEMO.set"
        if digest(preset) != HASHES[symbol]:
            raise RuntimeError(f"STOP: frozen preset hash differs for {symbol}")
        files = {kind: BASE / symbol / f"{kind}.csv" for kind in ("deals", "orders")}
        manifest[symbol] = {"preset_sha256": digest(preset), **{f"{kind}_sha256": digest(path) for kind, path in files.items()}}
        with files["deals"].open(encoding="utf-8-sig", newline="") as handle:
            deals = list(csv.DictReader(handle))
        with files["orders"].open(encoding="utf-8-sig", newline="") as handle:
            orders = {row["Order"]: row for row in csv.DictReader(handle)}
        entries = [r for r in deals if r["Direction"] == "in"]
        exits = [r for r in deals if r["Direction"] == "out"]
        assert len(entries) == len(exits) == EXPECTED[symbol][0]
        assert sum((Decimal(r["Profit"]) + Decimal(r["Commission"]) + Decimal(r["Swap"]) for r in deals if r["Symbol"] == symbol), Decimal(0)) == EXPECTED[symbol][1]
        for entry, exit_ in zip(entries, exits):
            en, ex = parse(entry["Time"]), parse(exit_["Time"])
            assert en < ex and en.date() == ex.date()
            assert Decimal(entry["Volume"]) == Decimal(exit_["Volume"])
            assert entry["Type"] != exit_["Type"]
            assert entry["Comment"] == "ORB|0|" + en.strftime("%Y%m%d")
            assert en.hour < 12 and ex.hour <= 17
            order = orders[entry["Order"]]
            trades.append({"symbol": symbol, "key": f"{symbol}:{entry['Order']}", "entry_order": entry["Order"],
                           "entry_time": entry["Time"], "exit_time": exit_["Time"], "date": en.strftime("%Y-%m-%d"),
                           "side": entry["Type"], "lots": float(entry["Volume"]), "entry": float(entry["Price"]),
                           "exit": float(exit_["Price"]), "initial_SL": float(order["S / L"]), "TP": float(order["T / P"]),
                           "entry_costs": float(Decimal(entry["Commission"]) + Decimal(entry["Swap"])),
                           "all_costs": float(sum((Decimal(r["Commission"]) + Decimal(r["Swap"]) for r in (entry, exit_)), Decimal(0))),
                           "net_USD": float(sum((Decimal(r["Profit"]) + Decimal(r["Commission"]) + Decimal(r["Swap"]) for r in (entry, exit_)), Decimal(0))),
                           "exit_comment": exit_["Comment"]})
    assert len(trades) == 137
    for binary in (BASE / "verified_build/ORB_EA.ex5", RESEARCH / "MQL5/Experts/ORB_EA.ex5"):
        if digest(binary) != BINARY_HASH:
            raise RuntimeError(f"STOP: frozen binary hash differs: {binary}")
    manifest["binary_sha256"] = BINARY_HASH
    (OUT / "input_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    return trades


def checked_connection():
    if not mt5.initialize(str(RESEARCH / "terminal64.exe"), portable=True, timeout=15000):
        raise RuntimeError(f"Research initialization failed: {mt5.last_error()}")
    terminal, account = mt5.terminal_info(), mt5.account_info()
    assert Path(terminal.path).resolve() == RESEARCH.resolve()
    assert Path(terminal.data_path).resolve() == RESEARCH.resolve()
    assert not terminal.trade_allowed and terminal.connected
    assert account.login == 5636781 and account.server == "Headway-Demo" and account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO


def retrieve(trade):
    cache = OUT / "ticks" / (trade["key"].replace(":", "_") + ".npz")
    if cache.exists():
        with np.load(cache, allow_pickle=False) as saved:
            return saved["ticks"]
    start, end = parse(trade["entry_time"]), parse(trade["exit_time"])
    ticks = mt5.copy_ticks_range(trade["symbol"], start-timedelta(seconds=2), end+timedelta(seconds=1), mt5.COPY_TICKS_ALL)
    if ticks is None or len(ticks) == 0:
        raise RuntimeError(f"No ticks for {trade['key']}: {mt5.last_error()}")
    assert np.all(np.diff(ticks["time_msc"]) >= 0)
    assert np.all(ticks["bid"] > 0) and np.all(ticks["ask"] >= ticks["bid"])
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, ticks=ticks)
    return ticks


def analyse_trade(trade, ticks, spec):
    times = ticks["time_msc"]
    entry_second = int(parse(trade["entry_time"]).timestamp())
    exit_second = int(parse(trade["exit_time"]).timestamp())
    side = 1 if trade["side"] == "buy" else -1
    entry_quote = ticks["ask"] if side > 0 else ticks["bid"]
    close_quote = ticks["bid"] if side > 0 else ticks["ask"]
    tolerance = spec.trade_tick_size / 100
    entries = np.flatnonzero((ticks["time"] == entry_second) & (np.abs(entry_quote-trade["entry"]) < tolerance))
    if not len(entries):
        raise RuntimeError(f"Entry quote/time mismatch: {trade['key']}; no timezone shift or synthetic fill substituted")
    first = int(entries[0])
    exits = np.flatnonzero((ticks["time"] == exit_second) & (np.abs(close_quote-trade["exit"]) < tolerance))
    fallback = not len(exits)
    if fallback:
        exits = np.flatnonzero(ticks["time"] == exit_second)
    if not len(exits):
        raise RuntimeError(f"No tick in reported exit second for {trade['key']}")
    last = int(exits[0])
    assert last > first
    entry_ms, exit_ms = int(times[first]), int(times[last])
    quote_profit = side * (close_quote-trade["entry"]) * spec.trade_contract_size * trade["lots"]
    if spec.currency_profit == "JPY":
        # JPY proceeds buy USD at Ask; a JPY liability is funded by selling USD at Bid.
        pnl = quote_profit / np.where(quote_profit >= 0, ticks["ask"], ticks["bid"])
    else:
        assert spec.currency_profit == "USD"
        pnl = quote_profit
    pnl = pnl + trade["entry_costs"]
    base = parse(trade["entry_time"]).replace(hour=0, minute=0, second=0)
    row = {**trade, "entry_tick_broker": label(entry_ms), "exit_tick_broker": label(exit_ms),
           "entry_quote_match": True, "exit_quote_match": not fallback,
           "exit_time_fallback": "first tick in report exit second" if fallback else "",
           "tick_count": last-first, "max_gap_seconds_while_open": float(np.diff(times[first:last]).max()/1000) if last-first > 1 else 0.0}
    anchors = {}
    for text in ("15:20", "15:25", "15:30", "15:35", "15:45", "16:00"):
        hour, minute = map(int, text.split(":"))
        target = int((base + timedelta(hours=hour, minutes=minute)).timestamp()*1000)
        if target < entry_ms:
            status, floating, contribution, quote_ms, age = "NOT_YET_OPEN", None, 0.0, None, None
        elif target >= exit_ms:
            status, floating, contribution, quote_ms, age = "CLOSED", None, trade["net_USD"], None, None
        else:
            index = int(np.searchsorted(times, target, side="right")-1)
            assert first <= index < last
            floating = float(pnl[index]-trade["entry_costs"])
            contribution = float(pnl[index])
            quote_ms = int(times[index])
            age = (target-quote_ms)/1000
            status = "OPEN"
        anchors[text] = {"status": status, "unrealised_USD": floating, "contribution_USD": contribution,
                         "quote_broker_time": None if quote_ms is None else label(quote_ms), "quote_age_seconds": age}
        key = text.replace(":", "_")
        if text != "15:25":
            row.update({f"status_{key}": status, f"unrealised_USD_{key}": floating,
                        f"quote_time_{key}": anchors[text]["quote_broker_time"], f"quote_age_seconds_{key}": age})
    row["open_at_15_30"] = anchors["15:30"]["status"] == "OPEN"
    row["equity_contribution_USD_15_25"] = anchors["15:25"]["contribution_USD"]
    row["status_15_25"] = anchors["15:25"]["status"]
    row["unrealised_USD_15_25"] = anchors["15:25"]["unrealised_USD"]
    row["quote_time_15_25"] = anchors["15:25"]["quote_broker_time"]
    row["quote_age_seconds_15_25"] = anchors["15:25"]["quote_age_seconds"]
    row["equity_contribution_USD_16_00"] = anchors["16:00"]["contribution_USD"]
    row["pnl_change_USD_15_25_to_16_00"] = anchors["16:00"]["contribution_USD"]-anchors["15:25"]["contribution_USD"]
    # Rolling five-minute changes, not M5 candle high-low or a hypothetical exit.
    endpoints = np.arange(first, last)
    starts = np.searchsorted(times, times[endpoints]-300000, side="right")-1
    valid = starts >= first
    endpoints, starts = endpoints[valid], starts[valid]
    row.update(worst_5min_pnl_change_USD=None, worst_5min_signed_price_pips=None, worst_5min_start=None, worst_5min_start_quote_time=None, worst_5min_end=None,
               worst_5min_start_quote_age_seconds=None)
    if len(endpoints):
        changes = pnl[endpoints]-pnl[starts]
        pick = int(np.argmin(changes))
        j, k = int(starts[pick]), int(endpoints[pick])
        if changes[pick] < 0:
            pip = 0.01 if trade["symbol"] == "USDJPY" else 0.0001
            row.update(worst_5min_pnl_change_USD=float(changes[pick]),
                       worst_5min_signed_price_pips=float(side*(close_quote[k]-close_quote[j])/pip),
                       worst_5min_start=label(int(times[k])-300000), worst_5min_start_quote_time=label(int(times[j])), worst_5min_end=label(int(times[k])),
                       worst_5min_start_quote_age_seconds=float((times[k]-300000-times[j])/1000))
        else:
            row["worst_5min_pnl_change_USD"] = 0.0
    # Reconcile historical conversion/cent rounding against the actual exit deal.
    exit_jpy = side*(trade["exit"]-trade["entry"])*spec.trade_contract_size*trade["lots"]
    exit_model = exit_jpy
    if spec.currency_profit == "JPY":
        exit_model /= float(ticks["ask"][last] if exit_jpy >= 0 else ticks["bid"][last])
    row["exit_model_minus_deal_USD"] = float(exit_model + trade["all_costs"] - trade["net_USD"])
    return row


def make_clock_rows():
    start, end = datetime(2026, 7, 22), datetime(2026, 10, 20)
    rows = []
    day = start
    while day <= end:
        ny = day.replace(hour=8, minute=30, tzinfo=ZoneInfo("America/New_York"))
        utc = ny.astimezone(timezone.utc)
        # Exact explicit EU rule used by the frozen include for this year.
        eu_dst = datetime(2026, 3, 29, 1, tzinfo=timezone.utc) <= utc < datetime(2026, 10, 25, 1, tzinfo=timezone.utc)
        offset = 180 if eu_dst else 120
        broker = utc + timedelta(minutes=offset)
        rows.append({"date": day.strftime("%Y-%m-%d"), "weekday": day.strftime("%A"),
                     "broker_UTC_offset_minutes": offset, "NewYork_UTC_offset_minutes": int(ny.utcoffset().total_seconds()/60),
                     "broker_minus_NewYork_hours": offset/60-ny.utcoffset().total_seconds()/3600,
                     "US_release_NewYork": ny.strftime("%H:%M"), "US_release_UTC": utc.strftime("%H:%M"),
                     "US_release_broker": broker.strftime("%H:%M"), "US_release_Lagos": utc.astimezone(ZoneInfo("Africa/Lagos")).strftime("%H:%M")})
        assert broker.strftime("%H:%M") == "15:30"
        day += timedelta(days=1)
    return rows


def main():
    trades = load_trades()
    offline = sys.argv[1:] == ["--offline"]
    if sys.argv[1:] and not offline:
        raise RuntimeError("Only --offline is accepted as an argument")
    if not offline:
        checked_connection()
    results, specifications = [], {}
    try:
        previous_specs = json.loads((OUT / "symbol_specifications.json").read_text()) if offline else {}
        for symbol in SYMBOLS:
            spec = SimpleNamespace(**previous_specs[symbol]) if offline else mt5.symbol_info(symbol)
            assert spec and spec.trade_contract_size > 0
            specifications[symbol] = {key: getattr(spec, key) for key in ("name", "digits", "point", "trade_tick_size", "trade_contract_size", "currency_base", "currency_profit")}
        for i, trade in enumerate(trades):
            if offline and not (OUT / "ticks" / (trade["key"].replace(":", "_") + ".npz")).exists():
                raise RuntimeError("Offline mode refuses to retrieve missing ticks")
            spec = SimpleNamespace(**specifications[trade["symbol"]])
            results.append(analyse_trade(trade, retrieve(trade), spec))
            if (i+1) % 15 == 0:
                print(f"Validated tick paths {i+1}/137", flush=True)
    finally:
        if not offline:
            mt5.shutdown()
    assert len(results) == 137 and all(r["entry_quote_match"] for r in results)
    (OUT / "part_a_trades.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    (OUT / "symbol_specifications.json").write_text(json.dumps(specifications, indent=2)+"\n", encoding="utf-8")
    export("part_a_all_137_trades.csv", results)
    export("daily_clock_relation.csv", make_clock_rows())
    exposed = [r for r in results if r["open_at_15_30"]]
    export("positions_open_15_30.csv", exposed)
    worst = sorted((r for r in results if r["worst_5min_pnl_change_USD"] is not None), key=lambda r: r["worst_5min_pnl_change_USD"])[:10]
    export("ten_largest_adverse_5min.csv", worst)
    summary = {}
    for symbol in (*SYMBOLS, "COMBINED"):
        rows = [r for r in results if symbol == "COMBINED" or r["symbol"] == symbol]
        held = [r for r in rows if r["open_at_15_30"]]
        summary[symbol] = {"trades": len(rows), "baseline_net_USD": round(sum(r["net_USD"] for r in rows), 2),
                           "open_at_15_30": len(held), "open_at_15_30_percent": 100*len(held)/len(rows),
                           "eventual_net_of_held_trades_USD": round(sum(r["net_USD"] for r in held), 2),
                           "held_trade_pnl_change_15_25_to_16_00_USD": sum(r["pnl_change_USD_15_25_to_16_00"] for r in held),
                           "all_trade_pnl_change_15_25_to_16_00_USD": sum(r["pnl_change_USD_15_25_to_16_00"] for r in rows),
                           "max_absolute_exit_reconstruction_residual_USD": max(abs(r["exit_model_minus_deal_USD"]) for r in rows),
                           "exit_tick_time_fallbacks": sum(not r["exit_quote_match"] for r in rows)}
    output = {"observed_utc": datetime.now(timezone.utc).isoformat(), "summary": summary,
              "held_dates": sorted({r["date"] for r in exposed}), "entry_quote_matches": 137,
              "backtests_run": 0, "variant_started": False,
              "tick_time_convention": "Broker wall-clock labels encoded as epoch fields, as demonstrated by research_probe.json and all 137 executable entry quote matches.",
              "unrealised_USDJPY_method": "Contemporaneous inverse JPY conversion using Ask for JPY proceeds and Bid for JPY liabilities; historical deal exits used for residual checks."
              }
    (OUT / "part_a_metrics.json").write_text(json.dumps(output, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(output, indent=2), flush=True)


if __name__ == "__main__":
    main()
