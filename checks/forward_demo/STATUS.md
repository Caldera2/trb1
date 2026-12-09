# Forward Demo Experiment Status

**As of 9 December 2026 (Africa/Lagos).** TRB1 is prepared in an exact-account-bound, compiled, hard-disarmed candidate. Local Headway-Demo isolation is now verified and held for the experiment. The package is **not activated** and has submitted no orders. See the [final enrollment readiness report](FINAL_ENROLLMENT_READINESS_20261209.md) for evidence, hashes, blockers and the activation checklist.

## Verified

- Frozen strategy baseline `5852791`, engineering milestone `036fc6c`, documentation baseline `2bb9300`, original Shadow build and `main` are unchanged.
- The separate experimental build retains all 21 detectors independently Active across EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD. It keeps continuous eligible M5 evaluation, `InpMaxTrades=0`, independent qualification and the approved V4.2 routing treatment for FVG, OTE, BPR and Silver Bullet.
- The exact-account-bound candidate is hard-disarmed: `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, `InpV3AllowDemo=false`. It is not installed or attached. No `OrderSend` was called.
- Fresh isolation evidence after a terminal restart: Headway-Demo is connected and flat; global Algo Trading is off; maintenance startup profile has zero attached EAs; all four scheduled tasks are disabled; all four inventoried order-capable workers are suspended. The user confirmed this account is used only on this laptop with no VPS, remote terminal or external trading service. Prior bots are preserved for later restoration.
- The original 938-file backup hash checks pass; the refreshed 940-file snapshot and 74-file maintenance snapshot also pass. Five transient active lockfiles were excluded. No existing orders or positions were changed.
- Current offline validation: native compile `0 errors, 0 warnings`; 73 Python tests passed; frozen-source regression and synthetic dashboard rendering passed. The dashboard preview is explicitly marked synthetic. Supervisor/risk behavior passed offline fixtures; no live supervisor or reporting task is running.
- Preflight risk limits are 0.10% per trade, 0.50% aggregate open risk, 1% daily loss, persistent 5% peak-equity stop and three consecutive losses. Broker SL/TP is mandatory; limits are three total and one per symbol. The exact current dollar ceilings are kept in the private machine evidence.
- Read-only broker checks support DAY expiration. `OrderCheck` passed for pending DAY requests on EURUSD, GBPUSD and USDJPY; no request was submitted. No metal request passed the fixture eligibility gate.
- The approved holdout amendment retires the original 1 December 2026–31 May 2027 interval as untouched evidence for affected comparisons and seals 1 March–31 August 2028 as the replacement holdout. No replacement-holdout outcomes were accessed.

## Not yet eligible for activation

- The 90-session candidate dates, 10 December 2026–19 April 2027, and day-30/day-60 reviews, 22 January and 5 March, remain provisional. Weekly Quote/Trade sessions for all five symbols were read from MT5 Symbol Specification in broker server time; the exact 2026–27 holiday schedule and server UTC/DST offset remain unverified, so the calendar and build must be rebound before final approval. See the session table in the [final readiness report](FINAL_ENROLLMENT_READINESS_20261209.md). Headway's public holiday guidance is general, not a substitute for the account-specific dated calendar ([MT5 session guide](https://hw.online/faq/metatrader-5-trading-hours-guide-market-sessions-server-time/), [Headway holiday guidance](https://hw.online/faq/forex-market-holiday-schedule-christmas/)).
- Metal eligibility is signal-specific. At the refreshed sample, minimum-volume 1-ATR risk exceeded the 0.10% per-trade ceiling for both XAUUSD and XAGUSD. Minimum-stop-geometry checks do not establish a valid strategy stop; no metal trade was eligible. FX illustrative one-ATR calculations fit below the cap, but each actual structural stop, spread, margin and protection must pass a fresh per-signal check. See the exact instrument diagnostics in the [final readiness report](FINAL_ENROLLMENT_READINESS_20261209.md).
- The schedule and binary must be regenerated if the verified start date differs. Current candidate remains hard-disarmed and cannot be activated by changing an input preset.
- No experimental order has been authorized or submitted. There is no actual strategy performance result; profitability remains unproven.

## Current operator state

The maintenance profile is the terminal startup profile; the old EAs, tasks and workers remain isolated. Keep that state while the activation decision is pending. Do not restore the old automation until the experiment ends and all TRB1 exposure has been reconciled. Do not attach or arm the candidate. Final demo-order activation still requires a separate explicit approval after calendar verification and exact-build review. Live trading remains disabled.

See [the final readiness report](FINAL_ENROLLMENT_READINESS_20261209.md), [the sanitized build receipt](ENROLLMENT_CANDIDATE.json), [the holdout amendment](HOLDOUT_AMENDMENT.md), [the protocol](PROTOCOL.md) and [the installation runbook](INSTALL_RUNBOOK.md).
