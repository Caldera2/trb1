# TRB1 V4.2 Forward Demo Experiment

This is a disarmed, separate demo-experiment package based on strategy baseline `5852791`, engineering milestone `036fc6c`, and handover `2bb9300`. It does not alter the Shadow build, research registrations, original results, or `main`.

> **Current enrollment status (9 December 2026):** The approved metals-risk amendment is compiled in an exact-account-bound candidate that remains hard-disarmed and unattached. The fresh read-only preflight confirms the existing Headway-Demo account is connected and flat, and local isolation remains in place. Gold and silver use 0.40% per-trade caps only in the separate forward-demo copy; structural-stop eligibility remains per signal. Activation remains **NO-GO** until the calendar procedure is approved, the 90-session dates and offsets are confirmed and rebound into a new build, and separate final order approval is given. No order was sent. Read the [current risk/calendar amendment](../checks/forward_demo/RISK_AMENDMENT_AND_CALENDAR_PROCEDURE_20261209.md), [current status](../checks/forward_demo/STATUS.md) and [amended build receipt](../checks/forward_demo/RISK_AMENDMENT_CANDIDATE.json). The original Shadow build and published readiness evidence are preserved.

## Current state

- All 21 frozen ORB, SMC and ICT detectors and the five frozen instruments are retained. See the [strategy rules](../checks/research_readiness/handover/STRATEGIES.md) and [compatibility matrix](../checks/research_readiness/handover/COMPATIBILITY.md).
- The pre-existing V4.2 Shadow package is unchanged. The separate candidate has all 21 detectors independently Active, all five instruments, and an empty Restricted allowlist. This gathers exploratory evidence; it does not qualify or promote a strategy.
- The exact-account-bound candidate is hard-disabled with `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, and `InpV3AllowDemo=false`. No order was submitted. The private build and exact preset hashes are recorded by the current [sanitized receipt](../checks/forward_demo/ENROLLMENT_CANDIDATE.json).
- The current isolated maintenance profile is flat, connected to Headway-Demo, and globally disarmed. It has no attached EAs; all four known scheduled tasks are disabled and four inventoried workers are suspended. User confirmed no VPS, remote terminal or external service. This state is private, local maintenance evidence; see the final readiness report.
- The 9 December amendment was approved: the original 1 Dec 2026–31 May 2027 interval is retired as untouched validation evidence for affected comparisons, and 1 March–31 August 2028 is the replacement sealed holdout. No replacement-holdout outcomes were accessed.
- The candidate is fixed at 90 broker trading days, provisionally 10 Dec 2026–19 Apr 2027, with descriptive reviews at days 30 and 60. The exact Headway 2026–27 symbol sessions, holidays and UTC offsets are unverified, so these dates must be regenerated and rebound before activation.

## Files

- `TRB1_Forward.mqh` is the staged fail-closed account, time-window, chart, journal, and supervisor-lease guard. It adds no detector predicates.
- `presets/*.set` are review-only, disarmed input examples. Their `review_only` magics are not valid experiment magics; do not attach these files to an operating terminal.
- `dashboard-preview/` is populated with synthetic sample values so the report layout can be reviewed without broker outcomes.
- `tools/build_trb1_forward_demo.py` copies and verifies frozen source from the strategy baseline, adds the guard in `.validation`, emits five run-specific presets, and compiles the review build.
- `tools/trb1_forward_control.py` contains read-only account preflight and the future fail-closed lease supervisor.
- `tools/trb1_forward_collect.py` joins experiment journals to exact, read-only broker history and executable-side ticks after the holdout release.
- `tools/trb1_forward_report.py` writes HTML, JSON and CSV reports. It rejects Shadow outcomes in the demo-results pipeline.
- `tools/trb1_forward_daily.ps1` chains read-only collection and dashboard reporting. Scheduling it is deferred until a separate account/profile passes isolation and the run is approved.

## Compile and inspect the disarmed package

Use the existing MetaEditor and terminal's MQL5 include directory, but write all staging files under a new `.validation` directory. The builder refuses output elsewhere and checks that all strategy files still byte-match both `5852791` and `036fc6c`.

```powershell
python tools/build_trb1_forward_demo.py `
  --output .validation/forward-review-next `
  --editor 'C:\path\to\metaeditor64.exe' `
  --mql5 'C:\path\to\terminal\MQL5'
```

The successful build must report `0 errors, 0 warnings`. Review `manifest.json`, and confirm `profile=review_only`, `armed=false`, `InpForwardEnabled=false`, and the five symbol presets. A local manifest is a build receipt, not permission to trade.

For a later exact approved run, use the same builder with its private completed plan:

```powershell
python tools/build_trb1_forward_demo.py `
  --output .validation/forward-<run-id> `
  --editor 'C:\path\to\metaeditor64.exe' `
  --mql5 'C:\path\to\terminal\MQL5' `
  --approved-plan 'C:\private\TRB1-approval\plan.json'
```

That isolated copy sets each of the 21 detector modes Active, while keeping the original Shadow build untouched. Its `InpForwardEnabled=true` is insufficient to submit: the demo account, server, data path, dates, journal, protection and fresh supervisor lease must also match. Do not deploy the EA or start the supervisor until an operator has reviewed the compiled manifest and all five exact presets, rechecked account isolation and current equity, and given the final activation approval. A latched STOP requires a new reviewed run ID; do not remove the latch to resume an old run.

Run the offline dashboard example:

```powershell
python tools/trb1_forward_report.py --synthetic --output .validation/forward-dashboard
```

The generated page must show the synthetic-data notice. Do not put broker statements or outcome files in the repository.

## Before any future enabled run

1. Preserve the separate original Shadow protocol and the replacement sealed holdout. Review the [approved holdout amendment](../checks/forward_demo/HOLDOUT_AMENDMENT.md).
2. Review [the experiment protocol](../checks/forward_demo/PROTOCOL.md) and [approval packet](../checks/forward_demo/APPROVAL_PACKET.md). A run-specific decision must authorize both demo orders and access to that run's outcomes, pin the exact demo login and terminal data path privately, and bind the dates, frozen configuration, and risk limits.
3. Obtain a fresh account preflight. The existing maintenance isolation currently passes locally; reverify no chart EA, enabled/running trading task, order-capable worker, foreign exposure, or conflicting service. The user confirmed the account is used only on this laptop; stop if any new actor is discovered.
4. Build and review the exact run package and its hashes before approval. Use a clean experiment profile on the authorized existing installation while the verified local isolation remains held. The exact five charts, M5 timeframe, per-symbol magics, source, preset and compile manifest must match.
5. Keep every order protected by broker-side SL and TP. If any of the proposed risk, spread, minimum volume, margin, stop-distance, identity, journal, clock or portfolio checks fail, keep the signal Shadow-only and record the rejection.
6. Start the supervisor from an interactive session after all approval and preflight checks pass. If the supervisor stops or loses its fresh lease, new submissions stop; the broker SL/TP and position management remain separate. Review and reconcile the run before restart.
7. After the exact run is active with final authorization, use the daily script to collect/report its outcomes. Preserve raw source files, manifests and the approval privately. Do not use dashboard preview numbers as results.

For this immediate-start route, review the [dated amendment](../checks/forward_demo/IMMEDIATE_START_AMENDMENT_DRAFT_20261209.md), [run-long isolation procedure](../checks/forward_demo/ISOLATION_PROCEDURE_20261209.md), and [final readiness report](../checks/forward_demo/FINAL_ENROLLMENT_READINESS_20261209.md). The old bots are currently suspended/disabled under the user's run-long isolation authorization. Final TRB1 order submission still requires separate approval.

## Validation performed

The current exact-account-bound candidate compiled with zero errors and warnings and remains detached and hard-disarmed. The full offline unittest suite passed 73 tests; frozen-source regression and preset/hash checks passed. A prior native Strategy Tester fixture passed 17/17 controlled execution assertions, which is not broker-demo performance evidence. No actual orders were submitted and no holdout outcomes were accessed. The authorized local bots/tasks/workers are isolated for the experiment and pending restoration after final reconciliation. Current state and blockers are in the [final readiness report](../checks/forward_demo/FINAL_ENROLLMENT_READINESS_20261209.md).
