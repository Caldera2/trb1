# TRB1 V4.2 Forward Demo — Final Preparation Review

> **Historical approval packet.** Its earlier account snapshot, old review hashes, and claim that local bots remained active predate the authorized isolation. For current isolation evidence, exact disarmed candidate hashes and blockers, use [the final enrollment readiness report](FINAL_ENROLLMENT_READINESS_20261209.md) and [candidate receipt](ENROLLMENT_CANDIDATE.json). Activation still requires a verified Headway calendar and separate final order approval.

**Holdout amendment:** approved on 9 December 2026.

**Build status:** compiled, independent detectors Active in the experimental copy, but disarmed.

**Activation:** NO-GO until current account isolation, complete backup, exact 90-date run plan, and separate final approval are verified. No order was submitted and no live trading is enabled.

> **Superseded note:** Local bots/tasks/workers are now isolated after fresh user confirmation and a verified post-restart check. The calendar is still provisional. Use the final readiness report for current state.

## Frozen scope and experimental settings

| Setting | Prepared candidate |
|---|---|
| Strategy source | Frozen baseline `5852791`; all 21 ORB/SMC/ICT detectors independently Active only in this experimental copy. Frozen Shadow research remains unchanged. |
| Instrument scope | EURUSD, GBPUSD, USDJPY, XAUUSD, XAGUSD. |
| Qualification | One independently qualifying strategy can submit; no strategy agreement is required. No trade is forced to increase frequency. |
| Continuous scanning | `InpMaxTrades=0`; all 21 detectors evaluate each eligible newly closed M5 candle; one position or pending order per symbol; at most three open positions plus pending orders portfolio-wide. |
| Duplicate protection | Each consumed `model + direction + origin` setup remains durably marked. Reentry after close requires a new setup identity. |
| Routing treatment | The four-model V4.2 independent route is explicitly retained as an experimental treatment for FVG, OTE, BPR, and Silver Bullet. Other detectors retain the opening-range route and model-specific time/context requirements. |
| Risk ceilings | 0.10% initial risk per trade; 0.50% aggregate open risk; 1.00% broker-day loss; 5.00% drawdown from persisted run equity high-water; three consecutive run-wide losses. |
| Protection | Broker-side SL and TP are mandatory. No martingale, grid recovery, uncontrolled averaging, risk increase, or live-account execution. |
| Metals | Minimum lot only when actual stop risk, spread, margin, broker distance, costs, and portfolio limits all pass. No forced order. |
| Pending expiry | Forward package requires DAY-expiry support and sends `ORDER_TIME_DAY`. The internal setup expiry cancels earlier; unsupported broker flags reject before submission. |
| Holdout | Original 1 Dec 2026–31 May 2027 interval is retired as untouched evidence for affected comparisons. Replacement 1 Mar–31 Aug 2028 remains sealed. Outcome access for this exact experiment begins only after separate final activation approval. |

## Prepared build identity

The review build lives in the ignored local directory `.validation/forward-immediate-final-20261209/`. It is **not an account-bound deployment package**: login is `0`, `InpForwardEnabled=false`, no approval hash/run ID is embedded, and it cannot submit orders. Its five presets set all 21 detectors independently Active (`InpV32ShadowMask=0`, `InpForwardActiveDetectors=true`) in this experimental copy while the forward execution gate remains disarmed. The frozen Shadow build remains unchanged and the Restricted allowlist remains empty.

MetaEditor X64 Regular compiled with **0 errors, 0 warnings**. SHA-256 values:

| Artifact | SHA-256 |
|---|---|
| Staged EA source | `294c649284118690515278438c0396c59807f82d7622b570ecd848202669f049` |
| Compiled EA | `66db0759fbf880ab560bbb332541a915c0f0370af81b09d5261b9fb3ac68e837` |
| Forward adapter | `2df146fb4629d6d5dc0388de75d9567cce9f3fb3da9c19ee91ee077c96f0400f` |
| Generated exact settings | `2b0c6dc2773cab24fb15fe610de048d9f8b61868e76731efa48aa827417e1c69` |
| Builder | `ddda880edb314e80bf66812ecec95f76fc9aa2269574741d67eb3f9375f83677` |
| Independent route adapter | `d3cf17778fad858a0b9cd362a02600af9d1d341ba0517f72d203978379ef2813` |

| Preset | SHA-256 |
|---|---|
| EURUSD | `755f16736589e8247c71d6bc22d73c6026b265fee2c4df2572fa815a0f8b7d9f` |
| GBPUSD | `2e0ff3eefbbf103997be637bfac299f2de184bff4168ee5f9804e5e9d26f64e3` |
| USDJPY | `20f00273308a81beeeb3d32f0eb5cf0f72ebf43d3f272fd85e22ebf2a5f731d7` |
| XAUUSD | `8b6cfa772159ab0a921268fab46d50c47888d60bfb2c0b07a83941fe1cdd6374` |
| XAGUSD | `10487cca6325c122fa97666eaf5c5e00f214f861ccaaf09b25176eb4462e4d52` |

The exact compiler manifest, including frozen native-source pins, remains in the local ignored build directory. The committed [immediate-start package manifest](IMMEDIATE_START_PACKAGE.json) records the candidate hashes and validation evidence. The final activated build must be regenerated from a private exact run plan and reviewed again because it will bind the real login, data path, start/end, 90 broker dates, offsets, approval digest, and account magic numbers.

## Read-only account and risk snapshot

Read-only preflight at `2026-12-09 08:47 UTC` (`09:47 Africa/Lagos`) found a connected USD hedging **demo** account with equity/free margin **$1,108.11**, zero positions, and zero pending orders. These figures are a snapshot only and must be refreshed before any run.

| Ceiling at that snapshot | Cash amount |
|---|---:|
| 0.10% per trade | $1.10811 |
| 0.50% aggregate stop risk | $5.54055 |
| 1.00% daily loss | $11.08110 |
| 5.00% run drawdown from enrollment equity | $55.40550 |

The minimum lot and step were 0.01 for all five instruments. Before spread, commission, swap, allowed deviation, and other costs, the 0.10% budget equated to approximately 110 stop ticks for EURUSD, 110 for GBPUSD, 178 for USDJPY, 110 for XAUUSD, and 22 for XAGUSD. Tick value-loss per lot was $1.00, $1.00, $0.6203, $1.00, and $5.00 respectively. These are headroom illustrations, not proof that any current setup or metal order is eligible. Actual eligibility must use `OrderCalcProfit`, `OrderCalcMargin`, and `OrderCheck` at the fresh quote.

All five symbol specs reported expiration mode `15`, which includes DAY expiry and limit orders. The existing prior demo receipt records broker acceptance of a DAY-expiring pending order. The Python MT5 module omits named expiry flag constants, so the preflight uses the documented bit value `2`; the native EA separately checks `SYMBOL_EXPIRATION_DAY` before sending. Fresh flags are still required at enrollment.

## Isolation evidence and blocker

The fresh snapshot found **three existing chart EAs** on EURUSD, GBPUSD, and USDJPY, **four enabled scheduled tasks**, and **four active order-capable local worker processes** (two scanner and two execution-consumer processes). The scanner and consumer tasks were Running; the waiter and Demo Bot tasks were Ready. All four tasks remained enabled. Zero positions/orders at one observation does not establish stable flatness or isolation. An earlier poll had found an open position. No backup was made, bots/tasks/charts were not suspended or changed, and no operator-confirmed remote/VPS/manual access inventory is available.

The older count of seven process nodes reconciles to five core nodes (two scanner, two execution-consumer, one Demo Bot) plus two Natural Outcome Test Waiter launcher/helper nodes. A later five-node scan counted the five core processes. The latest read-only census counted four because the Demo Bot task was Ready. This reconciles the local counts but does not establish exclusive access. See the [approved conditional isolation procedure](ISOLATION_PROCEDURE_20261209.md).

## Date plan and causal warm-up

The amendment preserves prior records, retires the affected original holdout evidence, and seals 1 March–31 August 2028 as the replacement interval. A provisional weekday schedule starts 10 December 2026. It excludes 25 December, 1 January, and 26 March as expected full closures; on this provisional list, day 30 is 22 January, day 60 is 5 March, and day 90 is 19 April 2027. The exact Headway 2026–27 instrument-specific sessions and holidays have not been verified. Before activation, refresh all five symbol sessions, count only dates with at least one open instrument, verify UTC offsets, and regenerate the exact calendar if required or if approval misses the proposed start. Do not use the provisional plan to create an account-bound order build.

The compiled adapter permits warm-up from sufficient already-completed historical bars. It rejects insufficient history; the frozen evaluators use closed-bar context and continue to reject missing, discontinuous, stale, or misaligned required data. This introduces no future-bar access. Warm-up observations from the retired period are part of the exploratory information set.

## Validation results

- Native MetaEditor build: **0 errors, 0 warnings**; all 21 Active only in the disarmed experimental copy; five symbols, `InpMaxTrades=0`, risk limits and empty Restricted allowlist pinned.
- Full unittest discovery: **67 passed**; see the latest dated validation record for the focused test command and exact scope.
- Native Strategy Tester cadence fixture: **17/17 assertions passed**, 100% real ticks, two sequential protected fills on EURUSD in one session (ORB then a fresh FVG setup), same-setup duplicate rejected after close, three protected DAY pending orders across EURUSD/GBPUSD/USDJPY, third-slot capacity observed, fourth portfolio proposal rejected, cleanup confirmed. This is simulator-only execution-path evidence, not Headway demo fills or strategy profitability.
- Supervisor tests cover persistent equity high-water recovery, 5% drawdown latch, run-wide three-loss latch, missing-state fail-closed behavior, lease freshness/expiry, emergency STOP, restart with open protected run-owned exposure, and no new enrollment unless flat.
- All tests are offline or in a dedicated portable Strategy Tester. No live or Headway order was placed, no existing bot was suspended, and the operating terminal/account were not modified.

## Final activation checklist

Activation stays blocked until every item below is satisfied and separately approved:

1. [ ] Fresh attended inventory of all local terminals, 54 chart definitions, EAs, task actions/states, workers, services, and known remote/VPS/manual access.
2. [ ] Complete private, hashed backup of original profile, chart/EA settings, binaries, task definitions, worker configuration, and recovery state.
3. [ ] Stable flat Headway-Demo account at the exact login/server, with zero open positions and pending orders. Do not close/cancel existing exposure without separate approval.
4. [ ] Verified exclusive account use for the complete run; suspend all conflicting local tasks/workers and chart EAs only after conditions 1–3 pass; verify the isolation repeatedly throughout the run.
5. [ ] Fresh `OrderCalcProfit`, `OrderCalcMargin`, and `OrderCheck` risk, spread, margin, stop-distance, minimum-lot and DAY-expiration checks for every symbol; metals remain reject-only if the minimum lot exceeds the budget.
6. [ ] Pin the exact 90 Headway open dates, offsets, inclusive start, exclusive end, day-30/day-60 review dates, replacement-holdout checks, run ID, and private approval hash. Do not use an expired candidate calendar.
7. [ ] Regenerate the account-bound EA/presets; verify all hashes, demo-only guard, `InpForwardEnabled`, all 21 independent Active, `InpMaxTrades=0`, empty Restricted allowlist, 0.10%/0.50%/1%/5% limits, three-loss stop, 1-per-symbol and 3-total caps, and mandatory SL/TP.
8. [ ] Review the full run-long isolation evidence, report viewers, emergency STOP and recovery process; then give a separate final activation approval bound to the exact account, plan, build, presets, risk limits, and outcomes.

Until then, keep the compiled candidate detached and disarmed. Do not enable live trading.
