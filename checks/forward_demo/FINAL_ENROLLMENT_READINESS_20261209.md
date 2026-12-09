# TRB1 V4.2 Forward Demo — Final Enrollment Readiness

**Prepared:** 9 December 2026 (Africa/Lagos)
**Branch:** `codex/trb1-v42-forward-demo`
**Candidate run ID:** `trb1fd-20261209`
**Decision:** **Prepared, isolated and disarmed. Do not activate yet.**

This report supersedes the earlier same-day enrollment snapshots. The account-specific evidence and exact account binding remain in the local private maintenance/build folders; this tracked report omits the account login, terminal data path, and live account cash figures. The user confirmed the existing Headway-Demo account is used only on this laptop, with no VPS, remote terminal, or external trading service. Local isolation was then verified after a terminal restart.

## Verified build and frozen scope

- Frozen strategy baseline: `5852791155e9cce8bacf000d6c4400b8589b5fe5` (`5852791`). Engineering milestone: `036fc6ca9c54915ea3eb4f2812acb15688c53d0b`. Documentation baseline: `2bb93009d3c90c8ae82d2ceb7bdd66761cd8763f`.
- The private account-bound build compiled with MetaEditor **0 errors, 0 warnings**. Its experimental copy keeps all 21 detectors Active independently on EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD; uses continuous eligible closed-M5 evaluation with `InpMaxTrades=0`; permits one strategy to qualify alone; and retains V4.2 independent routing for FVG, OTE, BPR and Silver Bullet.
- Risk and capacity inputs are 0.10% maximum initial risk per trade, 0.50% aggregate open risk, 1% daily loss stop, persistent 5% peak-equity drawdown stop, three consecutive losses, one position/order per symbol, and three total positions/orders. Broker-side SL and TP remain mandatory. Metals remain subject to per-signal volume, spread, margin and protected-stop checks.
- The build is intentionally non-authorizing: `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, `InpV3AllowDemo=false`; it is not installed or attached. No `OrderSend` was called. The original Shadow build and frozen strategy source were not altered.

| Artifact | SHA-256 |
|---|---|
| `manifest.json` | `36a7746bbd430cea811a5a98a48123640ce977c1a64dbf6024f9545aad036c96` |
| `ORB_TRB1_Forward_Demo.mq5` | `fef98e2c0959dded1040c75a9f78d95375cff466649b01618ca56c1104f3aebf` |
| `ORB_TRB1_Forward_Demo.ex5` | `14bdac7c0b2f2acc8dffbf5a987ee31119711930e5d619f94343c879af314cb9` |
| `presets/EURUSD.set` | `a1f52593a48d0ec7b6337a99928ee8f545f04301af917e55e45ff9803782736a` |
| `presets/GBPUSD.set` | `3f5e7f080150c58dd0ec1a7501084550dac1d158c3f798b87491b167b62cb3a7` |
| `presets/USDJPY.set` | `55dd02473fb8c1818f0de00880c4daa2d6df57af07de78d35136e76f634cd72b` |
| `presets/XAUUSD.set` | `f8a32c786b587557b7fe6ce74dcdd35707a7d279c15b2a7dc06d88649c269afe` |
| `presets/XAGUSD.set` | `4371dab23da16dca2dcaf721f82e6ff99a1a59d5ac6d247e022f3e11882c801d` |

All five presets were checked for `InpMaxTrades=0`, disabled forward submission, demo-only guard disabled, independent detector mode, independent V4.2 routing, account/magic binding, and the requested risk and portfolio limits. Hashes identify this **disarmed candidate**, not an activation-authorized binary. A date-bound activation build will have different hashes.

## Account isolation and backup evidence

Immediately after the verified terminal restart, the connected account was confirmed as Headway-Demo and a demo account, with zero open positions and zero pending orders. MT5 global Algo Trading was **off**. The startup profile was the EA-free maintenance profile. No existing chart EAs were attached. All four inventoried scheduled tasks were disabled and all four identified order-capable local worker processes were suspended. The isolation check was repeated after restart. The original bots, chart definitions, task definitions, worker settings and recovery records were preserved; none were deleted, and no position/order was changed.

The earlier seven-node count is reconciled in the [isolation procedure](ISOLATION_PROCEDURE_20261209.md): five core nodes (two scanner, two execution-consumer and one Demo Bot) plus two Natural Outcome Test Waiter helper nodes. The later census found four actively running order-capable processes because the Demo Bot and waiter were not running then. The four running order-capable processes are now suspended, and the four scheduled tasks are disabled to prevent those workers from restarting.

The pre-existing 938-file backup passed all 938 indexed hash checks. The refreshed 940-file snapshot passed 940/940; the current maintenance backup passed 74/74. Five transient active lockfiles were deliberately omitted. The older baseline manifest shows 74 expected differences against the refreshed versions; the separate original archive remains intact and verified. Private evidence is retained under `%LOCALAPPDATA%\TRB1\demo-maintenance\TR39bcd5` and related maintenance archives. Do not publish those private account files.

The user’s confirmation establishes that no remote/VPS actor is expected. The machine-side checks establish the local terminal/task/worker state; they cannot independently enumerate services outside this laptop or prove a third party has no credentials. Keep the local isolation and account binding under review throughout any future run.

## Refreshed risk and instrument preflight

Read-only checks used `OrderCalcProfit`, `OrderCalcMargin` and `OrderCheck`; the DAY pending-order check also used `OrderCheck`. The final equity and free-margin amounts, plus their exact dollar ceilings, are retained in the private local snapshot and supplied directly to the operator rather than published in this branch. The governing ceilings are 0.10% per trade, 0.50% aggregate open risk, 1% daily loss and 5% peak-equity drawdown. They must be recalculated from then-current equity before any future start.

| Instrument | Min lot / step | Contract | Sample spread | Sample 1-ATR risk at min lot (% of equity) | Preflight result |
|---|---:|---:|---:|---:|---|
| EURUSD | 0.01 / 0.01 | 100,000 | 7 points | 0.024% | Illustrative checks passed; each real setup still needs its own stop/risk check. |
| GBPUSD | 0.01 / 0.01 | 100,000 | 8 points | 0.033% | Illustrative checks passed; each real setup still needs its own stop/risk check. |
| USDJPY | 0.01 / 0.01 | 100,000 | 10 points | 0.015% | Illustrative checks passed; each real setup still needs its own stop/risk check. |
| XAUUSD | 0.01 / 0.01 | 100 | 36 points | 0.260% | **Blocked:** sampled 1-ATR risk exceeds the 0.10% per-trade ceiling; one illustrative sell-side protection also failed `OrderCheck` with invalid stops. No trade. |
| XAGUSD | 0.01 / 0.01 | 5,000 | 12 points | 0.311% | **Blocked:** sampled 1-ATR risk exceeds the 0.10% per-trade ceiling. No trade. |

For all symbols, the broker-reported stop level was zero at the snapshot. The calculated minimum-stop geometry is only a numerical floor; it is **not** an acceptable structural strategy stop and does not make a signal eligible. A real setup must pass all broker, spread, margin, stop and 0.10% risk protections at its actual entry price. No forced metal order is allowed.

Headway's symbol expiration flags included DAY. Fresh pending DAY `OrderCheck` results were `Done` on EURUSD, GBPUSD and USDJPY. No pending request was prepared for the metals because the fixture risk/margin eligibility gate rejected them. These are dry checks only; no order was submitted.

## Calendar and experiment dates

The MT5 Symbol Specification UI was inspected on 9 December 2026. It shows these weekly **Quote and Trade** windows in broker server time:

| Symbols | Monday–Thursday | Friday | Weekend |
|---|---|---|---|
| EURUSD, GBPUSD | 00:00–24:00 | 00:00–23:59 | Closed |
| USDJPY | 01:00–24:00 | 01:00–23:59 | Closed |
| XAUUSD, XAGUSD | 01:05–23:58 | 01:05–23:58 | Closed |

These are the current weekly specification rows, not a dated holiday calendar. The package carries a provisional 90-day candidate from **10 December 2026 to 19 April 2027**, with descriptive reviews planned for **22 January 2027** (day 30) and **5 March 2027** (day 60). Do not treat those dates as finalized: the exact account/server UTC offset (including daylight-saving changes) and Headway's account-specific 2026–27 holiday/early-close schedule remain unverified. The candidate manifest correctly keeps `calendar_verified=false`.

Headway's public MT5 guide directs clients to each symbol's Market Watch **Specification** for exact quote/trade sessions in broker server time; its public holiday guidance is general rather than the account-specific dated schedule ([MT5 trading-hours guide](https://hw.online/faq/metatrader-5-trading-hours-guide-market-sessions-server-time/), [holiday guidance](https://hw.online/faq/forex-market-holiday-schedule-christmas/)). Obtain the dated 2026–27 closures and server UTC/DST offset through the existing terminal/client support, then regenerate the 90 qualifying trading dates, review dates, UTC bounds, run ID, exact plan, build and hashes. No performance outcomes were inspected or used for tuning.

The holdout amendment approved by the user is preserved: retire the original 1 December 2026–31 May 2027 interval as untouched independent-validation evidence for affected comparisons and use **1 March–31 August 2028** as the replacement sealed period. The replacement remains sealed; no outcomes were accessed.

## Monitoring, supervisor and validation

- `tools/trb1_forward_collect.py`, `tools/trb1_forward_report.py` and `tools/trb1_forward_daily.ps1` provide run-owned collection and daily HTML/JSON/CSV reporting. A synthetic dashboard was rendered and displays its synthetic-data notice. No live dashboard, collector schedule or trading supervisor was started.
- Offline regression covers lease expiry, emergency STOP, restart/durable risk recovery, daily loss, 5% high-water drawdown, consecutive losses, portfolio limits and duplicate prevention. These are fixtures, not a live supervisor restart with experiment exposure.
- Validation on this checkout: MetaEditor compile **0 errors, 0 warnings**; `python -m unittest discover -s tests`: **73 passed**; Python compilation, frozen-source regression and candidate hash checks passed. The previous native tester fixture's 17/17 assertions test controlled execution behavior only, not Headway profitability.
- No demo market or pending order was sent. Actual profitability, win rate, expectancy, metals fills and live recovery behavior for this exact experiment remain **unproven**.

## Activation checklist — all must pass

1. Keep this build disarmed and unattached until the operator's separate final demo-order approval. Never permit live-account execution.
2. Obtain the exact Headway server holiday calendar, server UTC/DST offset, and Quote/Trade sessions for all five symbols; rebuild the valid 90-day schedule and review dates from the intended start.
3. Generate a new exact account-bound approval plan and candidate using that schedule. Compile it, verify all source/binary/preset hashes and safeguards, and present the new hashes before activation.
4. While maintaining the already authorized isolation, recheck demo identity, flat positions/orders, global Algo state, task/worker/EA isolation, backup currency, equity, free margin, current costs, symbol contract details, per-signal stop geometry, margin and DAY expiration. Recalculate cash ceilings from then-current equity.
5. Confirm the dashboard/collector destination, supervisor lease, durable STOP/high-water state, emergency shutdown and recovery checklist. Maintain mandatory broker SL/TP and all approved caps.
6. Obtain the separate final order-submission approval bound to the exact new run ID, plan, account, dates and hashes. Until then, do not attach, arm, or submit.
7. At experiment end, latch STOP, reconcile every run-owned position/order and execution record, then restore the original profile, EAs, tasks and workers from verified backups and confirm their original state.

## Project state

No strategy optimization was performed. Strategy baseline `5852791`, engineering milestone `036fc6c`, original Shadow build, registered protocols and `main` remain preserved. `main` and `origin/main` were both at `337f6c46938e04d84bd96ede1ce620917e950034` before the final documentation update; the closeout rechecks the main ref before push. The forward experiment is **not activated** and TRB1 profitability is unproven.
