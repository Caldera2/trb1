# TRB1 V3.3 validation

**NO-GO for deployment.** V3.3 is a frozen research candidate. The evidence does not establish a reproducible positive edge after costs for strategy-specific exit activation or changes to entry priority. Turtle Soup uses Shadow and the Restricted allowlist is empty. The December 2026–May 2027 holdout was excluded.

The V3.3 EA binary SHA-256 is `3d54136f07c419a3d995c3f59f9749261040f62bf5780e403f9079f84149f30b`. MetaEditor compiled with zero errors and warnings. The no-order scripts passed 135 assertions. The EURUSD March Adaptive run reproduced the frozen V3.2 order and deal tables exactly, including the +$4.99 net. The strategy detectors use the same V3.2 implementation and the V3.3 default retains the frozen exit selection. [Operational checks](OPERATIONS.md)

## Exit profiles and the extended-session failure

The frozen V3.2 standard-window sums across separate forex accounts were −$29.48 Adaptive, +$62.80 Liquidity, and +$79.91 VolatilityTrail. The same EURUSD March experiment with the extra New York session produced +$4.12 Adaptive, +$10.01 Liquidity, and −$15.19 VolatilityTrail over 31 positions per treatment. Liquidity versus Adaptive averaged +0.048R on 30 equivalent entries with a 95% broker-day interval of [−0.188R, +0.284R]. VolatilityTrail versus Adaptive averaged −0.207R on 28 equivalent entries with an interval of [−0.513R, +0.102R]. Excluding the three largest Liquidity improvements moves its mean paired difference to −0.115R in that cohort. A moderate fixed-fill friction overlay moved extended-session Liquidity to −$6.91. [Matched exits](results/exit_comparisons.csv) · [Cost sensitivity](results/cost_sensitivity.csv)

Paired V3.3 positions match on setup, actual fill timestamp and price, direction, session, original stop, initial cash risk and executed volume. Frozen V3.2 rows lack the millisecond fill time and match on the remaining fields. Unmatched positions are reported explicitly. Cash returns across symbols sum separate $993 accounts. Net-R intervals resample broker days with at least five distinct days. The test compares fixed exit policies, and its findings do not depend on a newly optimized threshold.

## Historical coverage

A full 6 January 2025 to 1 December 2026 request downloaded portions of the Headway archive and failed to yield a complete V3.3 matrix on the first three launches. The coverage fallback and the May frozen-version runs give narrower valid comparisons where the tester produced a reconciled native result. The time windows that informed the exit hypotheses, including the original March and August 2026 tests, are exploratory. The 2025 retrospective samples also predate the fixed 2026 hypotheses and serve as historical checks. Reported months use exit month, and months without observed trades are excluded from the active-month consistency counts. The cache inventory records downloaded files, and only the native run evidence supports backtest coverage. [Coverage inventory](results/cache_coverage.csv) · [Native results and failed runs](results/run_manifest.json)

The final study reconciled 39 native matrix passes and recorded 24 direct controls, plus four separate metal controls. For each of the three forex symbols, the November–December 2025 and January–November 2026 standalone Adaptive controls reported 100% real ticks. All six matched their corresponding matrix's cash results and closed-position counts. This independently verifies the data windows with one control per instrument and period. [Extended matrix](results/native_matrix.csv) · [Native controls](results/native_controls.csv)

| Standard forex coverage window | Adaptive | Liquidity | VolatilityTrail |
|---|---:|---:|---:|
| 3 November–31 December 2025 | −$65.62 | −$81.72 | −$86.51 |
| 5 January–30 November 2026 | −$268.56 | −$75.32 | −$153.63 |

Across the 2026 instruments, VolatilityTrail improved by 0.113R per matched fill versus Adaptive over 271 matches, with a 95% interval of [+0.016R, +0.215R]. Its absolute combined net remained negative. In the retrospective 2025 sample the same paired difference was −0.098R over 58 matches, with an interval of [−0.288R, +0.084R]. Liquidity's 2026 pooled difference was +0.133R over 241 matches, with an interval of [−0.007R, +0.262R]. The largest three gains made up 13.7% of gross matched Liquidity gains and 12.5% for VolatilityTrail in the 2026 pooled sample. GBPUSD Liquidity earned +$52.32 over 136 positions with seven profitable months out of eleven. Its matched interval crossed zero, and the moderate and severe cost overlays moved it to −$30.75 and −$95.36. [Matched exits](results/exit_comparisons.csv) · [Monthly consistency](results/monthly_consistency.csv) · [Cost sensitivity](results/cost_sensitivity.csv)

| Common May 2026 comparison | EURUSD | GBPUSD | USDJPY | Sum |
|---|---:|---:|---:|---:|
| Original ORB baseline | +$8.69 | −$1.52 | −$13.88 | −$6.71 |
| V1.05 parallel | −$4.09 | −$3.57 | −$35.82 | −$43.48 |
| Frozen V3.0 | −$7.54 | −$0.41 | −$24.48 | −$32.43 |
| Frozen V3.1 | −$8.50 | −$5.73 | −$23.02 | −$37.25 |
| V3.3 replay of V3.2 Adaptive | −$3.67 | −$3.55 | −$18.19 | −$25.41 |
| V3.3 replay of V3.2 Liquidity | −$3.91 | +$5.33 | −$28.60 | −$27.18 |
| V3.3 replay of V3.2 VolatilityTrail | −$3.91 | −$7.87 | −$28.60 | −$40.38 |

The frozen comparison uses the V1.05 binary in baseline and parallel-entry modes and the original compiled releases for V3.0 and V3.1. Legacy native reports support per-position cash reconstruction and a USD-equivalent initial-stop risk estimate. The V1.05 parallel rows retain the original model-mask tags. Older reports lack exact regime and excursion attribution in some cases. Their positions are excluded from the identical-risk exit pairs. [Frozen controls](results/native_controls.csv) · [Extended performance matrix](results/native_matrix.csv)

## Entry and operational results

March EURUSD provided 664 emitted opportunities with verified decision quotes. The replay produced 150 hypothetical fills and 147 complete milestone paths. Of those complete paths, 84 reached 0.5R, 62 reached 1R, 44 reached 2R and 32 reached 3R before the initial stop. The native strategy recorded ten opportunities as occupied. Four of the later paths reached 1R, three of which carried a higher score than the incumbent. One of those incumbents realized a loss. This small set does not establish a benefit from replacing positions or delaying same-symbol entries. [Entry opportunity methods](OPPORTUNITIES.md) · [Quote paths](results/opportunity_paths.csv)

Native XAUUSD and XAGUSD controls recovered 100% real-tick reports for 23–26 November 2026, with both SMT peer histories synchronized over the paired window. The native mixed exposure fixture passed all eight checks. The operating demo still supported active automation, which blocked actual broker-side demo orders, open-position restart and connection interruption. [Metals coverage and results](METALS.md) · [Broker-demo status](OPERATIONS.md)
