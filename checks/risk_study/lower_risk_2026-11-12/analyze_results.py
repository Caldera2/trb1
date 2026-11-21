"""Compare the two registered lower risks with the existing frozen control."""
from pathlib import Path
import argparse
import csv
import json
import re
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import analyze
analyze.ROOT = HERE
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")


def key(trade):
    return (trade["symbol"], trade["entry_time"], trade["side"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--partial", action="store_true")
    args = parser.parse_args()
    results, missing, matching = [], [], []
    for level in ("0.1", "0.25"):
        for symbol in SYMBOLS:
            p = analyze.folder(level, symbol)
            if not (p / "report.htm").exists() or not (p / "completion.json").exists():
                missing.append((level,symbol))
                continue
            r = analyze.analyze_case(level, symbol)
            control = json.loads((BASE / "risk_scaling/0p5" / symbol / "metrics.json").read_text())
            old, new = {key(t):t for t in control["completed_trades"]}, {key(t):t for t in r["completed_trades"]}
            text = (p / "EA_Journal.txt").read_text(encoding="utf-8")
            minimum = analyze.journal_events(text, "risk-sized volume below broker minimum")
            failures = [line for line in text.splitlines() if re.search(r"failed|\berror\b|retcode=|ambiguous",line,re.I)]
            r.update(worst_closed_trade=min((t["net"] for t in r["completed_trades"]),default=None),
                     matched_control_entries=len(old.keys() & new.keys()),
                     missing_control_entries=len(old.keys() - new.keys()),
                     additional_entries=len(new.keys() - old.keys()),
                     control_trade_count=len(old), minimum_volume_log_events=len(minimum),
                     minimum_volume_block_days=len(set(e["time"][:10] for e in minimum)),
                     execution_error_lines=failures)
            for k in sorted(old.keys() | new.keys()):
                matching.append({"risk_pct":float(level),"symbol":symbol,"entry_time":k[1],"side":k[2],
                                 "status":"matched" if k in old and k in new else "control_only" if k in old else "lower_risk_only",
                                 "control_volume":old.get(k,{}).get("volume"),"lower_risk_volume":new.get(k,{}).get("volume")})
            analyze.save(p / "comparison.json", {"minimum_volume_events":minimum,
                         "matched_control_entries":r["matched_control_entries"],
                         "missing_control_entries":r["missing_control_entries"],
                         "additional_entries":r["additional_entries"],"execution_error_lines":failures})
            results.append(r)
    analyze.save(HERE / "progress.json", {"completed":len(results),"missing":missing})
    if missing:
        if not args.partial:
            raise SystemExit("Lower-risk native study incomplete")
        print(json.dumps({"completed":len(results),"missing":len(missing)}))
        return
    analyze.save(HERE / "results.json", results)
    analyze.table(HERE / "trade_matching.csv", matching)
    selected = ["risk_pct","symbol","trades","net","profit_factor","native_max_equity_drawdown_cash",
                "native_max_equity_drawdown_pct","worst_closed_trade","worst_realized_day_net",
                "matched_control_entries","missing_control_entries","additional_entries",
                "minimum_volume_log_events","minimum_volume_block_days"]
    analyze.table(HERE / "summary.csv", [{k:r[k] for k in selected} for r in results])
    controls = [json.loads((BASE / "risk_scaling/0p5" / s / "metrics.json").read_text()) for s in SYMBOLS]
    aggregates=[]
    for level, rows in [(0.1,[r for r in results if r['risk_pct']==.1]),(.25,[r for r in results if r['risk_pct']==.25]),(.5,controls)]:
        aggregates.append({"risk_pct":level,"trades":sum(r['trades'] for r in rows),"net":sum(r['net'] for r in rows),
                           "largest_individual_equity_drawdown_pct":max(r['native_max_equity_drawdown_pct'] for r in rows),
                           "largest_individual_equity_drawdown_cash":max(r['native_max_equity_drawdown_cash'] for r in rows),
                           "worst_closed_trade":min((t['net'] for r in rows for t in r['completed_trades']),default=None)})
    analyze.save(HERE / "aggregates.json", aggregates)
    lines=["# Lower-risk backtests — 12 November 2026", "",
           "Six predeclared native backtests completed. Only InpRiskPercent changed. Entries, filters, range, SL/TP, break-even, time exit and guard rules remain the frozen v1.00 configuration. No demo/live or production-source change was made.", "",
           "Each symbol was simulated separately with $1,000 on M5 real ticks over 22 July–20 October 2026 inclusive (65 weekdays). The completed 0.5% control was reused; it was not rerun. These are the same inspected dates, not new out-of-sample evidence.", "",
           "## Native results", "",
           "| Risk | Pair | Trades | Net USD | PF | Max equity DD USD | Max relative equity DD | Worst closed trade USD | Worst realized day USD |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in results:
        worst='n/a' if r['worst_closed_trade'] is None else f"{r['worst_closed_trade']:+.2f}"
        lines.append(f"| {r['risk_pct']:g}% | {r['symbol']} | {r['trades']} | {r['net']:+.2f} | {r['profit_factor']} | {r['native_max_equity_drawdown_cash']:.2f} | {r['native_max_equity_drawdown_pct']:.2f}% | {worst} | {r['worst_realized_day_net']:+.2f} |")
    lines += ["", "## Comparison with the fixed control", "",
              "Net sums the three independent $1,000 tests, representing $3,000 of separately simulated capital. The drawdown columns are the largest individual-pair values, not a shared-account portfolio drawdown. Native maximum cash drawdown and maximum relative drawdown may occur at different peaks.", "",
              "| Risk | Total trades | Total net USD | Largest pair equity DD USD | Largest pair relative DD | Worst closed trade USD |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in aggregates:
        worst='n/a' if r['worst_closed_trade'] is None else f"{r['worst_closed_trade']:+.2f}"
        lines.append(f"| {r['risk_pct']:g}% | {r['trades']} | {r['net']:+.2f} | {r['largest_individual_equity_drawdown_cash']:.2f} | {r['largest_individual_equity_drawdown_pct']:.2f}% | {worst} |")
    lines += ["", "## Minimum-lot effects and entry coverage", "",
              "Reducing risk can make a setup too small to trade at the broker's minimum volume. The EA skips it rather than exceeding the planned risk. A later fresh crossing can become tradable and consume that session's entry slot instead. These eligibility changes can alter the trade sample despite identical strategy rules. They must not be described as an improved entry edge.", "",
              "Matches require the same symbol, entry time and side. Logged sizing blocks count rejected checks, not necessarily unique trade opportunities.", "",
              "| Risk | Pair | Matched control entries | Control-only entries | New entries | Minimum-lot block checks | Days with these blocks |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in results:
        lines.append(f"| {r['risk_pct']:g}% | {r['symbol']} | {r['matched_control_entries']} | {r['missing_control_entries']} | {r['additional_entries']} | {r['minimum_volume_log_events']} | {r['minimum_volume_block_days']} |")
    lines += ["", "## Interpretation and limits", "",
              "At initial equity, planned hard-SL risk is $1 at 0.1%, $2.50 at 0.25%, and $5 at 0.5%. Smaller exposure changes both possible gains and losses. Volume steps can make realized allocations smaller than these budgets; fills and costs can make realized losses exceed a plan. Native worst-trade values above are historical observations, not future caps.", "",
              "A lower dollar drawdown by itself does not improve the strategy's expectancy. Every result, including lost trade coverage and any negative pair, is retained. No parameter was retuned after inspecting these results. A completed replay does not prove an edge or guarantee a small future loss, and it does not resolve the earlier code audit defects.", "",
              "The frozen source and EX5 were not edited or recompiled. Native report inputs were checked against all 76 registered inputs per run (456 comparisons). See VERIFICATION.json for final hashes, completion/data-quality checks and the unchanged demo-process observation.", "",
              "## Evidence", "",
              "PREREGISTRATION.md and its saved hash were created before the first test. summary.csv, results.json, aggregates.json and trade_matching.csv contain unrounded values. Each case folder contains its UTF-16 preset, input diff, native HTML, orders/deals/trades, EA journal and native log slices. The existing 0.5% control is in ../risk_scaling/0p5/. No additional risk level, strategy variant, live change or research-source edit was added.", ""]
    (HERE / "RESULTS.md").write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps({"native_cases_analyzed":len(results),"native_input_comparisons":sum(r['native_input_comparisons'] for r in results),"aggregates":aggregates},indent=2))


if __name__ == '__main__':
    main()
