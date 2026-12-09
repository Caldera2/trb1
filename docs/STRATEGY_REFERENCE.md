# Strategy Reference

All detector definitions remain in the frozen V3 strategy modules. Detection and signal construction are concentrated in `src/mql5/strategies/ORB_V3_Signals.mqh` and `ORB_V3.mqh`; market structure/context is in `src/mql5/market/ORB_V3_Market.mqh`; qualifications are in `src/mql5/strategies/ORB_V32_Qualification.mqh`; shared risk and exits are applied after detection. The table identifies the model and its original routing family, not a promise that it will trade frequently or profitably.

| Detector | Original entry dependency / route |
|---|---|
| ORB | Completed opening range and closed-bar break/retest rules |
| Momentum | Completed opening range plus momentum confirmation |
| Retest | Completed opening range, breakout and retest conditions |
| Continuation | Original ORB/session context and follow-up continuation conditions |
| Fair Value Gap (FVG) | Three-candle imbalance formation and causal confirmation; independent market-window route only in the named V4.2 experiment |
| Order Block | Confirmed structural order-block zone in the original session route |
| Optimal Trade Entry (OTE) | Dealing-range retracement zone and causal structural confirmation; independent market-window route only in the named V4.2 experiment |
| Liquidity Sweep / MSS | Liquidity raid with confirmed structure shift and invalidation |
| Silver Bullet | Registered ICT time window; independent route in the named V4.2 experiment |
| Inverse FVG (IFVG) | Confirmed inversion of a prior fair-value gap in the original route |
| Breaker Block | Failed order-block level and confirmed breaker behavior |
| Power of Three | Accumulation, manipulation and distribution sequence in the original route |
| SMT | Relative swing divergence against its configured comparison symbol |
| Judas Swing | Session-specific false expansion and reversal confirmation |
| Turtle Soup | Prior high/low sweep and closed-bar rejection |
| MMBM | Market Maker Buy Model sweep/structure sequence |
| MMSM | Market Maker Sell Model sweep/structure sequence |
| Balanced Price Range (BPR) | Overlapping opposing imbalance zones; independent market-window route only in the named V4.2 experiment |
| Volume Imbalance | Gap between adjacent candle bodies under its existing predicate |
| Rejection Block | Rejection candle/zone with structural invalidation |
| Mitigation Block | Retest/mitigation of an eligible prior block |

The named independent route is a forward-demo experimental treatment for FVG, OTE, BPR and Silver Bullet. Other models retain their existing opening-range route. The frozen Shadow build and original research are unchanged. One independently qualified detector is sufficient; strategy agreement is not required. Every candidate still passes the common risk, execution, broker and calendar guards.

## Exit and position management

Detectors emit setup direction, entry method, structural invalidation, projected target, expiry and model identity. `V3Submit` and the shared execution checks require a valid stop/target before submission; broker-side SL and TP are attached to entries. The fixed research policy and the forward adapter do not tune detector-specific exit parameters during the experiment. `V31Milestones` derives the already configured management levels; `V3ScaleOut` and `V3Close` request scale-out or close actions; `V31SubmitExit` persists exit intent and `V31Resolve` reconciles it after uncertain responses or restart. Pending orders use the broker-supported DAY policy plus the existing earlier internal setup expiry. Implementation is in `src/mql5/execution/ORB_V3_Execution.mqh` and `src/mql5/management/ORB_V31_Management.mqh`. This migration changes only include paths and source layout; all exit parameters and journal behavior are frozen and separately covered by regression tests.
