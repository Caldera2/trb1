# Frozen build manifest

**Reference installed EA: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`, 140,802 bytes.** The old aa42 build is retired. MT5 and MetaEditor file versions were both checked as **5.0.0.6230**, runtime MT5 **6230**. No source, source defaults, terminal inputs or installed binary were modified for this package.

Installed EA: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`.

The **exact installed reference binary produced the 137-trade regression** in `checks/logging_build/attempt_2`: EURUSD **47 / +$50.15**, GBPUSD **49 / −$27.16**, USDJPY **41 / +$61.24**, combined **+$84.23**. All native Orders/Deals fields match the accepted Prompt 3 baseline. This verified build also **passed the 122-check restart harness with zero failures**: that is the compiled retained-state tester harness using this frozen EA source, not a demonstrated Windows/terminal restart. The 28 candidate and 28 paired reference diagnostic fixture checks also passed. Evidence copies: [regressions](evidence/regression_results.json), [restart result](evidence/harness_results.json), [fixtures](evidence/fixture_comparison.json), [verified build](evidence/build_manifest.json), [completion](evidence/completion.json).

## Installed file inventory

All six installed files were compared with their workspace copies and attempt-2 hashes before and after package preparation. EA and Range binary timestamps below are **UTC filesystem modification times**, not inferred compilation times. Includes **ORB_Common.mqh and ORB_Sizing.mqh** are both required.

| File | Bytes | SHA-256 | Modified UTC |
| --- | ---: | --- | --- |
| `ORB_EA.mq5` | 59,769 | `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837` | 2026-10-22T12:15:42.475581+00:00 |
| `ORB_EA.ex5` | 140,802 | `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` | 2026-10-22T12:17:01.251136+00:00 |
| `ORB_Common.mqh` | 6,212 | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` | 2026-10-21T11:52:24.644959+00:00 |
| `ORB_Sizing.mqh` | 2,233 | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` | 2026-10-21T23:07:12.404877+00:00 |
| `ORB_Range_Check.mq5` | 2,802 | `d70db75dfe2f8c456974ce7f0937e5203c451f86aae886814c5381465571d193` | 2026-10-21T12:22:05.400958+00:00 |
| `ORB_Range_Check.ex5` | 17,756 | `da06774dd912c9db2a8e82106876fb613b1b041c3cb861da14145e2d7e0e21ab` | 2026-10-21T18:02:55.430501+00:00 |

Full installed/workspace paths: [build_manifest.json](build_manifest.json). Before/after checks: [before](build_before.json), [after](build_after.json). These files are inventoried, not copied/recompiled/reinstalled by this package.

## Frozen presets

| Symbol | Final magic | File |
| --- | ---: | --- |
| EURUSD | 26021201 | [ORB_EURUSD_DEMO.set](settings/ORB_EURUSD_DEMO.set) |
| GBPUSD | 26021202 | [ORB_GBPUSD_DEMO.set](settings/ORB_GBPUSD_DEMO.set) |
| USDJPY | 26021203 | [ORB_USDJPY_DEMO.set](settings/ORB_USDJPY_DEMO.set) |

All **76 inputs for each symbol** were checked against its actual validated attempt-2 run. **Only InpMagic differs**: 26021101/102/103 → 26021201/202/203. All other bytes are preserved, including UTF-16 encoding. [Readable diff](SETTINGS_DIFF.md), [all 228 comparisons](SETTINGS_DIFF.csv). Source-default comparison separately confirms that magic and verbosity 2 are the only approved overrides; source verbosity default remains 1. No terminal preset was loaded.

## Package verification and limits

The comparison tool reconciled **137/137** normalized reference trades and rejected November dates against old coverage. **14 offline checks passed**, including duplicate entries, unreviewed/missing days, missing exits, changed lots/fills, wrong build, clock conversion and all 14 diagnostic names. These are package-tool checks, not new MT5 strategy runs. [Verification record](verification/results.json), [self comparison](verification/self_comparison.csv).

The read-only terminal snapshot remains **Headway-Demo / login 5636781 / USD / demo / hedging**, **$994.04** balance/equity, **zero positions and zero pending orders**, connected, with Algo Trading already enabled. No setting was toggled, chart attached, EA activated, tester run started or order sent. [Snapshot](verification/account_snapshot.json).

Not performed or verified: exact broker account commission schedule; first natural final-magic ownership/SIZING checks; 26 October chart/range comparison; actual process restarts; forward intraday equity monitoring; November tester history or demo outcomes. Daily trades use the supplied manual export instructions; only Experts splitting and normalized-ledger comparison are automated. Signal-candle prices and market-exit request quotes absent from existing logs must be captured separately or flagged unknown. No future event is marked PASS.

Pre-start **26 Oct–1 Nov** and official **from 2 Nov** logs are separate. Cases c/d stay **NOT EXERCISED LIVE**. Source/binary changes or input retuning require separate review; none are proposed here. [Setup](SETUP_CHECKLIST.md), [daily export](DAILY_EXPORT.md), [comparison](COMPARE.md), [pass/fail rules](PASS_FAIL.md), [restart plan](RESTART_PLAN.md), [logging audit](LOGGING_AUDIT.md).

Retired preflight is preserved in `history/aa42_preflight/`, excluded from the current ZIP and checksums. `evidence/` files are provenance snapshots; references to the previous hash or 'package not yet started' describe the earlier verification task. Current authority is this manifest. Use `SHA256SUMS.json` to verify the delivery contents; the archive has the same contents, excluding that archive itself and historical files.
