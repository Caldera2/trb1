# Forward Experiment Readiness Status

**As of 9 December 2026 (Africa/Lagos).** This is a prepared but inactive demo experiment. There is no forward profitability result.

## Verified

- Frozen strategy source files match commit `5852791` and engineering milestone `036fc6c`. The package is on a separate branch from `main`.
- The builder stages only under `.validation`, verifies frozen-source equality, emits five symbol presets and a run manifest, and compiled the review-only EA with `0 errors, 0 warnings`.
- All 21 detector identities, the five instruments, the frozen execution engine, independent candidate evaluation, existing portfolio protections and the empty Restricted allowlist remain intact. The frozen build remains all-Shadow; only the separate demo experiment copy maps all 21 detectors to Active after explicit run approval.
- The review build is disarmed (`InpForwardEnabled=false`, embedded login `0`, all Shadow). Broker order submission was not attempted. A separate exact-plan build uses all 21 independently Active only after the explicit approval path.
- Dashboard aggregation/reporting is offline-capable; the committed preview is explicitly synthetic. Actual report/collection code has a post-holdout gate and separates Shadow from broker-demo outcomes.
- Account preflight was read-only. It observed a flat Headway-Demo account but also active attached EAs and external trading automation. No existing automation was stopped or edited.

## Conditional

- Exact-account execution depends on a new private run plan, a fresh flat-account check, sufficient margin, broker protection distances, current quotes/costs, and exclusive account/profile isolation.
- Forex eligibility must be checked per signal using current prices, costs and stop geometry. Metal eligibility is more restrictive at 0.01 lot; current quote/spread/commission/margin must pass live calculations. Historical metal testing does not establish forward order eligibility.
- Restart and monitoring recovery depend on the supervisor process and a fresh three-second lease. A stale lease or STOP prevents new entries. The control intentionally does not suspend existing bots.
- Daily automated reporting is provided as a script but is not scheduled. Schedule it only on the isolated experiment environment after separate run approval.

## Unproven or blocked

- No strategy has been shown profitable by this experiment; there are no forward entries or P&L observations.
- The current shared Headway-Demo account fails isolation because existing bots/tasks/workers remain active. Starting the experiment there could conflict with their positions or management.
- The latest equity and broker-spec snapshot is time-bound. No fresh current spread, metals quote eligibility or required margin determination was made for this package.
- The 30/60/90 day screens are descriptive, not formal strategy-promotion evidence. The original V4 qualification standards remain in force.
- The reserved holdout has not elapsed as of this report. Do not expose actual outcome reports until 1 June 2027 UTC or later and the approved Headway broker-day boundary.

## Go/no-go

**NO-GO for activation now. GO for offline package review only.** Reopen activation review only after the holdout-release date, fresh account isolation and equity checks, exact artifact review, an approved run-specific plan, and separate approval for demo orders and outcome access. If the shared account cannot be safely isolated without interrupting existing bots, do not trade this experiment on that account.
