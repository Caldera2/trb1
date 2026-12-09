# Forward Demo Experiment Status

**Updated:** 9 December 2026 (Africa/Lagos)
**Branch:** `codex/trb1-v42-forward-demo`
**Status:** candidate prepared and disarmed; final activation is **NO-GO**.

## Verified this turn

- Fresh read-only Headway-Demo preflight: connected USD hedging demo, $1,108.11 equity/free margin, no open positions or pending orders, one chart with no detected EA, zero running workers, four inventoried scheduled tasks disabled.
- Dynamic 10% trading-capital budget and separate 10% aggregate margin ceiling; instrument risk ceilings 0.10% FX and 0.40% metals; aggregate stop risk 0.50%; daily loss 1%; persistent peak-equity stop 5%; three-loss stop.
- All 21 detectors and five symbols in the isolated, account-bound build; independent qualification, continuous eligible M5 scanning, `InpMaxTrades=0`, empty Restricted allowlist, and the explicit V4.2 four-model routing treatment.
- EA and native no-send capital fixture compile with zero errors and warnings. Native fixture: seven checks, zero failures, orders, deals or simulated trades. Python compileall and all 98 offline regression tests pass.
- Exact candidate hashes, cash risk calculations, calendar limitations, local isolation evidence and recovery instructions are in [the final deployment preparation report](FINAL_DEPLOYMENT_PREPARATION_20261209.md).

## Remaining activation blockers

- No separate final order-activation approval; the account-bound package remains hard-disarmed, uninstalled and unattached.
- Official Headway 2027 holiday/early-close and account-specific future server/DST schedule could not be established. The fail-closed daily rolling calendar procedure must be freshly satisfied before entries.
- Metal eligibility requires a live qualifying setup with structural stop and current broker calculations. No metals order was attempted.
- A fresh isolation and flat-account check is mandatory at the actual activation boundary. Prior backup/isolation evidence is preserved; this turn did not suspend or modify bots or terminal state.
- Strategy profitability is unproven; no order or experiment outcome was accessed.

The original Shadow build, strategy baseline `5852791`, engineering milestone `036fc6c`, documentation milestone `2bb9300`, prior research, replacement sealed holdout, and `main` are preserved.
