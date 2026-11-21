# Frozen-build logging audit

**L1, L2, L3 and L4 are closed within the approved scope. No new source or binary change is recommended by this review.** Evidence: `evidence/static_diff_review.json`, `fixture_comparison.json`, `fixture_log_lines.txt`, `regression_results.json`; original full verification remains in `../logging_build/attempt_2/`.

| Item | Exact causes | Evidence and cadence |
| --- | --- | --- |
| L1 | `confirmation_bars_unavailable`, `current_bar_unavailable` | Both emitted in injected native-data failures; once per cause per five-minute broker-clock bucket per EA load |
| L2 | `halt`, `history_unavailable`, `own_magic_position`, `other_magic_position`, `pending_order`, `deadline`, `position_restore_failed`, `order_restore_failed` | All eight emitted; own-position blocks also occur in natural regressions. Other-magic and pending-order evaluators sent no additional request. Once per cause per five-minute bucket per load |
| L3 | `missing quote or invalid stop` | Both predicates exercised separately, reported as the approved combined cause; condition text unchanged. Symbol/magic, broker time, supplied tick bid/ask/time, candidate SL, TP, current SL and stops-level points included. Once per stable position/cause per load |
| L4 | `invalid_symbol_increments`, `filling_type_unavailable`, `invalid_indicator_handle` | Initialization failure branches emitted in fixtures, level 0 visibility in source |

There were **28 candidate and 28 paired reference fixture checks**, zero failures, covering 14 causes. The three production regressions' Orders/Deals were identical in every field; original sizing, accepted-entry, filter, BE and close lines were unchanged. New-line maxima per symbol/day were **89, 56, 83** (EUR/GBP/JPY). Rate limiting suppresses repeated messages for the same cause; it does not count every tick. Reloading resets diagnostic rate-limit memory.

Existing `SIZING` lines at verbosity 2 report budget, final volume, native SL loss, intended quote and SL. `Accepted` reports actual fill/SL/TP/lots. `BLOCK` reports filter/sizing rejection reasons. Close reasons use `ORB|TIMEEXIT`, `ORB|DAILYLOSS`, `ORB|STREAKHALT`, `ORB|RISKHALT` or `ORB|SAFETYCLOSE` as applicable; actual close deals must be reconciled with those logs, SL or TP. Successful BE is `SL improved to ...`. A separate production `restored halt` line does not exist: use initialization, baseline, panel, read-only F3 state and native history.

Normal silent cadence in the frozen configuration includes: no new M5 bar; waiting/building before a complete range; invalid/not-yet-ready/already-completed session iteration; no qualifying fresh closed-candle crossing (including stale confirmation); a repeated attempt in the same bar; duplicate session bookkeeping; and a stop candidate that does not improve protection. Position management also returns normally when no position/action is due. These are not individual rejected setups and do not promise a skip line on every bar. A previously logged halt/history failure may suppress repeated evaluation without another line each tick. L2 deadline diagnostics cover the guarded order/retry path; routine session iteration outside its window can stay silent.

Disabled optional modes are **outside this audit's completeness claim**. ATR-buffer and touch-entry data guards, optional partial/trailing/news modes and every optional-mode combination were not newly instrumented. Their existing behavior was preserved. This is not evidence that every possible early return in every mode logs a reason. All approved defaults remain frozen.

Every actual rejected eligible setup should have its existing BLOCK or relevant DIAG/skip evidence. **A complete day with no trade and no skip line is INVESTIGATE**, even when a normal no-crossing day is plausible: check range/session availability, connection, bar closes, magic and initialization before classifying it. Never infer a normal day from an empty log.

Rare failures are controlled tester injections, not demonstrated live outages. The 122 restart checks simulate retained-state recovery; they do not prove an actual terminal restart. Retry-stage exposure/deadline races, allocation exhaustion and every native failure variant were not individually exercised. See `evidence/NOT_VERIFIED.md`, a historical verification-scope snapshot; its statement that no package existed describes that earlier task.

Operational recommendations only: retain raw logs and native history, capture a signal-candle close and before-send/exit quote when available, and flag ambiguous joins or unknown execution slippage. There is no missing required L1–L4 cause or missing requested close-comment path identified here. Nothing was patched for this package.
