"""Audit the new build's native EURUSD report and read-only broker history."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_FLOOR
from pathlib import Path
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from analyze_tester import ReportParser, read_text


def stamp(text):
    return datetime.strptime(text, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)


def export(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = ReportParser()
    parser.feed(read_text(ROOT / "EURUSD_final_report.htm"))
    fields = {}
    for row in parser.rows:
        for i, cell in enumerate(row[:-1]):
            if cell.endswith(":"):
                fields[cell[:-1]] = row[i + 1]
    tables = {}
    for section in ("Orders", "Deals"):
        index = parser.rows.index([section])
        header = parser.rows[index + 1]
        values = []
        for row in parser.rows[index + 2:]:
            if row == ["Deals"]:
                break
            if len(row) == len(header) and re.match(r"\d{4}\.\d{2}\.\d{2}", row[0]):
                values.append(dict(zip(header, row)))
        tables[section] = values
        export(ROOT / (section.lower() + ".csv"), values)
    text = read_text(ROOT / "EURUSD_final_agent.log")
    actual = dict((k, v.strip()) for k, v in re.findall(r"\b(Inp\w+)=(.*)", text))
    preset = dict(line.split("=", 1) for line in read_text(ROOT / "EURUSD_risk_default_verbose.set").splitlines())
    assert len(preset) == 76
    for key, value in preset.items():
        try:
            equal = Decimal(actual[key]) == Decimal(value)
        except Exception:
            equal = actual.get(key) == value
        assert equal, (key, actual.get(key), value)
    assert actual["InpSizing"] == "0" and actual["InpRiskPercent"] == "0.5" and actual["InpVerbosity"] == "2"
    assert fields["Initial Deposit"] == "993.00"
    assert fields["History Quality"] == "100% real ticks"
    ranges = {day: (Decimal(hi), Decimal(lo)) for day, hi, lo in re.findall(
        r"ORB\|0\|(\d{8}) range high=([\d.]+) low=([\d.]+)", text)}
    assert len(ranges) == 64
    modifications = defaultdict(list)
    for time, ticket, side, entry, sl, tp in re.findall(
        r"(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+position modified "
        r"\[#(\d+) (buy|sell) [\d.]+ EURUSD ([\d.]+) sl: ([\d.]+) tp: ([\d.]+)\]", text):
        modifications[ticket].append({"time": time, "side": side, "entry": entry, "sl": sl, "tp": tp})
    order_map = {row["Order"]: row for row in tables["Orders"]}
    trades, active = [], None
    balance = Decimal("993.00")
    for deal in tables["Deals"]:
        if deal["Type"] == "balance":
            balance = Decimal(deal["Balance"].replace(" ", ""))
            continue
        if deal["Direction"] == "in":
            assert active is None
            active = {"entry_deal": deal, "entry_order": order_map[deal["Order"]], "equity_before_entry": str(balance)}
        elif deal["Direction"] == "out":
            assert active is not None
            active.update(exit_deal=deal, exit_order=order_map[deal["Order"]])
            trades.append(active)
            active = None
        else:
            raise AssertionError(deal)
        balance = Decimal(deal["Balance"].replace(" ", ""))
    assert active is None and len(trades) == 47
    assert len(tables["Orders"]) == 94 and len(tables["Deals"]) == 95
    sessions = Counter(t["entry_deal"]["Comment"] for t in trades)
    assert max(sessions.values()) == 1
    assert sum(len(v) for v in modifications.values()) == text.count("SL improved to") == 23
    issues = [line for line in text.splitlines() if re.search(r"failed|error|retcode=|rejected|ambiguous", line, re.I)]
    assert not issues, issues
    (ROOT / "trades.json").write_text(json.dumps(trades, indent=2), encoding="utf-8")

    import MetaTrader5 as mt5
    import numpy as np
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe", timeout=10000), mt5.last_error()
    symbol = mt5.symbol_info("EURUSD")
    assert symbol.digits == 5 and symbol.trade_contract_size == 100000
    records, time_exits = [], []
    for i, trade in enumerate(trades):
        opening, closing, order = trade["entry_deal"], trade["exit_deal"], trade["entry_order"]
        start, end = stamp(opening["Time"]), stamp(closing["Time"])
        assert start.strftime("%H:%M:%S") >= "08:35:00" and start.hour < 12
        side = 1 if opening["Type"] == "buy" else -1
        entry, sl, tp, lots = map(Decimal, [opening["Price"], order["S / L"], order["T / P"], opening["Volume"]])
        high, low = ranges[start.strftime("%Y%m%d")]
        risk_price = side * (entry - sl)
        assert sl == (low if side > 0 else high) and risk_price > 0
        assert side * (tp - entry) == 2 * risk_price
        budget = Decimal(trade["equity_before_entry"]) * Decimal("0.005")
        per_lot_loss = risk_price * Decimal("100000")
        expected_lots = ((budget / per_lot_loss) / Decimal("0.01")).to_integral_value(rounding=ROUND_FLOOR) * Decimal("0.01")
        assert lots == expected_lots, (opening, expected_lots, budget, risk_price)
        initial_risk = per_lot_loss * lots
        assert initial_risk <= budget
        changes = modifications[opening["Order"]]
        assert len(changes) <= 1
        for change in changes:
            assert Decimal(change["sl"]) == entry
            assert side * (Decimal(change["sl"]) - sl) > 0
            assert Decimal(change["tp"]) == tp
        ticks = mt5.copy_ticks_range("EURUSD", start, end + timedelta(seconds=1), mt5.COPY_TICKS_ALL)
        assert ticks is not None and len(ticks), (opening["Order"], mt5.last_error())
        market = ticks["bid"] if side > 0 else ticks["ask"]
        multiples = side * (market - float(entry)) / float(risk_price)
        qualifying = np.flatnonzero(multiples >= 1 - 1e-8)
        first = ticks[int(qualifying[0])] if len(qualifying) else None
        first_time = datetime.fromtimestamp(int(first["time_msc"]) / 1000, timezone.utc) if first is not None else None
        if changes:
            assert first_time is not None
            assert first_time.replace(microsecond=0) == stamp(changes[0]["time"]), (opening["Order"], first_time, changes)
        else:
            assert first_time is None, (opening["Order"], first_time, closing)
        bar_start = start.replace(minute=start.minute // 5 * 5, second=0)
        bars = mt5.copy_rates_range("EURUSD", mt5.TIMEFRAME_M5, bar_start - timedelta(minutes=10), bar_start - timedelta(seconds=1))
        assert bars is not None and len(bars) == 2
        previous, reference = Decimal(str(float(bars[0]["close"]))), Decimal(str(float(bars[1]["close"])))
        buffer = Decimal("0.00010")
        if side > 0:
            assert reference > high + buffer and previous <= high + buffer
        else:
            assert reference < low - buffer and previous >= low - buffer
        comment = closing["Comment"]
        if comment == "ORB|TIMEEXIT":
            target = start.replace(hour=17, minute=0, second=0)
            quotes = mt5.copy_ticks_range("EURUSD", target, target + timedelta(minutes=1), mt5.COPY_TICKS_ALL)
            assert quotes is not None and len(quotes)
            quote = quotes[0]
            quote_time = datetime.fromtimestamp(int(quote["time_msc"]) / 1000, timezone.utc)
            assert quote_time.replace(microsecond=0) == end
            fill_quote = float(quote["bid"] if side > 0 else quote["ask"])
            assert abs(fill_quote - float(closing["Price"])) < 1e-9
            time_exits.append({"entry_order": opening["Order"], "exit_order": closing["Order"], "time": closing["Time"],
                               "first_tick_time_msc": int(quote["time_msc"]), "first_tick_bid": float(quote["bid"]),
                               "first_tick_ask": float(quote["ask"]), "exit_fill": float(closing["Price"]), "comment": comment})
        assert end.hour < 17 or (end.hour == 17 and end.minute == 0)
        reason = ("TP" if comment.startswith("tp ") else ("BE stop" if comment.startswith("sl ") and changes
                  else ("Initial SL" if comment.startswith("sl ") else comment)))
        records.append({"date": start.strftime("%Y-%m-%d"), "entry_time": opening["Time"], "entry_order": opening["Order"],
                        "side": opening["Type"], "entry": float(entry), "SL": float(sl), "TP": float(tp), "lots": float(lots),
                        "SL_distance_pips": float(risk_price / Decimal("0.0001")), "entry_equity_USD": float(Decimal(trade["equity_before_entry"])),
                        "intended_budget_USD": float(budget), "actual_initial_SL_risk_USD": float(initial_risk),
                        "raw_risk_lots": float(budget / per_lot_loss), "exit_time": closing["Time"], "exit_order": closing["Order"],
                        "exit_fill": float(closing["Price"]), "exit_reason": reason, "realized_profit_USD": float(closing["Profit"]),
                        "first_1R_server_time": first_time.isoformat() if first_time else None,
                        "first_1R_bid": float(first["bid"]) if first is not None else None,
                        "first_1R_ask": float(first["ask"]) if first is not None else None,
                        "BE_time": changes[0]["time"] if changes else None, "BE_change_count": len(changes), "audited_ticks": len(ticks)})
        if (i + 1) % 10 == 0:
            print("EURUSD trade, sizing and tick audit:", i + 1, "/", len(trades), flush=True)
    mt5.shutdown()
    export(ROOT / "trade_audit.csv", records)
    samples = records[:8] + [r for r in records if r["exit_reason"] == "ORB|TIMEEXIT"]
    assert len(samples) == 10
    export(ROOT / "sample_trades.csv", samples)
    blocks = Counter(re.findall(r"BLOCK ([^\r\n]+)", text))
    missing = [line for line in text.splitlines() if "M1 coverage" in line]
    summary = {"report_fields": fields, "trading_days": 65, "completed_ranges": len(ranges), "trades": len(trades),
               "lot_distribution": dict(Counter(r["entry_deal"]["Volume"] for r in trades)),
               "min_lot_blocks": sum(n for name, n in blocks.items() if "below broker minimum" in name),
               "EMA_blocks": blocks["closed higher-timeframe EMA"], "spread_blocks": sum(n for name, n in blocks.items() if name.startswith("spread")),
               "other_blocks": missing, "all_76_inputs_match_preset": True, "all_risks_within_budget": True,
               "protected_opening_orders": len(trades), "exact_2R_targets": len(trades), "fresh_M5_crossings": len(records),
               "BE_changes": sum(r["BE_change_count"] for r in records), "trades_reaching_1R": sum(r["first_1R_server_time"] is not None for r in records),
               "time_exits": time_exits, "daily_loss_closes": text.count("Close: daily halt"),
               "streak_halt_closes": text.count("Close: consecutive-loss halt"), "late_entries": 0, "duplicate_session_entries": 0,
               "execution_issues": issues, "audited_position_ticks": sum(r["audited_ticks"] for r in records), "samples": samples}
    (ROOT / "audit_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("EURUSD report, sizing, signal, SL/TP, BE and time-exit checks passed.", flush=True)


if __name__ == "__main__":
    main()
