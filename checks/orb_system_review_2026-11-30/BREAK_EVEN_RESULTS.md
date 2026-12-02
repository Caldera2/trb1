# Break-even comparison results

**Run date:** 30 November 2026 (Lagos)  
**Plan SHA-256:** `8a8596f2a2c2b21e3679e8d9ced3998aa2a5a977ef9277e8ab99dd61f0cceddb`  
**Trading binary:** frozen `ORB_EA.ex5`, SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`  
**Development window:** 1 July–31 December 2025 (tester end-exclusive 1 January 2026). These dates are exploratory development data, not the final untouched holdout.  
**Setup:** EURUSD, GBPUSD, USDJPY; M5; Every tick based on real ticks; 0.5% equity risk; $993 independent deposit per pair; 250 ms execution delay; fixed frozen inputs except the single declared arm. Each pair used an independent tester account; summed P/L is not a simultaneous portfolio result. The tester reported zero commission; a separate hypothetical $7 per standard lot round trip was subtracted as cost stress.

## All arms

Wins/losses/flats are closed positions with native tester P/L respectively positive, negative, or exactly zero after broker-reported costs. Win rate uses every closed position as denominator. The extra-cost stress removes exact-zero trades from the flat bucket, so stress win rate is also given separately.

| Arm | Trades | Native W/L/F | Native win rate | Average win / loss | Native net | Native expectancy/trade | Net after $7/lot stress | Stressed expectancy/trade | Native PF | Worst pair DD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BE off | 287 | 86 / 201 / 0 | 29.97% | $8.00 / −$4.07 | −$130.02 | −$0.453 | −$222.00 | −$0.774 | 0.841 | 10.05% GBPUSD |
| Current 1R | 287 | 66 / 196 / 25 | 23.00% | $8.09 / −$3.38 | −$128.87 | −$0.449 | −$221.34 | −$0.771 | 0.806 | 8.33% GBPUSD |
| 0.5R | 287 | 49 / 181 / 57 | 17.07% | $8.25 / −$2.55 | −$56.86 | −$0.198 | −$150.52 | −$0.524 | 0.877 | 7.56% GBPUSD |
| 1.5R | 287 | 80 / 198 / 9 | 27.87% | $8.13 / −$3.86 | −$113.84 | −$0.397 | −$206.73 | −$0.720 | 0.851 | 8.47% GBPUSD |
| Existing range/ATR filter | 272 | 64 / 184 / 24 | 23.53% | $8.11 / −$3.38 | −$101.95 | −$0.375 | −$187.00 | −$0.688 | 0.836 | 8.22% GBPUSD |

All arms completed with 100% real ticks, matching bars and ticks by symbol, and zero logged order, close, or stop-modification errors. The range filter retained 94.8% of baseline entries. It improved pooled stressed net by $34.34 versus 1R but remained at −$187, so it failed the preregistered positive-stressed-net criterion. The 0.5R arm improved stressed net by $70.82 and reduced every pair's drawdown, but still lost money after the cost stress and reduced win rate. No arm passed the preregistered gate.

## Break-even attribution

`SL improved to` lines have no position ID. Each was matched by broker timestamp to the sole open trade for that symbol; every event mapped to exactly one trade interval. Counts below are therefore log/deal attribution, not a counterfactual estimate of what the position would have earned without break-even.

| Arm | Successful BE moves | Moved positions that later closed positive / zero / negative | SL exit at the moved BE price* | Outcomes of those SL exits: positive / zero / negative |
|---|---:|---:|---:|---:|
| BE off | 0 | N/A | 0 | N/A |
| Current 1R | 122 | 64 / 25 / 33 | 42 | 0 / 25 / 17 |
| 0.5R | 170 | 49 / 57 / 64 | 90 | 0 / 57 / 33 |
| 1.5R | 95 | 75 / 9 / 11 | 14 | 0 / 9 / 5 |
| Range/ATR filter | 117 | 62 / 24 / 31 | 40 | 0 / 24 / 16 |

\*Counted when the deal comment identifies an SL exit and exit price is within two symbol ticks of the logged moved stop. Zero or negative realized results are expected with a stop at entry because costs, spread path, and stop execution remain. The 64 positions in the 1R arm that ended positive after a BE move include TP/time exits; they were not all closed by the BE stop.

## Pair-level drawdown for the preregistered no-increase check

| Pair | BE off | Current 1R | 0.5R | 1.5R | Range filter |
|---|---:|---:|---:|---:|---:|
| EURUSD | 7.42% | 7.26% | 3.29% | 6.90% | 5.43% |
| GBPUSD | 10.05% | 8.33% | 7.56% | 8.47% | 8.22% |
| USDJPY | 5.57% | 4.75% | 4.15% | 4.37% | 4.30% |

## Decision

The 1R rule is enabled in the frozen baseline and worked mechanically, but it does not create positive expectancy in this sample. Earlier 0.5R moves reduced drawdown and losses but lowered win rate; neither outcome justifies changing the frozen/demo setting from this development window. Keep the future prospective holdout untouched and do not deploy any arm based on these results.

Raw per-symbol trades, native reports, journals, ticks/bars, and run metadata are in `study/development/`. See `plan.json` and `RESEARCH_PLAN.md` for the exact pre-set criteria and costs.
