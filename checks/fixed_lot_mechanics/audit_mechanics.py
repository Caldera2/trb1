"""Audit native MT5 report/Journal and broker ticks; never submit orders."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from analyze_tester import ReportParser, read_text


def stamp(text):
    # MT5's series labels are broker server times, preserved as numeric labels.
    return datetime.strptime(text, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)


def main():
    report = ReportParser()
    report.feed(read_text(ROOT / "fixed_001_report.htm"))
    fields = {}
    for row in report.rows:
        for i, cell in enumerate(row[:-1]):
            if cell.endswith(":"):
                fields[cell[:-1]] = row[i + 1]
    tables = {}
    for name in ("Orders", "Deals"):
        start = report.rows.index([name])
        header = report.rows[start + 1]
        rows = []
        for row in report.rows[start + 2:]:
            if row == ["Deals"]:
                break
            if len(row) == len(header) and re.match(r"\d{4}\.\d{2}\.\d{2}", row[0]):
                rows.append(dict(zip(header, row)))
        tables[name] = rows
        with (ROOT / (name.lower() + ".csv")).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)
    orders = {row["Order"]: row for row in tables["Orders"]}
    text = read_text(ROOT / "fixed_visual_agent.log")
    defaults = dict(line.split("=", 1) for line in read_text(ROOT.parent / "ORB_Defaults_Check_20261021.set").splitlines())
    actual = dict((k, v.strip()) for k, v in re.findall(r"\b(Inp\w+)=(.*)", text))
    differences = {}
    for key, value in defaults.items():
        found = actual.get(key)
        try:
            equal = Decimal(found) == Decimal(value)
        except Exception:
            equal = found == value
        if not equal:
            differences[key] = {"default": value, "actual": found}
    assert differences == {"InpSizing": {"default": "0", "actual": "1"}}, differences
    ranges = {day: (Decimal(hi), Decimal(lo)) for day, hi, lo in re.findall(
        r"ORB\|0\|(\d{8}) range high=([\d.]+) low=([\d.]+)", text)}
    changes = defaultdict(list)
    pattern = (r"(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+position modified "
               r"\[#(\d+) (buy|sell) ([\d.]+) XAUUSD ([\d.]+) sl: ([\d.]+) tp: ([\d.]+)\]")
    for time, ticket, side, volume, entry, sl, tp in re.findall(pattern, text):
        changes[ticket].append({"time": time, "side": side, "volume": volume, "entry": entry, "sl": sl, "tp": tp})
    active = None
    trades = []
    for deal in tables["Deals"]:
        if deal["Type"] == "balance":
            continue
        if deal["Direction"] == "in":
            assert active is None, "Overlapping positions"
            active = {"entry_deal": deal, "entry_order": orders[deal["Order"]]}
        elif deal["Direction"] == "out":
            assert active is not None
            active.update(exit_deal=deal, exit_order=orders[deal["Order"]])
            trades.append(active)
            active = None
        else:
            raise AssertionError(deal)
    assert active is None
    assert len(trades) == 47
    assert len(tables["Orders"]) == 94
    assert len(tables["Deals"]) == 95  # Includes the initial deposit row.
    assert len(ranges) == 65
    assert fields["History Quality"] == "100% real ticks"
    session_counts = Counter(t["entry_deal"]["Comment"] for t in trades)
    assert max(session_counts.values()) == 1
    issues = [line for line in text.splitlines() if re.search(r"failed|error|retcode=|rejected|unavailable|ambiguous", line, re.I)]
    assert not issues, issues
    for trade in trades:
        opening = trade["entry_deal"]
        order = trade["entry_order"]
        time = stamp(opening["Time"])
        assert time.hour >= 8 and time.strftime("%H:%M:%S") >= "08:35:00" and time.hour < 12
        assert opening["Volume"] == "0.01"
        assert Decimal(order["S / L"]) > 0 and Decimal(order["T / P"]) > 0
        side = 1 if opening["Type"] == "buy" else -1
        entry, sl, tp = (Decimal(opening["Price"]), Decimal(order["S / L"]), Decimal(order["T / P"]))
        hi, lo = ranges[time.strftime("%Y%m%d")]
        assert sl == (lo if side > 0 else hi)
        risk = side * (entry - sl)
        assert risk > 0 and side * (tp - entry) == 2 * risk
        modifications = changes[opening["Order"]]
        assert len(modifications) <= 1
        for modification in modifications:
            assert Decimal(modification["sl"]) == entry
            assert side * (Decimal(modification["sl"]) - sl) > 0
            assert Decimal(modification["tp"]) == tp
        trade.update(initial_risk_price=float(risk), direction=side,
                     modifications=modifications, original_sl=float(sl), original_tp=float(tp))
    assert sum(len(t["modifications"]) for t in trades) == 21
    assert text.count("SL improved to") == 21
    (ROOT / "trades.json").write_text(json.dumps(trades, indent=2), encoding="utf-8")
    print("Native report audit: 47 protected 0.01-lot entries, exact opposite-boundary SL and 2R TP; 21 single stop improvements; no repeated-session or late entries.", flush=True)

    import MetaTrader5 as mt5
    import numpy as np
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe", timeout=10000), mt5.last_error()
    audits = []
    for i, trade in enumerate(trades):
        opening, closing = trade["entry_deal"], trade["exit_deal"]
        start, end = stamp(opening["Time"]), stamp(closing["Time"])
        ticks = mt5.copy_ticks_range("XAUUSD", start, end + timedelta(seconds=1), mt5.COPY_TICKS_ALL)
        assert ticks is not None and len(ticks), (opening["Order"], mt5.last_error())
        side, entry, risk = trade["direction"], float(opening["Price"]), trade["initial_risk_price"]
        market = ticks["bid"] if side > 0 else ticks["ask"]
        rs = side * (market - entry) / risk
        indices = np.flatnonzero(rs >= 1 - 1e-9)
        first = ticks[int(indices[0])] if len(indices) else None
        first_time = datetime.fromtimestamp(int(first["time_msc"]) / 1000, timezone.utc) if first is not None else None
        modifications = trade["modifications"]
        if modifications:
            assert first_time is not None
            assert first_time.replace(microsecond=0) == stamp(modifications[0]["time"]), (opening["Order"], first_time, modifications)
        else:
            assert first_time is None, ("1R reached without a modification", opening, first_time, closing)
        bar_start = start.replace(minute=start.minute // 5 * 5, second=0)
        bars = mt5.copy_rates_range("XAUUSD", mt5.TIMEFRAME_M5, bar_start - timedelta(minutes=10), bar_start - timedelta(seconds=1))
        assert bars is not None and len(bars) == 2
        hi, lo = ranges[start.strftime("%Y%m%d")]
        previous, reference = (float(bars[0]["close"]), float(bars[1]["close"]))
        if side > 0:
            assert reference > float(hi) + .10 and previous <= float(hi) + .10
        else:
            assert reference < float(lo) - .10 and previous >= float(lo) - .10
        audits.append({"entry_order": opening["Order"], "entry_time": opening["Time"], "exit_time": closing["Time"],
                       "side": opening["Type"], "entry_price": entry, "initial_sl": trade["original_sl"], "tp": trade["original_tp"],
                       "initial_risk_price": risk, "closed_M5_close": reference, "previous_M5_close": previous,
                       "tick_count": len(ticks), "maximum_R_to_exit_second": float(rs.max()),
                       "first_1R_server_time": first_time.isoformat() if first_time else None,
                       "first_1R_bid": float(first["bid"]) if first is not None else None,
                       "first_1R_ask": float(first["ask"]) if first is not None else None,
                       "first_1R_multiple": float(rs[int(indices[0])]) if len(indices) else None,
                       "stop_modification_time": modifications[0]["time"] if modifications else None,
                       "stop_modification_count": len(modifications), "exit_comment": closing["Comment"],
                       "exit_price": float(closing["Price"]), "reported_profit_USD": float(closing["Profit"])})
        if (i + 1) % 10 == 0:
            print("Broker tick and candle audit:", i + 1, "/", len(trades), flush=True)
    mt5.shutdown()
    with (ROOT / "trade_mechanics_audit.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(audits[0]))
        writer.writeheader()
        writer.writerows(audits)
    result = {"report_fields": fields, "only_input_change": differences, "trading_days": len(ranges),
              "trades": len(trades), "opening_orders_with_SL_TP": len(trades), "exact_2R_targets": len(trades),
              "confirmed_fresh_M5_crossings": len(audits), "entries_after_cutoff": 0, "repeated_session_entries": 0,
              "break_even_changes": 21, "trades_reaching_1R": sum(a["first_1R_server_time"] is not None for a in audits),
              "hard_time_exits": text.count("Close: session hard time exit"), "daily_halt_closes": text.count("Close: daily halt"),
              "filter_blocks": dict(Counter(re.findall(r"BLOCK ([^\r\n]+)", text))), "execution_issues": issues,
              "exit_comments": dict(Counter(a["exit_comment"] for a in audits)), "audits": audits}
    (ROOT / "mechanics_analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("All report, Journal, tick and candle checks passed.", flush=True)


if __name__ == "__main__":
    main()
