# Coordinated candle-quality and EMA-slope results

Frozen three-pair ORB, 1 July–31 December 2025, M5 real-tick model, fixed 250ms delay, $993 independent deposit per pair, 0.5% risk, range-edge SL, 2R TP, 1R BE. These dates were already examined; every result here is exploratory. No SL/TP or BE experiment was repeated. Control parity runs verify the new test-only gates preserve the frozen strategy when false.

## Arithmetic pooled results

The pooled statistics combine separate single-pair tester accounts. They are not a shared-account portfolio. DD is the largest single-pair native relative equity DD; no combined or stressed intraday equity DD is asserted.

| Arm | Trades W/L/F | Native WR | Native avg win / loss | Native net / expectancy | Native PF | Stressed net / expectancy | Stress PF | Largest pair DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 287 (66/196/25) | 23.00% | $8.09 / $-3.38 | $-128.87 / $-0.449 | 0.806 | $-221.34 / $-0.771 | 0.699 | 8.33% |
| candle_quality | 247 (57/168/22) | 23.08% | $7.80 / $-3.45 | $-134.75 / $-0.546 | 0.767 | $-212.17 / $-0.859 | 0.668 | 10.98% |
| ema_slope | 278 (65/189/24) | 23.38% | $8.20 / $-3.45 | $-119.50 / $-0.430 | 0.817 | $-210.01 / $-0.755 | 0.709 | 9.31% |

Stress subtracts an extra hypothetical $7 per round-trip standard lot after native testing; native broker commission was zero. Stressed lots do not re-compound costs. This is a sensitivity charge, not an execution guarantee or actual commission schedule. Detailed stressed W/L/zero and average gains/losses are in summary.json.

## Per-pair results

| Pair | Arm | Trades W/L/F | WR | Avg win / loss | Net / expectancy | PF | Native DD | Stress net / expectancy | Candle/slope/data skips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | control | 99 (23/68/8) | 23.23% | $8.71 / $-3.34 | $-27.03 / $-0.273 | 0.881 | 7.26% | $-62.87 / $-0.635 | 0/0/0 |
| EURUSD | candle_quality | 86 (17/63/6) | 19.77% | $8.41 / $-3.47 | $-75.72 / $-0.880 | 0.654 | 10.98% | $-106.38 / $-1.237 | 29/0/0 |
| EURUSD | ema_slope | 94 (24/63/7) | 25.53% | $8.75 / $-3.53 | $-12.61 / $-0.134 | 0.943 | 7.27% | $-47.40 / $-0.504 | 0/13/0 |
| GBPUSD | control | 98 (21/71/6) | 21.43% | $8.51 / $-3.57 | $-74.39 / $-0.759 | 0.706 | 8.33% | $-104.84 / $-1.070 | 0/0/0 |
| GBPUSD | candle_quality | 84 (20/58/6) | 23.81% | $8.47 / $-3.48 | $-32.58 / $-0.388 | 0.839 | 7.11% | $-57.50 / $-0.685 | 51/0/0 |
| GBPUSD | ema_slope | 96 (20/69/7) | 20.83% | $8.52 / $-3.57 | $-75.85 / $-0.790 | 0.692 | 9.31% | $-105.81 / $-1.102 | 0/14/0 |
| USDJPY | control | 90 (22/57/11) | 24.44% | $7.05 / $-3.20 | $-27.45 / $-0.305 | 0.850 | 4.75% | $-53.63 / $-0.596 | 0/0/0 |
| USDJPY | candle_quality | 77 (20/47/10) | 25.97% | $6.60 / $-3.37 | $-26.45 / $-0.344 | 0.833 | 3.67% | $-48.29 / $-0.627 | 44/0/0 |
| USDJPY | ema_slope | 88 (21/57/10) | 23.86% | $7.26 / $-3.22 | $-31.04 / $-0.353 | 0.831 | 4.98% | $-56.80 / $-0.645 | 0/18/0 |

## Baseline losses avoided, wins missed, and replacements

Signals match symbol + side + exact entry timestamp. Baseline outcomes absent from a candidate are counterfactual attribution, not cash saved. A later crossing on the same day is a replacement. Native reruns include replacement trades and equity-dependent resizing.

| Pair | Candidate | Baseline losses absent | Baseline wins absent | Flats absent | Replacement entries |
|---|---|---:|---:|---:|---:|
| EURUSD | candle_quality | 13 | 8 | 2 | 10 |
| EURUSD | ema_slope | 6 | 1 | 1 | 3 |
| GBPUSD | candle_quality | 28 | 8 | 1 | 23 |
| GBPUSD | ema_slope | 5 | 1 | 0 | 4 |
| USDJPY | candle_quality | 21 | 9 | 5 | 22 |
| USDJPY | ema_slope | 7 | 2 | 1 | 8 |
| All independent runs | candle_quality | 62 | 25 | 8 | 55 |
| All independent runs | ema_slope | 18 | 4 | 2 | 15 |

## Preset decisions

- **candle_quality: FAIL**; retained 86.06%, stressed WR 23.08%. Failed conditions: stressed_winrate_gain_3pp, positive_stressed_net_and_gain_25, no_pair_dd_increase, no_worse_average_stressed_loss.
- **ema_slope: FAIL**; retained 96.86%, stressed WR 23.38%. Failed conditions: stressed_winrate_gain_3pp, positive_stressed_net_and_gain_25, no_pair_dd_increase, no_worse_average_stressed_loss.

## Closed-bar and implementation evidence

Source CopyRates is series-indexed: the candidate reads bars[1], while the original ClosedDirection requires that bar to end at the current signal-bar opening. Native feature timestamps were checked to be 300–359 seconds after signal_bar. H1 EMA is read through BufferValue at shifts 1 and 4; the original H1 price-direction check remains. No current-bar candle or EMA0 is used. The feature log was independently recalculated at rounded diagnostic precision, and every accepted candidate entry was checked against its enabled gate. Zero/invalid range and unavailable closed EMA have explicit rejection paths, counted above; they are not silently replaced. See summary.json for the actual data-availability counts.

The research source compiles with 0 errors/0 warnings and cannot initialize outside the tester. It adds only two default-false entry flags and diagnostic logs to a separate frozen source copy. Production worktree EA/README changes were preserved. [build_manifest.json](build_manifest.json) gives exact hashes; each parity_SYMBOL.json records normalized order/deal equality against the frozen reports.

Agent-log size rotation made the filtered EA_Journal incomplete for the last two slope cases. No raw file was overwritten or rerun: the complete independently captured Tester/core log retained their forwarded EA messages. Feature audits, skipped-signal counts and order-error counts were reconstructed from that complete native log for every arm. The native reports and trades already reconciled normally; the correction concerns evidence collection, not strategy outcomes.

## Interpretation and next action

Neither candidate passed the registered criteria. There is no evidence sufficient to adopt either filter from this screen. No threshold is relaxed, optimized or combined after viewing outcomes.

The historical windows have been reused across several candidate families, so apparent selection gains can reflect fitting to those windows. No new genuinely out-of-sample evidence was generated. Follow the prospective data/forward plan rather than repeatedly tuning these dates; any redesign requires a defined hypothesis and untouched prospective evaluation. No account, chart, risk setting or order was changed by this task.

Related files: [PREREGISTRATION.md](PREREGISTRATION.md), [plan.json](plan.json), [summary.json](summary.json), and native reports under study/development. Coordination roles and final conclusions are recorded separately in HANDOFF.md.
