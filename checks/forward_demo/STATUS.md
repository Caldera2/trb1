# Forward Demo Experiment Status

**Updated:** 10 December 2026, 09:47 (Africa/Lagos)
**Branch:** `codex/trb1-v42-forward-demo`
**Status:** candidate prepared and disarmed; calendar preflight passed, final activation **NO-GO**.

## Verified this turn

- Fresh read-only Headway-Demo preflight at 08:44 UTC: connected USD hedging demo, $1,108.11 equity/free margin, no open positions or pending orders, one chart with no detected EA, zero running workers, four inventoried scheduled tasks disabled. Account trade permission is true; terminal Algo Trading remains off.
- Dynamic 10% trading-capital budget and separate 10% aggregate margin ceiling; instrument risk ceilings 0.10% FX and 0.40% metals; aggregate stop risk 0.50%; daily loss 1%; persistent peak-equity stop 5%; three-loss stop.
- All 21 detectors and five symbols in the isolated, account-bound build; independent qualification, continuous eligible M5 scanning, `InpMaxTrades=0`, empty Restricted allowlist, and the explicit V4.2 four-model routing treatment.
- Windows time resynchronized at 09:30 Africa/Lagos, stratum 5. At 08:38 UTC the rolling calendar used a fresh UTC+2 broker tick, Headway company-news index and five-symbol session fingerprints. The SHA-256 journal validated with no calendar blockers. The run remains `not_started` until 11 Dec 00:00 UTC; no runtime lease or order was issued.
- Current spreads were 7/8/10/36/12 points for EURUSD/GBPUSD/USDJPY/XAUUSD/XAGUSD, all within their configured ceilings. Metals still need a qualifying structural setup and signal-specific risk/margin checks; none was forced.
- The isolated account-bound candidate compiled with zero errors and warnings; the native no-send fixture passed seven checks with zero failures, orders, deals or simulator trades. Python compileall and all 102 offline regression tests pass.
- Exact candidate hashes, cash risk calculations, account snapshot, calendar evidence, isolation state and recovery instructions are in [the final operational readiness report](FINAL_OPERATIONAL_READINESS_20261210.md).

## Remaining activation blockers

- No separate final order-activation approval; the account-bound package remains hard-disarmed, uninstalled and unattached.
- The terminal Algo Trading control is off. It was left unchanged; an execution-authorized build and explicit approval are still required before changing deployment state.
- The live supervisor, runtime lease, and actual collector were not started. Supervisor restart, lease expiry, emergency STOP, persistent loss/drawdown and recovery behavior passed offline regression tests only. Dashboard output was verified with synthetic data only.
- Metal eligibility remains setup-specific. Current spreads are within limits, but no current structural stop or OrderCalcProfit/OrderCalcMargin/OrderCheck eligibility was tested for a qualifying signal. No metals order was attempted.
- The complete future Headway holiday/DST calendar remains unavailable; under the approved rolling policy this is not independently a blocker. Fresh daily evidence remains required.
- A fresh isolation and flat-account check is mandatory at the actual activation boundary. Prior backup/isolation evidence is preserved; this turn did not suspend or modify bots or terminal state.
- Strategy profitability is unproven; no order or experiment outcome was accessed.

The original Shadow build, strategy baseline `5852791`, engineering milestone `036fc6c`, documentation milestone `2bb9300`, prior research, replacement sealed holdout, and `main` are preserved.
