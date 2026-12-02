# Coordinated ORB research handoff

Completed 30 November 2026, Africa/Lagos. **Both new entry ideas failed the preset acceptance criteria. No deployment or trading change was made.**

## What each chat did

- **Build MT5 ORB Expert Advisor** (`01a15e43-8c95-7312-bc94-64a610560e1c`): found the other chat with Codex list/read tools, sent coordination messages, registered the two unused candle/slope hypotheses, created a separate portable tester in this folder, compiled a tester-only research copy, completed nine native runs, audited all accepted entries against their enabled gates, exported 287 control signal-feature rows, and preserved production artifacts and preexisting terminals. No BE or SL/TP study was repeated; three false-flag control runs were required to prove parity for the new research copy.
- **Enable the bot to open trades** (`01a21c56-125b-7250-a2a4-66e9176de234`): reviewed prior findings and comparison validity independently; agreed not to duplicate tests, use this tester or edit this folder/shared files. It then reviewed the final results, raw replacement-trade timing, closed-bar feature audit, parity requirement and rotated-log recovery. It found no substantive issue changing either FAIL conclusion. It ran no new strategy tests for this coordination.

Coordination actually occurred through Codex thread messaging. The peer initially lacked permission to reply in its own chat; after receiving explicit user authorization there, it acknowledged responsibilities and sent both methodological and final review findings. See [COORDINATION.json](COORDINATION.json). Shared MT5 research PID 15612 and account terminal PID 4852 remained alive; this task did not touch their UI, charts, inputs or orders. Other independent project background processes were left alone.

## Exact entry ideas and completed results

Frozen comparison: EURUSD, GBPUSD and USDJPY; M5; SERVER 08:00–08:30 range, 12:00 cutoff and 17:00 exit; opposite-range-edge SL, 2R TP, BE 1R, risk 0.5%, EMA H1/200 on, one entry per session, daily guard 2%, three-loss halt. Every native test uses 1 July–31 December 2025, a separate $993 deposit and 250ms execution delay. The original frozen source/binary and 76 preset inputs are identified in [PREREGISTRATION.md](PREREGISTRATION.md); source/binary hashes for the separate research copy are in [build_manifest.json](build_manifest.json).

1. **Candle quality:** completed signal candle has a directional body at least 50% of its full range and closes in the outer 25% in trade direction. No current candle is used. This can suppress indecisive breaks but also eliminate winning reversal entries.
2. **EMA slope:** require direction agreement between the last completed H1 EMA200 value and its value three completed H1 bars earlier (shifts 1 and 4). Keep the original price-vs-EMA rule. This can exclude flat/opposing trends but lags reversals and overlaps the old trend filter.

| Arm | Trades | Win rate | Native net | Stressed net | Stressed expectancy | Largest pair native DD | Decision |
|---|---:|---:|---:|---:|---:|---:|---|
| Frozen control | 287 | 23.00% | −$128.87 | −$221.34 | −$0.771 | 8.33% | Reference |
| Candle quality | 247 | 23.08% | −$134.75 | −$212.17 | −$0.859 | 10.98% | FAIL |
| Closed H1 EMA slope | 278 | 23.38% | −$119.50 | −$210.01 | −$0.755 | 9.31% | FAIL |

Stressed net subtracts a hypothetical $7 per round-trip standard lot from native trades; it does not recompute sizes after those hypothetical charges. Pooled trade arithmetic is **not a shared-account portfolio**, and the DD column is the largest independent pair DD. Native commission was zero in these tests. All original control orders/deals matched the frozen reports, bar/tick counts matched within every pair, and full tester/core logs recorded zero order/protection errors. Logged features had no missing EMA, invalid-candle or enabled-gate violations in these cases. Missing-data guard paths were reviewed but not exercised by a naturally missing-data case.

Both candidates retained enough trades but failed the required >=3pp stressed win-rate gain, positive stressed net >=$25 above control, no higher pair DD and no worse average stressed loss. Candle quality avoided 62 baseline native losers but missed 25 winners and generated 55 later replacement entries. EMA slope avoided 18 losers, missed four winners and generated 15 replacements. The peer checked all 55/15 replacements were later on the same date as a baseline entry. This uses the operational symbol/entry-time/side matching definition; it is not proof of a causal financial effect for each trade.

Earlier entry ideas remain rejected: the 20-point breakout buffer, GBPUSD-short exclusion, range/ATR filter, session VWAP, spread/stop <=15% and the 10:00 cutoff. In particular the latest prior spread/stop and cutoff stressed nets were −$229.17 and −$194.95, versus −$221.34 control; neither passed. VWAP completed and failed, despite the older stale 'inconclusive' document. See the preserved [prior-study inventory](../entry_quality_2026-11-30/PRIOR_STUDIES.md). No failed rule was repackaged as a new discovery.

## Evidence, limitations and out-of-sample status

**No new genuinely out-of-sample evidence was produced.** July–December 2025 had already been examined in earlier tests. The historical direction/VWAP studies used then-registered holdouts but failed; those dates are now examined as well. The future 1 December 2026–31 May 2027 window remains reserved and is not available in full as of this handoff. Do not relabel another pass over the same dates as final validation.

The new feature dataset closes a reporting gap: [baseline_signal_features.csv](baseline_signal_features.csv) contains 287 control trades with completed candle body/location, closed-D1-ATR/range ratio, EMA1/EMA4 and later outcome. [BASELINE_FEATURES.md](BASELINE_FEATURES.md) reports descriptive feature groups. Those labels may generate hypotheses, not prove an edge. They are conditional on the original filters having passed; earlier EMA-blocked signals still have unknown realized counterfactual outcomes.

Agent logs rotated at their size limit during the last two slope cases, making the automatically filtered EA_Journal incomplete. The complete independent Tester/core captures retained the full events. Analysis reconstructed features/skips/errors from those complete logs for every case without overwriting raw files or rerunning the strategy. The peer reviewed that fallback. Regex/event checks and finite historical tests do not prove absence of every possible execution defect.

## Next action and user decision

Keep both research variants out of the running account. Use the prepared [prospective observation plan](../entry_quality_2026-11-30/PROSPECTIVE_DEMO_PLAN.md) to gather complete signal features, account equity/costs and operational evidence after the actual loaded configuration has been verified. The plan is prepared only; no new demo collection, logger attachment or chart change was started here. A later structural redesign should be specified before a fresh prospective evaluation rather than continuing threshold tuning on these same windows.

**No essential decision or clarification is needed to complete this research.** Any installation, demo reconfiguration or live rollout remains a separate explicit user decision after review. The existing uncommitted EA/README work was preserved; [VERIFICATION.json](VERIFICATION.json) records the checks.

Detailed per-pair metrics, all rejected candidates, attribution and acceptance checks: [RESULTS.md](RESULTS.md), [summary.json](summary.json), and the native reports/logs/trades in `study/development/`.
