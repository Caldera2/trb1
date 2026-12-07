# TRB1 V3.2 validation

## Scope and outcome

V3.2 completed 168 native optimization passes, with reconciled cash ledgers in all 168. Forty-seven passes closed zero positions. The standard forex tests covered EURUSD, GBPUSD and USDJPY from 2 March to 1 April and 3 to 28 August 2026. The date parameters are Strategy Tester bounds in broker time. An additional March EURUSD matrix expanded the New York session. Every instrument and treatment started with its own simulated $993 account and a 250 ms execution delay. The matrices used MT5's real-tick mode and their local agents logged tick history synchronization. The native single-run checks obtained explicit 100% real-tick reports. Sums across instruments are descriptive sums of independent accounts. The December 2026–May 2027 holdout was excluded. [Matrix tick coverage](matrix_tick_coverage.csv) · [Native single-run checks](results/native_controls.csv)

The V3.2 EA binary SHA-256 is `e2f12c3bfed75afc0ecc51aa13e5bd7ab599c072632e844b00212f6775ba0c0e`. The V3.1 comparator SHA-256 is `28a87a0879f533402fcc721c1445a9ec584eb49dda14ea0d047b00b2349a0a12`. The frozen V1.05, V3.0 and V3.1 benchmarks remain available with the previous [V3.1 report](../orb_v31/VALIDATION.md). The March original combined and isolated Turtle Soup numbers reproduced the published V3.1 results.

**No tested configuration demonstrated a robust positive edge after measured execution costs.** Some exit arms finished positive in both forex windows, but the symbol-level intervals and matched comparisons did not establish a reproducible gain across instruments, and a number of profitable cells had insufficient observations for uncertainty estimates. Turtle Soup stays in Shadow and no Restricted cells are approved.

## Turtle Soup

| Treatment | March closed | March net | August closed | August net |
|---|---:|---:|---:|---:|
| All detectors, Turtle Soup original | 54 | −$61.56 | 22 | −$17.83 |
| All detectors, Turtle Soup confirmed | 48 | −$12.20 | 19 | −$12.73 |
| All detectors, Turtle Soup Shadow | 46 | −$15.38 | 17 | −$14.10 |
| Turtle Soup original, isolated | 41 | −$68.15 | 11 | −$14.89 |
| Turtle Soup confirmed, isolated | 8 | −$2.91 | 4 | −$8.30 |

The original variant allows entry after a closed candle raids and reclaims a mapped level. The confirmation variant requires the next closed candle to break past the reclaim candle toward the reversal and to respect its adverse extreme. The stop is anchored to the raid's structural invalidation. In March, the average isolated loss per position fell from 0.348R to 0.108R and mean favorable excursion rose from 0.72R to 0.97R. Mean spread went from 14.4% to 12.5% of initial stop distance. In August the isolated confirmed mean fell to −0.433R from −0.290R for the original. March original trades spanned Open (17), Pullback (11), Range (8) and Trend (5), with 23 longs and 18 shorts. The differences combine entry timing and a substantial change in the cohort. [Position evidence by regime and side](results/position_evidence.csv)

The March reference emitted 543 Turtle Soup candidates. Among these, 82 passed as Shadow, 414 failed liquidity or stop geometry, 45 failed spread-to-stop and 2 invalidated at the trigger. The empty Restricted arm exactly matched Shadow net and position count in both windows. There were no Turtle Soup orders in those two arms. [Strategy eligibility](results/strategy_eligibility.csv) · [Stage counts](results/execution_journal_analysis.csv)

## Seven detectors with no March fills

| Detector | Diagnosis from March isolated runs |
|---|---|
| Silver Bullet | Each pair had 528 evaluations in eligible time windows out of 1,804 usable direction/session evaluations. Four setups emitted on GBPUSD and USDJPY and failed liquidity or stop geometry. The extended EURUSD test expanded the window to 1,452 evaluations and still emitted zero. |
| IFVG and Breaker | No setups emitted in 5,412 combined standard evaluations per detector. Each also emitted zero in 4,312 extended EURUSD evaluations. The decisive stage was the pattern detector. |
| Market Maker Buy Model | Three emitted and all failed liquidity or stop geometry. Extending EURUSD produced one more with the same rejection. |
| Market Maker Sell Model | Six emitted and all failed liquidity or stop geometry. Extended EURUSD emitted one and it failed the same gate. |
| Balanced Price Range | Thirteen emitted and failed spread relative to initial stop. Extended EURUSD emitted six, including five spread rejections and one liquidity or stop rejection. |
| Mitigation Block | Three emitted and all failed liquidity or stop geometry. Extended EURUSD emitted three and all failed that gate. |

[Isolated and extended experiments](results/experiment_results.csv) · [Execution stages and blockers](results/execution_journal_analysis.csv)

## Exit profiles

Liquidity-only runs summed to +$39.74 in March and +$23.06 in August. Volatility trailing summed to +$50.91 and +$29.00, respectively. Failed-setup exit and Liquidity produced the same aggregate outcomes in these forex windows. Removing partials improved the sum to −$2.09 in March and reduced it to −$16.87 in August.

The matched comparisons hold the setup identity, session, side, actual entry price, initial broker stop, native cash risk and volume constant. Unpaired positions are counted separately because changes in holding time or cash balance can affect later fills and sizing. Fixed 2R, delayed break-even, structural trailing, failed-setup exit and volatility trailing are matched to Liquidity. The no-partials arm is matched to Adaptive. Fixed 2R changes the broker TP after the entry and risk eligibility checks. For example, GBPUSD March fixed 2R lost 0.442R per matched position versus Liquidity across 15 matches, with a broker-day 95% interval of [−0.904R, −0.071R]. The corresponding August difference was +0.165R over seven matches with an interval of [−0.237R, +0.731R]. [Matched exits](results/paired_exit_results.csv)

## Execution

The quote audit queried Headway ticks around each of the 14 frozen V3.1 spread cancellations. Four limits, three GBPUSD and one USDJPY, later saw the appropriate Ask or Bid touch the original order price before expiry. Thirteen saw a quote within the 20% spread-to-stop ceiling in five seconds and the remaining cancellation took 23.867 seconds. A quote touch is a counterfactual opportunity with unknown fill and outcome. The frozen journal records cancellation in broker seconds and the quote audit sampled the full indicated second, so one native cancel-second peak fell below the threshold despite the recorded tester spread reason. [Frozen cancellation events](frozen_v31_spread_cancellations.csv) · [Native quote follow-up](frozen_v31_cancel_audit.csv)

| Entry treatment, standard forex | March closed | March net | August net |
|---|---:|---:|---:|
| Midpoint reference | 46 | −$15.38 | −$14.10 |
| Market confirmation | 48 | −$7.50 | −$14.10 |
| Near limit | 47 | −$25.57 | −$14.10 |
| ATR-sensitive spread tolerance | 45 | +$2.77 | −$14.10 |

The volatility arm applies a five-second persistence check to an additional soft band derived from stop risk and ATR. Point, stop-distance and expected-reward caps still apply immediately. This arm increased March spread-related pending cancellations to 21 from 18. It produced one pending fill versus three on the reference. Market confirmation waits for a directional close and applies the same live quote and chase protections. The March reference logged 14 blocked candidates with a higher heuristic score than the incumbent. March GBPUSD's 80–89 score group averaged −0.192R over eight positions versus −0.048R over nine positions in the 70–79 group. Relative scores alone give insufficient grounds to displace an open position or choose eligible cells. [Score observations](results/heuristic_score_observations.csv) · [Execution quotes](results/execution_quotes.csv)

## Metals coverage

The catalogue found Headway symbols XAUUSD, XAGUSD and XAUAUD. XAUUSD and XAGUSD have a native minimum volume and step of 0.01 lots. Broker risk is priced through `OrderCalcProfit` in account currency at both the reference and final volumes. Gold's contract is 100 units per lot with a 0.01 price increment. Silver's contract is 5,000 units per lot with a 0.001 increment. The presets use separately configured ATR lookbacks and spread ceilings and include London and New York opening ranges. Gold and silver are positive SMT peers. The exposure gate combines precious-metals positions and pending orders at their broker SL risk alongside the existing total and currency limits. [Native catalogue](native_metals.csv) · [MetaTrader OrderCalcProfit](https://www.mql5.com/en/docs/trading/ordercalcprofit)

At 0.01 lot with a hypothetical 1.00 price-unit stop, native return values were a $1 loss for gold and $50 for silver in each direction. This read-only sizing test used supplied prices and placed no orders. Separate March and August history probes returned no tick data for either metal. The additional November pre-holdout controls and mixed portfolio run did not produce valid native reports. There is no tested metals expectancy or passing mixed-asset execution result in this release. [Native sizing probe](metal_profit_probe.csv) · [Metals history probe](metals_history.json) · [Run outcomes](results/manifest.json)

## Reported statistics

Position-level net includes deal profit, swap, commission and fees. Release reports also include adverse and favorable Bid/Ask excursions over the interval between first and final deal times, observed execution slippage, initial spread relative to risk, and journal-counted observations. Tester-reported fees, commission and swap were zero in the standard forex reference runs. Spread and execution timing remain reflected in the entry and exit prices. Profit factor across completed positions is calculated from their net outcomes. The experiment table gives native equity drawdown and the performance slices give closed-cash drawdown. Win-rate intervals use Wilson's method. Net-R and matched differences use a day-cluster bootstrap with at least five distinct broker days. An empty interval indicates fewer than five sampled days. Shadow candidates and quote touches contribute no hypothetical return to the P&L. [Performance dashboard](results/performance.html) · [Performance metrics](results/performance_metrics.csv)
