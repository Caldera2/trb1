# TRB1 V4.2 — Dynamic Capital and Calendar Deployment Preparation

**Prepared:** 9 December 2026 (Africa/Lagos)
**Branch:** `codex/trb1-v42-forward-demo`
**Strategy baseline:** `5852791`
**Engineering milestone:** `036fc6c`
**Documentation milestone:** `2bb9300`
**Decision:** **NO-GO for order activation. Prepared candidate is hard-disarmed.**

## Scope and preservation

This is an exploratory forward-demo package only. The frozen 21-detector strategy implementation, original Shadow build, prior research records, replacement sealed holdout (1 March–31 August 2028), and `main` remain unchanged. The experimental copy retains all 21 independently Active detectors on EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD, continuous eligible M5 scanning, fresh-setup duplicate prevention, unlimited session trade count, one order/position per symbol, three total, and the separately named V4.2 independent routing treatment for FVG, OTE, BPR and Silver Bullet. All 21 names are: ORB, Momentum, Retest, Continuation, FVG, Order Block, OTE, Liquidity Sweep/MSS, Silver Bullet, IFVG, Breaker, Power of Three, SMT, Judas Swing, Turtle Soup, MMBM, MMSM, BPR, Volume Imbalance, Rejection Block and Mitigation Block. No signal agreement is required.

The generated account-bound candidate has `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, `InpV3AllowDemo=false`, and `armed=false`. It is not installed or attached. No broker request or experimental order was submitted.

## Dynamic capital and current read-only account snapshot

The 9 December read-only preflight observed a connected USD Headway-Demo hedging account, equity and free margin of **$1,108.11**, no open positions, no pending orders, and no unresolved local margin reservation. Broker open and pending margin were both zero. Existing inventory and margin reads were reported verified. The snapshot was read-only; the EA was not attached.

| Current ceiling | Calculation | Amount |
|---|---:|---:|
| Dynamic trading-capital budget | 10% × $1,108.11 | $110.81 |
| Aggregate margin utilization | 10% × $1,108.11 | $110.81 |
| FX initial stop risk, each trade | 0.10% × $1,108.11 | $1.11 |
| XAUUSD/XAGUSD initial stop risk, each trade | 0.40% × $1,108.11 | $4.43 |
| Aggregate open stop risk | 0.50% × $1,108.11 | $5.54 |
| Broker-day loss stop | 1.00% × $1,108.11 | $11.08 |
| Persistent run peak-equity stop | 5.00% × $1,108.11 | $55.41 |

The capital allocation is a dynamic software budget, not segregated broker funds or risk-per-trade permission. Open position margin and broker pending-order margin are counted once, plus only unresolved durable local reservations; `OrderCalcMargin` and `OrderCheck` projections are compared conservatively rather than summed. Each proposed trade must independently pass instrument stop-risk, aggregate stop-risk, margin cap and broker free-margin checks. Equity reductions block new exposure when limits are exceeded but do not automatically liquidate protected positions.

The live symbol metadata snapshot reported a 0.01 minimum volume step for each of the five symbols. Metals remain signal- and stop-geometry-specific: the snapshot cannot establish eligibility without a live qualifying setup, structural stop, current spread, contract/tick terms and fresh `OrderCalcProfit`, `OrderCalcMargin` and `OrderCheck` results. No metal trade was attempted or forced.

## Experiment schedule and broker calendar

The private disarmed candidate is bound to run ID `trb1fd-dyn-20261209`, a proposed **10 December 2026 00:00 UTC** start, a 90 eligible broker-weekday objective, and a **8 June 2027 00:00 UTC** absolute deadline (exactly 180 calendar days after the proposed start). Days 30 and 60 are counted-date descriptive reviews; dates are derived from the durable journal, not preselected by outcomes. This is a preparation candidate only. If final approval occurs after its proposed start, regenerate the plan, dates, account preflight, build and hashes before considering activation.

As checked on 9 December 2026, Headway's official company-news index showed current dated notices but did not establish a complete 2027 holiday/early-close schedule for the five instruments or a future account-specific server/DST calendar. The published 19 November notice is limited to 20–27 November 2026 and lists metals changes for those dates. Therefore the candidate does not guess future UTC offsets or closure dates. The rolling policy requires fresh synchronized UTC/server-clock agreement, live symbol session evidence, current official notice retrieval, and a journal-bound per-symbol entry lease. Missing, stale, changed or conflicting evidence blocks new entries. Weekdays are not excluded for no signal, rejection, downtime, loss, spread, margin or safety stops; only fully evidenced broker-wide closure across every strategy window qualifies for exclusion. The existing 90-day goal and 180-day deadline remain independent.

## Local isolation evidence and operational limits

The fresh read-only local preflight found one MT5 chart with no detected EA attachment, zero running workers, and four inventoried scheduled tasks all disabled; the connected account was flat. The operator previously confirmed this demo account is used only on the laptop and approved isolation of previous bots. The existing maintenance report records the preserved bot backups and prior isolation work. No bots, tasks, chart profiles, account state, terminal files, or network controls were changed during this preparation. The read-only snapshot cannot independently prove absence of unreported remote access; the operator's laptop-only declaration remains part of the approval record.

Supervisor, lease, durable risk state, emergency STOP, daily reporting and exact-account guards are present. The full offline suite covers restart/recovery and safety states. This turn did not attach the supervisor/EA or run an account-connected monitoring service. Daily report generation is documented in `checks/forward_demo/INSTALL_RUNBOOK.md`; actual profitability metrics remain unavailable until separately authorized demo enrollment.

## Build and validation evidence

The EA and the dedicated no-send capital fixture compiled with MetaEditor **0 errors, 0 warnings**. The fixture ran in the isolated portable Strategy Tester with 100% real-tick history, **7 checks, 0 failures, 0 orders, 0 deals and 0 simulated trades**. It exercises dynamic-capital arithmetic, `OrderCalcProfit`, `OrderCalcMargin`, `OrderCheck`, market and DAY-pending admission, risk/margin caps and rejection above the cap; its code does not submit orders.

`python -m compileall -q tools tests` succeeded. `python -m unittest discover -s tests` passed **98 tests**.

| Artifact | SHA-256 |
|---|---|
| Detached package manifest | `1c908be461e5b974da586f848fbd1fb9e9b01d77cf4ea3029cb740dcbff07066` |
| Staged EA source | `d2fc9ffa2489b031a488267810e62f3d1165dd06aa4e4cac71c5c9e13f63461e` |
| Compiled EA binary | `57e277d648200812a030ad68bdb8ce1b7fb5ddcafda865b0a2184dd8cd6691aa` |
| EURUSD preset | `b6b4dd337aeaaf9d7e9e8f0b92a55dcab9c88e14cdaf472f166c0207060a33a3` |
| GBPUSD preset | `b68e62bab031e062f52c183b1ee70ab97bc4ffc6ebcba0658b01b1b2829bcf3c` |
| USDJPY preset | `048befbad11f048008e5e59af65d0e4cbbc95574ee2354786820f293e605def3` |
| XAUUSD preset | `41fa7ee17393999627471e1ca0dde034dbcbc2cf2142b7cda8eb25584d0661e6` |
| XAGUSD preset | `302c34d6933747adf7e9a57bb9e4381445eba30ac666d31be7d32bcfac90caa4` |
| Native fixture binary | `6b0f85579437bd1a1c1999f3d2c2846e95e0090424383a9aa18c0db8041de5e5` |

The detached `manifest.sha256` matches `manifest.json`. Each preset was checked for all active detectors, independent routing, `InpMaxTrades=0`, expected symbol-specific risk, dedicated magic, empty Restricted list, disabled execution and disabled demo-order guard. The full staged build stays in ignored `.validation/`; nothing was copied into MT5's live data directory.

## Activation blockers and checklist

Activation remains **NO-GO** because separate final activation approval has not been given; the candidate's order flags are deliberately false. Also required at a future approval boundary are a fresh flatness/isolation and backup review, fresh symbol/quote/specification and cash-risk calculation, a current daily Headway calendar decision for all strategy windows, and regeneration of any expired date-bound plan/build. Gold and silver may execute only if minimum supported volume with the unchanged structural stop, costs and broker requirements is inside both the 0.40% per-trade limit and remaining 0.50% aggregate risk/margin capacity.

After separate exact-build approval only: verify the signed plan and account identity; refresh preflight and broker calendar leases; start the supervisor in attended mode; check persistent STOP/high-water/day-loss/lease state; attach only the approved demo copy and five presets; verify broker-side SL/TP and dashboard journals; then confirm reconciled risk before allowing further entries. Emergency STOP durably blocks new entries, requests cancellation of experiment-owned pending orders when broker access permits, and preserves protected management of owned positions. On completion or abort, stop new submissions, reconcile and clear only fixture/run-owned exposure, verify zero run-owned orders/positions and remove temporary run state, then restore the preserved previous environment. Live accounts remain rejected.

## Research status

This preparation introduces no strategy optimization and supplies no profitability evidence. The candidate is a platform for a fixed descriptive forward screen, not a qualified strategy or promotion decision. The replacement holdout remains sealed. No experiment outcomes were accessed.
