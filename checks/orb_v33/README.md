# TRB1 V3.3 research

The V3.3 study starts from [V3.2 commit e9c9677](https://github.com/Caldera2/trb1/commit/e9c9677ae5d036820038cd9e26e4c2604ec1fe3d). The 21 detector implementations use the existing V3.2 source and routing. One independently eligible setup is sufficient. The Adaptive default, 0.5% modeled per-entry risk, execution protections, and Turtle Soup Shadow default are used in the reference. The Restricted allowlist starts empty.

- [Validation and go/no-go decision](VALIDATION.md)
- [Extended performance matrix](results/native_matrix.csv), [native benchmark controls](results/native_controls.csv), [performance by instrument and market context](results/performance.csv), [monthly results](results/monthly_performance.csv) and [monthly consistency](results/monthly_consistency.csv)
- [Matched exit comparison](results/exit_comparisons.csv) and [realized position evidence](results/realized_positions.csv)
- [Entry opportunity and excursion analysis](OPPORTUNITIES.md), [opportunity paths](results/opportunity_paths.csv), [opportunity summary](results/opportunity_summary.csv) and [position-blocking analysis](results/position_blocking.csv)
- [Cost assumptions and sensitivity](COSTS.md) and [cost stress results](results/cost_sensitivity.csv)
- [Metals coverage and native reports](METALS.md) and [operational validation](OPERATIONS.md)
- [Interactive standalone dashboard](results/performance.html) and [run manifest](results/run_manifest.json)

## Reproduction

MT5 Strategy Tester runs use the existing dedicated portable validation terminal. `compile.ps1` builds the EA and the MQL fixtures. Pass a path to the intended terminal's MQL5 includes when the machine has multiple terminals. Both March and August 2026 V3.2 samples are exploratory. The longer request extended from 6 January 2025 to the start of 1 December 2026. November 2025 and the full locally cached 2026 range are coverage fallbacks. The common frozen-version benchmark is 4 May through 29 May 2026. The earliest 2025 segment is historical development and any later 2025 comparison is retrospective evaluation of a hypothesis selected in 2026. December 2026 through May 2027 is reserved for holdout.

```powershell
python tools/run_trb1_v33.py --terminal $tester --candidate $v33 --suite history --output .validation/v33hist
python tools/run_trb1_v33.py --terminal $tester --candidate $v33 --suite coverage --output .validation/v33cached
python tools/run_trb1_v33.py --terminal $tester --candidate $v33 --suite verify-coverage --output .validation/v33quality
python tools/run_trb1_v33.py --terminal $tester --candidate $v33 --suite stress --output .validation/v33stress
python tools/run_trb1_v33.py --terminal $tester --candidate $v33 --v105 $v105 --v30 $v30 --v31 $v31 --suite benchmark --output .validation/v33bench
python tools/trb1_v33_results.py checks/orb_v33/results .validation/v33hist .validation/v33cached .validation/v33quality .validation/v33stress .validation/v33bench --exploratory .validation/v32_study
```

For quote replay, run the compiled `ORB_V33_Tick_Export` script in the dedicated Headway-Demo validator with automated trading disabled. The default export uses March 2026 and the three forex symbols. Pass its metadata CSV to `tools/trb1_v33_quotes.py --native-meta` to package the binary tapes. Provide the journal and packaged quote directory to `tools/trb1_v33_opportunities.py`. Quote files, native HTML reports and raw journals are retained in the local validation directories. The dashboard opens locally in a browser.
