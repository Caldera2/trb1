# ORB V2 entry/exit experiment — 7 December 2026

**Research only.** Version 1.04 source candidate; native MetaEditor compilation, self-test execution, real-tick regression and prospective evaluation are NOT yet performed. Do not install on the running demo/live EA or merge before review.

## Changes and input reference

| Input | Default | Meaning |
| --- | --- | --- |
| InpEntryModel | ENTRY_BASELINE (0) | 0 = original fresh crossing, 1 = momentum, 2 = retest. V2 models require closed candles (touch mode rejected). |
| InpMomentumBody | 0.60 | Directional body / high-low at least this fraction. |
| InpMomentumClose | 0.75 | Directional close location within candle at least this fraction. |
| InpRetestBars | 6 | Maximum number of subsequent consecutive signal candles after fresh crossing. |
| InpRetestToleranceATR | 0.10 | Boundary touch/penetration tolerance, frozen from closed ATR at initial break. |
| InpMaxEntryExtensionATR | 0.0 | Off at zero. At positive value, executable Ask (buy) / Bid (sell) distance from original boundary capped by current closed ATR multiple. Rechecked at every order calculation/retry. |
| InpFailedBreakoutExit | false | Close on confirmed invalidation even if losing; intentionally bypasses hold-losing only for this new exit reason. Other hold rules unchanged. |
| InpFailureBars | 2 | Consecutive, fully post-entry closed candles. |
| InpFailureToleranceATR | 0.0 | Close must be strictly inside the broken boundary by more than this multiple of last closed ATR. |

Retest: fresh crossing arms, never enters on that candle. A later directional candle must touch within tolerance, stay within penetration tolerance and close beyond the original buffered boundary. Closing at/inside the unbuffered boundary, deeper penetration, expiry, missing consecutive bars, busy symbol or risk/history halt cancels setup. Pending setups are memory-only: restart deliberately requires a new crossing. Existing session deadline, fresh crossing, reservation and position checks remain. Momentum and retest both revalidate the chart Bid against the buffered boundary before every order attempt; extension uses executable quote. No future candle is used.

Failure exit: reconstruct and persist the original entry-session boundary using the position tag and exact M1 range (not today's range). If boundary unavailable, retain existing broker protection. Require consecutive full post-entry bars with strict loss of the original boundary; a close signal latches across restarts and is routed through the existing owned-ticket close method with ORB|FAILBREAK comment. No SL widening. Existing time/risk/SL/TP management continues if closing fails. ATR tolerance is evaluated using latest closed ATR at detection, not retrospectively. Do not change session settings on open positions. Failure exit does not alter the separate session-end hold rule; a losing position can still remain overnight when that policy is enabled.

Continuation entries, retest-swing stop, stagnation exit and new trailing start are deliberately deferred until first-stage evidence. Existing stop modes, partial, BE and trailing remain available.

## Validation gates

1. Compile EA and tests with MetaEditor via compile.ps1; require 0 errors/warnings. Run tests/ORB_SelfTest.mq5 in isolated terminal and capture assertion count. New no-order assertions cover directional candle quality, retest boundaries, expiry/gaps, symmetric failure threshold and single-use confirmation.
2. Re-run frozen baseline presets against the corresponding prior test dates; compare exact trade ledger, entry/exit quotes, sizes, SL/TP, trade count and P&L. No baseline changes accepted without explanation.
3. Use a separate tester terminal and Headway real ticks, same frozen per-pair research presets from checks/be_review_2026-11-30/RESEARCH_PLAN.md (0.5% risk, 1 entry/session, 2% daily guard, 250 ms execution delay, $993 independent account, same broker settings). Run one change at a time:
   - baseline (all V2 off);
   - momentum 0.60/0.75 only;
   - retest 6 bars/0.10 ATR only;
   - baseline + extension cap 0.50 ATR only;
   - baseline + failed breakout exit 2 bars/0 tolerance only.
   These are hypotheses, not optimized settings. Keep existing 10-point buffer initially; test existing ATR buffer separately, not concurrently. Do not select a hybrid before independent screening.
4. Add real-tick scenarios: both directions, gap and stale quote before order and retry, retest expiry/cutoff/attach/restart, busy symbol, ambiguous opening request, no invalidation on pre-entry bars, incomplete history, invalidation with hold-losing enabled, close rejection, partial fill and terminal restart after latch, overnight original boundary recovery. Verify no unprotected/duplicate position and no SL loosening.
5. Report each pair and side: count, win/loss/flat, average win/loss, net expectancy, PF, equity drawdown, MFE/MAE and exit reason; repeat after actual modeled costs and additional hypothetical $7/standard-lot round-trip cost stress. Match tick coverage. Compare on equal conditions. Keep all failed arms. Use prior development periods only for exploration. The final window reserved in the previous plan is Dec 2026–May 2027, which is incomplete today; do not use it during tuning or claim a holdout pass. Freeze selected rules before evaluation. Forward demo only after authorized validation.
