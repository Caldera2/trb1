# Draft dated amendment: immediate-start exploratory demo experiment

> Historical request draft. Superseded by the operator-approved [holdout amendment](HOLDOUT_AMENDMENT.md) dated 9 December 2026. Preserve this file to show the request as originally proposed; its draft status and old decision questions are not the operative decision.

**Date:** 9 December 2026 (Africa/Lagos)

**Status:** Draft only. The registered dates and access guards remain unchanged. No outcome was opened for this draft, no order was submitted, and no account automation was modified.

**Approval required:** An explicit written decision accepting the holdout disposition below. A second, later activation approval is required after the amended build, exact account isolation, and fresh preflight have been reviewed.

## Requested change

Permit a separate, exploratory TRB1 V4.2 Headway-Demo profitability observation to begin on the first eligible Headway trading day after (a) this amendment is explicitly approved, (b) the updated date-bound build is compiled and reviewed, and (c) the existing account has passed the separately approved isolation and risk preflight. Before any result is viewed, pin the exact start timestamp, 90 ascending broker trading dates, offsets, end timestamp, run ID, account identity, artifact hashes, exposure channels, and report viewers in a run-specific manifest. The experiment is fixed at 90 trading days; day 30 and day 60 are descriptive reviews only. Do not extend it in response to results.

The 21 detector definitions, five instruments, frozen entries, exits, costs, risk ceilings and broker protections remain fixed. All 21 are independently Active only in the separate approved demo copy, with the Restricted allowlist empty. This is exploratory measurement, not strategy qualification or promotion. The experiment proposes maximum initial risk of 0.10% per trade, aggregate stop risk of 0.50%, a 1.00% broker-day loss stop, and a proposed 5.00% peak-equity drawdown stop. Broker-side SL and TP remain mandatory. Metals remain subject to minimum-volume risk, spread, stop, cost and margin eligibility.

## Evidence disposition requested

If approved, retire the **entire original reserved interval, 1 December 2026 through 31 May 2027**, as untouched independent validation for the affected TRB1 V4 claims. Conservatively mark every registered comparison that used or pooled any of those dates across the 21 ORB/SMC/ICT detectors and EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD as exploratory/contaminated, including per-strategy, per-instrument, pooled, control, architecture and feature comparisons. The new experiment exposes entry/rejection decisions, missing opportunities, executions, protection changes, costs, equity, P&L, dashboard views and human-readable summaries. Shared market context and cross-symbol features mean affected evidence cannot safely be narrowed to only the symbol that filled.

The history read for causal warm-up also forms part of the exposed input. In the current frozen presets, the adapter's daily warm-up count is 53 completed D1 bars for EURUSD, GBPUSD, USDJPY and XAUUSD, and 72 completed D1 bars for XAGUSD (`V32FrameBars + ATR period + 5`; the EMA filter is disabled). On an approved immediate start, only bars completed strictly before each decision may be used; M5/M15/H1/H4/D1 context must use completed candles, and a missing/late bar or continuity failure must reject the signal. The current code's post-cutoff-only warm-up prevents an immediate start and remains in force pending approval. The warm-up observations and any outcomes from the original reserved dates are included in the exposed evidence set.

Keep commit `036fc6c`, strategy baseline `5852791`, documentation commit `2bb9300`, the original registrations, source, manifests, reports and already published results unchanged. Preserve the record of their original status. Add this amendment as a dated companion; do not rewrite prior results or retroactively relabel their calculations. If approved, publish a separate status note that explains which original claims no longer constitute independent validation.

## Replacement untouched validation

Before the first experimental outcome is viewed, preregister **1 March 2028 through 31 August 2028** as a new six-month untouched validation interval, with exact inclusive/exclusive UTC bounds, Headway broker calendar, instrument scope, quote/cost methodology, statistical tests and acceptance criteria. This follows the separately registered September 2027–February 2028 Shadow observation. Seal raw outcomes, charts, dashboards, alerts and derived summaries for the replacement interval until its registered release. Do not use the 90-day experiment to change detector rules, select replacement dates, tune costs, exits, thresholds or risk, or change the acceptance criteria. If new implementation defects require a correction, record a new hypothesis/build and preserve the replacement interval as untouched only if no affected outcome has informed that correction.

The 90-day experiment may continue into a period beyond 31 May 2027 depending on the approval date. All of its observations are exploratory regardless of overlap. Any newly exposed dates outside the original six-month interval must also be excluded from future untouched validation and recorded in the manifest. No untouched interval begins before 1 March 2028 under this proposal.

## Current guard and approval boundary

The current approval schema, EA clock and reporting readers reject dates before 1 June 2027. Do not alter those restrictions, run an amended report, inspect account history, expose experimental outcomes or submit orders until the operator approves this amendment. After approval, engineering may update the date-bound plan/clock/report gates for this approved exploratory window, then compile and hash a new exact build. That build and the account-isolation evidence must be presented for separate final activation approval before any attachment with trading permission or supervisor lease.

## Explicit decision

Approval must state all of the following in the operator's own affirmative record:

1. Approve the full original 1 December 2026–31 May 2027 interval losing untouched/independent-validation status for the affected detector, instrument, pooled, control, routing and feature evidence.
2. Approve outcome exposure from the exact approved 90-day Headway-Demo run and its causal warm-up inputs after the final activation approval.
3. Approve the replacement untouched interval, 1 March–31 August 2028, and its sealed-release requirement.
4. Approve day-30/day-60 descriptive review only and the fixed 90-trading-day end.
5. Acknowledge that this amendment alone authorizes neither bot suspension nor order submission; both remain subject to separate explicit approvals.

| Field | Operator decision |
|---|---|
| Amendment | Approve / decline |
| Holdout disposition above | Approve / decline |
| Replacement untouched interval | Approve / decline |
| Operator and local date |  |
| Approval reference |  |
| Signature or affirmative reply |  |
