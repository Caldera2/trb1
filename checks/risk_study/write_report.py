"""Write the research report from completed native results and offline resampling."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABEL = "ILLUSTRATION ONLY - NOT A TRADING PLAN"


def money(value):
    return f"{value:+,.2f}"


def main():
    results = json.loads((ROOT / "all_results.json").read_text())
    simulations = json.loads((ROOT / "monte_carlo.json").read_text())
    if len(results) != 15 or len(simulations) != 16:
        raise SystemExit("Full native/resampling results are required")
    scaling = [r for r in results if r["risk_pct"] != 100]
    illustration = [r for r in results if r["risk_pct"] == 100]
    aggregates = []
    for level in (.5, 1, 2, 5):
        selected = [r for r in scaling if r["risk_pct"] == level]
        gross_profit = sum(r["gross_profit"] for r in selected)
        gross_loss = sum(r["gross_loss"] for r in selected)
        dates = {d for r in selected for d in r["daily_realized_pnl"]}
        by_day = {d: sum(r["daily_realized_pnl"].get(d, 0) for r in selected) for d in dates}
        worst = min(by_day, key=by_day.get)
        trades = sorted([t for r in selected for t in r["completed_trades"]], key=lambda t:(t["exit_time"],t["symbol"]))
        balance = peak = 3000.0
        max_balance_dd = 0.0
        for trade in trades:
            balance += trade["net"]
            peak = max(peak,balance)
            max_balance_dd = max(max_balance_dd,100*(peak-balance)/peak)
        aggregates.append({"risk_pct":level,"capital_basis":"3 independent $1000 native accounts; $3000 total",
                           "trades":len(trades),"net":sum(r["net"] for r in selected),
                           "profit_factor":gross_profit/abs(gross_loss) if gross_loss else None,
                           "largest_individual_equity_dd_pct":max(r["native_max_equity_drawdown_pct"] for r in selected),
                           "combined_realized_balance_dd_pct":max_balance_dd,
                           "worst_combined_realized_day":worst,"worst_combined_realized_day_net":by_day[worst],
                           "guard_activations":sum(r["daily_guard_activations"] for r in selected),
                           "guard_closed_trades":sum(r["daily_guard_closed_trades"] for r in selected)})
    (ROOT / "level_aggregates.json").write_text(json.dumps(aggregates,indent=2)+'\n',encoding='utf-8')
    lines = ["# Risk-scaling research — 12 November 2026", "",
             "All 15 registered native cases completed: twelve frozen-binary risk-scaling runs and three separately authorized 100% illustrations. Results do not prove an edge or authorize a demo/live change.", "",
             "Each native run starts with $1,000 on one symbol, using M5 real ticks, 22 July through 20 October 2026 inclusive. This is 65 forex weekdays per pair. Running the same dates again does not add independent market days.", "",
             "## Native risk-scaling results", "",
             "Maximum equity drawdown is the native report's maximum relative equity drawdown, including floating losses. Worst day and losing-streak figures below use realized all-in deal results; they are not minute/tick intraday loss estimates. A streak stops at a non-losing trade.", "",
             "| Risk | Pair | Trades | Net USD | PF | Max equity DD | Worst realized day USD | Longest losing streak | Loss over that streak | Daily guard / closed trades |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in scaling:
        lines.append(f"| {r['risk_pct']:g}% | {r['symbol']} | {r['trades']} | {money(r['net'])} | {r['profit_factor']} | {r['native_max_equity_drawdown_pct']:.2f}% | {money(r['worst_realized_day_net'])} | {r['longest_losing_streak_trades']} | {r['longest_losing_streak_loss_pct']:.2f}% | {r['daily_guard_activations']} / {r['daily_guard_closed_trades']} |")
    lines += ["", "## Per-level totals", "",
              "These totals combine three independently funded native tests ($3,000 total). They are not a native test of all three EAs sharing one $1,000 account. The largest-pair drawdown is explicitly not portfolio equity drawdown; the combined drawdown column covers realized balance only. A shared account has different equity sizing, margin and whole-account guard interactions.", "",
              "| Risk | Total net USD | Combined PF | Largest pair equity DD | Combined realized balance DD | Worst combined realized day USD | Guard activations / closes |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for a in aggregates:
        lines.append(f"| {a['risk_pct']:g}% | {money(a['net'])} | {a['profit_factor']:.4f} | {a['largest_individual_equity_dd_pct']:.2f}% | {a['combined_realized_balance_dd_pct']:.2f}% | {money(a['worst_combined_realized_day_net'])} | {a['guard_activations']} / {a['guard_closed_trades']} |")
    lines += ["", "The daily equity guard remains **2% at every risk level**. Higher planned hard-SL risk can therefore produce an earlier guard close. This is a study of the frozen EA with a changed risk input, not a simple multiplication of the baseline profits/losses. Where events occurred, per-case `guard_activations.csv`, `guard_closes.csv`, trades, native orders/deals and EA journals identify the times and positions closed. At 2%, fourteen guard activations followed broker SL exits and closed no additional positions; at 5%, 109 activations closed open positions.", "",
              "The 0.5% control retains all 137 original entry/exit deal times, sides and prices. Its net is +$83.35 versus +$84.23 in the $993 baseline: EURUSD +49.56 versus +50.15; GBPUSD -26.73 versus -27.16; USDJPY +60.52 versus +61.24. Only deal volumes and their profits differ because the requested initial deposit is now $1,000. See `baseline_deposit_comparison.json` and `baseline_deposit_deal_differences.csv`.", "",
              "## Weekly-block Monte Carlo", "",
              "10,000 paths per row, 100 closed trades per path, seed 20261112. Full calendar-week blocks of chronological realized fractional returns are sampled with replacement; the last block is truncated to 100 trades. Initial simulated equity is $1,000. Empty weeks remain in the sampling universe. Each row reports observed path counts out of 10,000 as well as percentages.", "",
              "Drawdown is from the running realized-equity peak, including initial capital. It excludes between-close floating losses. The pooled process preserves within-week cross-symbol close order but applies single-symbol fractional returns sequentially to a hypothetical common balance. It does not reconstruct simultaneous positions or rerun sizing, margin, guard and streak state under the resampled path. Use per-symbol rows for the more direct interpretation.", "",
              "| Risk | Source | DD >=25% | DD >=50% | DD 100% | Median maximum DD | 95th percentile maximum DD |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in simulations:
        cells=[]
        for name in ['25pct','50pct','100pct']:
            count=r['hits'][name]
            cells.append(f"{count/100:.2f}% ({count}/10000)")
        lines.append(f"| {r['risk_pct']:g}% | {r['symbol']} | {' | '.join(cells)} | {r['median_max_drawdown_pct']:.2f}% | {r['p95_max_drawdown_pct']:.2f}% |")
    lines += ["", "A zero ruin estimate does not establish safety. If the observed trade returns contain no total-account loss, this finite return bootstrap cannot invent a previously unseen gap, margin liquidation, execution failure or total-loss return. It also omits parameter uncertainty and dependencies across sampled week boundaries. There are only fourteen partial/full source calendar weeks, and this same window has already been inspected repeatedly. These results do not prove an edge.", "",
              f"## {LABEL}", "",
              "The user expanded the one illustration to one per named forex pair. The only research-source edit was `InpRiskPercent>5` to `InpRiskPercent>100`; input defaults and all other rules are unchanged. The 100% input sets planned loss at the original SL, not 100% margin usage or a guaranteed realized loss. The unchanged 2% daily guard and normal margin checks can prevent that planned loss from occurring.", "",
              "| Pair | Accepted trades | Net USD | Final balance | Max equity DD | Guard / closes | Zero balance observed | Broker stop-out deals | Loss larger than entry balance |",
              "| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |"]
    for r in illustration:
        i=r['illustration']
        lines.append(f"| {r['symbol']} | {r['trades']} | {money(r['net'])} | {r['final_balance']:.2f} | {r['native_max_equity_drawdown_pct']:.2f}% | {r['daily_guard_activations']} / {r['daily_guard_closed_trades']} | {'YES' if i['account_reached_zero'] else 'NO'} | {len(i['broker_stopout_deals'])} | {len(i['loss_exceeding_entry_balance'])} |")
    for r in illustration:
        i=r['illustration']
        first = r['guard_events'][0]['time'] if r['guard_events'] else 'not observed'
        biggest_loss=max((-100*t['return_fraction'] for t in r['completed_trades']),default=0)
        lines += ["", f"**{r['symbol']} — {LABEL}.** {r['trades']} completed trades during the window; first daily-guard activation {first}; entries before that first daily halt: {i['trades_before_first_daily_halt']}. Last accepted entry: {i['last_entry']}. Trades before zero: {i['trades_before_zero']} (null means zero was not observed). Daily halts reset on a later broker day and do not by themselves prove the account permanently stopped. Broker stop-out before original SL: {len(i['stopout_before_original_SL'])} evidenced deals. Largest realized trade loss was {biggest_loss:.2f}% of its entry balance. The configured 2% guard is an exit trigger, not a guaranteed maximum filled loss. Any absence of stop-out is a result of this simulation, not evidence that broker stop-out cannot occur. The marked `ILLUSTRATION_ONLY_REPORT.htm` view accompanies the unchanged native report."]
    build=json.loads((ROOT/'ILLUSTRATION_ONLY_build.json').read_text())
    lines += ["", "## Build and scope evidence", "",
              "- Frozen native binary: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`, 140,802 bytes. All twelve risk-scaling cases use this binary.",
              f"- Illustration binary: `{build['binary_sha256']}`, {build['bytes']:,} bytes; native compilation produced 0 errors and 0 warnings. It remains in the research terminal only.",
              "- All 76 native-reported inputs per case were compared against the registered preset: 1,140 comparisons across 15 cases, with zero mismatches. Each preset differs from its frozen preset only in risk percentage (no difference at 0.5%).",
              "- Registration: `PREREGISTRATION.md` and `preregistration_hash.json`; source diff: `ILLUSTRATION_ONLY_source.diff`; per-case configs, reports, journals, orders, deals and metrics remain in their registered folders.",
              "- The 100% source filename necessarily differs from the original. Its source text has only the authorized ceiling change; the version/defaults and strategy logic were not otherwise edited.",
              "- Existing code audit findings are not configuration drift. Three state-handling defects also exist in frozen source. This study did not inject their fault conditions or repair them, and a completed backtest does not close those audit findings.",
              "- The active demo was not restored, reconfigured, restarted or used to execute test orders. No production source, preset or manifest was replaced. The attachment's limited no-demo-change approval controlled over its general restoration advice.",
              "- This research repeated the specified July–October window. No additional extended-date study or November backtest was implicitly added.",
              "- Native execution uses the approved broker history, zero configured execution delay, frozen commission assumptions and tester fills. Refer to each case's native History Quality and data-quality lines. No live execution quality or profitable edge is established.", "",
              "## Files", "",
              "`risk_scaling_summary.csv`, `level_aggregates.json`, `monte_carlo_summary.csv`, `monte_carlo.json`, `all_results.json`, and `ILLUSTRATION_ONLY_summary.csv` contain the full values. `native_logs/` contains per-case native tester/agent log slices. `VERIFICATION.json` records the final process/hash checks and analysis boundary checks.", "",
              "Platform configuration and model definitions: [MetaQuotes startup/tester documentation](https://www.metatrader5.com/en/terminal/help/start_advanced/start). Risk at entry/SL is a profit calculation; required collateral is calculated separately: [OrderCalcProfit](https://www.mql5.com/en/docs/trading/ordercalcprofit), [OrderCalcMargin](https://www.mql5.com/en/docs/trading/ordercalcmargin).", ""]
    (ROOT/'RESULTS.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Saved RESULTS.md and per-level aggregates.')


if __name__=='__main__':
    main()
