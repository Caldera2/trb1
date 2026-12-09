# Forward Experiment Readiness Status

**As of 9 December 2026 (Africa/Lagos).** This is a prepared but inactive demo experiment. There is no forward profitability result. The immediate-start holdout amendment is a draft and the original date/outcome gates remain unchanged.

## Verified

- Frozen strategy source files match commit `5852791` and engineering milestone `036fc6c`. The package is on a separate branch from `main`.
- Local `main` now matches `origin/main` at `337f6c4`. The former local-only `6220d19` private workspace receipt is preserved on local branch `archive/local-main-private-receipt-6220d19`; it was not pushed. This research branch remains separate.
- The builder stages only under `.validation`, verifies frozen-source equality, emits five symbol presets and a run manifest, and compiled the review-only EA with `0 errors, 0 warnings`.
- All 21 detector identities, the five instruments, the frozen execution engine, independent candidate evaluation, existing portfolio protections and the empty Restricted allowlist remain intact. The frozen build remains all-Shadow; only the separate demo experiment copy maps all 21 detectors to Active after explicit run approval.
- The review build is disarmed (`InpForwardEnabled=false`, embedded login `0`, all Shadow). Broker order submission was not attempted. A separate exact-plan build uses all 21 independently Active only after the explicit approval path.
- Supervisor recovery now uses an operating-system lock plus a durable, exact-plan `run_state.json`. Same-run restart is allowed only when the approval hash, account and run still match and every remaining position/order is protected and run-owned; a new enrollment still requires flatness. Transient supervisor exit withdraws the lease without changing open positions; emergency STOP remains latched.
- The current date-gated warm-up requires 53 post-cutoff D1 bars for EURUSD, GBPUSD, USDJPY and XAUUSD, and 72 for XAGUSD. The EMA filter is disabled in the candidate presets. The proposed immediate amendment would permit only closed bars strictly before each decision and classify the affected history as exposed; no such gate change is made yet.
- A proposed 5.00% peak-equity drawdown stop is documented for operator review. It is not implemented or included in the current compiled guard.
- Dashboard aggregation/reporting is offline-capable; the committed preview is explicitly synthetic. Actual report/collection code has a post-holdout gate and separates Shadow from broker-demo outcomes.
- Account preflight was read-only. It observed a flat Headway-Demo account but also active attached EAs and external trading automation. No existing automation was stopped or edited.

## Conditional

- Exact-account execution depends on a new private run plan, a fresh flat-account check, sufficient margin, broker protection distances, current quotes/costs, and exclusive account/profile isolation.
- Forex eligibility must be checked per signal using current prices, costs and stop geometry. Metal eligibility is more restrictive at 0.01 lot; current quote/spread/commission/margin must pass live calculations. Historical metal testing does not establish forward order eligibility.
- Restart and monitoring recovery depend on the supervisor process and a fresh three-second lease. A stale lease or STOP prevents new entries. Same-run restart with open positions now requires durable approval-state and run-owned protection checks.
- Daily automated reporting is provided as a script but is not scheduled. Schedule it only on the isolated experiment environment after separate run approval.

## Unproven or blocked

- No strategy has been shown profitable by this experiment; there are no forward entries or P&L observations.
- The current shared Headway-Demo account fails isolation because existing bots/tasks/workers remain active. The last saved preflight counted seven workers; a later read-only marker scan recognized five. That discrepancy and any remote or unrecognized actor remain unresolved. Starting the experiment there could conflict with their positions or management.
- The latest equity and broker-spec snapshot is time-bound. No fresh current spread, metals quote eligibility or required margin determination was made for this package.
- The 30/60/90 day screens are descriptive, not formal strategy-promotion evidence. The original V4 qualification standards remain in force.
- The reserved holdout has not elapsed as of this report. Do not expose actual outcomes or change date restrictions until the dated amendment is explicitly approved. A new exact immediate-start build and final activation approval would still be required.

## Go/no-go

**NO-GO for activation now. GO for offline package review only.** First obtain explicit approval of the holdout amendment; then update and review the date-bound build, obtain separate authorization for run-long account isolation, refresh account/spec/risk checks, and request final activation approval. If the shared account cannot be exclusively isolated for the complete run, do not trade this experiment on that account.
