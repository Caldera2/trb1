# Breakout buffer comparison

**Status: 20-point candidate not accepted.** It did not meet the preregistered criteria, and the July holdout is incomplete for USDJPY.

## Setup

- Frozen EA binary: SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`.
- Compared `InpBufferPoints=10` against `20`; the 2R target, M5 signal, 0.5% risk, filters, other inputs, and $993 deposit stayed fixed.
- EURUSD, GBPUSD, and USDJPY; real ticks; no added execution delay.
- The comparison plan is registered in `plan.json`, SHA-256 `ca8f82af6dc57b3e73f518dca8d71b7860c66d8cc12b41b30e74cfdac1261fe6`.
- Earlier and recent control reports were reused from saved runs using the same binary, dates, and 10-point input. Their preset values and report fields were checked. The 20-point runs were generated for this comparison. The July holdout used fresh runs.
- “Win rate” here is profitable closed trades divided by all closed trades, including flat trades.
- The cost stress subtracts an additional hypothetical $7 per standard lot round trip. It is a sensitivity check, not a claim about actual account fees.

## Completed windows

| Window | Setting | Trades (wins) | Win rate | Net | After extra-cost stress | Profit factor |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 21 Oct–25 Nov | 10 points | 64 (13) | 20.31% | -$66.48 | -$88.60 | 0.610 |
| 21 Oct–25 Nov | 20 points | 63 (13) | 20.63% | -$57.62 | -$77.71 | 0.640 |
| 22 Jul–20 Oct | 10 points | 137 (45) | 32.85% | +$84.23 | +$19.13 | 1.258 |
| 22 Jul–20 Oct | 20 points | 126 (41) | 32.54% | +$88.55 | +$36.26 | 1.327 |

The recent period lost money under both settings. The 20-point version reduced the loss by $8.86 and raised pooled win rate by 0.32 percentage points, but remained negative after the cost stress.

In the earlier period, the 20-point version made $4.32 more and kept 92% of the control trades, but pooled win rate fell by 0.31 percentage points. Its GBPUSD relative equity drawdown increased slightly, from 5.58% to 5.61%.

| Completed window | Comparable tick/bar data | Higher pooled win rate | Higher net | Positive after cost stress | No pair drawdown increase | Retained at least 75% of trades | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Recent | Pass | Pass | Pass | **Fail** | Pass | Pass | **Fail** |
| Earlier | Pass | **Fail** | Pass | Pass | **Fail** | Pass | **Fail** |

All completed pair comparisons used 100% real ticks, with identical bars and ticks between settings for each symbol.

## July holdout, partial

The holdout covers 1–20 July, end-exclusive. EURUSD and GBPUSD completed with 100% real ticks, matching bar/tick counts between settings, and more than 3,000 M5 bars per pair.

| Pair | Setting | Trades (wins) | Net | After extra-cost stress | Relative equity drawdown |
| --- | ---: | ---: | ---: | ---: | ---: |
| EURUSD | 10 points | 12 (0) | -$49.42 | -$54.60 | 4.98% |
| EURUSD | 20 points | 10 (0) | -$39.72 | -$43.57 | 4.00% |
| GBPUSD | 10 points | 14 (1) | -$25.34 | -$30.03 | 3.30% |
| GBPUSD | 20 points | 12 (1) | -$17.05 | -$21.11 | 2.57% |

Across only these two pairs, the candidate reduced the loss by $17.99, but both settings remained negative after cost stress. This is not a complete three-pair holdout result.

The USDJPY control tester started but did not produce a verified report. It timed out after the MT5 log reported an MCP bind error on port 22346; that port was already owned by the running terminal (PID 6040). The test runner recorded no passed test and no report, so USDJPY is **unverified** and the July window is **incomplete**. No live terminal settings, trades, EA inputs, source, or frozen presets were changed; the completed tester runs recorded live terminal PID 6040 before and after.

## Decision

The candidate failed the preregistered criteria in both completed windows, and the holdout is incomplete. The evidence does not support changing the live strategy to a 20-point buffer or claiming improved accuracy. Keep the validated 10-point setup for now. This was a parameter comparison of a rule-based EA, not machine-learning training.

Detailed per-case metrics, native reports, and logs are in the sibling `recent`, `earlier`, and `holdout` folders. `summary.json` contains the completed-window aggregates and remains marked `pass: false`.

## Exploratory direction breakdown of the 10-point baseline

I matched each entry deal to its exit in the saved 2R control reports for the earlier and recent windows. Net includes the reported deal profit, commission, and swap. These are descriptive results from dates already used in the comparisons, so they generate a hypothesis; they do not validate a new filter.

| Pair | Entry side | Trades | Winners | Win rate | Net |
| --- | --- | ---: | ---: | ---: | ---: |
| EURUSD | Buy | 27 | 7 | 25.9% | -$10.60 |
| EURUSD | Sell | 42 | 15 | 35.7% | +$46.07 |
| GBPUSD | Buy | 34 | 10 | 29.4% | +$8.96 |
| GBPUSD | Sell | 36 | 6 | 16.7% | -$64.93 |
| USDJPY | Buy | 36 | 15 | 41.7% | +$62.87 |
| USDJPY | Sell | 26 | 5 | 19.2% | -$24.62 |

GBPUSD sells were weak in both windows: earlier 4/24 winners and -$32.43; recent 2/12 winners and -$32.50. GBPUSD buys were net positive in both, but the sample is still small. USDJPY sells were negative in both windows, while its buys changed from strongly positive earlier to negative recently. EURUSD's aggregate short advantage also disappeared in the recent window.

**Research lead:** a GBPUSD short-entry filter is the clearest candidate to investigate, but do not apply it to live/demo trading from this evidence. The direction split was discovered after examining these outcomes; choosing and judging a filter on the same dates would overfit. It needs a new, untouched test period with all other inputs fixed and the pass rule written first.
