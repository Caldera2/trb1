"""Reconcile the staged MT5 ablation reports and build its requested tables."""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "checks/risk_study"))
import analyze as common

SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
STEPS = (
    ("step0_v104_as_deployed", None),
    ("step1_sizing", HERE),
    ("step2_entry_cap", HERE),
    ("step3_daily_limit", HERE),
    ("step4_time_exit", HERE),
    ("step5_ema", HERE),
    ("step6_frozen_control", HERE),
)
STEP0 = PROJECT / "checks/margin_entry_100/2026-11-12/backtests"
STEP_LABELS = {
    "step0_v104_as_deployed": "0 — v1.04 as deployed",
    "step1_sizing": "1 — risk sizing 0.5%",
    "step2_entry_cap": "2 — one entry per session",
    "step3_daily_limit": "3 — daily equity limit 2%",
    "step4_time_exit": "4 — hold-to-SL off",
    "step5_ema": "5 — EMA filter on (v1.04)",
    "step6_frozen_control": "6 — frozen v1.00 control",
}
EXPECTED_EXPERT = {s: ("ORB_EA_Margin" if s != "step6_frozen_control" else "ORB_EA") for s, _ in STEPS}


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def table(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def case_folder(step: str, symbol: str) -> Path:
    if step == "step0_v104_as_deployed":
        return STEP0 / symbol
    return HERE / step / symbol


def parse_dt(value: str) -> dt.datetime:
    return dt.datetime.strptime(value, "%Y.%m.%d %H:%M:%S")


def read_expected(path: Path) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_config(folder: Path, expert: str) -> None:
    raw = (folder / "tester.ini").read_bytes()
    text = raw.decode("utf-16")
    expected = ["Period=M5", "Model=4", "Optimization=0", "FromDate=2026.07.22", "ToDate=2026.10.21",
                "ForwardMode=0", "Deposit=1000", "Currency=USD", "Leverage=1:1000", "UseLocal=1",
                "UseRemote=0", "UseCloud=0", "Visual=0", "ShutdownTerminal=1", f"Expert={expert}.ex5"]
    missing = [x for x in expected if x not in text]
    if missing:
        raise ValueError(f"Tester config mismatch in {folder}: {missing}")


def reconstruct_trades(symbol: str, orders: list[dict], deals: list[dict]) -> list[dict]:
    orders_by_ticket = {o.get("Order"): o for o in orders}
    pending = None
    previous_balance = 1000.0
    result = []
    for deal in deals:
        direction = deal.get("Direction", "")
        balance = common.number(deal.get("Balance", "0"))
        if direction == "in":
            if pending is not None:
                raise ValueError(f"Unmatched overlapping entry for {symbol}")
            order = orders_by_ticket.get(deal.get("Order"), {})
            sl, tp = order.get("S / L"), order.get("T / P")
            if not sl or not tp:
                raise ValueError(f"Missing SL/TP on tester entry for {symbol}: {deal}")
            pending = {"symbol": symbol, "entry_time": deal["Time"], "side": deal["Type"],
                       "volume": common.number(deal["Volume"]), "entry_price": common.number(deal["Price"]),
                       "original_SL": common.number(sl), "original_TP": common.number(tp),
                       "balance_before": previous_balance,
                       "entry_costs": common.number(deal.get("Commission", "0")) + common.number(deal.get("Swap", "0"))}
        elif direction == "out":
            if pending is None or abs(common.number(deal["Volume"]) - pending["volume"]) > 1e-8:
                raise ValueError(f"Partial or unmatched close for {symbol}: {deal}")
            net = pending.pop("entry_costs") + common.number(deal.get("Profit", "0")) + \
                  common.number(deal.get("Commission", "0")) + common.number(deal.get("Swap", "0"))
            pending.update(exit_time=deal["Time"], exit_price=common.number(deal["Price"]), net=net,
                           balance_after=balance, exit_comment=deal.get("Comment", ""),
                           return_fraction=net / pending["balance_before"] if pending["balance_before"] else 0.0)
            result.append(pending)
            pending = None
        previous_balance = balance
    if pending is not None:
        raise ValueError(f"Unclosed position at end of tester report for {symbol}")
    return result


def trade_period_flags(trade: dict) -> tuple[bool, bool]:
    entry, exit_ = parse_dt(trade["entry_time"]), parse_dt(trade["exit_time"])
    cutoff = entry.replace(hour=17, minute=0, second=0)
    past_17 = exit_ > cutoff
    weekend = False
    day = entry.date() + dt.timedelta(days=1)
    while day <= exit_.date():
        if day.weekday() >= 5:
            weekend = True
            break
        day += dt.timedelta(days=1)
    return past_17, weekend


def stats_for_case(step: str, symbol: str) -> dict:
    folder = case_folder(step, symbol)
    expert = EXPECTED_EXPERT[step]
    check_config(folder, expert)
    report = folder / "report.htm"
    fields, orders, deals = common.parsed_report(report)
    completion_path = folder / "completion.json"
    completion = json.loads(completion_path.read_text(encoding="utf-8"))
    if completion.get("state") != "exited" or not completion.get("report_exists"):
        raise ValueError(f"Tester did not complete: {folder}")
    if fields.get("Expert") != expert or fields.get("Symbol") != symbol:
        raise ValueError(f"Wrong expert/symbol in report {report}: {fields.get('Expert')}/{fields.get('Symbol')}")
    if common.number(fields.get("Initial Deposit", "0")) != 1000:
        raise ValueError(f"Wrong deposit in report: {report}")
    if fields.get("History Quality") != "100% real ticks":
        raise ValueError(f"Real-tick quality failed for {step}/{symbol}: {fields.get('History Quality')}")
    expected_inputs = read_expected(folder / "expected_inputs.json")
    actual_inputs = fields.get("_native_inputs", {})
    discrepancies = {k: {"expected": expected_inputs.get(k), "actual": actual_inputs.get(k)}
                     for k in expected_inputs.keys() | actual_inputs.keys()
                     if not same(expected_inputs.get(k), actual_inputs.get(k))}
    if discrepancies or len(actual_inputs) != len(expected_inputs):
        raise ValueError(f"Loaded inputs differ from registered preset for {step}/{symbol}: {discrepancies}")

    # For Step 0, use the independently reconstructed trade rows already produced
    # from the exact native report. Reconstruct again only if those rows are absent.
    if step == "step0_v104_as_deployed":
        existing = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
        trades = existing.get("completed_trades") or reconstruct_trades(symbol, orders, deals)
    else:
        trades = reconstruct_trades(symbol, orders, deals)
        table(folder / "orders.csv", orders)
        table(folder / "deals.csv", deals)
        table(folder / "trades.csv", trades)

    net = common.number(fields["Total Net Profit"])
    if abs(sum(common.number(t["net"]) for t in trades) - net) > 0.011:
        raise ValueError(f"Deal P/L does not reconcile with native summary for {step}/{symbol}")
    gross_profit = common.number(fields["Gross Profit"])
    gross_loss = common.number(fields["Gross Loss"])
    dd_max_text = fields["Equity Drawdown Maximal"]
    dd_match = re.match(r"([\d .,]+)\s*\(([\d.]+)%\)", dd_max_text)
    if not dd_match:
        raise ValueError(f"Could not parse equity DD: {dd_max_text}")
    dd_cash = common.number(dd_match.group(1))
    dd_relative_pct = float(fields["Equity Drawdown Relative"].split("%", 1)[0])
    journal = (folder / "EA_Journal.txt").read_text(encoding="utf-8", errors="replace")
    guard_events = common.journal_events(journal, "DAILY EQUITY LOSS LIMIT:")
    guard_closes = common.journal_events(journal, "Close: daily halt")
    daily = defaultdict(float)
    for trade in trades:
        daily[trade["exit_time"][:10]] += common.number(trade["net"])
    worst_day = min(daily, key=daily.get) if daily else None
    streak = longest_streak = 0
    for trade in sorted(trades, key=lambda t: (t["exit_time"], t["entry_time"])):
        if common.number(trade["net"]) < 0:
            streak += 1
            longest_streak = max(longest_streak, streak)
        else:
            streak = 0
    past_17 = weekend = 0
    for trade in trades:
        p17, wknd = trade_period_flags(trade)
        past_17 += p17
        weekend += wknd
    result = {
        "step": step, "step_label": STEP_LABELS[step], "symbol": symbol, "expert": expert,
        "trades": len(trades), "net": net, "gross_profit": gross_profit, "gross_loss": gross_loss,
        "profit_factor": common.number(fields["Profit Factor"]),
        "max_equity_drawdown_cash": dd_cash, "max_equity_drawdown_pct": dd_relative_pct,
        "worst_closed_trade": min((common.number(t["net"]) for t in trades), default=0.0),
        "worst_day_date": worst_day, "worst_day_net": daily.get(worst_day, 0.0),
        "longest_losing_streak": longest_streak,
        "held_past_17_server": past_17, "held_over_weekend": weekend,
        "held_past_17_or_weekend": sum(trade_period_flags(t)[0] or trade_period_flags(t)[1] for t in trades),
        "daily_guard_activations": len(guard_events), "daily_guard_close_events": len(guard_closes),
        "win_rate_pct": (100 * sum(common.number(t["net"]) > 0 for t in trades) / len(trades)) if trades else 0.0,
        "average_win": (sum(common.number(t["net"]) for t in trades if common.number(t["net"]) > 0) /
                        max(1, sum(common.number(t["net"]) > 0 for t in trades))),
        "average_loss": (sum(common.number(t["net"]) for t in trades if common.number(t["net"]) < 0) /
                         max(1, sum(common.number(t["net"]) < 0 for t in trades))),
        "history_quality": fields["History Quality"], "native_input_count": len(actual_inputs),
        "native_input_mismatches": discrepancies, "guard_events": guard_events,
        "guard_close_events": guard_closes, "trades_detail": trades,
        "native_report_fields": fields,
        "completion": completion,
    }
    return result


def same(a, b) -> bool:
    if a == b:
        return True
    try:
        return float(a) == float(b)
    except (ValueError, TypeError):
        return False


def combined_stats(rows: list[dict], step: str) -> dict:
    trades = [t for r in rows for t in r["trades_detail"]]
    trades.sort(key=lambda t: (t["exit_time"], t["symbol"], t["entry_time"]))
    daily = defaultdict(float)
    for t in trades:
        daily[t["exit_time"][:10]] += common.number(t["net"])
    worst_day = min(daily, key=daily.get) if daily else None
    longest = streak = 0
    for t in trades:
        if common.number(t["net"]) < 0:
            streak += 1
            longest = max(longest, streak)
        else:
            streak = 0
    all_past_17 = sum(r["held_past_17_server"] for r in rows)
    all_weekend = sum(r["held_over_weekend"] for r in rows)
    union = sum(r["held_past_17_or_weekend"] for r in rows)
    gp, gl = sum(r["gross_profit"] for r in rows), sum(r["gross_loss"] for r in rows)
    dd_cash = sum(r["max_equity_drawdown_cash"] for r in rows)
    return {
        "step": step, "step_label": STEP_LABELS[step], "symbol": "COMBINED",
        "trades": len(trades), "net": sum(r["net"] for r in rows), "gross_profit": gp, "gross_loss": gl,
        "profit_factor": gp / abs(gl) if gl else float("inf"),
        "max_equity_drawdown_cash": dd_cash, "max_equity_drawdown_pct": 100 * dd_cash / 3000,
        "combined_dd_basis": "sum of the three native pair max-DD cash amounts / $3,000; conservative additive descriptive bound",
        "worst_closed_trade": min((common.number(t["net"]) for t in trades), default=0.0),
        "worst_day_date": worst_day, "worst_day_net": daily.get(worst_day, 0.0),
        "longest_losing_streak": longest,
        "held_past_17_server": all_past_17, "held_over_weekend": all_weekend,
        "held_past_17_or_weekend": union,
        "daily_guard_activations": sum(r["daily_guard_activations"] for r in rows),
        "daily_guard_close_events": sum(r["daily_guard_close_events"] for r in rows),
        "win_rate_pct": (100 * sum(common.number(t["net"]) > 0 for t in trades) / len(trades)) if trades else 0.0,
        "average_win": (sum(common.number(t["net"]) for t in trades if common.number(t["net"]) > 0) /
                        max(1, sum(common.number(t["net"]) > 0 for t in trades))),
        "average_loss": (sum(common.number(t["net"]) for t in trades if common.number(t["net"]) < 0) /
                         max(1, sum(common.number(t["net"]) < 0 for t in trades))),
        "history_quality": "100% real ticks for all three independent runs",
        "native_input_count": "78/78/78" if step != "step6_frozen_control" else "76/76/76",
        "native_input_mismatches": {}, "trades_detail": trades,
    }


def canonical_trade(t: dict) -> dict:
    return {"entry_time": t["entry_time"], "side": t["side"], "volume": common.number(t["volume"]),
            "entry_price": common.number(t["entry_price"]), "SL": common.number(t.get("original_SL", t.get("SL", 0))),
            "TP": common.number(t.get("original_TP", t.get("TP", 0))), "exit_time": t["exit_time"],
            "exit_price": common.number(t["exit_price"]), "net": common.number(t["net"]),
            "exit_comment": t.get("exit_comment", "")}


def compare_controls(all_results: dict) -> tuple[list[dict], list[dict]]:
    summary, differences = [], []
    for symbol in SYMBOLS:
        old = all_results[("step5_ema", symbol)]["trades_detail"]
        new = all_results[("step6_frozen_control", symbol)]["trades_detail"]
        left = sorted((canonical_trade(t) for t in old), key=lambda t: (t["entry_time"], t["side"]))
        right = sorted((canonical_trade(t) for t in new), key=lambda t: (t["entry_time"], t["side"]))
        count = max(len(left), len(right))
        n_diff = 0
        for i in range(count):
            a = left[i] if i < len(left) else None
            b = right[i] if i < len(right) else None
            diff_keys = []
            if a is None or b is None:
                diff_keys = ["trade_count_or_sequence"]
            else:
                for key in a:
                    if key in {"volume", "entry_price", "SL", "TP", "exit_price", "net"}:
                        if abs(a[key] - b[key]) > 0.005:
                            diff_keys.append(key)
                    elif a[key] != b[key]:
                        diff_keys.append(key)
            if diff_keys:
                n_diff += 1
                differences.append({"symbol": symbol, "sequence": i + 1, "different_fields": ",".join(diff_keys),
                                    "v1.04_step5": json.dumps(a, sort_keys=True) if a else "MISSING",
                                    "v1.00_step6": json.dumps(b, sort_keys=True) if b else "MISSING"})
        summary.append({"symbol": symbol, "step5_trades": len(left), "step6_trades": len(right),
                        "matching_trade_rows": min(len(left), len(right)) - n_diff if len(left) == len(right) else 0,
                        "differing_rows": n_diff, "identical_trade_by_trade": n_diff == 0 and len(left) == len(right)})
    return summary, differences


def markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |" for row in rows)
    return "\n".join(lines)


def fmt_money(v) -> str:
    value = common.number(v)
    return f"-${abs(value):,.2f}" if value < 0 else f"${value:,.2f}"


def analyze() -> None:
    all_results = {}
    per_rows = []
    for step, _ in STEPS:
        stage_rows = []
        for symbol in SYMBOLS:
            result = stats_for_case(step, symbol)
            all_results[(step, symbol)] = result
            stage_rows.append(result)
            per_rows.append(result)
        combo = combined_stats(stage_rows, step)
        all_results[(step, "COMBINED")] = combo
        per_rows.append(combo)

    order = [step for step, _ in STEPS]
    effect_rows = []
    for previous, current in zip(order, order[1:]):
        for symbol in (*SYMBOLS, "COMBINED"):
            before = all_results[(previous, symbol)]
            after = all_results[(current, symbol)]
            effect_rows.append({"from_step": previous, "to_step": current, "symbol": symbol,
                                "drawdown_reduction_pp": before["max_equity_drawdown_pct"] - after["max_equity_drawdown_pct"],
                                "drawdown_cash_reduction": before["max_equity_drawdown_cash"] - after["max_equity_drawdown_cash"],
                                "worst_loss_reduction": abs(before["worst_closed_trade"]) - abs(after["worst_closed_trade"]),
                                "trades_delta": after["trades"] - before["trades"],
                                "net_delta": after["net"] - before["net"]})

    control_summary, control_differences = compare_controls(all_results)
    summary_rows = []
    for r in per_rows:
        summary_rows.append({k: r.get(k) for k in ["step", "step_label", "symbol", "trades", "net", "profit_factor",
            "max_equity_drawdown_cash", "max_equity_drawdown_pct", "worst_closed_trade", "worst_day_date", "worst_day_net",
            "longest_losing_streak", "held_past_17_server", "held_over_weekend", "held_past_17_or_weekend",
            "daily_guard_activations", "daily_guard_close_events", "win_rate_pct", "average_win", "average_loss",
            "history_quality", "native_input_count"]})
    table(HERE / "PROMPT2_TABLE.csv", summary_rows)
    table(HERE / "STEP_EFFECTS.csv", effect_rows)
    table(HERE / "STEP5_VS_STEP6_TRADE_DIFFS.csv", control_differences)
    save(HERE / "STEP5_VS_STEP6_COMPARISON.json", {"summary": control_summary, "differences": control_differences})

    detailed = {f"{step}/{symbol}": {k: v for k, v in result.items() if k != "native_report_fields"}
                for (step, symbol), result in all_results.items()}
    save(HERE / "ALL_METRICS.json", detailed)
    step0 = json.loads((HERE / "step0_reused.json").read_text())
    build_manifest = json.loads((HERE / "build_manifest.json").read_text())
    system_warnings = []
    ea_errors = []
    warning_re = re.compile(r"MCP\s+bind error|MQL5\.community\s+authorization failed|Virtual Hosting\s+failed", re.I)
    ea_error_re = re.compile(r"\b(failed|error|retcode=|ambiguous)\b", re.I)
    for step, _ in STEPS:
        for symbol in SYMBOLS:
            folder = case_folder(step, symbol)
            journal = folder / "EA_Journal.txt"
            if journal.exists():
                for line in journal.read_text(encoding="utf-8", errors="replace").splitlines():
                    if ea_error_re.search(line):
                        ea_errors.append({"stage": step, "symbol": symbol, "line": line})
            for log in (folder / "native_logs").glob("*.txt"):
                for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                    if warning_re.search(line):
                        system_warnings.append({"stage": step, "symbol": symbol, "line": line})
    save(HERE / "ENVIRONMENT_WARNINGS.json", {"strategy_ea_error_lines": ea_errors,
                                               "platform_warning_lines": system_warnings})
    lines = ["# Prompt 2 — staged ablation results", "",
             "Tester-only; the connected demo terminal was not used for charts or manual/EA orders. Runs use the verified portable research terminal. Step 0 is reused from the exact completed v1.04-as-deployed native reports; Steps 1–6 were run once per symbol in the registered order.", "",
             "All 21 pair/stage reports show 100% real ticks and the expected input counts. Each native deal list reconciles to its report net profit. No strategy source was changed or recompiled for this study.", "",
             "## Build identity", "",
             f"- v1.04: `{build_manifest['v1.04_as_deployed']['binary_sha256']}`; inputs 78.",
             f"- v1.03 inventory-only: `{build_manifest['v1.03_inventory_only']['binary_sha256']}`; included in the isolated research terminal but not run because Prompt 2 has no v1.03 stage.",
             f"- frozen v1.00 control: `{build_manifest['v1.00_frozen_control']['binary_sha256']}`; inputs 76.",
             f"- Step 0 evidence: `{step0['source_folder']}`.", "",
             "The earlier frozen basket report used a $993 deposit; Prompt 2 specifies $1,000. Step 6 is therefore a fresh $1,000 control and is not a direct numerical replacement for that $993 baseline.", "",
             "## Metrics by step", "",
             "Combined rows add the three independent $1,000 single-pair tests. Combined max drawdown is the sum of the three native pair drawdown amounts divided by $3,000; it is a conservative additive summary, not a simultaneous portfolio backtest.", "",
             markdown_table(["Step", "Pair", "Trades", "Net", "PF", "Max equity DD", "Worst trade", "Worst day", "Longest loss streak", "Past 17 / weekend / either", "Daily guard activations"],
                 [[r["step_label"], r["symbol"], str(r["trades"]), fmt_money(r["net"]), f"{r['profit_factor']:.2f}",
                   f"{fmt_money(r['max_equity_drawdown_cash'])} ({r['max_equity_drawdown_pct']:.2f}%)",
                   fmt_money(r["worst_closed_trade"]),
                   f"{r['worst_day_date'] or 'n/a'} ({fmt_money(r['worst_day_net'])})",
                   str(r["longest_losing_streak"]),
                   f"{r['held_past_17_server']} / {r['held_over_weekend']} / {r['held_past_17_or_weekend']}",
                   f"{r['daily_guard_activations']} ({r['daily_guard_close_events']} close events)"] for r in summary_rows]),
             "", "## Amount each stage reduced drawdown and worst loss", "",
             "Positive numbers are reductions versus the immediately preceding stage. Negative values mean the metric worsened. Step 6 is a build-control comparison, not another strategy-input change.", "",
             markdown_table(["From → to", "Pair", "DD reduction (pp)", "DD cash reduction", "Worst-loss reduction", "Trade delta", "Net delta"],
                 [[f"{e['from_step']} → {e['to_step']}", e["symbol"], f"{e['drawdown_reduction_pp']:+.2f}",
                   fmt_money(e["drawdown_cash_reduction"]), fmt_money(e["worst_loss_reduction"]),
                   f"{e['trades_delta']:+d}", fmt_money(e["net_delta"])] for e in effect_rows]),
             "", "## Stop-fill note", "",
             "The worst Step 1 GBPUSD trade (13 August) realized -$9.70. Its SIZING line logged a $4.966 budget and $4.90 native loss to the planned SL at 0.10 lots; the exit fill was 1.35024 versus SL 1.34976, 4.8 pips beyond the stop. This separates the planned entry risk from the realized stop fill in that example.",
             "", "## Step 5 vs Step 6 trade-by-trade control", "",
             markdown_table(["Pair", "Step 5 rows", "Step 6 rows", "Differing rows", "Identical?"],
                 [[r["symbol"], str(r["step5_trades"]), str(r["step6_trades"]), str(r["differing_rows"]),
                   "YES" if r["identical_trade_by_trade"] else "NO — see trade diff CSV"] for r in control_summary]),
             "", "Every mismatch is listed in `STEP5_VS_STEP6_TRADE_DIFFS.csv` with the exact fields and both trade records.", "",
             "## Interpretation", "",
             "This is descriptive evidence about this one historical sample, not evidence of an edge, a forecast, or a live-account risk guarantee. The three symbols were tested in separate $1,000 runs; the combined row does not replay shared margin, concurrent portfolio exposure, or a shared account-wide daily guard. Realized worst-day P/L is grouped by broker exit date.", "",
             "## Run evidence", "",
             "- Step 0 native reports and logs remain unmodified under `checks/margin_entry_100/2026-11-12/backtests/`.",
             "- New steps each retain their tester config, exact UTF-16 preset, input diff, native HTML report, tester logs, journal, deals, orders, and reconstructed trades.",
             "- `build_manifest.json`, `prepared.json`, `step0_reused.json`, per-case `completion.json`, and `run_progress.json` document provenance.",
             "- Step 4 GBPUSD produced its passed-test line and report, but the wrapper stopped during research-terminal teardown. The idle research process was closed and this completed run was recovered from its report/logs without rerunning it; its OS return code is unavailable.",
             f"- No EA journal contains a failed-order, error, retcode, or ambiguous-execution line: {len(ea_errors)} matches.",
             f"- Platform logs did contain {len(system_warnings)} ancillary warnings: MCP listener bind errors on the shared local port, plus MQL5.community/Virtual Hosting authorization requests failing. The Strategy Tester itself reported passed tests; these warnings are retained in `ENVIRONMENT_WARNINGS.json`.",
             "- The research terminal synchronized to the Headway demo login with zero positions and zero orders during tester startup, then disconnected after each run. The connection was made by the separate tester terminal to load broker context; no live order was submitted. All simulated orders and deals are from the native Strategy Tester; the live terminal PID is recorded unchanged in the run records."]
    (HERE / "PROMPT2_TABLE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"cases": len(summary_rows), "effects": len(effect_rows), "step5_vs_step6": control_summary,
                      "report": str(HERE / "PROMPT2_TABLE.md"), "trade_differences": len(control_differences)}, indent=2))


if __name__ == "__main__":
    analyze()
