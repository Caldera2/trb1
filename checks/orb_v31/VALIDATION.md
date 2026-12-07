# TRB1 V3.1 validation

The study used MT5 on 7 December 2026. The registered experiments used a separate $993 tester balance per pair, 0.5% modeled risk per V3 position and 250 ms simulated execution delay. The source and data windows are documented in the [research protocol](README.md).

## Native compilation and regression

The EA and fixtures compiled with 0 errors and 0 warnings. The no-order self-test passed **120 assertions**. The original [30-case V3 benchmark](frozen_v30_benchmark.csv) retains its binary hash, results and effective SMT peer. The [V3 validation report](../orb_v3/VALIDATION.md) retains the 137-trade legacy regression.

## USDJPY SMT correction

The seven affected runs reuse the frozen V3.0 source and change the USDJPY peer from inverse GBPUSD to inverse EURUSD. The original peer was rerun at score 65 in March to check reproducibility. That control reproduced **-$28.37**.

| Study window | Score floor | Original peer net | Corrected peer net |
|---|---:|---:|---:|
| later | 65 | -$27.02 | -$27.02 |
| earlier | 60 | -$15.13 | -$9.97 |
| earlier | 65 | -$9.84 | -$5.05 |
| earlier | 70 | -$5.05 | -$5.05 |
| development | 65 | -$28.37 | -$33.69 |
| development | 60 | -$28.37 | -$33.69 |
| development | 70 | -$30.49 | -$35.14 |

## Independent strategies and leave-one-out

The March matrix contains **183 passes**, including **63 isolated model runs** and **63 leave-one-out runs**. It had **34 zero-position passes**, including **32 isolated runs**. The isolated arms closed 127 positions in total. These models closed zero positions across the three isolated March samples: BPR, Breaker, IFVG, MMBM, MMSM, MitigationBlock, SilverBullet. The files include all 183 passes and their numeric outcomes.

Matrix passes used the broker real-tick model. MT5's optimization XML does not expose per-pass tick quality. The same combined settings were rerun in single-test mode with native tick-quality reporting.

| Pair | Matrix combined net | Direct combined net | Native tick quality | Comparison |
|---|---:|---:|---|---|
| EURUSD | $0.35 | $0.35 | 100% real ticks | Matches |
| GBPUSD | -$14.66 | -$14.66 | 100% real ticks | Matches |
| USDJPY | -$47.25 | -$47.25 | 100% real ticks | Matches |

## Entry and exit controls

The V3-entry comparison holds planned protection and initial risk constant while switching post-fill management. The legacy-entry controls use the same ORB entry and legacy initial stop and target across both exit policies.

| Pair | V3 entry and adaptive exit | V3 entry and legacy exit | ORB entry and adaptive exit | ORB entry and legacy exit |
|---|---:|---:|---:|---:|
| EURUSD | $0.35 | $19.89 | $3.63 | $6.81 |
| GBPUSD | -$14.66 | -$18.03 | $13.15 | $18.94 |
| USDJPY | -$47.25 | -$32.57 | -$18.30 | -$29.30 |

## Score and regime results

Higher scores did not consistently indicate better realized expectancy. In March, the relaxed score gate selected the same positions and produced the same net as the normal combined arm on all three pairs. The score weights and offsets remain at their frozen values. Every score bucket in the CSV includes model, direction, symbol, regime, sample size and uncertainty bounds where applicable. Regime-only arms are included in the matrix, with their own sample counts.

| Sample | Score band | Completed positions | Mean net R |
|---|---|---:|---:|
| march isolated | 60-69 | 5 | 0.2167 |
| march isolated | 70-79 | 58 | -0.2283 |
| march isolated | 80-89 | 62 | -0.1049 |
| march isolated | 90-100 | 2 | 1.3143 |
| august score observation | 70-79 | 3 | -0.05 |
| august score observation | 80-89 | 7 | -0.2758 |
| august score observation | 90-100 | 2 | -0.5024 |

## Limit placement and expirations

The default midpoint treatment recorded **14 cancellations**. The cancellation journal by reason reads **spread 14**. The near-price treatment produced more pending fills in this window. The complete table includes pre-placement rejections by strategy, including spread and nearby liquidity constraints. Market confirmations are market orders, so their fills appear in total positions and expectancy rather than pending fills.

| Treatment | Pending fills | Cancellations | Broker expirations |
|---|---:|---:|---:|
| combined | 1 | 14 | 4 |
| limit near | 4 | 5 | 5 |
| limit far | 0 | 5 | 0 |
| limit confirmation | 0 | 0 | 0 |
| limit expiry half | 1 | 12 | 6 |
| limit expiry double | 2 | 14 | 3 |

## Stagnation exits

The normal combined arm had one stagnation exit with a complete follow-up horizon, on GBPUSD at 2026.03.30 09:45:00 broker time. Its next 60 minutes reached 0.008R favorable and -2.802R adverse from the close. This sample is too small to estimate the value of the stagnation rule. The full excursion file also includes exploratory rows from other treatments.

| Pair | Original rule | Off | Double time allowance | 0.50R progress threshold |
|---|---:|---:|---:|---:|
| EURUSD | $0.35 | $0.35 | $0.35 | $1.01 |
| GBPUSD | -$14.66 | -$17.90 | -$17.90 | -$14.66 |
| USDJPY | -$47.25 | -$47.25 | -$47.25 | -$47.25 |

## Target and milestone feasibility

The adjusted exit ladder put every measured milestone below the target in **54/54** combined positions. The frozen fixed ladder did so in **30/54**. Compressed milestones reduced net P&L compared with the fixed-ladder treatment on all three pairs in March. This result supports further exit research before promotion.

## EMA and economic-news comparison

The news test uses three timestamp-verified BLS releases in the [committed calendar](verified_news.csv), with a 30-minute buffer on each side. The candidate count measures evaluations inside the blackout, including candidates that could have failed other filters. It does not count foregone fills.

| Pair | EMA off and news off | EMA off and news on | EMA on and news off | EMA on and news on | News-blocked evaluations per news-on arm |
|---|---:|---:|---:|---:|---:|
| EURUSD | -$7.69 | -$7.69 | $14.46 | $14.46 | 28 |
| GBPUSD | -$4.86 | -$4.86 | $18.88 | $18.88 | 29 |
| USDJPY | -$48.36 | -$48.36 | $1.88 | -$9.41 | 41 |

## Portfolio, restart and fault checks

The independent no-order chart workers returned **first=1 second=-1 result=PASS**. The native portfolio case executed **12** assertions against the lock, intent, pending risk and simultaneous exposure across EURUSD and GBPUSD. The restart fixture stopped and relaunched the same terminal, recovering a prepared partial and an unresolved full intent. The linked comparisons include **4** broker-testing cases that reached the configured interruption and reconciled without duplicate tagged exits.

The first two EURUSD full-close injections completed the test but never reached a strategy-driven full exit. Those attempts remain in the failure manifest. The GBPUSD recheck used the March stagnation exit to reach both boundaries. The first portfolio fixture counted only the PLACED acknowledgement, even when the native tester created the orders and returned DONE. The recheck accepted both documented success statuses and audited the actual pending orders. A real broker outage and a restart with an open demo position remain unverified.

## Published data

- [All matrix passes](results/matrix_cases.csv)
- [Native comparisons and fault cases](results/native_comparisons.csv)
- [Score bands and expectancy](results/score_expectancy.csv)
- [Pending outcomes and reasons](results/pending_outcomes.csv)
- [Post-stagnation excursions](results/stagnation_excursions.csv)
- [Build identifiers and failed attempts](results/run_manifest.json)
