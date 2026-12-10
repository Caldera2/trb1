# TRB1 V4.2 Forward Demo — Final Operational Readiness

**Prepared:** 10 December 2026 (Africa/Lagos)

**Forward-demo branch:** `codex/trb1-v42-forward-demo`

**Candidate:** `trb1fd-final-20261211`
**Decision:** **NO-GO for order activation.** The calendar preflight passed, but the reviewed artifact remains hard-disarmed, terminal Algo Trading is off, and separate final activation authorization has not been given.

## Preserved scope and research boundaries

This is the prepared exploratory Headway-Demo build, not a strategy revision or profitability qualification. It retains all 21 detectors—ORB, Momentum, Retest, Continuation, FVG, Order Block, OTE, Liquidity Sweep/MSS, Silver Bullet, IFVG, Breaker, Power of Three, SMT, Judas Swing, Turtle Soup, MMBM, MMSM, BPR, Volume Imbalance, Rejection Block and Mitigation Block—independently Active in the experimental copy. The five instruments remain EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD. The original Shadow configuration and frozen strategy baseline `5852791` are unchanged.

Each detector is evaluated independently on eligible newly closed M5 candles; one qualifying strategy is sufficient. `InpMaxTrades=0` permits sequential fresh setups; consumed-signal deduplication, one position or pending order per symbol, and three total are retained. The existing V4.2 independent route for FVG, OTE, BPR and Silver Bullet remains an explicit experimental treatment. Other models retain their original completed-opening-range route. The Restricted mask is empty.

The approved holdout amendment retires 1 December 2026–31 May 2027 as untouched independent-validation evidence for affected comparisons while preserving the original records and results. The replacement 1 March–31 August 2028 period remains sealed and was not accessed. The proposed forward run has not started; no forward outcome was accessed. Trading performance remains unproven.

## Prepared schedule

| Item | Pinned candidate value |
|---|---|
| Run ID | `trb1fd-final-20261211` |
| Intended start | 11 December 2026, 00:00 UTC / 01:00 Africa/Lagos |
| Assessment | 90 eligible broker trading days |
| Absolute deadline | 9 June 2027, 00:00 UTC / 01:00 Africa/Lagos (180 calendar days after start) |
| Descriptive reviews | After counted days 30 and 60 |
| Calendar policy | `headway-rolling-calendar-v1`; journal-counted weekdays, only evidenced broker-wide closures excluded |

This plan is prepared but unapproved and order-disarmed. The daily calendar evidence is short-lived and must be refreshed at the run boundary and throughout operation. The complete future 2027 Headway holiday/DST calendar was not available; under the approved rolling policy, its absence alone does not block activation.

## Read-only Headway-Demo snapshot

The final read-only preflight at 10 December 2026 08:44 UTC verified the exact account-bound plan identity, USD hedging demo, and connected terminal. The account was flat with balance/equity/free margin of **$1,108.11**; open and pending-order counts were both zero. Broker open and pending margin were zero. Inventory risk and margin reads verified. The account permits trading, but the MT5 terminal's global **Algo Trading** control remains off. No order, MT5 history API query/export, bot suspension, configuration edit, EA attachment or supervisor start occurred during this preflight. The terminal initially displayed its History view; those account rows were not captured or analyzed. No TRB1 forward outcome was accessed.

Local isolation checks found one installed MT5 process, one saved chart with no attached EA, four inventoried scheduled tasks disabled, and zero recognized execution-worker processes. The operator has confirmed laptop-only account access with no VPS or remote automation. The previously verified 938-file bot backup remains preserved; it was not refreshed in this read-only check. No existing bot, chart, task or saved configuration was changed.

### Clock, session and notice evidence

At 08:36 UTC Windows Time reported leap indicator 0, stratum 5, source `time.windows.com`, and its last successful sync at 09:30:27 Africa/Lagos. Fresh broker quote time was approximately 10:38 server time (UTC+2), within the 90-second system-clock tolerance. The five Quote and Trade session specifications had been read from the MT5 Specification dialogs at 9 December 22:02 UTC; their hashes and timestamps remain within the approved seven-day freshness period. On Thursday, at the live 10:42 server-time observation, all five instruments were within their quoted trading windows:

| Symbols | Broker session (Mon–Thu) | Current observation |
|---|---|---|
| EURUSD, GBPUSD | 00:00–24:00 | Open |
| USDJPY | 01:00–24:00 | Open |
| XAUUSD, XAGUSD | 01:05–23:58 | Open |

The official [Headway company-news index](https://hw.online/company-news/company/) was retrieved at 08:36 UTC, SHA-256 `00967df17e1408eaf254136fe34e38bfe227bc20581cdff8ce48814afa414f35`. The current rolling calendar decision at 08:38 UTC used fresh quotes, the synchronized clock, this notice hash, and all five session fingerprints. Its hash-chained journal validated with record SHA-256 `34a730e27cf48779e4cf926f115b9e5deba204dde0118e2e3d1be91b27120f9d`; it had no calendar blockers. This was a calendar-only decision for broker date 10 December. Since the run's start is 11 December, progress remains `not_started`. No runtime lease was written and this decision does not authorize an order.

See [rolling-calendar validation](CALENDAR_VALIDATION.md) for the session fingerprints, prior clock failure and recovery, decision-chain details and test limits.

### Current quote and minimum-volume diagnostics

All five symbols reported 0.01 minimum volume and 0.01 volume step; DAY pending expiration and limit orders are supported. The observed spreads below were within the unchanged configured ceilings. The maximum structural stop is the stop-distance budget at minimum lot after configured spread/commission reserves; each real setup still needs its own valid structural stop and current broker calculations.

| Symbol | Spread points | Ceiling | Per-trade cash cap | Stop-distance budget |
|---|---:|---:|---:|---:|
| EURUSD | 8 | 40 | $1.10811 | 47 ticks |
| GBPUSD | 8 | 40 | $1.10811 | 47 ticks |
| USDJPY | 10 | 40 | $1.10811 | 113 ticks |
| XAUUSD | 35 | 85 | $4.43244 | 335 ticks |
| XAGUSD | 12 | 45 | $4.43244 | 23 ticks |

No qualifying metal signal was present, so no signal-specific `OrderCalcProfit`, `OrderCalcMargin` or `OrderCheck` was run and no metal order was attempted. Gold and silver are eligible only when minimum volume, current spread, structural stop, remaining portfolio risk, margin, broker stops, and both broker-side SL/TP pass on a real qualifying setup. No trade is forced to increase frequency.

## Risk and execution limits at the current equity

| Protection | Limit | Current cash equivalent |
|---|---:|---:|
| Dynamic capital allocation | 10% of equity | $110.81 |
| Aggregate margin utilization | 10% of equity | $110.81; current use $0 |
| FX initial stop risk | 0.10% per trade | $1.10811 per FX trade |
| Metals initial stop risk | 0.40% per trade | $4.43244 per metals trade |
| Aggregate open stop risk | 0.50% | $5.54055 |
| Daily loss stop | 1.00% | $11.08110 |
| Persistent peak-equity drawdown stop | 5.00% | $55.40550 at current equity; the experiment high-water mark initializes from fresh equity at approved enrollment |
| Consecutive losses | 3 | Persistent halt; no automatic reset |

Broker-side SL and TP remain mandatory. There is no martingale, grid recovery or uncontrolled averaging. Pending orders use broker-supported DAY expiration. Aggregate margin, open stop risk, per-symbol exposure, daily loss, drawdown, spread, minimum lot and duplicate-setup protections remain enabled.

## Exact hard-disarmed candidate artifacts

The package was built under ignored local `.validation/final-calendar-guard-disarmed-r6-20261211/`, verified against its 42 manifest entries, and not copied into MT5. Manifest and detached checksum match. Every frozen source hash declared in the candidate manifest matches strategy baseline `5852791`.

| Artifact | SHA-256 |
|---|---|
| Manifest | `1600d3bc0fc3f42fa609f427c07af8d55b2d01ba0224052b2f55ee91bda65d04` |
| EA source | `d2fc9ffa2489b031a488267810e62f3d1165dd06aa4e4cac71c5c9e13f63461e` |
| EA binary | `d9bb8b05c5c8948e75b995dabaec450c7dd6911dfccd76d8dffd7b52fd09e73a` |
| EURUSD preset | `ad3b6bf877eb129c36ba0bdb46b69280de5255cd0a67780cfd705bd9a10e090f` |
| GBPUSD preset | `80b9615b42c5deefaf4bf138135fea003844083f6c7c24caed8de8553fa1e6dc` |
| USDJPY preset | `4234ec93247b605dbf78ea04828687652f0db3a0c9cb8001d70488b55e6d3123` |
| XAUUSD preset | `5a9a40e3a365a598c433a0bece894daa81ef611ad2909fbb43d32f92c311001f` |
| XAGUSD preset | `7400ece2046246a046b29e6c5e056d4aa1f508435755557de1f354f9210c9cbf` |
| Calendar implementation | `3b8cb25bb09c77ec319730939b2759513dbc485b7a48df67a51326cd694f570e` |
| Calendar policy document | `263165ced8c39bc530469b9f0d36c179e4c464909c2f680badf4ad0f4b201a91` |
| Calendar validation document | `734f0cca8177d40a3d168dffe2fcbdf58955b1bb82608c447983902302d5bdd2` |
| Supervisor | `88505c00548de18c76cff173711a4d444989019bd4fa9c9f5a50b3e513dfb76f` |
| Capital/risk config | `ab9e48d8cdf70b4350d0073d5ad587855afbcf7b4255c1f31893d08e79bcfe60` |
| Capital allocation policy | `ef14abc9147ea2d9ed51ce914414035c1660580dddc8bd9e2f05834297e2c637` |
| Installation runbook | `90cf013e8117c97f8abfa30818667de6cfc0d4629c7c73b000afe5b587e1795d` |

The account-bound manifest states `armed=false` and `execution_authorized=false`. The five presets have `InpMaxTrades=0`, independently Active detector mode, zero Shadow mask and zero Restricted mask. `InpForwardEnabled=false` and `InpV3AllowDemo=false`; these flags remain false. An execution-authorized build must be generated as a separate artifact from a separately approved private plan, producing a different manifest/binary. Review that exact manifest and binary before any installation or chart attachment. Do not edit or “arm” this package in place.

## Validation and operational boundaries

- MetaEditor compiled the EA and native fixture with **0 errors, 0 warnings**.
- The isolated native no-send fixture passed **7/7 checks**, **0 failures**, with **0 orders, 0 deals and 0 simulated trades** at 100% real-tick quality. Fixture binary SHA-256: `d2f94049502d4b0e8ecf8e8b11cd38d166b0c25159ca176737fa84029f5fc85a`.
- `python -m unittest discover -s tests`: **102 passed**. The 20 supervisor-specific tests include simulated restart with protected run-owned exposure, durable loss/drawdown halts, STOP latching and lease expiry. Python `compileall` and `git diff --check` passed.
- The non-authorizing lease fixture generated, renewed and expired temporary test leases. No live supervisor, account-bound lease or collector was started. Supervisor recovery has offline test evidence only; recovery through a running account-connected process has not been demonstrated.
- The dashboard rendered with synthetic data only. No actual demo trades or profitability outcomes were collected. The collector/reporting code and offline tests passed, but continuous monitoring is not running.
- Emergency STOP is durable and does not auto-reset. Use the [installation and recovery runbook](INSTALL_RUNBOOK.md) for the command bound to the exact run ID. STOP blocks new entries, withdraws the lease, requests cancellation only of run-owned pending orders when broker access permits, and leaves protected management of existing positions intact.

## Repository review and activation decision

The current forward-demo branch is separate from `main`; remote `main` remains `337f6c46938e04d84bd96ede1ce620917e950034`. The repository-architecture branch remains separately at `0ee6d9303a77c23cd9f97e2ed4b0d009529a6025` for draft-PR review. It is a migration candidate, not a replacement for this Phase 1 deployment artifact. The migration validation build had a different EA binary, and the refactor branch predates the latest forward-branch clock-hardening commits. Do not merge until the exact current branch is integrated and capital/calendar parity and native builds are revalidated.

**Final activation result: NO-GO.** The read-only account, isolation, clock, session, notice and calendar checks passed, but final activation approval is absent by design, the package has no execution authority, terminal Algo Trading is off, and no live supervisor/lease is active. Keep every detector in Shadow on the original build and leave this experimental build unattached. Strategy profitability remains unproven; no execution or live-trading approval follows from this report.
