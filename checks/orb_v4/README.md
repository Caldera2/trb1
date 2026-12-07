# TRB1 V4 entry edge research

V4 is a research branch from frozen V3.3 commit `ac34b14`. The study isolates the entry decision for 21 frozen detectors and four causal reconstructions. It keeps the broker route closed, uses one fixed initial exit policy, and tests three matched controls per model and instrument.

- [Frozen hypotheses and decision gates](PREREGISTRATION.md) and [machine-readable protocol](protocol.json)
- [Entry definitions, reconstructions and the frozen breakout audit](ENTRY_AUDIT.md)
- [Go/no-go assessment](VALIDATION.md) and [data coverage and metals analysis](DATA_COVERAGE.md)
- [Per-strategy summary](results/strategy_summary.md), [full performance and uncertainty](results/performance.csv), [control tests](results/comparisons.csv) and [qualification record](results/qualification.csv)
- [Opportunity features and hypothetical outcomes](results/opportunity_dataset.csv), [matched control paths](results/control_dataset.csv), [stage counts](results/opportunity_funnel.csv) and [native detector scan coverage](results/native_scan_coverage.csv)
- [Feature associations](results/feature_associations.csv), [feature model checks](results/feature_models.csv) and [run manifest](results/manifest.json)

## Reproduce the frozen study

Use the existing dedicated portable `trb1_v3_terminal` for native shadow capture. Compile `tests/ORB_V4_Shadow_Research.mq5` with MetaEditor and the existing MQL5 include directory. The fixture includes the frozen strategy source. The capture program enables all 21 Shadow bits, disables the demo order route and rejects any tester execution. The optional quote tape comes from the same 100% real-tick tester run. Use separate output names for independent captures.

```powershell
python tools/run_trb1_v4_capture.py --terminal $tester --binary $wrapper --output .validation/v4fx --windows eval_may eval_nov development exploratory_march --symbols EURUSD GBPUSD USDJPY
python tools/run_trb1_v4_capture.py --terminal $tester --binary $wrapper --output .validation/v4qfx --windows eval_may --symbols EURUSD GBPUSD USDJPY --export-quotes
python tools/run_trb1_v4_capture.py --terminal $tester --binary $wrapper --output .validation/v4qrem --windows eval_nov development --symbols EURUSD GBPUSD USDJPY --export-quotes
python tools/run_trb1_v4_capture.py --terminal $tester --binary $wrapper --output .validation/v4metretry --windows eval_nov --from-date 2026.11.23 --symbols XAUUSD XAGUSD --export-quotes
python tools/trb1_v4_analyze.py --output checks/orb_v4/results --capture .validation/v4fx --capture .validation/v4qfx --capture .validation/v4qrem --capture .validation/v4metretry --tape eval_may .validation/v4qfx/quotes_eval_may --tape eval_nov .validation/v4qrem/quotes_eval_nov --tape eval_nov .validation/v4metretry/quotes_eval_nov --tape development .validation/v4qrem/quotes_development --tape exploratory_march .validation/v33native_tape
```

The later successful capture for a given instrument and window takes precedence when more than one source is supplied. The manifest lists failed attempts, replacements and hashes. Quote directories can be provided more than once per window for disjoint instruments. Public data contain decision evidence, summarized costs, outcomes and replay identifiers. The large raw tapes and MT5 journals are kept in the local validation directories. The frozen V3.3 Strategy Tester execution ledger contributes no rows to V4's hypothetical ledger. [V3.3 reference evidence](../orb_v33/results/realized_positions.csv)

A native-shadow row preserves the emitted setup ID, qualification, disposition, closing-bar context, and frozen proposed stop and structural invalidation. When the native journal emits the same setup more than once at the same millisecond, its later entries get a journal-order suffix in the dataset identity. A reconstructed row comes from the standalone closed-bar generator. Only eligible proposals with adequate predecision volatility history enter the common replay. The feature analysis uses spread relative to initial risk at the decision. The replay table separately records spread at the modeled fill. Each row is conditional on its period, actual quote coverage and registered requirements.
