# Forward Demo Experiment Status

**Updated 9 December 2026 (Africa/Lagos).** The approved 0.40% XAUUSD/XAGUSD risk amendment is compiled in a separate exact-account-bound, hard-disarmed candidate. The refreshed read-only preflight confirms the existing Headway-Demo is connected, USD-denominated and flat; local isolation remains held. The package is **not activated** and has submitted no orders. The exact build and presets are recorded in [RISK_AMENDMENT_CANDIDATE.json](RISK_AMENDMENT_CANDIDATE.json). The current calendar and risk assessment is [RISK_AMENDMENT_AND_CALENDAR_PROCEDURE_20261209.md](RISK_AMENDMENT_AND_CALENDAR_PROCEDURE_20261209.md); the earlier readiness report remains historical and is not the authority for the amended metal limits.

## Verified

- Frozen strategy baseline `5852791`, engineering milestone `036fc6c`, documentation baseline `2bb9300`, original Shadow build and `main` are unchanged.
- The separate experimental build retains all 21 detectors independently Active across EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD. It keeps continuous eligible M5 evaluation, `InpMaxTrades=0`, independent qualification and the approved V4.2 routing treatment for FVG, OTE, BPR and Silver Bullet.
- The exact-account-bound candidate is hard-disarmed: `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, `InpV3AllowDemo=false`. It is not installed or attached. No `OrderSend` was called.
- Fresh isolation evidence after a terminal restart: Headway-Demo is connected and flat; global Algo Trading is off; maintenance startup profile has zero attached EAs; all four scheduled tasks are disabled; all four inventoried order-capable workers are suspended. The user confirmed this account is used only on this laptop with no VPS, remote terminal or external trading service. Prior bots are preserved for later restoration.
- The original 938-file backup hash checks pass; the refreshed 940-file snapshot and 74-file maintenance snapshot also pass. Five transient active lockfiles were excluded. No existing orders or positions were changed.
- Current offline validation: native compile `0 errors, 0 warnings`; 76 Python regression tests passed. The dashboard preview is explicitly marked synthetic. The experiment EA and supervisor were not attached or armed.
- Amended risk limits are 0.10% per FX trade, 0.40% per gold or silver trade, 0.50% aggregate open risk, 1% daily loss, persistent 5% peak-equity stop and three consecutive losses. At refreshed equity of $1,108.11 the corresponding ceilings are $1.10811 FX, $4.43244 each metal, $5.54055 portfolio, $11.08110 daily, and $55.40550 peak drawdown. Broker SL/TP is mandatory; capacity remains three total and one per symbol.
- Read-only broker checks support DAY expiration. `OrderCheck` passed for pending DAY requests on EURUSD, GBPUSD and USDJPY; no order was submitted. At the fresh metal snapshot, synthetic minimum-distance checks returned `Done` with buffered risk of $1.45 for XAUUSD and $3.93 for XAGUSD against the $4.43244 cap. These do not include a strategy's structural stop and do not establish an eligible signal.
- The approved holdout amendment retires the original 1 December 2026–31 May 2027 interval as untouched evidence for affected comparisons and seals 1 March–31 August 2028 as the replacement holdout. No replacement-holdout outcomes were accessed.

## Not yet eligible for activation

- The 90-session candidate dates, 10 December 2026–19 April 2027, and day-30/day-60 reviews, 22 January and 5 March, remain provisional. Weekly sessions were read from MT5 Symbol Specification, but the exact 2026–27 holiday/early-close schedule and Headway's 2027 UTC/DST offset remain unverified. Obtain dated account-specific confirmation, pin 90 qualifying dates and offsets, then rebuild and rehash before final approval. The official company-news index currently shows a dated trading-hours notice for 20–27 November 2026, not the proposed full-run calendar ([Headway company news](https://hw.online/company-news/company/), [20–27 November notice](https://hw.online/company-news/trading-hours-revised-november-20-27/)).
- Metal eligibility is signal-specific under the amended 0.40% limits. The read-only minimum-distance diagnostic passes at the latest snapshot, but no qualifying signal's structural stop was available; actual metal execution remains conditional on a fresh per-signal cost, risk, spread, margin and broker check.
- The schedule and binary must be regenerated if the verified start date differs. Current candidate remains hard-disarmed and cannot be activated by changing an input preset.
- No experimental order has been authorized or submitted. There is no actual strategy performance result; profitability remains unproven.

## Current operator state

The maintenance profile is the terminal startup profile; the old EAs, tasks and workers remain isolated. Keep that state while the activation decision is pending. Do not restore the old automation until the experiment ends and all TRB1 exposure has been reconciled. Do not attach or arm the candidate. Final demo-order activation still requires a separate explicit approval after calendar verification and exact-build review. Live trading remains disabled.

See the [current risk amendment](RISK_AMENDMENT_AND_CALENDAR_PROCEDURE_20261209.md), [amended build receipt](RISK_AMENDMENT_CANDIDATE.json), [historical readiness report](FINAL_ENROLLMENT_READINESS_20261209.md), [holdout amendment](HOLDOUT_AMENDMENT.md), [protocol](PROTOCOL.md) and [installation runbook](INSTALL_RUNBOOK.md).
