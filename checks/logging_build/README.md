# Logging-only build report

**Later result: [attempt 2 passed](attempt_2/README.md)** with installed hash `4df0ad17…`, 137 identical trades, 122 passing restart checks and paired logging fixtures. The report below preserves the first attempt's warning and rollback and describes the state at that earlier stop.

## Executive summary

This attempt added diagnostic logging to the ORB expert advisor without intending to change its trading behavior. The candidate was **not accepted or installed**: MetaEditor reported **0 errors and 1 warning**, while the required result was zero warnings. Work stopped at that compilation gate in accordance with the instruction to stop on any failure.

The warning is in the newly added diagnostic context helper. It reports that the return value of `OrderSelect` is not checked when the helper attempts to restore the previously selected order. The warning was not suppressed, and no further repair or verification run was performed.

The installed EA and workspace source/binary were restored to the validated reference. No demo chart was attached, no order was submitted, and no terminal restart was performed. This candidate is not approved for demo use or forward deployment.

## Intended change

The candidate adds diagnostic-only memory and logging to help explain selected entry blocks, missing data, stop-update failures, and initialization failures. It does not add inputs, includes, trading state, terminal global variables, or execution requests.

The diagnostic levels in the candidate are:

| Level | Diagnostic causes added | When the candidate emits them |
| --- | --- | --- |
| L1 | `confirmation_bars_unavailable`; `current_bar_unavailable` | When confirmation rates cannot be copied, or the signal timeframe's current bar cannot be read. The log includes timeframe, request or bar details, and the last error. |
| L2 | `halt`; `history_unavailable`; `own_magic_position`; `other_magic_position`; `pending_order`; `deadline` | When entry evaluation is blocked by halt/history state, symbol exposure, a pending order, or an expired entry deadline. Context includes stage, halt state/cause, history state, and available position/order details. |
| L3 | `missing quote or invalid stop` | When quote acquisition fails or the proposed stop fails validation. The log captures the combined cause and includes quote, stop, ticket, and position context. |
| L4 | `invalid_symbol_increments`; `filling_type_unavailable`; `invalid_indicator_handle` | When required symbol increments, a filling type, or indicator handles are unavailable during initialization. These initialization diagnostics are emitted at log level 0. |

### Diagnostic rate limiting

In the candidate, non-forced diagnostics are disabled when `InpVerbosity` is below 1. Otherwise, diagnostics without a position identifier are limited to once per cause and five-minute clock bucket; diagnostics associated with a position identifier are limited to once per cause and position for the lifetime of that EA load. Forced initialization diagnostics bypass these limits. The rate-limit table is in memory only and introduces no durable state or global-variable keys.

These limits were inspected in source but **were not measured in a completed run**.

## Behavior-preservation review

The candidate diff is retained in [source.diff](source.diff). The accompanying static review reports that, after removing the added diagnostic helpers/calls and normalizing redundant braces around a single return, the complete MQL token sequences match the original. It also reports that all 76 input definitions match and that original conditions, return values, and existing call order are preserved.

The added code is limited to:

* A diagnostic rate-limit table and helper.
* An entry-block context helper that records halt/history state and inspects symbol exposure.
* Diagnostic calls at the L1–L4 branches.

No include, input, trading/global-variable key, sizing rule, filter, guard, stop/TP rule, retry behavior, or execution request was changed in the candidate diff.

The entry context helper attempts to restore the previously selected position/order after collecting exposure details. The unchecked order-restoration call is the compiler warning that stopped this attempt.

The L3 condition remains the original combined condition, as requested. Its diagnostic uses the combined cause `missing quote or invalid stop`; it does not claim to distinguish quote acquisition failure from stop-validation failure. The added log includes broker time, tick bid/ask/time, candidate SL, TP, current SL, stop level in points, ticket, and stable position identifier. The condition text was not changed.

The static source comparison is not a substitute for the runtime regressions and log checks that remain unrun.

## Build result

MetaEditor reported:

```text
ORB_EA.mq5(641,25): warning 83: return value of 'OrderSelect' should be checked
Result: 0 errors, 1 warnings, 10904 ms elapsed, cpu='X64 Regular'
```

The required gate was **0 errors and 0 warnings**. Compilation therefore **failed the acceptance gate**, despite having no errors. The candidate was not installed, and no warning was suppressed.

See [ORB_EA.compile.log](ORB_EA.compile.log) for the complete compiler output.

## Verification status

| Check | Result |
| --- | --- |
| Complete diff and original-token/input comparison | PASS, static review only |
| Compile with 0 errors and 0 warnings | FAIL: 0 errors, 1 warning |
| Candidate binary installed | NOT PERFORMED; candidate not installed |
| Workspace and installed EA restored to validated reference | PASS, according to the recorded restoration identities |
| Three forex regressions with exact 137 Orders/Deals | NOT RUN after the compile gate failed |
| Existing 122-check restart harness | NOT RUN after the compile gate failed |
| Fixtures for new diagnostic lines and no-order proof | NOT EXERCISED |
| Per-symbol and maximum-daily diagnostic counts | NOT MEASURED |
| Demo chart activation, order submission, or terminal restart | NOT PERFORMED |

Regression presets and an unchanged copy of the restart harness were prepared before compilation. Their presence does not mean those tests passed.

## Preserved state

* The installed EA was not changed by this attempt.
* The workspace EA source and binary were restored from the validated reference.
* The recorded installed EA SHA-256 is `aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17`.
* No compiler output from this attempt was installed.
* No new hash is approved for a demo manifest or forward deployment.
* Prompt 4 and the demo package remain on hold.

See [restored_build_identity.json](restored_build_identity.json), [before.json](before.json), and [completion.json](completion.json) for the recorded identities and completion status.

## Retained candidate artifacts

The failed candidate and review materials are kept separately from the restored build:

* [Candidate source](failed_compile_candidate/ORB_EA.mq5)
* [Candidate identity, size, and UTC timestamps](candidate_identity.json)
* [Complete source diff](source.diff)
* [Changed-line inventory and classification](changed_lines.csv)
* [Static diff review](static_diff_review.json)
* [Compiler output](ORB_EA.compile.log)

## Follow-up needed

If this diagnostic change is resumed, first handle and check the order-selection restoration result in the diagnostic helper. Then repeat compilation and stop if the zero-warning gate is not met. Only after a clean compile should the skipped runtime regressions, restart harness, diagnostic fixtures, no-order proof, and rate-limit measurements be run. Do not install or deploy the candidate until those required checks have passed and its identity has been approved.
