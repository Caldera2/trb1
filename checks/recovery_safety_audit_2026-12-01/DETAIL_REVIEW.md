# July 25 recovery reproduction: independent review

Date: 2026-12-01

## Scope

Read-only review of `checks/recovery_reconciliation_draft_2026-12-01/detail_results/`. No terminal, scanner, account, chart, or production-source changes were made. This note supplements `REPORT.md`; it does not replace the three-symbol audit there.

## Test controls and parity

Three single-day EURUSD M5 real-tick tester runs were compared: the worktree baseline, the logging-only instrumented build, and the combined recovery draft. Their tester configurations report Headway-Demo login 5636781, 2025-07-25 through 2025-07-26, model 4, $993 USD deposit, and 1:1000 leverage. The three `.set` files decode to identical input key/value pairs. Each report lists 288 bars, 140,575 ticks, and 100% real ticks.

The baseline and logging-only runs have identical exported order and deal rows. Both open the same 0.06-lot EURUSD buy at 08:40:03, quote/fill 1.17446, SL 1.17373, TP 1.17592; both close at 08:40:16 with `ORB|SAFETYCLOSE`, exit 1.17447, net deal profit +$0.06. Thus the extra diagnostic logging did not change this test's entries or exits. The tester's `Model=4` and report's tick-quality label describe the saved run; this is not evidence that every date or symbol has complete historical coverage.

## Directly reproduced history-bound failure

The instrumented callback at 08:40:03 records:

- `HistorySelect` upper bound: 08:40:02, one second before the accepted deal timestamp.
- `DEAL_TIME` lookup for deal 2: failed, error 4755.
- Position ID: 0; matching record index: -1.
- Selected lists: zero orders and one deal; history refresh reported success and cleared `dirty`.

The later 08:40:16 closing-deal callback can retrieve its deal and record normally. The baseline and diagnostic run then log an unrecoverable-position safety close. This is direct evidence that, in this reproduced tester case, the successful refresh did not include the just-accepted entry in a usable way because its time bound lagged the deal by one second. It upgrades the stale-history-bound explanation from a hypothesis to a confirmed mechanism for this one case only.

## Combined draft behavior in this case

The combined experimental draft logs recovery of position 2 at 08:40:08 with original risk 0.00073. It later improves the stop to entry 1.17446 at 09:05:48, then the broker stop exits at 09:10:32 with fill 1.17445 and net -$0.06. This shows the draft avoids the reproduced `SAFETYCLOSE` for this path, but does not demonstrate a profitable result or a generally safe recovery policy.

## Limits and remaining checks

- This is one EURUSD day and one recovered position. The other 17 historical safety-close events, other symbols, terminal restarts, and broader regression behavior remain unproven.
- The draft can still fail if the deal is visible but its original order/SL is delayed; if the next refresh remains incomplete; or if closing-deal history/costs are not reconciled before the dirty flag is cleared. The callback ignores a failed `RecoverPosition` after finding the record. These paths need separate fault-injection and native tests.
- Do not treat the 08:40:08 recovery as permission to defer management of an unprotected position. Preserve the broker's existing SL/TP and define an explicit bounded policy for pending reconciliation versus genuinely unrecoverable risk.
- This is an experimental draft only. No production patch, installation, or live/demo setting change is endorsed by this review.

## Follow-on 30-second grace draft: source-level review

The peer subsequently prepared `checks/recovery_reconciliation_draft_2026-12-01/ORB_EA_recovery_grace_draft.mq5` and `ORB_RecoveryGrace.mqh`. The draft requires a positive broker SL before waiting, reasserts `g_dirty` when reconciliation remains pending, skips the end-of-tick refresh while pending, and delays the entry notification until recovery succeeds. The existing safety-close fallback remains after the configured grace condition. Its saved compile log reports zero errors and zero warnings. This reviewer did not compile or run the draft.

The peer then revised the helper to use `GetTickCount64`, storing the per-position monotonic start in a terminal global variable and resetting that start if the OS counter moved backwards. The earlier helper's `TimeCurrent`-behind-fill caveat is addressed in this revision; a system reboot restarts a fresh 30-second window. The saved compile logs report zero errors and zero warnings, and `recovery_grace_verification.json` now reports 17/17 static/helper-state checks.

The prepared MQL harness invokes the shared grace helper and simulates the dirty/waiting state; the Python checker searches source text and repeats the helper predicate. These are helper/state-simulation checks, not execution of the EA's actual `ManagePositions`, `OnTradeTransaction`, or `RecoverPosition` paths. They do not establish that the native EA holds, retries, recovers, notifies, or closes as intended. Also, `g_dirty` causes a full `HistorySelect(0, now)` and ledger rebuild again on each tick during the wait; burst tick load and history-scan cost have not been measured. Full native, EA-path, delayed-order-SL, no-SL, closing-deal/guard, and timeout/restart tests remain outstanding.

## Follow-on pending-deal queue draft: source-level review

The peer then added `ORB_EA_reconciliation_queue_draft.mq5`. The current saved compile log reports zero errors and zero warnings; `reconciliation_queue_verification.json` reports 22/22 static/state-model checks. This version persists pending deal tickets, restores them on startup, checks deal/order getter success, rate-limits full-history refreshes to 500 ms, and keeps entry evaluation blocked while a ticket remains unresolved. Its recorded test scope is explicitly static source checks and a no-send state model, not native MT5 callbacks or a live history server.

That initial queue snapshot still dropped delayed transaction notifications: it removed a now-visible ticket without replaying the original `OPEN` or `CLOSE` message. The peer subsequently added replay and per-ticket markers. The later 76,216-byte source snapshot is reviewed separately in [QUEUE_SOURCE_REVIEW.md](QUEUE_SOURCE_REVIEW.md), including the unresolved ledger/guard validation order, source/binary mismatch, adaptive throttle and notification-delivery limits. No native tester run has validated this later queue candidate.

## Evidence files

- `checks/recovery_reconciliation_draft_2026-12-01/detail_results/summary.json`
- `checks/recovery_reconciliation_draft_2026-12-01/detail_results/ea_baseline/EA_Journal.txt`
- `checks/recovery_reconciliation_draft_2026-12-01/detail_results/ea_detail/EA_Journal.txt`
- `checks/recovery_reconciliation_draft_2026-12-01/detail_results/ea_combined/EA_Journal.txt`
- `checks/recovery_reconciliation_draft_2026-12-01/detail_results/{ea_baseline,ea_detail,ea_combined}/tester.ini`
- `checks/recovery_reconciliation_draft_2026-12-01/detail_terminal/MQL5/Profiles/Tester/ORB_EA_{Baseline_Detail,History_Detail,Combined_Detail}.set`

## Conclusion

The one-second-stale `HistorySelect` bound is now directly reproduced as the reason this July 25 test path loses the entry record and reaches the safety-close path. The current draft handles this specific missing-record callback on a later tick, but it is not ready to adopt: delayed order-SL retrieval, repeated missing history, closing-deal reconciliation, and the remaining historical events still require validation.
