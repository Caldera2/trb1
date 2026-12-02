# Combined recovery draft review — read-only

Reviewed checks/recovery_reconciliation_draft_2026-12-01/ORB_EA_combined_draft.mq5 against the preceding signal-retry draft. The only added recovery change is:

`int r=RecordIndex(id); if(r<0) { g_dirty=true; return; }`

This correctly prevents that particular callback return from leaving an apparently clean ledger after a missing position record. It can help when the entry record becomes available by the very next tick. No terminal or harness was run by this reviewer, so this is a source-level assessment, not execution evidence.

## Cases it does not recover

1. **Deal visible, original order/SL unavailable.** RefreshHistory builds a record, clears dirty, and RecordIndex succeeds. OnTradeTransaction calls RecoverPosition, but its false return is ignored. If HistoryOrderGetDouble cannot yet read the original SL, risk metadata is not saved; the draft never sets dirty again on that path. Notify may still print an OPEN with zero/unavailable SL. On the next tick, ManagePositions can request the same safety-close. Merely making the order available later does not refresh the application's selected history lists.
2. **Entry still absent at the next tick.** The added dirty flag lasts until OnTick calls RefreshHistory. That successful-but-incomplete refresh clears it again. ManagePositions then tries recovery and may safety-close before another refresh. This is one deferred reconciliation attempt, not a bounded reconciliation lifecycle or a guarantee that the just-created deal/order is available.
3. **Transient read/selection failure despite a matching record.** Property getter success is not checked, and RecoverPosition failure does not propagate a pending state to the caller. Session/range reconstruction failures or invalid recovered risk are also unchanged. Some should remain permanent safety failures; the draft currently cannot distinguish them from temporarily incomplete data.
4. **Late closing history.** A missing DEAL_ADD record leaves dirty set for one tick, but there is still no postcondition establishing that the closing deal and its cash costs entered the refreshed ledger before dirty is cleared. Native daily/streak guard restoration therefore needs specific tests beyond an entry-only missing-record case.

## Boundaries to preserve

Unrelated symbols/magics can legitimately have no RecordIndex because the ledger filters to the EA's ownership. The new branch also marks those transactions dirty. That is mainly an extra refresh/performance issue, not proof of an owned missing entry; test it explicitly. Do not assume every r<0 is an entry problem.

Do not replace missing original SL with the current position SL on restart: the stop might already be at BE or trailed. Do not remove protection or indefinitely defer management of an unprotected position. A future draft needs explicit, tested treatment of owned-but-pending reconciliation, unavailable history versus genuinely invalid risk, the next-tick retry boundary, and preservation of the existing fail-safe behavior when recovery really is impossible. This review does not choose or implement that policy.

Conclusion: **useful narrow prototype, incomplete for delayed original-order history and repeated incompleteness. Not ready for production or adoption.** The original 18 native events remain observational evidence until a faithful reproduction and corrected native comparison are recorded.

## Prepared harness and logging review after disk cleanup

Read-only review of the prepared History_Reconcile_draft_NoSend_Test.mq5 found five assertions covering dirty state, next-tick ledger visibility, immediate visibility, HistorySelect failure and unrelated transaction type. PositionsTotal is stubbed to0 and RecoverPosition totrue. These tests can establish synthetic ledger behavior, not actual risk/session reconstruction, original-order SL availability, stop protection or management. In particular, they do not currently execute the delayed original-order scenario. The peer was told to preserve that distinction when reporting results.

ORB_EA_history_audit_only.mq5 initially adds diagnostic Prints and property reads without a new history-selection mutation or trading rule branch. However, its callback_now diagnostic is read after RefreshHistory; it is not necessarily the exact upper bound originally supplied to HistorySelect. I requested logging the actual RefreshHistory parameter and selected-list counts from inside the function, getter success/error distinctions, and parity against an uninstrumented native run. Those requests are evidence controls, not confirmation of the hypothesis. This review did not edit the peer's source or run any test.
