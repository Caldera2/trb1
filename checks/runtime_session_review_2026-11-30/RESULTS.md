# London opening anchor results

Six native MT5 real-tick runs: three parity controls and three candidate runs; July–December 2025, fixed 250ms delay, independent $993 accounts, 0.5% risk, frozen range-edge SL/2R TP/1R BE. These dates were already examined. No out-of-sample evidence was generated.

The single candidate moves the range to London 08:00–08:30, while preserving SERVER 12:00 entry cutoff and 17:00 exit. Native range logs show SERVER 10:00–10:30, so the entry opportunity is shorter. All other strategy rules are held fixed. See PREREGISTRATION.md and plan.json for the exact inputs and gates.

## Independent-account arithmetic totals

These sums are not a shared-account portfolio. Drawdown is the largest native single-pair equity drawdown; combined and stressed intraday drawdown are unavailable. W/L/zero classify signed net cash P/L, not TP/SL reason. A tiny slipped break-even loss counts as a loss.

| Arm | Trades W/L/zero | Win rate | Average win / loss | Net / expectancy | PF | Stress net / expectancy | Stress PF | Largest pair DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 287 (66/196/25) | 23.00% | $8.09 / $-3.38 | $-128.87 / $-0.45 | 0.806 | $-221.34 / $-0.77 | 0.699 | 8.33% |
| london_anchor | 226 (70/140/16) | 30.97% | $5.68 / $-3.33 | $-68.43 / $-0.30 | 0.853 | $-112.32 / $-0.50 | 0.774 | 7.39% |

Native reports retain historical Bid/Ask, broker swap and commission. Stress subtracts an extra hypothetical $7 per round-trip lot after the test, without re-compounding costs or re-running guards; it is a cost sensitivity, not an account simulation. All stress W/L/zero, average win/loss and lot totals are in summary.json. Fixed tester delay cannot guarantee live fills, latency, stop gaps or fees.

## Per pair

| Pair | Arm | Trades W/L/zero | Win rate | Avg win / loss | Native net / expectancy | PF | Native equity DD | Stress net / expectancy | Stress PF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | control | 99 (23/68/8) | 23.23% | $8.71 / $-3.34 | $-27.03 / $-0.27 | 0.881 | 7.26% | $-62.87 / $-0.64 | 0.754 |
| EURUSD | london_anchor | 72 (20/48/4) | 27.78% | $5.20 / $-3.22 | $-50.64 / $-0.70 | 0.673 | 7.39% | $-65.06 / $-0.90 | 0.606 |
| GBPUSD | control | 98 (21/71/6) | 21.43% | $8.51 / $-3.57 | $-74.39 / $-0.76 | 0.706 | 8.33% | $-104.84 / $-1.07 | 0.621 |
| GBPUSD | london_anchor | 73 (21/47/5) | 28.77% | $5.93 / $-3.57 | $-43.08 / $-0.59 | 0.743 | 6.49% | $-54.91 / $-0.75 | 0.689 |
| USDJPY | control | 90 (22/57/11) | 24.44% | $7.05 / $-3.20 | $-27.45 / $-0.30 | 0.850 | 4.75% | $-53.63 / $-0.60 | 0.735 |
| USDJPY | london_anchor | 81 (29/45/7) | 35.80% | $5.83 / $-3.19 | $25.29 / $0.31 | 1.176 | 3.47% | $7.65 / $0.09 | 1.049 |

## Skipped signals and data/operational checks

| Pair | Arm | EMA | Spread | Minimum lot | Broker distance | Session/range data | Order/protection errors |
|---|---|---:|---:|---:|---:|---:|---:|
| EURUSD | control | 145 | 0 | 0 | 0 | 0 | 0 |
| EURUSD | london_anchor | 75 | 0 | 0 | 0 | 1 | 0 |
| GBPUSD | control | 135 | 0 | 0 | 0 | 3 | 0 |
| GBPUSD | london_anchor | 70 | 0 | 3 | 0 | 1 | 0 |
| USDJPY | control | 173 | 0 | 0 | 0 | 0 | 0 |
| USDJPY | london_anchor | 58 | 0 | 0 | 0 | 1 | 0 |

Counts are logged events, not necessarily unique daily setups. Complete native Tester/core logs are used because agent logs can rotate at their size limit. Bar/tick counts match within each pair, all reports state 100% real ticks, and control orders/deals match the frozen reports. Candidate trade sizes are recomputed natively from the changed range and equity. The 100% native quality label does not establish complete M1 coverage: the recorded missing-minute skips fail the stricter data gate and remain in the scored exploratory results.

After testing, a separate project's background Python process reopened this portable terminal. No external task was interrupted. Inputs, native completion and parity were verified for the saved six runs, with no observed report alteration, but exclusive terminal ownership cannot be assumed for future work. See RUNTIME.md.

## Clock and signal evidence

For 24 and 27 October 2025 (either side of the EU change), all candidate native range records match SERVER 10:00–10:30. The GBPUSD control has no range on 24 October: native M1 coverage was incomplete, so that control bracket is NOT VERIFIED. No substitute date or rerun was used to erase it. Exact records and coverage errors are in summary.json. The frozen common helper maps London 08:00 to UTC 07:00 in summer and 08:00 in winter, and broker 10:00 in both under UTC+2/EU-DST settings. London cutoff 10:00 and end 15:00 map to SERVER 12:00 and 17:00. These are configured schedule rules; they do not independently prove the broker followed that clock on every historical day. No candidate entry outside [10:30,12:00) was accepted by the audit.

Exact entry timestamp and direction overlap is descriptive: a new range can produce wholly different signals, stops and sizes. Absent baseline losers are not cash saved, and unmatched candidate entries are not automatically replacement versions of a rejected baseline signal. Detailed overlap rows are retained in summary.json.

## Registered decision

- control_sample: PASS
- retention: PASS
- stressed_winrate_gain: PASS
- positive_stressed_net_and_gain: FAIL
- no_pair_dd_increase: FAIL
- no_worse_average_stressed_loss: PASS
- no_order_error_increase: PASS
- no_session_or_range_data_failure: FAIL
- exact_control_parity: PASS

**London anchor: FAIL**. Failed gates: positive_stressed_net_and_gain, no_pair_dd_increase, no_session_or_range_data_failure. No threshold was relaxed after viewing results.

This candidate does not justify adoption. There is no credible validated improvement from this experiment. Do not select a favorable pair or modify the deadline after seeing these outcomes.

The broader evidence still has repeated use of the historical windows and negative stressed controls. No new variant is installed. The next action is to finish operational retry/logger verification and restore prospective equity coverage only with explicit authorization; any future strategy redesign needs a new hypothesis and genuinely unobserved evaluation. See RUNTIME.md for the live diagnosis.
