# Independent review of resumed recovery tests

The peer ran three isolated cases after the user cleared disk space: baseline no-send history mock, one-branch draft no-send history mock, and logging-only native July25 audit. This chat only read their saved artifacts. It did not launch or close a terminal, pause a scanner, send orders or edit production source.

## What actually ran

- Baseline synthetic history harness: five assertions, two expected failures (dirty preservation and later ledger reconstruction).
- Draft synthetic history harness: five assertions, zero failures. This is the narrow RecordIndex/dirty-flag behavior discussed in DRAFT_REVIEW.md. RecoverPosition and position-management behavior were stubbed, not exercised.
- Native logging-only current-worktree baseline: EURUSD M5, July25–26 2025, $993 deposit, real ticks with fixed250ms delay, one completed trade, net+$0.06, reported100% real ticks. Source is the instrumented worktree baseline, not the corrected combined draft and not the frozen binary. Original frozen version closed the corresponding trade earlier for-$0.30 because it lacks the worktree protected-loser hold.

Evidence lives under checks/recovery_reconciliation_draft_2026-12-01/isolated_results/. The evidence.txt summary duplicates messages forwarded through agent and core logs; these copies are not separate executions. Use the complete native core log for event counts.

## Observed native state

1. Execution/Accepted log is broker08:40:03 at1.17446, SL1.17373, TP1.17592, volume0.06.
2. The post-refresh transaction diagnostic prints callback_now08:40:02, transaction deal2, history_deal_time0, position_id0, RecordIndex-1, history_oktrue, dirtyfalse.
3. At later ticks08:40:08 through08:40:16, recovery diagnostics still show RecordIndex-1, original_order_sl0, range foundtrue, dirtyfalse and history_oktrue.
4. The protected losing quote initially delays closure. At08:40:16 the position is safety-closed at1.17447 for+$0.06. That close transaction refresh then finds the record (index0).

**Confirmed in this instrumented case:** the application retained an incomplete recovery ledger with a clean flag while the position remained open, and that state led to repeated recovery failure and a safety-close. The printed callback quote clock lags the execution log by one second.

**Strongly supported but not directly measured:** the initial HistorySelect end was stale and excluded the just-added deal. The code passes TimeCurrent, but this audit logged callback_now only after RefreshHistory, not the exact parameter used inside it. Getter success and error codes were not logged; returned0 does not itself identify why a lookup failed. No uninstrumented-versus-instrumented same-window native parity has yet been verified. Do not equate this case with conclusive attribution of all18 historical failures.

**Still untested:** the combined draft's native behavior, repeated incomplete history on the next tick, visible deal with unavailable original-order SL, the three GBP delayed-but-successful counterexamples under instrumentation, live/demo restart recovery, full three-pair regression, and true CSV/account-switch logger behavior. No new profitability claim follows from the five mock passes.

## Scanner resumption boundary

The peer reports scanner PID17364 resumed as the same process after the approved pause. It then spawned a terminal from the recovery-audit tester path; original terminal selection was not restored or independently confirmed. The first observed scanner status briefly showed SAFETY_HALTED/UNKNOWN; a later report showed RUNNING/OPEN on Headway-Demo, listed safety checks true and entries DISABLED_RESEARCH_MODE. These are the peer's observations, not a continuous-uptime audit by this chat. Do not describe scanning as uninterrupted or the environment as fully restored. No scanner or terminal configuration was changed during this follow-up review.

Next priority is a complete reviewed reconciliation fix and controlled operational validation, with explicit terminal ownership. Entry-strategy research remains as-tested and exploratory. No prototype is installed or production-ready.
