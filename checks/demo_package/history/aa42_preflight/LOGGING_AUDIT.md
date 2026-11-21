# Read-only logging audit — gaps found; no changes made

The required statement “every skip logs a reason” **does not pass** for the frozen build. Source inspection establishes the gaps below. Their absence from otherwise successful test journals cannot establish that silent branches never occur.

| ID | Case | ORB_EA.mq5 lines | Finding |
| --- | --- | --- | --- |
| L1 | silent entry-data gate | 698, 701 | Unavailable confirmation bars or current-bar time returns without an ORB skip reason, including the validated closed-bar mode. |
| L2 | silent exposure/pre-send gate | 644, 651, 694 | SymbolBusy and combined halt/history/deadline preflight returns have no specific skip reason at that return. A same-symbol manual/other-magic position or order can therefore block a new entry silently. |
| L3 | silent BE/stop validation gate | 859 | Missing quote or invalid proposed SL/TP returns before PositionModify, without the later skipped/rejected reason line. |
| L4 | initialization diagnostic gap | 1028, 1029, 1030, 1042, 1046 | Invalid symbol increments, filling-type setup failure and invalid indicator handles can return INIT_FAILED without an EA-specific cause/value log. MT5/library diagnostics may still appear. |

[Unchanged production source](../../ORB_EA.mq5). [Exact source statements, recommendations and verification limits](logging_gaps.json).

L1–L3 affect auditable entry/stop decisions. L4 is an additional startup diagnostic gap. Existing halt/history messages can explain some grouped returns, but not every actual predicate, e.g. exposure belonging to a different magic on the same symbol. Some gaps are reachable with the frozen default modes; this is not limited to optional features.

Recommendations are **logging only**, for a separately approved build: emit the specific data/exposure/deadline/stops cause at the relevant decision, with symbol, magic, broker time and key values. Bound repeated messages by eligible bar, attempt or position so that normal waiting does not create tick-by-tick spam. Include explicit initialization failure reasons. Do not change signals, filters, guards, retry counts, stops or execution behavior. No fix has been applied.

Normal cadence, no crossing, non-improving SL and duplicate-call suppression also include silent returns. They are not treated here as proof of missing valid trades. The concrete failure is that genuine unavailable-data/exposure/invalid-stop decisions can return without a specific reason. A new production logging path must not be inferred from a generic MT5 message or from test-only RESTART_PASS output.

## Close comments

All full EA-initiated close paths route through CloseManaged at lines 752–776. CloseComment at 730–736 chooses TIMEEXIT, DAILYLOSS, STREAKHALT, RISKHALT or SAFETYCLOSE; CloseTagged places that string in the outgoing request at line 144 before OrderSend. Partial reduction has `ORB partial` at line 159; partial exits are disabled in the frozen preset. Source inspection found no missing requested close comment in those paths.

| Reason | Requested comment | Saved execution evidence |
| --- | --- | --- |
| Time exit | ORB|TIMEEXIT | Four production baseline exits: EURUSD two; USDJPY two |
| Daily loss | ORB|DAILYLOSS | One actual closing deal in the tester recovery harness; prior halt is synthetic |
| Consecutive-loss halt | ORB|STREAKHALT | Source present; saved harness proves halt reconstruction, not a streak-tagged open-position close |
| Persisted halt / safety | ORB|RISKHALT / ORB|SAFETYCLOSE | Source present; no such closing deal in these saved runs |
| Partial | ORB partial | Source present; disabled in validated defaults; not exercised here |

Examples: EURUSD deal 43, 1 September 17:00:00, `ORB|TIMEEXIT`; recovery-harness EURUSD deal 45, 2 September 09:55:00, `ORB|DAILYLOSS`. The latter is fixture-assisted tester evidence, not an observed natural demo guard breach. Broker-triggered SL/TP closes are separate from EA-sent market-close comments. Future broker preservation of comments and real-demo execution have not been verified.

Observed ordinary filter rejections use Filter at lines 114–115, with named BLOCK text at verbosity 1/2. Range/data reasons in UpdateSessions, sizing blocks and accepted sizing values are logged. The 137 baseline accepted entries have 137 SIZING lines (budget, final volume, native loss). [Journal counts](logging_summary.json), [exact journal lines](journal_evidence.json), [actual tagged closing deals](deal_comment_evidence.json). These successes do not close the silent-return gaps.

## Stop instruction

The supplied final Prompt 4 says: **“If you find something missing or wrong, list it as a recommendation and stop; do not fix it.”** That clause applies to the skip-reason gaps found here. Source/binary remain frozen at aa42da3f…; no logging fix, deployment or forward test was performed. See [delivery status](README.md) for the uncompleted package items.
