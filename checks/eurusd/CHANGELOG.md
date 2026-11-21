# EURUSD validation changes — 21 October 2026

All **76 EA input declarations and default values are unchanged**. Session times, stop rules, entry conditions, targets, filters, risk percentage, sizing modes and guard thresholds remain frozen. No parameter search was performed.

1. **Exact-R precision fix.** The EURUSD audit reproduced an exact 1R short quote (`entry=1.12007`, original SL `1.12059`, Ask `1.11955`) evaluating infinitesimally below 1R in binary floating-point arithmetic. The original code moved the stop on the next quote, one second later. `RiskMultipleReached` now allows only **one ten-millionth of a symbol tick** of arithmetic tolerance. It recognizes the intended exact boundary without admitting a whole tick below it. The same helper covers the optional partial-R threshold. The default partial setting remains off. Regression assertions cover EURUSD, USDJPY, XAUUSD and one-tick-below counterexamples.

2. **Explicit close reasons and comments.** EA-initiated full closes use the same ticket, direction, price, volume, filling check, magic and deviation fields as the installed `CTrade::PositionClose(ticket, deviation)`, with a short request comment added: `ORB|DAILYLOSS`, `ORB|TIMEEXIT`, `ORB|STREAKHALT`, or an explicit safety/recovered-halt tag. Close logs include the position ID, actual entry, exit fill, volume, reason and applicable guard threshold. The conditions deciding when to close are unchanged. Preservation of the three requested tags was verified in native tester Deals tables; preservation by the live broker remains unverified.

3. **Persistent halt reason.** Existing daily halt flags still control behavior. An additional terminal-global field records whether the latch came from daily equity loss or consecutive losses, so re-init can log the correct cause. Older flags without the new field retain their protective behavior and are labeled `persisted risk halt`, rather than being mislabeled as a daily-loss event. This adds audit context without changing latch timing or reset rules.

4. **Correct entry price in transaction logs.** The previous notification used the historical market order's requested price, which MT5 recorded as `0.00`. The history ledger now computes the volume-weighted price of actual entry deals for logging. Order execution and original-risk calculations are unchanged.

5. **Useful rejection values.** Spread checks log actual and maximum broker points. A below-minimum-volume rejection includes sizing mode, raw and rounded lots, broker minimum/step, percentage-risk budget, minimum-lot SL loss and account currency. These add diagnostics without changing rejection conditions.

The pre-change complete sources/builds are preserved in [source_before](source_before/). The first EURUSD build and its manifest are preserved in [build_r1](build_r1/); its original report and logs remain alongside the final ones. The final boundary-corrected production test is **[EURUSD_final_report.htm](EURUSD_final_report.htm)**, with [its raw agent log](EURUSD_final_agent.log). Trade count and recorded P/L were unchanged by the precision correction; P/L was not used to choose the fix.

Compilation with installed MetaEditor 5 build 6230: EA, range script, forex self-test and recovery harness each report **0 errors, 0 warnings**. [Final compiler logs](compile/final/). The updated EA source and `.ex5` were copied to the selected terminal's `MQL5/Experts/` and hash-checked. [Final build manifest](final_build_manifest.json).

The recovery harness and self-test are separate test programs under [tests](tests/). The harness is guarded to run only in Strategy Tester. Its synthetic prior-halt injections are explicitly identified in its log and are separate from the production EURUSD backtest.
