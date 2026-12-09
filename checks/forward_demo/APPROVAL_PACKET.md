# TRB1 V4.2 Forward Demo: Approval Packet

**Decision state: no run authorized. No outcome access authorized. No order path is armed.** This packet presents a proposed immediate-start amendment; it does not itself change any date guard, expose results, suspend existing bots, or authorize an order.

## Proposed configuration

| Item | Proposal |
|---|---|
| Strategy source | Frozen baseline `5852791`; all 21 existing ORB, SMC and ICT detectors; independent detector qualification; one valid qualified strategy can be sufficient. |
| Instruments | EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD, with their frozen symbol-specific presets and risk checks. |
| Strategy mode | Leave the frozen V4.2 build with all 21 in Shadow. In the separate approved experiment only, set all 21 detectors independently Active to measure demo fills; keep the Restricted allowlist empty. This is a bounded demo experiment, not strategy qualification or promotion. |
| Initial risk | Maximum 0.10% of current equity per new position, based on broker-calculated loss to mandatory broker-side SL and including conservative entry deviation/cost checks. |
| Open risk | Maximum 0.50% of equity across all managed open positions, pending orders and proposed entries. |
| Daily loss | Stop new entries at 1.00% of the broker-day starting equity; persist the stop across restart. |
| Maximum equity drawdown | **Proposed 5.00% stop from the run's highest observed equity**; operator review required. It is not yet part of the executable approved-run guard and must be implemented, compiled and regression-tested before activation if accepted. |
| Metal eligibility | Only trade the minimum valid lot when current spread, stop geometry, deviation, tick value, commission, margin, broker stop rules and the same portfolio caps all pass. Otherwise reject and log. |
| Duration | Fix exactly 90 Headway trading dates before any observation. Day 30 and day 60 reviews are descriptive only; close at day 90. Stop earlier only for safety, integrity, or operator discretion. |
| Start and holdout | Proposed first eligible Headway day after separate amendment approval, new build review and final activation approval. This proposal retires the whole 1 December 2026–31 May 2027 holdout as independent evidence for affected results. The existing date gates remain unchanged until the amendment is approved. |
| Replacement validation | Preregister 1 March–31 August 2028 as a new sealed six-month untouched period before viewing experiment outcomes. |
| Execution account | Existing Headway-Demo only if fresh isolation succeeds. The current account is not isolated; its EAs and worker processes remain running. |

Risk limits are ceilings, not targets. Broker execution, gaps, commissions or slippage may exceed planned stop risk. No martingale, grid, uncontrolled averaging or automatic risk increase is permitted.

## Observed account conditions (read-only)

The persisted read-only preflight at `2026-12-09 06:59:59 Africa/Lagos` observed a connected USD Headway-Demo hedging account, equity and free margin of `$1,119.33`, and zero positions and pending orders. The proposed ceilings at that snapshot were `$1.11933` per trade, `$5.59665` aggregate initial stop risk, and `$11.19330` daily loss. These are stale immediately as equity changes and must be recalculated at enrollment. The account login and data path remain private and are not reproduced here.

Minimum volume and pre-cost stop headroom at that snapshot were 0.01 lot / 0.01 step for all five instruments. The rough maximum stop distance at minimum volume before spread, commission, swap, and allowed deviation were EURUSD 111 ticks, GBPUSD 111 ticks, USDJPY 180 ticks, XAUUSD 111 ticks, and XAGUSD 22 ticks. These do not establish current trade eligibility. No live metal orders or quote-level eligibility test were performed for this forward package.

The same preflight found three `ORB_EA` chart attachments (EURUSD, GBPUSD, USDJPY), four enabled/running scheduled tasks, and seven worker processes. They were not suspended or changed. A later read-only process-marker scan recognized five worker processes; the discrepancy and possibility of unrecognized/remote access remain unresolved. The account's flatness is not sufficient to prove isolation. **Current decision: reject activation on this shared environment.** The exact run-long isolation procedure is in [the isolation plan](ISOLATION_PROCEDURE_20261209.md); it requires separate explicit authorization.

## Holdout amendment decision requested

The proposed immediate-start amendment is dated 9 December 2026. It asks you to retire the full original December 2026–May 2027 holdout as untouched/independent evidence for affected per-strategy, per-symbol, pooled, control, architecture and feature comparisons. It also registers 1 March–31 August 2028 as a replacement untouched validation period. No gate or outcome reader has been changed, and no result has been opened. Read the complete [dated amendment](IMMEDIATE_START_AMENDMENT_DRAFT_20261209.md) and [account-isolation procedure](ISOLATION_PROCEDURE_20261209.md) before deciding.

If approved, the full reserved interval and any dependent comparisons lose untouched/independent status while the original protocols, source and published calculations remain preserved as written. Approval of the amendment must be explicit. It does not authorize account maintenance or orders. Following amendment approval, prepare and present a new date-bound build; only then can a separate final activation decision be considered.

## Explicit decisions required later

Before any enabled order path, the operator must review a completed, private run record that pins all of the following and explicitly approve them:

- Exact Headway-Demo server, login, terminal executable and data directory.
- Evidence that the account is exclusively isolated, flat at enrollment, and has no conflicting bot, EA, worker or scheduled task.
- Run ID, inclusive UTC start, exclusive UTC end, 90 broker trading dates, broker offsets, and stop conditions.
- Strategy baseline and exact source, builder, compiled EA and five preset hashes.
- Explicit acknowledgment that the experiment-only configuration enables demo orders from all 21 still-unproven detectors independently; no detector requires agreement from another.
- Exact risk ceilings (0.10% / 0.50% / 1.00%), protected-order requirement, and per-symbol minimum-volume checks.
- Separate affirmative decisions for demo order submission and access to the run's actual outcomes after the holdout release.
- The holdout disposition above, with any proposed amendment dated and signed before exposure.

## Current build identity and readiness blockers

The current build is **review-only and remains under the original 1 June 2027 date gate**. It is not an immediate-start execution candidate. The latest verified local hashes are:

| Artifact | SHA-256 |
|---|---|
| Review EA source | `7498b775373645d0e0236d4bd158cafd6cb5edfec34303d7fcab3974644094c4` |
| Compiled review EA | `6f2bbcdf9d77dc7dbf65a5233b7ea336f1933159d436576a55da65a45f13140b` |
| Forward adapter | `bffa4b65330fb8d9795461bef7ee398a13d3b55080945a4e9b609e2042175573` |
| EA builder | `615229bd357ab165de3e52c23d4f4892862d4c760725c814ede3ad75ce68198d` |

The supervisor recovery code has a separate source hash in [the readiness receipt](BUILD_VALIDATION.md). Because the amendment is not approved, no enabled immediate-start build, new date restriction or final account-bound preset has been generated. After approval, those changed artifacts must be compiled and reviewed by hash before the separate final activation approval.

The current guard waits for 53 completed D1 bars after 1 June 2027 for the three FX symbols and XAUUSD, and 72 for XAGUSD. This is about two to three months of post-cutoff daily data, so the present binary cannot support an immediate start. The proposed amendment permits only causal warm-up from completed bars strictly before each decision and marks those input dates as exposed. The frozen signal logic consumes closed-bar context; M5 continuity and any missing required timeframe bars must continue to reject the signal. No look-ahead or parameter change is proposed.

The 5% peak-equity drawdown stop is a **proposal pending review**, not yet implemented or verified in the binary. Approval of its threshold must precede implementation and activation; it may only stop new entries and request cancellation of experiment-owned pending orders, while existing positions retain broker-side SL/TP and normal protected management.

## Activation checklist

Every item below must be completed before enabling experimental demo orders. The first three approval gates are separate:

1. [ ] Explicitly approve or decline the dated holdout amendment, the loss of independent-validation status for the affected original interval, and the replacement sealed period.
2. [ ] After amendment approval, review the updated causal warm-up/date logic and the new exact build/preset hashes. Keep all date gates and outcome tools unchanged until that approval is recorded.
3. [ ] Separately authorize the exact run-long isolation maintenance plan for the existing account. Do not suspend any EA, task or worker before this authorization.
4. [ ] Verify the exact existing account is demo, flat, exclusive for the full run, and has no local, remote, VPS, manual or unknown trading actor. Back up original profile, EAs, task definitions and worker configuration first.
5. [ ] Refresh equity, free margin, spreads, contract and fee specs, minimum lot/step, stop/freeze distance and margin. Recalculate the 0.10% / 0.50% / 1.00% ceilings and reject any metal signal whose minimum valid size exceeds the same limits.
6. [ ] Review and accept or reject the proposed 5.00% peak-equity drawdown stop. If accepted, implement it, make its state restart-safe, prove it blocks new entries and cancels only experiment-owned pending orders, and compile/regression-test the final binary.
7. [ ] Confirm mandatory broker-side SL/TP, 15-second lease expiration, emergency STOP, daily-loss persistence, account-wide exposure, duplicate prevention, journal health and same-run open-position recovery on the exact run build.
8. [ ] Verify the 21 detector masks are independently Active only in the experiment copy, the Restricted allowlist is empty, the live-account guard rejects live login, and the original Shadow build is unchanged.
9. [ ] Provide a separate final activation approval bound to the final source, binary and five preset hashes, account identity, exact 90 dates, risks, outcome viewers and emergency procedure. Only then may the supervisor lease and experiment EAs be enabled.

The approval file is private because it contains the account login and terminal path. Keep it outside the repository and never place a password or authentication token in it. Approval of this packet alone does not start a run.
