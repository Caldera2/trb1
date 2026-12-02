# ORB recovery investigation — 1 December 2026

The isolated candidate repairs the reproduced delayed-history case and passed an actual-function native harness. It has not been installed. Whole-system readiness and a profitable strategy are not established.

## Verified repair evidence

- Current candidate: `ORB_EA_reconciliation_queue_draft.mq5`, SHA256 `ccc4bfbb59cf04ac97f6985105058a632101805b9649880820a25dff178861e1`; binary `b728b31143ffffe490106252b440576088c0a95b9e86112272d59e228a8d3aeb`. The atomic compile log reports zero errors and zero warnings.
- The July25 EURUSD native reproduction uses 288 bars/140,575 ticks and the same entry as the saved baseline. The candidate recovers original risk at 08:40:08, replays one OPEN notification, moves SL to entry at 09:05:48, and exits at the broker stop at 09:10:32. There is no recovery-failure safety close. The stop fill is one point below entry, net -$0.06; moving a stop to entry does not establish a zero-loss fill.
- `HistorySnapshot_Queue_NoSend_Test.mq5` extracts the candidate's actual ledger/queue functions. Its native run passed 16/16 assertions, including a failed winning-profit getter retaining the prior ledger without a false halt, correct retry, deferred genuine loss halt, delayed order SL/recovery, persisted tickets and notification replay. History API, positions, `RecoverPosition`, notification delivery, globals and clock are stubbed. This is not complete EA callback or terminal-restart fault injection.
- The candidate builds a checked temporary ledger before committing it, persists pending deal tickets, blocks entries until reconciliation, retries with backoff, and uses explicit test/live clocks. A protected position receives a bounded recovery wait before the existing fallback becomes eligible. The existing `HoldLosingToSL` policy can still hold a protected losing position after that wait expires.

## July regression status

`JULY_REGRESSION_PLAN.md` preregisters three pairs, July1–August1 2025, worktree baseline versus candidate, identical presets, $993 deposit and 250ms execution delay. This control is not the separately frozen installed EA. Raw results are under `july_regression`.

EURUSD passes the limited operational screen: both runs have 16 entries, 6,620 bars and 3,211,198 ticks, matching inputs and identical entry rows. Every economic deal row matches except the reproduced July25 exit. Baseline net is -$14.44 and candidate net -$14.56. Complete forwarded Tester logs show baseline OPEN15/CLOSE16/safety-close1 versus candidate OPEN16/CLOSE16/safety-close0. This confirms corrected mechanics in the observed window; it does not improve profitability.

GBPUSD is **inconclusive**. Its baseline has 2,459,582 ticks and 0% reported real ticks; the late candidate has 2,542,491 ticks and 3% reported real ticks. Both have 6,608 bars and 15 trades, but the data mismatch and generated-tick share invalidate a matched real-tick comparison. Preserve both; do not substitute a rerun silently.

USDJPY is **incomplete**. Its baseline was still backfilling history from November2026 toward July2025 while free space approached the2GiB reserve. Only our exact PID/creation/config-owned download and runner were stopped before that floor; no result was produced, and its candidate was never launched. `RESOURCE_ABORT.json` records the action. `ANALYSIS.json` is the authoritative machine-readable per-pair assessment. A complete three-pair pass must not be claimed from partial or invalid data.

The initial runner returned before an MT5 updater handed off the GBPUSD candidate. Preserve raw `july_regression/summary.json` as failed launcher output. The same candidate test later finished; its `RECOVERY.json` records exact source log provenance and the report was not rerun. Remaining registered cases are tracked in `continuation_summary.json`. Agent log byte-offset segments were incomplete after log rotation. Counts use coverage-checked forwarded Tester log segments, not the truncated Agent fragments.

## Runtime restoration

The approved atomic tests temporarily paused scanner10944, consumer14156, agent16204 and natural monitor21780. All four were resumed. The synthetic natural-outcome monitor then automatically opened the isolated terminal and exited on a safety check. It was not rearmed because its execution path can submit a synthetic demo trade.

The scanner also selected that test terminal and reported a safety halt. A reviewed one-line connection fix now supplies its existing `MT5_PATH` override or the original `C:\Program Files\MetaTrader 5\terminal64.exe`, matching the consumer's connection policy. The old scanner source is preserved byte-for-byte in `scanner_before_path_binding.py`; `scanner_path_binding.diff` contains the change. Only the research scanner was restarted (10944 to26468); no strategy or execution qualification setting changed. Its fresh report is RUNNING/OPEN/scanning7of7, with new entries disabled in research mode. Consumer14156 and agent16204 remain running. External isolated-terminal child5504 was left untouched.

`RESTORED_RUNTIME_OBSERVATION.json` verifies the original main MT5 PID15712, its executable/data paths, demo5636781/Headway-Demo, no positions or orders, and the installed frozen ORB hash `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`. This is a point-in-time check. `SCANNER_CONNECTION_RESTORATION.json` records the restart operation; the later observation supersedes its awaiting-report status.

The old atomic pause runner is retired pending the lifecycle fixes in the peer's `RUNNER_LIFECYCLE_REVIEW.md`: its raw test status did not gate cleanup success, and watchdog/ownership/race handling needs hardening. Do not use it for another pause batch. July continuation uses no client pauses and refuses an unqualified natural monitor or another tester.

## Remaining work and limits

- Obtain enough disk headroom and reliable, version-matched real-tick data for the inconclusive pairs before declaring three-symbol regression passed. About2.12GiB remained after the guarded stop; no files were deleted. Preserve the complete EURUSD and atomic evidence when freeing space.
- Exercise actual whole-EA delayed closing history, delayed original-order reads, missing-stop behavior, timeout/hold semantics, terminal/account-switch restart, and real logger CSV recovery. The logger draft has earlier mock coverage but is not installed or live-file validated.
- Check the remaining historical recovery events and a longer period after execution behavior is corrected. Historical strategy-filter and SL/TP failures remain as-tested findings, not validation of the repaired engine.
- Notification markers prevent repeated attempts in normal replay but cannot guarantee delivery if the program crashes between persisting a marker and sending a notice. Delayed partial-close labels use position state at replay time. A permanently unavailable required history record blocks entries and needs clearer per-ticket diagnostics.
- No production EA, README, chart inputs, account risk settings or orders were changed by the ORB investigation. The explicit scanner connection edit and monitoring-service restart are the operational restoration described above.

Independent review: `../recovery_safety_audit_2026-12-01/QUEUE_SOURCE_REVIEW.md`, `RUNNER_LIFECYCLE_REVIEW.md`, and `HANDOFF.md`. Build hashes and compile evidence: `ATOMIC_BUILD_MANIFEST.json`. Atomic runtime evidence: `atomic_results/summary.json` and the per-case complete native logs.
