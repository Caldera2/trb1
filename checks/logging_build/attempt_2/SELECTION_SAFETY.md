# Selection-state safety and native-return audit

**The safety argument uses option (a): every new production diagnostic call immediately precedes an existing return.** We do not claim full restoration of an absent native selection. The full-source token check also verifies the call placement. [Static review](static_diff_review.json), [reproducible checker](verify_source.py), [complete diff](source.diff).

| New call site | Selection when called | What follows the existing return |
| --- | --- | --- |
| OpenTrade initial preflight | Halt/history may short-circuit before exposure selection; otherwise SymbolBusy has enumerated current positions/orders | Caller Evaluate checks SymbolBusy again, explicitly selecting by index before reading properties. Any subsequent session iteration uses session/quote/filter data. |
| OpenTrade retry preflight | SymbolBusy has checked exposure; deadline/halt can also block | Same caller path. No later code in this OpenTrade invocation executes. |
| Evaluate busy gate | SymbolBusy selected the first matching position or pending order | Returns to OnTick. The remaining DrawPanel loop explicitly calls PositionGetTicket before reading position properties. Next tick's manager selects each ticket afresh. |
| Evaluate unavailable bars/current time | No new position/order enumeration in the diagnostic call | Same OnTick path; no cached-selection-dependent entry or order operation follows. |
| ImproveStop quote/stop failure | The owned ticket has already been selected by the original function | Diagnostic only reads the existing tick/stop snapshot. It does not enumerate/select exposure. ImproveStop returns; manager iterations select their own ticket. |
| OnInit failure | Whatever native cache was present | Diagnostic reads symbol properties/handles and returns INIT_FAILED; no successful initialization or trading path follows. |

The entry-context helper saves positive current position/order tickets, inspects exposure and tests both restoration calls. A failed restore emits one rate-limited diagnostic, then **immediately returns from the helper**. It does not retry, change a guard, clear globals, modify a stop, close a position or submit an order. The original caller then executes its unchanged return.

A zero saved ticket represents no usable selection; there is no added attempt to fabricate or restore an empty cache. A cached ticket may also refer to a position/order that has since disappeared. Those cases rely on the caller safety above, rather than claiming the native cache can always be reconstructed. No downstream decision identified here reads that cache before a fresh selection. Existing strategy call order is unchanged.

## Checked native calls in the new helpers

| Call | Handling |
| --- | --- |
| PositionGetTicket / OrderGetTicket | Assigned to a ticket and tested `>0` before reading the selected object's details. |
| PositionSelectByTicket restore | Boolean checked. Failure logs `position_restore_failed` and returns immediately. |
| OrderSelect restore | Boolean checked. Failure logs `order_restore_failed` and returns immediately; warning 83 is resolved. |
| ArrayResize | Returned array size checked before writing the new rate-limit record; failure exits only the diagnostic helper. |
| PositionGetInteger/Double/String and OrderGetInteger/Double/String | Return values are used as diagnostic snapshot data/classification. Zero/empty may indicate absent data; they do not decide a new trading branch. |
| SymbolInfoInteger/Double | Values are printed, including zero stops level, which is valid. No new position/order selection is made. |
| TimeCurrent / TimeToString / GetLastError | Used for diagnostic timestamps, cadence and observed error values. No ResetLastError was added. The error value can be retained from an earlier operation; the explicit cause and property values identify the branch. |
| HistorySelect*, SymbolInfoTick | No new calls in the helpers. The original L3 SymbolInfoTick/StopsValid condition remains textually unchanged and already checks its result. |

Diagnostic state consists only of a local-to-the-EA rate-limit array. No trading-state fields or terminal global-variable keys were added or changed. L1/L2 use M5 clock buckets; L3 uses stable position identifiers. The cache resets on a real EA reload; it is not a new durable store.

## Runtime evidence

The paired tester fixtures explicitly force position/order restoration failure. Both source variants retain the same entry decision and native request counts. Other-magic and pending-order probes both show **requests 1 → 1** after fixture creation, so no additional request is submitted by the blocked EA path. A stale cached closed-position selection also fails restoration at the deadline probe and safely returns; a later probe reports the deadline normally. These events are in [the exact log lines](fixture_log_lines.txt).

[Fixture comparison](fixture_comparison.json) verifies matching inputs, Orders, Deals, request counters and blocking snapshots against the reference. The three production regressions and 122-check recovery harness also match. Actual live concurrent broker updates/process restarts remain outside this tester proof; [limits](NOT_VERIFIED.md).
