# Forward Demo Experiment Status

**As of 9 December 2026 (Africa/Lagos).** The forward-demo package is prepared as an exact-account-bound candidate, compiled, and disarmed. No actual forward result exists. Activation is **NO-GO** while account isolation and Headway's exact run calendar remain unverified.

## Verified

- Frozen strategy baseline `5852791`, engineering milestone `036fc6c`, documentation baseline `2bb9300`, original Shadow build and main branch are unchanged.
- The experimental copy retains all 21 detectors, all five instruments, independent qualification, continuous M5 opportunity scanning, `InpMaxTrades=0`, fresh setup identity and the approved V4.2 routing treatment for FVG, OTE, BPR and Silver Bullet.
- The private candidate is account-bound to the existing Headway-Demo demo identity but hard-disarmed: `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false` and `InpV3AllowDemo=false`. It was compiled with 0 errors and 0 warnings and was not installed or attached.
- All five presets were hash-checked. Each sets the 0.10% per-trade, 0.50% aggregate, 1% daily and 3-consecutive-loss limits; peak-equity drawdown is guarded persistently at 5%. One position/pending per symbol and three total are preserved. Broker SL/TP and DAY pending expiration remain required.
- Full unit suite: 70 passed. Python compilation, build hash verification, account-binding checks and frozen-source regression passed. A previous native Strategy Tester fixture passed 17/17 assertions; it does not establish Headway profitability.
- Read-only account check at 10:11:32 UTC: connected Headway-Demo demo, $1,108.11 equity/free margin, zero positions/orders, 54 charts and three attached M5 `ORB_EA` charts. No order was submitted.
- A private backup contains 938 files (110,829,162 bytes); all 938 indexed SHA-256 hashes verified. Five transient active lock files were omitted from the backup. No task or EA was suspended, and no position or pending order was changed.
- The approved holdout amendment retires the affected original interval as independent evidence and seals 1 March–31 August 2028 as the replacement holdout. No replacement-holdout outcomes were inspected.

## Blockers

- The user was unsure whether remote terminals, VPSs or mobile sessions connect to the account and asked to keep local bots running. Exclusive account access is therefore unconfirmed. Three chart EAs, four scheduled tasks, two scanner processes and two order-submission worker processes remain. The flat snapshot is momentary and can change.
- The 90-day candidate dates (10 December 2026–19 April 2027; reviews 22 January and 5 March) are provisional. Headway's exact 2026–27 holiday schedule and instrument sessions/UTC offsets have not been verified.
- XAGUSD is currently ineligible at the sampled stop geometry: estimated 0.01-lot loss $1.85 exceeds the $1.10811 risk cap; the sampled spread cost was $0.80. XAUUSD only passed diagnostic near-floor OrderChecks; actual structural setup stops must pass per-signal checks. No metal order was sent.
- No experimental order has been authorized or submitted, and no actual strategy profitability or expectancy has been measured.

## Decision

Keep the package disarmed and unattached. Do not suspend local bots without fresh authorization after remote access is understood. Require exclusive account use, a fresh flat-account and broker-spec preflight, a verified 90-day calendar, exact final hashes, and separate final demo-order authorization before activation. Live trading remains disabled.

See [the enrollment review](ENROLLMENT_REVIEW.md), [the sanitized build receipt](ENROLLMENT_CANDIDATE.json), [the holdout amendment](HOLDOUT_AMENDMENT.md), [the protocol](PROTOCOL.md), and [the installation runbook](INSTALL_RUNBOOK.md).
