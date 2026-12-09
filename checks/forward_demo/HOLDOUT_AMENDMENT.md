# Proposed holdout amendment for the forward demo study

**Status: Draft, awaiting a separate explicit decision.** The original 1 December 2026 through 31 May 2027 holdout stays sealed. This document does not amend the registered study or authorize account activity. The prepared package rejects forward execution and actual-outcome reporting before 1 June 2027. Continue preparation through isolated compilation, synthetic fixtures, and previously verified operational receipts. [V4 preregistration](../orb_v4/PREREGISTRATION.md) · [V4.2 prospective protocol](../orb_v42/PROSPECTIVE_PROTOCOL.md) · [Proposed forward experiment](PROTOCOL.md)

## Why visibility matters

Visible forward entries, exits, missing setups, protection failures, balance and equity, strategy or instrument breakdowns, and inferred P&L can reveal the reserved market interval. Visibility includes MT5 charts and history, dashboard refreshes and automated reports, alerts, screenshots and human recollection that subsequently informs development. Running a visible demo study within the holdout can contaminate independence even if the code and parameter values stay fixed. Shared detector inputs, execution logic and cross-symbol context can also transfer information across strategies or instruments. A later report cannot restore independence for evidence already seen or used.

## Recommended disposition

Retain the full original holdout and wait until both UTC and the broker calendar have passed 31 May 2027. Run the forward demo experiment only after model, build, account, isolation, clock and dates are approved and frozen. Keep outcomes in a separate experiment ledger. The prospectively registered Shadow study still uses its prescribed September 2027 through February 2028 blocks and its separate order-disabled environment. If the 90-day demo calendar overlaps those months, keep the reporting and development decisions separate from the registered Shadow evaluation, record the overlap, and disclose any related access when judging independence. [Registered Shadow release and dates](../orb_v42/PROSPECTIVE_PROTOCOL.md)

## Alternative requiring a new written approval and implementation review

If a visible in-holdout start is explicitly requested, publish a **new dated amendment before collection or exposure**. Pin the exact interval, account, detectors, instruments, upstream data and derived views, channels of exposure, permitted recipients, planned use and attribution scheme. Record which originally reserved slices and related comparisons will lose claimed independence. Mark exposed observations exploratory and keep the original registration, manifests and prior results legible at their original commits. Declare any remaining independently sealed evidence and any fresh replacement validation interval prospectively with its own fixed rules and appropriate nonoverlap. Do not choose replacement dates based on observed profitability. If the overlap cannot be isolated and defended, treat the full affected evaluation as exploratory. This alternative needs a separately reviewed implementation because the prepared execution and reporting gates enforce the existing cutoff.

## Approval record

| Decision item | Required operator entry |
|---|---|
| Holdout disposition | Preserve the full holdout with a post-holdout start, or approve a separately scoped dated amendment that names exposed slices and their revised evidentiary role. |
| Outcome scope | State which account, run, intervals, reports, viewers and alerts are approved. Specify the earliest access date. |
| Execution and isolation | State whether exact, isolated Headway-Demo submission is authorized. Identify the account privately and give separate permission for any proposed changes to existing bots or workers. |
| Evidence status | Confirm affected results are labelled exploratory and independently sealed evidence retains its original status. Record any fresh prospective validation window before observing it. |
| Record | Record the approving operator, date, approval reference, selected scope and pinned artifact hashes. |

Preparing this branch, compiling a demo configuration and viewing synthetic dashboard fixtures remain permitted engineering work under the sealed-holdout disposition. A broker account being a demo account does not grant permission to open experimental orders or expose outcomes during the reserved window.
