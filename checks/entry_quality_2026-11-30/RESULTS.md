# Entry-quality comparison results

Previously inspected 1 July–31 December 2025; three independent $993 accounts; M5 real-tick model, 250 ms delay; all original frozen strategy inputs unchanged except the declared candidate. SL remains opposite range edge, TP 2R, BE 1R, risk 0.5%. These are exploratory results.

## Arithmetic pooled results

This combines trades from separate account simulations. It is not a shared-account portfolio. Largest pair drawdown is shown; shared-account and cost-stressed intraday equity drawdown were not reconstructed.

| Arm | Trades W/L/F | Native WR | Avg win / loss | Native net / expectancy | PF | Stressed WR | Stressed net / expectancy | Stress PF | Largest pair DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 287 (66/196/25) | 23.00% | $8.09 / $-3.38 | $-128.87 / $-0.449 | 0.806 | 23.00% | $-221.34 / $-0.771 | 0.699 | 8.33% |
| spread_stop_15pct | 279 (63/193/23) | 22.58% | $7.93 / $-3.32 | $-141.60 / $-0.508 | 0.779 | 22.58% | $-229.17 / $-0.821 | 0.677 | 8.42% |
| cutoff_10_server | 230 (51/158/21) | 22.17% | $8.01 / $-3.34 | $-119.63 / $-0.520 | 0.774 | 22.17% | $-194.95 / $-0.848 | 0.668 | 8.62% |

Broker-reported commission was zero. Stress subtracts an additional hypothetical $7 per round-trip standard lot from each trade after the native run. Historical spreads are in tick prices; fixed delay does not guarantee live fills. Risk-sized lots compound native equity but are not recalculated for the hypothetical fees.

## Each pair

| Pair | Arm | Trades | WR | Avg win / loss | Native net / expectancy | PF | Native equity DD | Stress net / expectancy | Ratio / EMA / min-lot / stops skips |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | control | 99 | 23.23% | $8.71 / $-3.34 | $-27.03 / $-0.273 | 0.881 | 7.26% | $-62.87 / $-0.635 | 0/145/0/0 |
| EURUSD | spread_stop_15pct | 97 | 22.68% | $8.55 / $-3.39 | $-42.24 / $-0.435 | 0.817 | 8.42% | $-76.33 / $-0.787 | 13/154/0/0 |
| EURUSD | cutoff_10_server | 78 | 17.95% | $8.67 / $-3.15 | $-54.99 / $-0.705 | 0.688 | 8.46% | $-84.04 / $-1.077 | 0/106/0/0 |
| GBPUSD | control | 98 | 21.43% | $8.51 / $-3.57 | $-74.39 / $-0.759 | 0.706 | 8.33% | $-104.84 / $-1.070 | 0/135/0/0 |
| GBPUSD | spread_stop_15pct | 92 | 20.65% | $8.25 / $-3.36 | $-71.55 / $-0.778 | 0.687 | 7.27% | $-98.85 / $-1.074 | 14/145/0/0 |
| GBPUSD | cutoff_10_server | 78 | 21.79% | $8.25 / $-3.65 | $-64.13 / $-0.822 | 0.686 | 8.62% | $-88.56 / $-1.135 | 0/109/0/0 |
| USDJPY | control | 90 | 24.44% | $7.05 / $-3.20 | $-27.45 / $-0.305 | 0.850 | 4.75% | $-53.63 / $-0.596 | 0/173/0/0 |
| USDJPY | spread_stop_15pct | 90 | 24.44% | $7.03 / $-3.20 | $-27.81 / $-0.309 | 0.848 | 4.75% | $-53.99 / $-0.600 | 1/173/0/0 |
| USDJPY | cutoff_10_server | 74 | 27.03% | $7.34 / $-3.20 | $-0.51 / $-0.007 | 0.997 | 4.09% | $-22.35 / $-0.302 | 0/119/0/0 |

## Avoided baseline losers and missed baseline winners

An unchanged signal matches symbol + side + exact broker entry time. A later entry on the same day is a replacement, not a retained signal. Removed baseline outcomes are counterfactual attribution, not cash savings; changed equity can resize all later trades. Counts below use native P/L; stressed counts and exact omitted/new records are in summary.json.

| Pair | Candidate | Baseline losses absent | Baseline wins absent | Baseline flats absent | Replacement entries |
|---|---|---:|---:|---:|---:|
| EURUSD | spread_stop_15pct | 6 | 1 | 1 | 6 |
| EURUSD | cutoff_10_server | 12 | 9 | 0 | 0 |
| GBPUSD | spread_stop_15pct | 7 | 3 | 2 | 6 |
| GBPUSD | cutoff_10_server | 15 | 4 | 1 | 0 |
| USDJPY | spread_stop_15pct | 0 | 1 | 0 | 1 |
| USDJPY | cutoff_10_server | 11 | 2 | 3 | 0 |
| All independent runs | spread_stop_15pct | 13 | 5 | 3 | 13 |
| All independent runs | cutoff_10_server | 38 | 15 | 4 | 0 |

A rejected opportunity does not necessarily consume the session trade slot. The ratio filter produced replacement entries, which is why a simple delete-the-losers analysis would give a misleading result. The native runs include those subsequent eligible crossings, the original daily guard and changed native equity sizing. For the early-cutoff arm, absent entries after 10:00 are determined from the baseline; not logging every quiet excluded bar prevents an exact count of all hypothetical later signals.

## Preregistered decisions

- **spread_stop_15pct: FAIL**, retention 97.21%. Failed conditions: stressed_winrate_gain_3pp, positive_stressed_net_and_gain_25, no_pair_native_dd_increase.
- **cutoff_10_server: FAIL**, retention 80.14%. Failed conditions: stressed_winrate_gain_3pp, positive_stressed_net_and_gain_25, no_pair_native_dd_increase.

## Interpretation

Neither candidate passed. There is no credible evidence here for adopting either rule: any isolated pair-level improvement is insufficient when the registered combined net, drawdown, or win-rate requirements fail. Earlier timing and range patterns differ by pair. No threshold is retuned after seeing these results.

The next step is to keep these variants out of the running account, retain the future evaluation interval untouched for any separately locked candidate, and gather the missing signal features using the prospective observation plan. Repeatedly modifying thresholds on these dates would make apparent improvements less credible. If a properly specified redesign also fails prospective tests, the strategy may not offer a usable edge after costs.

Each original input is checked from the native report. Research false-flag controls reproduced frozen normalized orders/deals and bar/tick counts on every pair before candidate interpretation. All comparisons require actual complete tick synchronization, not only the tester History Quality label. The additional input and tester-only initialization guard are isolated from the worktree EA and running terminal.

The research source compiled with 0 errors and 0 warnings; it rejects initialization outside the tester. Exact reference and research source/binary hashes are in [build_manifest.json](build_manifest.json), with the source snapshot under build/. [VERIFICATION.json](VERIFICATION.json) records all nine completed cases, same per-symbol tick/bar totals, zero order/protection errors, unchanged worktree source and README hashes, preserved installed frozen binary, and both preexisting terminal PIDs. Other project background jobs were observed and left alone; this task made no direct account order or UI action.

See [PREREGISTRATION.md](PREREGISTRATION.md), [BASELINE_PATTERNS.md](BASELINE_PATTERNS.md), [PRIOR_STUDIES.md](PRIOR_STUDIES.md), [PROSPECTIVE_DEMO_PLAN.md](PROSPECTIVE_DEMO_PLAN.md), [summary.json](summary.json) and the native reports under study/development. No strategy setting has been selected for deployment by this screen.

Execution references: [MetaTrader tester settings](https://www.metatrader5.com/en/terminal/help/algotrading/testing) describe delays and commission options; [real and generated ticks](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation) explains changing real-tick spreads and possible generated replacements where ticks are missing. Complete synchronization, equal tick counts and reported history quality support comparability; they are not independent proof of perfect broker tick archives.
