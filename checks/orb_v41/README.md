# TRB1 V4.1 Data Coverage and Detector Integrity Audit

**Frozen for research.** V4.1 found and reproduced a market-maker detector control-flow defect. The scratch-build candidate passed the native fixtures in both directions. The original V4 decisions remain based on commit 83859ac. The finite archive expansion and the prevalence of small, clustered samples do not support a new profitability evaluation or promotion.

- [All 21 detector definitions, causal checks and defects](DETECTOR_INTEGRITY.md)
- [Signal rejection analysis](SIGNAL_REJECTIONS.md), [detailed funnel](detector_funnel.csv) and [all 375 sample shortfalls](sample_shortfall.csv)
- [Historical coverage and provider differences](DATA_COVERAGE.md) and [verified artifact manifest](manifest.json)
- [Preregistered two-arm routing comparison](ARCHITECTURE_PREREGISTRATION.md)

The native runs used the existing dedicated Headway tester, in all-Shadow or quote-only mode, and accepted zero broker orders or simulator fills. The operational Headway terminal was separate from every research launch. The Restricted allowlist is empty. The reserved December 2026–May 2027 holdout remains sealed.

## Reproduce the audit

Generate the 420-row native funnel and the registered shortfalls directly from the frozen public artifacts.

~~~powershell
python tools/trb1_v41_funnel.py
~~~

Compile the two native fixture arms and the instrumented observation build into a fresh temporary directory. Set $editor to the MetaEditor executable and $mql5 to the local MQL5 directory containing the standard Trade include tree. Choose a fresh output name for each run. The tools assemble the detector source from frozen commit 83859ac. The market-maker candidate exists only in the isolated fixture build.

~~~powershell
python tools/build_trb1_v41_fixtures.py --output $build --editor $editor --mql5 $mql5
python tools/run_trb1_v41_native.py fixtures --start 2026-11-24 --end 2026-11-25 --binary "$build/frozen/tests/ORB_V41_Detector_Integrity.ex5" --output .validation/v41frozen3 --symbols EURUSD
python tools/run_trb1_v41_native.py fixtures --start 2026-11-24 --end 2026-11-25 --binary "$build/sweep_candidate/tests/ORB_V41_Detector_Integrity.ex5" --output .validation/v41cand3 --symbols EURUSD
python tools/run_trb1_v41_native.py funnel --start 2026-11-24 --end 2026-11-26 --binary "$build/funnel/tests/ORB_V41_Funnel_Research.ex5" --output .validation/v41funnel --symbols EURUSD GBPUSD USDJPY XAUUSD XAGUSD
~~~

Use the coverage report to reproduce archive acquisition and revalidate hashes. The published files contain derived diagnostic counts and manifest records. Quote tapes and original archive packages stay in the separate local validation workspace.
