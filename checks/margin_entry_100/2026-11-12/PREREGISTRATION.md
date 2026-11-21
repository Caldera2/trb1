# $100 entry-margin test registration

Registered UTC: 2026-11-12T19:27:08.099645+00:00

User explicitly chose about $100 margin reserved per entry, with variable stop-loss risk, for demo and backtesting. Earlier fixed-$66 and fixed-$100 SL-risk ideas are superseded. No real-money/live deployment is authorized.

Create a separate v1.04 demo/tester-only EA from installed/workspace v1.03 (3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6). Add only margin-budget sizing, its validation/logging and demo/USD guards. Preserve all 77 existing loaded values except InpSizing (0 to 2); add InpEntryMargin=100. Existing percentage/lot modes remain available, and their existing logic is unchanged. In margin mode InpRiskPercent is inactive. The fixed margin is collateral, not a loss limit. Retain original source/binary and frozen manifest.

First run calculation-only native sizing tests. Then exactly one M5 real-tick backtest per EURUSD, GBPUSD and USDJPY, 22 July-20 October 2026 inclusive, tester end 21 October exclusive, $1,000 USD, leverage 1:1000, no tuning/optimization/forward/visual mode. Use the captured demo's inputs: EMA off, daily limit off, unlimited entries, consecutive-loss limit 3, hold losing to SL on. This is distinct from earlier frozen-strategy tests.

Verify all 78 native inputs per strategy run, standalone native margin <=100 at every sizing line, valid broker-volume steps, protective SL/TP at entry, and final-volume SL-loss disclosure. Historical price/fill/currency changes can make actual broker margin differ slightly from the pre-send calculation. Margin requires a nondecreasing native volume schedule; unit checks verify the final/next step on this broker.

Install only after sizing checks pass, while the intended demo account is flat and outside its entry window. Install under a separate EA name, preserve the logger and all three chart periods/magics/other inputs, export native readbacks, verify demo-only account type, and preserve rollback artifacts. Never modify the frozen manifest, never place a manual trade, never change unrelated settings or fix earlier audit defects in this task.
