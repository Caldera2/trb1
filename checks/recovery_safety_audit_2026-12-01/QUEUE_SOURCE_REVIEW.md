# Pending-deal queue source review — 1 December 2026

## Reviewed snapshot and scope

Read-only review of `checks/recovery_reconciliation_draft_2026-12-01/ORB_EA_reconciliation_queue_draft.mq5`, 76,216 bytes, SHA-256 `144110e52ed956016b83880f46f3ffa4cb8638dc93eb26a22fed0fb75ebc600f`. The peer is actively finishing the candidate; this identifies the reviewed snapshot rather than asserting that it is the final source. No tester, terminal, scanner, production code, account or chart was changed by this reviewer.

The source is newer than the saved `.ex5` (`093cd25c7962547eca2b70117e4fa18db4ade9736e6f533c145cdb4421f21f0e`) and compile log observed during this review. The old zero-error compile cannot validate this source snapshot. The saved static/state verification reports 28 checks with two failed literal checks for the old fixed 500ms throttle; the source now uses adaptive 500–5000ms backoff. A failed source-string check does not by itself demonstrate a runtime throttle failure. Neither source-edit ownership nor a fresh compilation was independently established here.

## Changes verified in source

- Missing deal tickets persist in terminal globals and reload at startup.
- New entries are gated while reconciliation is unresolved; existing position management still runs.
- Pending-event validation checks required deal and original-order property getter success, including realized costs.
- Notification replay now runs from reconciliation through `NotifyPendingDeal`, with per-ticket `N` markers. This addresses the earlier draft's dropped delayed notifications in normal execution.
- History retries back off from 500ms to 5000ms; forced callback/init refreshes bypass that throttle.
- Recovery waiting keeps the existing broker SL and TP; a missing hard SL still takes the original immediate close path.

## Unresolved ledger/guard validation path

`RefreshAndReconcile` calls `RefreshHistory` before validating pending events. `RefreshHistory` (snapshot lines 426–491) still reads the selected history with unchecked getters and immediately updates `g_records`, `g_realized`, `g_streak`, and potentially the persistent daily halt. `ReconcilePendingDeals` later checks the same event's properties, but does not reconstruct a validated ledger from those checked values or roll back a prematurely saved halt.

This permits an incorrect state if a getter fails during the ledger build and succeeds on the later validation read. For example, a winning trade's profit could be unavailable during the first read while its costs are readable, making a synthetic loss that can extend a streak and persist a halt. A subsequent successful validation would not undo that latch. This is a source-level failure scenario, not an observed native incident. It needs fault injection into the actual ledger and guard code and a policy for committing only complete validated history.

## Timing, fallback and reporting limits

1. **Fallback timing:** expiry makes the position eligible for the existing `CloseManaged` path. `CloseManaged` still invokes `HoldLosingSelected`; with `InpHoldLosingToSL=true`, a protected loser can remain open beyond the grace. Do not claim every unresolved position is closed at exactly 30 seconds.
2. **Historical timing:** both recovery grace and adaptive history retries use `GetTickCount64`, a system-uptime counter, while the tester simulates `TimeCurrent` from history. Therefore host execution speed and load can affect which historical tick reaches a retry/timeout. This is an inference from the source and documented clocks; no native timing experiment was run. A controlled clock design or explicit execution-speed limitation is needed before claiming deterministic tester parity. [GetTickCount64](https://www.mql5.com/en/docs/common/gettickcount64), [TimeCurrent](https://www.mql5.com/en/docs/dateandtime/timecurrent).
3. **Notification delivery:** the `N` marker is flushed before calling `Notify`. This avoids repeat attempts after restart, but a crash between those actions can still lose the notification. It does not prove exactly-once delivery.
4. **Replay labels:** the OPEN/partial-close/CLOSE label uses position state at replay time. An old partial close can be labeled CLOSE once the position has subsequently closed. Sorting uses deal milliseconds without a same-time ticket tie-break; same-millisecond events need an explicit ordering test.
5. **Restart clock:** the helper resets a persisted grace start when the new uptime is below it. This detects that reset condition, not every possible reboot; if the new uptime is already greater than the stored value, that comparison alone does not identify a new boot. Actual OS/terminal restart recovery remains untested.

## Disposition

Useful experimental progress, but no full EA-path, native history-delay, guard, restart or broad three-symbol regression evidence validates this queue snapshot. The other chat owns the candidate and any compilation or further tests. All findings above were sent to it. Keep adoption pending a validated final build and explicit review.

## Follow-up checked-ledger candidate

The peer addressed the main source findings in a later candidate: source SHA-256 `ccc4bfbb59cf04ac97f6985105058a632101805b9649880820a25dff178861e1` (79,263 bytes); binary SHA-256 `b728b31143ffffe490106252b440576088c0a95b9e86112272d59e228a8d3aeb` (158,674 bytes). The separate `ORB_EA_reconciliation_queue_atomic.compile.log` reports zero errors and zero warnings. The hashes and saved compile result were independently read.

Source review confirms that `RefreshHistory` builds temporary records, realized P/L and streak values using checked getters; it retains the previous ledger on a failed required read and uses `ArraySwap` only after the required reads/calculations succeed. A persistent consecutive-loss halt is applied in `RefreshAndReconcile` only after pending-event reconciliation succeeds. This addresses the specific unchecked-read/early-halt scenario described above at source level. An extracted-function fault-injection test is being prepared by the peer; no test result for that candidate is asserted here yet.

`ORB_ReconciliationClock.mqh` now uses simulated broker seconds multiplied by 1000 in tester mode, and system uptime in a running terminal. All retry/grace clock call sites in the inspected EA use this helper. This removes the earlier direct host-speed dependency for historical retries; tester resolution is one second and the two clock modes still require explicit tests. Same-millisecond pending deals now tie-break by ticket. The legacy hold-to-SL policy and broker protections remain in their existing paths.

No new blocking flaw was identified in these intended fixes by source inspection. Delivery/crash gaps for notifications, delayed partial-close labels, reboot/uptime persistence, forced-refresh throttling, and full EA callback/restart behavior remain limitations. A permanently unresolved pending ticket can block entries indefinitely, with no per-ticket cause log in the inspected reconciliation routine. These limits were sent to the peer. This is a source/compile review, not approval to install or a claim of native regression success.

## Extracted-function harness review

The prepared `HistorySnapshot_Queue_NoSend_Test.mq5` has SHA-256 `c7a6deeca10042b39b5b152eb8295f445095f1a212da4bb22023318eaf405854`, matching its saved manifest. Fourteen extracted function bodies were independently compared with the `ccc4bfbb…` EA snapshot and matched exactly: record lookup, queue/persistence/selection/sort helpers, notification replay, pending reconciliation, retry scheduling, checked history build and commit. Its compile log reports zero errors and zero warnings. Its manifest explicitly says `UNRUN`.

Prepared cases cover a failed winning-profit getter preserving the prior ledger and avoiding a false loss halt; successful retry committing the correct P/L and resetting the streak; a real three-loss halt deferred until pending resolution; original order SL and recovery delays; replay/idempotence; persisted ticket restoration; foreign-event removal; and adaptive retry boundaries. This is stronger coverage design than a duplicate Python model, but there is no runtime pass result yet. History APIs, position access, `RecoverPosition`, notification delivery, globals and the clock are stubbed. `OnTick`, `ManagePositions` and `OnTradeTransaction` are not executed by this harness; actual broker-history timing and terminal/OS restarts require separate tests.

The final duplicate Python/source checker currently reports 28/28 passes. That status is recorded only as static/model evidence. Additional collaborating MT5 processes are active; the peer has asked the user about temporarily pausing those helpers for isolated execution. This reviewer has not altered or restarted any of them.

## Authorized batch result

The user subsequently authorized the extra helper pause, and the peer executed the harness and a full-EA single-day native case. The saved raw harness output reports **16/16 assertions passed**; the July 25 case recovered at 08:40:08, replayed its OPEN, installed the entry-price stop at 09:05:48 and exited through broker SL at 09:10:32 for -$0.06, without a safety close. Actual aliased binaries match the recorded hashes. This upgrades the harness from prepared to executed, but retains its mocked dependencies and the native case's single-day/single-symbol scope.

The runner's process resume and original-account checks succeeded, but the resumed clients selected the research terminal, so overall restoration was incomplete. See [RUNNER_LIFECYCLE_REVIEW.md](RUNNER_LIFECYCLE_REVIEW.md) for independently checked raw results, lifecycle findings and connection recovery boundaries. No general deployment or full regression approval follows from these focused passes.
