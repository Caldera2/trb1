# Lower-risk backtests â€” 12 November 2026

Six predeclared native backtests completed. Only InpRiskPercent changed. Entries, filters, range, SL/TP, break-even, time exit and guard rules remain the frozen v1.00 configuration. No demo/live or production-source change was made.

Each symbol was simulated separately with $1,000 on M5 real ticks over 22 Julyâ€“20 October 2026 inclusive (65 weekdays). The completed 0.5% control was reused; it was not rerun. These are the same inspected dates, not new out-of-sample evidence.

## Native results

| Risk | Pair | Trades | Net USD | PF | Max equity DD USD | Max relative equity DD | Worst closed trade USD | Worst realized day USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.1% | EURUSD | 45 | +5.34 | 1.30 | 7.71 | 0.77% | -1.00 | -1.00 |
| 0.1% | GBPUSD | 41 | -4.52 | 0.76 | 9.92 | 0.99% | -0.98 | -0.98 |
| 0.1% | USDJPY | 31 | +5.47 | 1.46 | 5.65 | 0.56% | -1.04 | -1.04 |
| 0.25% | EURUSD | 47 | +25.25 | 1.48 | 22.00 | 2.15% | -2.52 | -2.52 |
| 0.25% | GBPUSD | 49 | -12.25 | 0.79 | 25.59 | 2.54% | -2.52 | -2.52 |
| 0.25% | USDJPY | 41 | +26.51 | 1.69 | 18.43 | 1.81% | -2.61 | -2.61 |

## Comparison with the fixed control

Net sums the three independent $1,000 tests, representing $3,000 of separately simulated capital. The drawdown columns are the largest individual-pair values, not a shared-account portfolio drawdown. Native maximum cash drawdown and maximum relative drawdown may occur at different peaks.

| Risk | Total trades | Total net USD | Largest pair equity DD USD | Largest pair relative DD | Worst closed trade USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.1% | 117 | +6.29 | 9.92 | 0.99% | -1.04 |
| 0.25% | 137 | +39.51 | 25.59 | 2.54% | -2.61 |
| 0.5% | 137 | +83.35 | 56.99 | 5.61% | -5.31 |

## Minimum-lot effects and entry coverage

Reducing risk can make a setup too small to trade at the broker's minimum volume. The EA skips it rather than exceeding the planned risk. A later fresh crossing can become tradable and consume that session's entry slot instead. These eligibility changes can alter the trade sample despite identical strategy rules. They must not be described as an improved entry edge.

Matches require the same symbol, entry time and side. Logged sizing blocks count rejected checks, not necessarily unique trade opportunities.

| Risk | Pair | Matched control entries | Control-only entries | New entries | Minimum-lot block checks | Days with these blocks |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0.1% | EURUSD | 44 | 3 | 1 | 3 | 3 |
| 0.1% | GBPUSD | 39 | 10 | 2 | 18 | 10 |
| 0.1% | USDJPY | 31 | 10 | 0 | 22 | 10 |
| 0.25% | EURUSD | 47 | 0 | 0 | 0 | 0 |
| 0.25% | GBPUSD | 49 | 0 | 0 | 0 | 0 |
| 0.25% | USDJPY | 41 | 0 | 0 | 0 | 0 |

## Interpretation and limits

At initial equity, planned hard-SL risk is $1 at 0.1%, $2.50 at 0.25%, and $5 at 0.5%. Smaller exposure changes both possible gains and losses. Volume steps can make realized allocations smaller than these budgets; fills and costs can make realized losses exceed a plan. Native worst-trade values above are historical observations, not future caps.

A lower dollar drawdown by itself does not improve the strategy's expectancy. Every result, including lost trade coverage and any negative pair, is retained. No parameter was retuned after inspecting these results. A completed replay does not prove an edge or guarantee a small future loss, and it does not resolve the earlier code audit defects.

The frozen source and EX5 were not edited or recompiled. Native report inputs were checked against all 76 registered inputs per run (456 comparisons). See VERIFICATION.json for final hashes, completion/data-quality checks and the unchanged demo-process observation.

## Evidence

PREREGISTRATION.md and its saved hash were created before the first test. summary.csv, results.json, aggregates.json and trade_matching.csv contain unrounded values. Each case folder contains its UTF-16 preset, input diff, native HTML, orders/deals/trades, EA journal and native log slices. The existing 0.5% control is in ../risk_scaling/0p5/. No additional risk level, strategy variant, live change or research-source edit was added.

## Research sizing choice

For the requested lower-dollar-loss objective, select 0.1% in research: initial planned SL risk $1, worst observed closed loss $1.04, largest individual-pair equity drawdown $9.92 (0.99%). The three independent tests totalled +$6.29 with 117 trades, against +$39.51 with 137 trades at 0.25%. GBPUSD still lost $4.52 at 0.1%; lower exposure did not establish an improved strategy edge. Some baseline entries were skipped and some later crossings substituted because of minimum-lot eligibility. This is a research choice only; demo/live settings were not changed. Future losses can exceed these historical observations.
