# Risk-scaling research — 12 November 2026

All 15 registered native cases completed: twelve frozen-binary risk-scaling runs and three separately authorized 100% illustrations. Results do not prove an edge or authorize a demo/live change.

Each native run starts with $1,000 on one symbol, using M5 real ticks, 22 July through 20 October 2026 inclusive. This is 65 forex weekdays per pair. Running the same dates again does not add independent market days.

## Native risk-scaling results

Maximum equity drawdown is the native report's maximum relative equity drawdown, including floating losses. Worst day and losing-streak figures below use realized all-in deal results; they are not minute/tick intraday loss estimates. A streak stops at a non-losing trade.

| Risk | Pair | Trades | Net USD | PF | Max equity DD | Worst realized day USD | Longest losing streak | Loss over that streak | Daily guard / closed trades |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5% | EURUSD | 47 | +49.56 | 1.43 | 4.47% | -5.31 | 5 | 2.41% | 0 / 0 |
| 0.5% | GBPUSD | 49 | -26.73 | 0.79 | 5.61% | -5.31 | 5 | 1.86% | 0 / 0 |
| 0.5% | USDJPY | 41 | +60.52 | 1.69 | 4.06% | -5.21 | 6 | 2.39% | 0 / 0 |
| 1% | EURUSD | 47 | +98.34 | 1.41 | 9.11% | -10.62 | 5 | 4.81% | 0 / 0 |
| 1% | GBPUSD | 49 | -51.70 | 0.80 | 11.27% | -10.62 | 5 | 3.89% | 0 / 0 |
| 1% | USDJPY | 41 | +124.67 | 1.67 | 8.01% | -11.18 | 6 | 4.86% | 0 / 0 |
| 2% | EURUSD | 47 | +205.92 | 1.41 | 17.70% | -23.56 | 5 | 9.59% | 7 / 0 |
| 2% | GBPUSD | 49 | -112.25 | 0.78 | 22.01% | -21.83 | 5 | 7.75% | 4 / 0 |
| 2% | USDJPY | 41 | +263.40 | 1.66 | 15.79% | -24.51 | 6 | 9.66% | 3 / 0 |
| 5% | EURUSD | 47 | -54.59 | 0.92 | 27.63% | -21.09 | 12 | 22.14% | 38 / 38 |
| 5% | GBPUSD | 49 | -456.56 | 0.33 | 51.36% | -21.70 | 27 | 43.73% | 42 / 42 |
| 5% | USDJPY | 41 | +55.16 | 1.08 | 22.93% | -29.11 | 10 | 18.93% | 29 / 29 |

## Per-level totals

These totals combine three independently funded native tests ($3,000 total). They are not a native test of all three EAs sharing one $1,000 account. The largest-pair drawdown is explicitly not portfolio equity drawdown; the combined drawdown column covers realized balance only. A shared account has different equity sizing, margin and whole-account guard interactions.

| Risk | Total net USD | Combined PF | Largest pair equity DD | Combined realized balance DD | Worst combined realized day USD | Guard activations / closes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5% | +83.35 | 1.2538 | 5.61% | 2.63% | -14.91 | 0 / 0 |
| 1% | +171.31 | 1.2503 | 11.27% | 5.34% | -30.53 | 0 / 0 |
| 2% | +357.07 | 1.2515 | 22.01% | 10.64% | -62.83 | 14 / 0 |
| 5% | -455.99 | 0.7808 | 51.36% | 23.36% | -70.19 | 109 / 109 |

The daily equity guard remains **2% at every risk level**. Higher planned hard-SL risk can therefore produce an earlier guard close. This is a study of the frozen EA with a changed risk input, not a simple multiplication of the baseline profits/losses. Where events occurred, per-case `guard_activations.csv`, `guard_closes.csv`, trades, native orders/deals and EA journals identify the times and positions closed. At 2%, fourteen guard activations followed broker SL exits and closed no additional positions; at 5%, 109 activations closed open positions.

The 0.5% control retains all 137 original entry/exit deal times, sides and prices. Its net is +$83.35 versus +$84.23 in the $993 baseline: EURUSD +49.56 versus +50.15; GBPUSD -26.73 versus -27.16; USDJPY +60.52 versus +61.24. Only deal volumes and their profits differ because the requested initial deposit is now $1,000. See `baseline_deposit_comparison.json` and `baseline_deposit_deal_differences.csv`.

## Weekly-block Monte Carlo

10,000 paths per row, 100 closed trades per path, seed 20261112. Full calendar-week blocks of chronological realized fractional returns are sampled with replacement; the last block is truncated to 100 trades. Initial simulated equity is $1,000. Empty weeks remain in the sampling universe. Each row reports observed path counts out of 10,000 as well as percentages.

Drawdown is from the running realized-equity peak, including initial capital. It excludes between-close floating losses. The pooled process preserves within-week cross-symbol close order but applies single-symbol fractional returns sequentially to a hypothetical common balance. It does not reconstruct simultaneous positions or rerun sizing, margin, guard and streak state under the resampled path. Use per-symbol rows for the more direct interpretation.

| Risk | Source | DD >=25% | DD >=50% | DD 100% | Median maximum DD | 95th percentile maximum DD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0.5% | EURUSD | 0.00% (0/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 4.55% | 8.76% |
| 0.5% | GBPUSD | 0.00% (0/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 8.96% | 15.41% |
| 0.5% | USDJPY | 0.00% (0/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 3.75% | 6.86% |
| 0.5% | POOLED_HYPOTHETICAL | 0.00% (0/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 6.20% | 12.88% |
| 1% | EURUSD | 0.29% (29/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 9.34% | 17.63% |
| 1% | GBPUSD | 15.20% (1520/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 17.50% | 29.15% |
| 1% | USDJPY | 0.01% (1/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 7.54% | 13.56% |
| 1% | POOLED_HYPOTHETICAL | 4.88% (488/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 12.35% | 24.89% |
| 2% | EURUSD | 18.35% (1835/10000) | 0.04% (4/10000) | 0.00% (0/10000) | 18.08% | 32.60% |
| 2% | GBPUSD | 77.07% (7707/10000) | 6.92% (692/10000) | 0.00% (0/10000) | 33.44% | 51.42% |
| 2% | USDJPY | 5.82% (582/10000) | 0.00% (0/10000) | 0.00% (0/10000) | 14.87% | 25.97% |
| 2% | POOLED_HYPOTHETICAL | 45.96% (4596/10000) | 1.91% (191/10000) | 0.00% (0/10000) | 23.97% | 44.60% |
| 5% | EURUSD | 78.04% (7804/10000) | 8.91% (891/10000) | 0.00% (0/10000) | 33.16% | 53.30% |
| 5% | GBPUSD | 100.00% (10000/10000) | 99.14% (9914/10000) | 0.00% (0/10000) | 72.71% | 81.29% |
| 5% | USDJPY | 85.27% (8527/10000) | 15.51% (1551/10000) | 0.00% (0/10000) | 35.80% | 58.78% |
| 5% | POOLED_HYPOTHETICAL | 96.35% (9635/10000) | 43.66% (4366/10000) | 0.00% (0/10000) | 47.87% | 67.42% |

A zero ruin estimate does not establish safety. If the observed trade returns contain no total-account loss, this finite return bootstrap cannot invent a previously unseen gap, margin liquidation, execution failure or total-loss return. It also omits parameter uncertainty and dependencies across sampled week boundaries. There are only fourteen partial/full source calendar weeks, and this same window has already been inspected repeatedly. These results do not prove an edge.

## ILLUSTRATION ONLY - NOT A TRADING PLAN

The user expanded the one illustration to one per named forex pair. The only research-source edit was `InpRiskPercent>5` to `InpRiskPercent>100`; input defaults and all other rules are unchanged. The 100% input sets planned loss at the original SL, not 100% margin usage or a guaranteed realized loss. The unchanged 2% daily guard and normal margin checks can prevent that planned loss from occurring.

| Pair | Accepted trades | Net USD | Final balance | Max equity DD | Guard / closes | Zero balance observed | Broker stop-out deals | Loss larger than entry balance |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| EURUSD | 4 | -278.70 | 721.30 | 29.22% | 4 / 4 | NO | 0 | 0 |
| GBPUSD | 3 | -134.61 | 865.39 | 14.06% | 3 / 3 | NO | 0 | 0 |
| USDJPY | 11 | -375.67 | 624.33 | 37.57% | 11 / 11 | NO | 0 | 0 |

**EURUSD — ILLUSTRATION ONLY - NOT A TRADING PLAN.** 4 completed trades during the window; first daily-guard activation 2026.10.01 10:25:00; entries before that first daily halt: 1. Last accepted entry: 2026.10.15 09:20:00. Trades before zero: None (null means zero was not observed). Daily halts reset on a later broker day and do not by themselves prove the account permanently stopped. Broker stop-out before original SL: 0 evidenced deals. Largest realized trade loss was 11.28% of its entry balance. The configured 2% guard is an exit trigger, not a guaranteed maximum filled loss. Any absence of stop-out is a result of this simulation, not evidence that broker stop-out cannot occur. The marked `ILLUSTRATION_ONLY_REPORT.htm` view accompanies the unchanged native report.

**GBPUSD — ILLUSTRATION ONLY - NOT A TRADING PLAN.** 3 completed trades during the window; first daily-guard activation 2026.07.30 09:15:00; entries before that first daily halt: 1. Last accepted entry: 2026.10.15 11:05:00. Trades before zero: None (null means zero was not observed). Daily halts reset on a later broker day and do not by themselves prove the account permanently stopped. Broker stop-out before original SL: 0 evidenced deals. Largest realized trade loss was 5.26% of its entry balance. The configured 2% guard is an exit trigger, not a guaranteed maximum filled loss. Any absence of stop-out is a result of this simulation, not evidence that broker stop-out cannot occur. The marked `ILLUSTRATION_ONLY_REPORT.htm` view accompanies the unchanged native report.

**USDJPY — ILLUSTRATION ONLY - NOT A TRADING PLAN.** 11 completed trades during the window; first daily-guard activation 2026.07.31 09:05:00; entries before that first daily halt: 1. Last accepted entry: 2026.10.14 08:45:00. Trades before zero: None (null means zero was not observed). Daily halts reset on a later broker day and do not by themselves prove the account permanently stopped. Broker stop-out before original SL: 0 evidenced deals. Largest realized trade loss was 7.07% of its entry balance. The configured 2% guard is an exit trigger, not a guaranteed maximum filled loss. Any absence of stop-out is a result of this simulation, not evidence that broker stop-out cannot occur. The marked `ILLUSTRATION_ONLY_REPORT.htm` view accompanies the unchanged native report.

## Build and scope evidence

- Frozen native binary: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`, 140,802 bytes. All twelve risk-scaling cases use this binary.
- Illustration binary: `1005f800f5e91ee7a9736f8c41fd6277ed6597d2b4493cd218bfd6bf3fc5aa4a`, 142,948 bytes; native compilation produced 0 errors and 0 warnings. It remains in the research terminal only.
- All 76 native-reported inputs per case were compared against the registered preset: 1,140 comparisons across 15 cases, with zero mismatches. Each preset differs from its frozen preset only in risk percentage (no difference at 0.5%).
- Registration: `PREREGISTRATION.md` and `preregistration_hash.json`; source diff: `ILLUSTRATION_ONLY_source.diff`; per-case configs, reports, journals, orders, deals and metrics remain in their registered folders.
- The 100% source filename necessarily differs from the original. Its source text has only the authorized ceiling change; the version/defaults and strategy logic were not otherwise edited.
- Existing code audit findings are not configuration drift. Three state-handling defects also exist in frozen source. This study did not inject their fault conditions or repair them, and a completed backtest does not close those audit findings.
- The active demo was not restored, reconfigured, restarted or used to execute test orders. No production source, preset or manifest was replaced. The attachment's limited no-demo-change approval controlled over its general restoration advice.
- This research repeated the specified July–October window. No additional extended-date study or November backtest was implicitly added.
- Native execution uses the approved broker history, zero configured execution delay, frozen commission assumptions and tester fills. Refer to each case's native History Quality and data-quality lines. No live execution quality or profitable edge is established.

## Files

`risk_scaling_summary.csv`, `level_aggregates.json`, `monte_carlo_summary.csv`, `monte_carlo.json`, `all_results.json`, and `ILLUSTRATION_ONLY_summary.csv` contain the full values. `native_logs/` contains per-case native tester/agent log slices. `VERIFICATION.json` records the final process/hash checks and analysis boundary checks.

Platform configuration and model definitions: [MetaQuotes startup/tester documentation](https://www.metatrader5.com/en/terminal/help/start_advanced/start). Risk at entry/SL is a profit calculation; required collateral is calculated separately: [OrderCalcProfit](https://www.mql5.com/en/docs/trading/ordercalcprofit), [OrderCalcMargin](https://www.mql5.com/en/docs/trading/ordercalcmargin).
