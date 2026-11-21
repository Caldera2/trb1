"""Offline descriptive comparisons only. No MT5 module, test run or strategy changes."""
from __future__ import annotations
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[2] / "logging_build/attempt_2"
PARENT = ROOT.parent
CURRENCIES = {"EURUSD": {"EUR", "USD"}, "GBPUSD": {"GBP", "USD"}, "USDJPY": {"JPY", "USD"}}
EXPECTED = {"EURUSD": (47, 50.15), "GBPUSD": (49, -27.16), "USDJPY": (41, 61.24)}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def export(name, rows):
    rows = list(rows)
    if not rows:
        (ROOT / name).write_text("", encoding="utf-8")
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (ROOT / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=keys)
        writer.writeheader(); writer.writerows(rows)


def broker_label(value):
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


def real_utc(value):
    # Every trade is in EU summer. These are broker labels, not real UTC.
    return broker_label(value)-timedelta(hours=3)


def matching_risk(trade, lines):
    stamp = trade["entry_time"]
    pattern = re.compile(r"(?P<date>\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d).*?SIZING budget=(?P<budget>[\d.]+) final_volume=(?P<volume>[\d.]+) native_SL_loss=(?P<risk>[\d.]+) entry=(?P<quote>[\d.]+) SL=(?P<sl>[\d.]+) currency=USD")
    found = []
    for number, line in enumerate(lines, 1):
        match = pattern.search(line)
        if match and match["date"] == stamp and abs(float(match["volume"])-trade["lots"]) < 1e-9 and abs(float(match["sl"])-trade["initial_SL"]) < 1e-9:
            found.append({"budget": float(match["budget"]), "native_risk_USD": float(match["risk"]),
                          "signal_quote": float(match["quote"]), "source_line": number, "full_log_line": line})
    assert len(found) == 1, (trade["key"], len(found))
    result = found[0]
    assert 0 < result["native_risk_USD"] <= result["budget"]+1e-8
    return result


def classify_exit(trade):
    stop = re.match(r"^sl\s+([\d.]+)", trade["exit_comment"], re.I)
    if not stop:
        return "TP" if trade["exit_comment"].lower().startswith("tp ") else "OTHER"
    stop_price = float(stop[1])
    tolerance = 0.0000005 if trade["symbol"] != "USDJPY" else 0.00005
    if abs(stop_price-trade["initial_SL"]) < tolerance:
        return "FULL_STOP"
    if abs(stop_price-trade["entry"]) < tolerance:
        return "BREAK_EVEN_STOP"
    return "OTHER_STOP"


def cohort(rows, symbol, flag, state):
    values = [r for r in rows if (symbol == "COMBINED" or r["symbol"] == symbol) and r[flag] == state]
    worst_usd = min(values, key=lambda r: r["net_USD"]) if values else None
    worst_r = min(values, key=lambda r: r["net_R"]) if values else None
    return {"pair": symbol, "flag": flag, "state": state, "count": len(values),
            "net_USD": sum(r["net_USD"] for r in values), "wins": sum(r["net_USD"] > 0 for r in values),
            "win_rate_percent": 100*sum(r["net_USD"] > 0 for r in values)/len(values) if values else None,
            "average_R": sum(r["net_R"] for r in values)/len(values) if values else None,
            "full_stop_outs": sum(r["exit_class"] == "FULL_STOP" for r in values),
            "break_even_exits": sum(r["exit_class"] == "BREAK_EVEN_STOP" for r in values),
            "worst_USD": worst_usd["net_USD"] if worst_usd else None,
            "worst_USD_trade": worst_usd["key"] if worst_usd else None,
            "worst_R": worst_r["net_R"] if worst_r else None,
            "worst_R_trade": worst_r["key"] if worst_r else None,
            "small_cell": 0 < len(values) < 10,
            "source_coverage": "PARTIAL_EUR" if symbol == "EURUSD" else "PARTIAL_JPY" if symbol == "USDJPY" else "NAMED_SCHEDULES_READ" if symbol == "GBPUSD" else "MIXED_PARTIAL"}


def main():
    assert BASE.exists(), BASE
    trades = read(PARENT / "part_a_trades.json")
    events = read(ROOT / "release_catalog.json")
    timed = [{**event, "moment": datetime.fromisoformat(event["utc"])} for event in events if event["utc"]]
    untimed = [{**event, "possible_from": datetime.fromisoformat(event["utc_possible_start"]), "possible_to": datetime.fromisoformat(event["utc_possible_end"])} for event in events if not event["utc"]]
    trace = []
    flags = ("release_30m_before_entry", "release_during_trade", "release_10m_before_SL")
    for symbol, (count, net) in EXPECTED.items():
        subset = [r for r in trades if r["symbol"] == symbol]
        assert len(subset) == count and abs(sum(r["net_USD"] for r in subset)-net) < 1e-8
    for trade in trades:
        path = BASE / trade["symbol"] / "EA_Journal.txt"
        risk = matching_risk(trade, path.read_text(encoding="utf-8-sig").splitlines())
        trade.update(initial_planned_SL_risk_USD=risk["native_risk_USD"], net_R=trade["net_USD"]/risk["native_risk_USD"],
                     exit_class=classify_exit(trade), counted_currencies="/".join(sorted(CURRENCIES[trade["symbol"]])))
        assert trade["exit_class"] != "OTHER_STOP", trade["key"]
        trace.append({"trade": trade["key"], "entry_time": trade["entry_time"], "volume": trade["lots"], "initial_SL": trade["initial_SL"],
                      **risk, "journal": str(path), "journal_SHA256": hashlib.sha256(path.read_bytes()).hexdigest()})
        en, ex = real_utc(trade["entry_tick_broker"]), real_utc(trade["exit_tick_broker"])
        intervals = {flags[0]: (en-timedelta(minutes=30), en), flags[1]: (en, ex), flags[2]: (ex-timedelta(minutes=10), ex)}
        currencies = CURRENCIES[trade["symbol"]]
        trade["entry_real_UTC"], trade["exit_real_UTC"] = en.isoformat(), ex.isoformat()
        for flag, (left, right) in intervals.items():
            if flag == flags[2] and trade["exit_class"] not in ("FULL_STOP", "BREAK_EVEN_STOP", "OTHER_STOP"):
                trade[flag] = "NOT_APPLICABLE"
                trade[flag+"_events"] = ""
                trade[flag+"_untimed_possible"] = ""
                continue
            exact = [e for e in timed if e["currency"] in currencies and left <= e["moment"] and (e["moment"] <= right if flag == flags[2] else e["moment"] < right)]
            possible = [e for e in untimed if e["currency"] in currencies and e["possible_from"] <= right and e["possible_to"] > left]
            trade[flag] = "YES" if exact else "UNKNOWN_TIME" if possible else "NO_LISTED_MATCH"
            trade[flag+"_events"] = ";".join(e["id"] for e in exact)
            trade[flag+"_untimed_possible"] = ";".join(e["id"] for e in possible)
    comparisons = [cohort(trades, symbol, flag, state) for symbol in (*EXPECTED, "COMBINED") for flag in flags for state in ("YES", "NO_LISTED_MATCH", "UNKNOWN_TIME", "NOT_APPLICABLE")]
    export("trade_overlap_flags.csv", trades)
    export("risk_denominator_trace.csv", trace)
    export("overlap_comparison.csv", comparisons)
    (ROOT / "trade_overlap_flags.json").write_text(json.dumps(trades, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    (ROOT / "overlap_comparison.json").write_text(json.dumps(comparisons, indent=2)+"\n", encoding="utf-8")
    with (PARENT / "ten_largest_adverse_5min.csv").open(encoding="utf-8", newline="") as file:
        windows = list(csv.DictReader(file))
    neighbours = []
    for window in windows:
        left, right = real_utc(window["worst_5min_start"]), real_utc(window["worst_5min_end"])
        candidates = [e for e in timed if e["currency"] in CURRENCIES[window["symbol"]]]
        before = max((e for e in candidates if e["moment"] <= left), key=lambda e: e["moment"], default=None)
        after = min((e for e in candidates if e["moment"] >= right), key=lambda e: e["moment"], default=None)
        inside = [e for e in candidates if left < e["moment"] < right]
        unknown = [e for e in untimed if e["currency"] in CURRENCIES[window["symbol"]] and e["possible_from"] < right and e["possible_to"] > left]
        row = {"trade": window["key"], "date": window["date"], "window_broker_start": window["worst_5min_start"], "window_broker_end": window["worst_5min_end"],
               "adverse_change_USD": float(window["worst_5min_pnl_change_USD"])}
        for label, event, boundary in (("before", before, left), ("after", after, right)):
            row.update({label+"_event": event["name"] if event else "none listed", label+"_agency": event["agency"] if event else None,
                        label+"_broker_time": event["broker_time"] if event else None,
                        label+"_minutes_away": abs((event["moment"]-boundary).total_seconds()/60) if event else None,
                        label+"_source": event["source_url"] if event else None, label+"_event_id": event["id"] if event else None})
        row["inside_events"] = "; ".join(e["agency"]+": "+e["name"]+" @ "+e["broker_time"] for e in inside)
        row["inside_event_ids"] = ";".join(e["id"] for e in inside)
        row["untimed_same_window_possible"] = "; ".join(e["agency"]+": "+e["name"] for e in unknown)
        row["unavailable_source_warning"] = "Destatis historical schedule unavailable; ECB statistical coverage partial" if window["symbol"] == "EURUSD" else "Japanese series coverage partial; some decision times unspecified" if window["symbol"] == "USDJPY" else "Only named official sources; not an exhaustive news calendar"
        neighbours.append(row)
    export("ten_adverse_windows_release_neighbours.csv", neighbours)
    sl_rows = []
    for trade in trades:
        if trade[flags[2]] == "YES":
            ex = datetime.fromisoformat(trade["exit_real_UTC"])
            for event in timed:
                if event["id"] in trade[flags[2]+"_events"].split(";"):
                    sl_rows.append({"trade": trade["key"], "exit_broker": trade["exit_tick_broker"], "exit_class": trade["exit_class"],
                                    "net_USD": trade["net_USD"], "net_R": trade["net_R"], "release": event["name"], "agency": event["agency"],
                                    "release_broker": event["broker_time"], "minutes_before_SL": (ex-event["moment"]).total_seconds()/60,
                                    "source_url": event["source_url"], "source_snapshot": event["source_snapshot"]})
    export("SL_exits_within_10m_of_listed_release.csv", sl_rows)
    hourly = []
    for pair in (*EXPECTED, "COMBINED"):
        relevant = set().union(*CURRENCIES.values()) if pair == "COMBINED" else CURRENCIES[pair]
        for hour in range(24):
            selected = [r for r in trades if (pair == "COMBINED" or r["symbol"] == pair) and int(r["entry_time"][11:13]) == hour]
            counted = [e for e in timed if e["currency"] in relevant and "2026-07-22" <= e["broker_time"][:10] <= "2026-10-20"
                       and datetime.fromisoformat(e["broker_time"]).weekday() < 5 and int(e["broker_time"][11:13]) == hour]
            hourly.append({"pair": pair, "entry_hour_broker": hour, "trades": len(selected), "full_stop_outs": sum(r["exit_class"] == "FULL_STOP" for r in selected),
                           "break_even_exits": sum(r["exit_class"] == "BREAK_EVEN_STOP" for r in selected), "all_SL_exits": sum("STOP" in r["exit_class"] for r in selected),
                           "net_USD": sum(r["net_USD"] for r in selected), "listed_timed_release_records_in_hour_over_65_weekdays": len(counted),
                           "distinct_release_instants_in_hour": len({e["utc"] for e in counted})})
    export("entry_hour_table.csv", hourly)
    summary = {"trades": len(trades), "net_USD": round(sum(r["net_USD"] for r in trades), 2), "risk_log_matches": len(trace),
               "exit_classes": dict(Counter(r["exit_class"] for r in trades)), "timed_release_records": len(timed), "untimed_release_records": len(untimed),
               "matched_SL_trades_10m": len({r["trade"] for r in sl_rows}), "SL_release_pairs_10m": len(sl_rows),
               "adverse_windows_with_timed_release_inside": sum(bool(r["inside_events"]) for r in neighbours),
               "comparison": comparisons, "adverse_windows": neighbours, "hourly": hourly,
               "all_R_denominators": "Original native_SL_loss at final volume from exact matching frozen SIZING log; no reference risk substituted",
               "Part_B": "CANCELLED", "new_backtests": 0, "terminal_access": "NONE — saved files only"}
    (ROOT / "RESULTS.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k: v for k,v in summary.items() if k not in ("comparison", "adverse_windows", "hourly")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
