"""Offline analysis of the registered native risk study; no terminal/account API."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "checks"))
from analyze_tester import ReportParser, read_text

SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
LEVELS = ("0.5", "1", "2", "5")
LABEL = "ILLUSTRATION ONLY - NOT A TRADING PLAN"
SEED, PATHS, HORIZON = 20261112, 10000, 100


def number(value):
    return float(str(value).replace(" ", "").replace(",", ""))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def table(path, rows):
    if not rows:
        return
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def folder(level, symbol):
    return ROOT / ("illustration_100pct" if level == "100" else "risk_scaling") / level.replace(".", "p") / symbol


def parsed_report(path):
    parser = ReportParser()
    parser.feed(read_text(path))
    fields = {}
    for row in parser.rows:
        for i, cell in enumerate(row[:-1]):
            if cell.endswith(":"):
                fields[cell[:-1]] = row[i + 1]
    fields["_native_inputs"] = dict(cell.split("=", 1) for row in parser.rows for cell in row
                                    if cell.startswith("Inp") and "=" in cell)
    orders, deals, mode, header = [], [], None, None
    for row in parser.rows:
        if row == ["Orders"]:
            mode, header = "orders", None
        elif row == ["Deals"]:
            mode, header = "deals", None
        elif mode and header is None and row and row[0] in ("Open Time", "Time"):
            header = row
        elif mode and header and len(row) == len(header) and row[0] and re.match(r"^\d{4}\.\d{2}\.\d{2}", row[0]):
            (orders if mode == "orders" else deals).append(dict(zip(header, row)))
    return fields, orders, deals


def timestamp(text):
    return dt.datetime.strptime(text, "%Y.%m.%d %H:%M:%S")


def journal_events(text, needle):
    result, seen = [], set()
    for line in text.splitlines():
        if needle not in line:
            continue
        times = re.findall(r"\b\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}\b", line)
        if not times:
            continue
        event_time = times[0]
        message = line[line.index(needle):]
        key = (event_time, message)
        if key not in seen:
            seen.add(key)
            result.append({"time": event_time, "message": message})
    return result


def analyze_case(level, symbol):
    p = folder(level, symbol)
    fields, orders, deals = parsed_report(p / "report.htm")
    completion = json.loads((p / "completion.json").read_text())
    if completion["state"] != "exited":
        raise ValueError(f"Incomplete native run: {p}")
    if number(fields["Initial Deposit"]) != 1000:
        raise ValueError("Wrong native initial deposit")
    preset_files = list(p.glob("risk_*.set"))
    if len(preset_files) != 1:
        raise ValueError("Expected one registered preset")
    expected_inputs = dict(line.split("=", 1) for line in preset_files[0].read_text(encoding="utf-16").splitlines()
                           if line and not line.startswith(";") and "=" in line)
    actual_inputs = fields["_native_inputs"]
    def equal(a, b):
        if a == b:
            return True
        try:
            return float(a) == float(b)
        except (ValueError, TypeError):
            return False
    discrepancies = {k:{"expected":expected_inputs.get(k),"actual":actual_inputs.get(k)}
                     for k in expected_inputs.keys() | actual_inputs.keys()
                     if not equal(expected_inputs.get(k),actual_inputs.get(k))}
    if discrepancies or len(actual_inputs) != 76:
        raise ValueError("Native/preset input mismatch: " + json.dumps(discrepancies))
    report_text = read_text(p / "report.htm")
    if not re.search(rf"InpRiskPercent={re.escape(level)}(?:\D|$)", report_text):
        raise ValueError("Risk input missing from native report")
    journal = (p / "EA_Journal.txt").read_text(encoding="utf-8")
    native = "\n".join(f.read_text(encoding="utf-8") for f in (p / "native_logs").glob("*.txt"))
    guard = journal_events(journal, "DAILY EQUITY LOSS LIMIT:")
    guard_closes = journal_events(journal, "Close: daily halt")
    table(p / ("ILLUSTRATION_ONLY_guard_activations.csv" if level == "100" else "guard_activations.csv"), guard)
    table(p / ("ILLUSTRATION_ONLY_guard_closes.csv" if level == "100" else "guard_closes.csv"), guard_closes)
    table(p / ("ILLUSTRATION_ONLY_orders.csv" if level == "100" else "orders.csv"), orders)
    table(p / ("ILLUSTRATION_ONLY_deals.csv" if level == "100" else "deals.csv"), deals)
    by_order = {o["Order"]: o for o in orders}
    pending, trades = None, []
    previous_balance = 1000.0
    for deal in deals:
        side = deal.get("Direction", "")
        balance = number(deal["Balance"])
        if side == "in":
            if pending is not None:
                raise ValueError("Multiple entry fills: dedicated reconciliation required, not silently assumed")
            order = by_order.get(deal["Order"], {})
            pending = {"symbol": symbol, "risk_pct": float(level), "entry_time": deal["Time"],
                       "side": deal["Type"], "volume": number(deal["Volume"]),
                       "entry_price": number(deal["Price"]), "original_SL": number(order.get("S / L") or 0),
                       "original_TP": number(order.get("T / P") or 0), "balance_before": previous_balance,
                       "entry_costs": number(deal["Commission"]) + number(deal["Swap"])}
        elif side == "out":
            if pending is None or abs(number(deal["Volume"]) - pending["volume"]) > 1e-8:
                raise ValueError("Partial/unmatched exit: dedicated reconciliation required")
            net = pending.pop("entry_costs") + number(deal["Profit"]) + number(deal["Commission"]) + number(deal["Swap"])
            pending.update(exit_time=deal["Time"], exit_price=number(deal["Price"]), net=net,
                           balance_after=balance, return_fraction=net / pending["balance_before"],
                           exit_comment=deal["Comment"])
            matching = [g for g in guard_closes if g["time"] == deal["Time"]]
            pending["daily_guard_close"] = bool(matching)
            trades.append(pending)
            pending = None
        previous_balance = balance
    if pending is not None:
        raise ValueError("Unclosed position at end of native report")
    expected_net = number(fields["Total Net Profit"])
    if abs(sum(t["net"] for t in trades) - expected_net) > 0.011:
        raise ValueError("Trade net does not reconcile to native report")
    daily = defaultdict(float)
    for offset in range(91):
        day = dt.datetime(2026, 7, 22) + dt.timedelta(days=offset)
        if day.weekday() < 5:
            daily[day.strftime("%Y.%m.%d")] = 0.0
    streak_count = max_count = 0
    streak_factor = 1.0
    longest_streak_pct = worst_streak_pct = 0.0
    for trade in trades:
        daily[trade["exit_time"][:10]] += trade["net"]
        if trade["net"] < 0:
            streak_count += 1
            streak_factor *= 1 + trade["return_fraction"]
            loss_pct = 100 * (1 - streak_factor)
            worst_streak_pct = max(worst_streak_pct, loss_pct)
            if streak_count > max_count:
                max_count, longest_streak_pct = streak_count, loss_pct
            elif streak_count == max_count:
                longest_streak_pct = max(longest_streak_pct, loss_pct)
        else:
            streak_count, streak_factor = 0, 1.0
    drawdown = fields["Equity Drawdown Maximal"]
    dd_cash, dd_pct = re.match(r"([\d .,-]+) \(([\d.]+)%\)", drawdown).groups()
    relative_dd_pct = float(fields["Equity Drawdown Relative"].split("%", 1)[0])
    daily_pct, running_balance = {}, 1000.0
    for day in sorted(daily):
        daily_pct[day] = 100 * daily[day] / running_balance if running_balance > 0 else None
        running_balance += daily[day]
    worst_day = min(daily, key=daily.get) if daily else None
    label = LABEL if level == "100" else "FROZEN RISK-SCALING RESEARCH"
    result = {"label": label, "risk_pct": float(level), "symbol": symbol, "trades": len(trades),
              "net": expected_net, "gross_profit": number(fields["Gross Profit"]),
              "gross_loss": number(fields["Gross Loss"]), "profit_factor": fields["Profit Factor"],
              "native_max_equity_drawdown_cash": number(dd_cash), "native_max_cash_drawdown_associated_pct": float(dd_pct),
              "native_max_equity_drawdown_pct": relative_dd_pct,
              "worst_realized_day": worst_day, "worst_realized_day_net": daily.get(worst_day, 0),
              "worst_realized_day_pct": min((v for v in daily_pct.values() if v is not None), default=None),
              "longest_losing_streak_trades": max_count, "longest_losing_streak_loss_pct": longest_streak_pct,
              "worst_losing_streak_loss_pct": worst_streak_pct, "daily_guard_activations": len(guard),
              "daily_guard_closed_trades": sum(t["daily_guard_close"] for t in trades),
              "final_balance": 1000 + expected_net, "history_quality": fields.get("History Quality"),
              "native_input_comparisons": len(actual_inputs), "native_input_mismatches": discrepancies,
              "native_fields": fields, "guard_events": guard, "guard_close_events": guard_closes,
              "data_quality_lines": [line for line in native.splitlines() if any(s in line.lower() for s in
                                      ["real ticks", "ticks absent", "mismatch", "generated ticks", "history ticks synchronized"])],
            "completed_trades": trades, "daily_realized_pnl": dict(daily), "daily_realized_pct": daily_pct}
    if level == "100":
        stopouts = [t for t in trades if re.search(r"\bstop.?out\b|^so\b", t["exit_comment"], re.I)]
        result["illustration"] = {
            "account_reached_zero": any(t["balance_after"] <= 0 for t in trades),
            "trades_before_zero": next((i for i,t in enumerate(trades,1) if t["balance_after"] <= 0), None),
            "loss_exceeding_entry_balance": [t for t in trades if -t["net"] > t["balance_before"] + 0.005],
            "broker_stopout_deals": stopouts,
            "stopout_before_original_SL": [t for t in stopouts if t["original_SL"] > 0 and
                                           ((t["side"] == "buy" and t["exit_price"] > t["original_SL"]) or
                                            (t["side"] == "sell" and t["exit_price"] < t["original_SL"]))],
            "trades_before_first_daily_halt": sum(t["entry_time"] <= guard[0]["time"] for t in trades) if guard else None,
            "last_entry": trades[-1]["entry_time"] if trades else None,
            "no_accepted_trade": not trades,
            "blocking_lines": [line for line in journal.splitlines() if any(s in line.lower() for s in
                               ["margin", "budget", "entry attempt", "equity loss limit"])],
        }
    save(p / ("ILLUSTRATION_ONLY_metrics.json" if level == "100" else "metrics.json"), result)
    table(p / ("ILLUSTRATION_ONLY_trades.csv" if level == "100" else "trades.csv"), trades)
    return result


def week_blocks(trades):
    first = dt.datetime(2026, 7, 20)
    weeks = {first + dt.timedelta(weeks=i): [] for i in range(14)}
    for trade in sorted(trades, key=lambda t: (t["exit_time"], t["symbol"])):
        when = timestamp(trade["exit_time"])
        week = (when - dt.timedelta(days=when.weekday())).replace(hour=0, minute=0, second=0)
        weeks.setdefault(week, []).append(trade["return_fraction"])
    return list(weeks.values())


def monte_carlo(blocks, paths=PATHS, horizon=HORIZON, seed=SEED):
    if not any(blocks):
        return {"status": "NOT_ESTIMABLE", "reason": "No closed trades"}
    rng = random.Random(seed)
    hits = [0, 0, 0]
    max_dd_values = []
    for _ in range(paths):
        equity = peak = 1000.0
        maximum = 0.0
        completed = 0
        ruined = False
        while completed < horizon:
            for value in blocks[rng.randrange(len(blocks))]:
                if value <= -1:
                    equity, ruined = 0.0, True
                elif not ruined:
                    equity *= 1 + value
                peak = max(peak, equity)
                maximum = max(maximum, (peak - equity) / peak)
                completed += 1
                if completed >= horizon:
                    break
        hits[0] += maximum >= .25
        hits[1] += maximum >= .50
        hits[2] += ruined  # Positive equity rounding near zero is not a mathematical 100% loss.
        max_dd_values.append(100 * maximum)
    max_dd_values.sort()
    return {"status": "EMPIRICAL_BLOCK_BOOTSTRAP", "seed": seed, "paths": paths,
            "closed_trades_per_path": horizon, "source_weeks": len(blocks),
            "nonempty_source_weeks": sum(bool(block) for block in blocks),
            "drawdown_basis": "realized equity at trade closes; not intratrade/tick equity",
            "probability_drawdown_ge_25pct": hits[0] / paths,
            "probability_drawdown_ge_50pct": hits[1] / paths,
            "probability_drawdown_100pct": hits[2] / paths,
            "hits": {"25pct": hits[0], "50pct": hits[1], "100pct": hits[2]},
            "median_max_drawdown_pct": max_dd_values[paths // 2],
            "p95_max_drawdown_pct": max_dd_values[math.ceil(paths * .95) - 1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    results, missing = [], []
    for level in (*LEVELS, "100"):
        for symbol in SYMBOLS:
            if not (folder(level, symbol) / "report.htm").exists():
                missing.append({"risk_pct": level, "symbol": symbol})
                continue
            results.append(analyze_case(level, symbol))
    if missing and not args.partial:
        raise SystemExit(f"Incomplete study: {len(results)}/15 native reports available")
    keys = ["label", "risk_pct", "symbol", "trades", "net", "profit_factor", "native_max_equity_drawdown_pct",
            "worst_realized_day_net", "longest_losing_streak_trades", "longest_losing_streak_loss_pct",
            "daily_guard_activations", "daily_guard_closed_trades", "final_balance"]
    table(ROOT / "risk_scaling_summary.csv", [{k:r[k] for k in keys} for r in results if r["risk_pct"] != 100])
    table(ROOT / "ILLUSTRATION_ONLY_summary.csv", [{k:r[k] for k in keys} for r in results if r["risk_pct"] == 100])
    save(ROOT / "analysis_progress.json", {"native_reports_analyzed": len(results), "missing": missing})
    if missing:
        print(json.dumps({"analyzed": len(results), "missing": len(missing)}))
        return
    simulations = []
    for level in LEVELS:
        selected = [r for r in results if r["risk_pct"] == float(level)]
        for symbol in (*SYMBOLS, "POOLED_HYPOTHETICAL"):
            trades = [t for r in selected if symbol == "POOLED_HYPOTHETICAL" or r["symbol"] == symbol for t in r["completed_trades"]]
            simulations.append({"risk_pct": float(level), "symbol": symbol, **monte_carlo(week_blocks(trades))})
    save(ROOT / "monte_carlo.json", simulations)
    table(ROOT / "monte_carlo_summary.csv", [{k:r.get(k) for k in ["risk_pct", "symbol", "paths",
          "probability_drawdown_ge_25pct", "probability_drawdown_ge_50pct", "probability_drawdown_100pct",
          "median_max_drawdown_pct", "p95_max_drawdown_pct"]} for r in simulations])
    save(ROOT / "all_results.json", results)
    print(json.dumps({"analyzed": len(results), "monte_carlo_sets": len(simulations)}))


if __name__ == "__main__":
    main()
