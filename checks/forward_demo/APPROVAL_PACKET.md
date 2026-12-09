# TRB1 V4.2 Forward Demo: Approval Packet

**Decision state: no run authorized. No outcome access authorized. No order path is armed.** This packet presents the prepared configuration for a later, run-specific decision. It does not suspend existing bots or amend the original registrations.

## Proposed configuration

| Item | Proposal |
|---|---|
| Strategy source | Frozen baseline `5852791`; all 21 existing ORB, SMC and ICT detectors; independent detector qualification; one valid qualified strategy can be sufficient. |
| Instruments | EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD, with their frozen symbol-specific presets and risk checks. |
| Strategy mode | Leave the frozen V4.2 build with all 21 in Shadow. In the separate approved experiment only, set all 21 detectors independently Active to measure demo fills; keep the Restricted allowlist empty. This is a bounded demo experiment, not strategy qualification or promotion. |
| Initial risk | Maximum 0.10% of current equity per new position, based on broker-calculated loss to mandatory broker-side SL and including conservative entry deviation/cost checks. |
| Open risk | Maximum 0.50% of equity across all managed open positions, pending orders and proposed entries. |
| Daily loss | Stop new entries at 1.00% of the broker-day starting equity; persist the stop across restart. |
| Metal eligibility | Only trade the minimum valid lot when current spread, stop geometry, deviation, tick value, commission, margin, broker stop rules and the same portfolio caps all pass. Otherwise reject and log. |
| Duration | Fix 90 Headway trading dates before any observation. Report descriptive screens at days 30 and 60, then close at day 90; stop early only for safety, data integrity, or operator discretion. |
| Start and holdout | No enabled run or outcome access before 1 June 2027 UTC and the approved broker-day boundary. Preserve the December 2026–May 2027 holdout intact. |
| Execution account | Existing Headway-Demo only if fresh isolation succeeds. The current account is not isolated; its EAs and worker processes remain running. |

Risk limits are ceilings, not targets. Broker execution, gaps, commissions or slippage may exceed planned stop risk. No martingale, grid, uncontrolled averaging or automatic risk increase is permitted.

## Observed account conditions (read-only)

The latest preflight at `2026-12-09 05:59:59 UTC` observed a connected USD Headway-Demo hedging account, equity and free margin of `$1,119.33`, and zero positions and pending orders. The proposed ceilings at that snapshot were `$1.11933` per trade, `$5.59665` aggregate initial stop risk, and `$11.19330` daily loss. These are stale immediately as equity changes and must be recalculated at enrollment.

Minimum volume and pre-cost stop headroom at that snapshot were 0.01 lot / 0.01 step for all five instruments. The rough maximum stop distance at minimum volume before spread, commission, swap, and allowed deviation were EURUSD 111 ticks, GBPUSD 111 ticks, USDJPY 180 ticks, XAUUSD 111 ticks, and XAGUSD 22 ticks. These do not establish current trade eligibility. No live metal orders or quote-level eligibility test were performed for this forward package.

The same preflight found three active ORB chart EAs, four enabled/running scheduled trading tasks, and seven worker processes. They were not suspended or changed. The account's flatness is not sufficient to prove isolation. **Current decision: reject activation on this shared environment.** Future use requires a separately authorized maintenance/isolation procedure and a new preflight.

## Holdout decision requested

Recommended choice: preserve the complete original December 2026–May 2027 holdout, do not view or publish its outcomes, and set the earliest future observation start after 31 May 2027 in both UTC and Headway's broker calendar. The forward demo report must remain inaccessible until release. The separate prospective Shadow protocol keeps its original September 2027–February 2028 blocks; overlap must be disclosed and the two datasets and decision processes kept separate.

If any visible run, dashboard, alert, P&L or equity result is exposed during the holdout, the affected interval and any dependent comparisons may lose independent-validation status. A replacement interval would require a new dated preregistration before exposure. The original protocols and results remain preserved as written.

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

The approval file is private because it contains the account login and terminal path. Keep it outside the repository and never place a password or authentication token in it. Approval of this packet alone does not start a run.
