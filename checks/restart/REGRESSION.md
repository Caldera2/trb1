# Fresh production regressions

**All 137 complete trade records are unchanged from the sizing-validated build.** The EA was freshly recompiled and installed, then all three runs were repeated: M5, every tick based on real ticks, 22 July–20 October 2026 inclusive (tester end 21 October exclusive), $993 USD, 1:1000, equity sizing 0.5%, verbosity 2, other defaults and original magics 26021101/102/103. All 76 inputs matched each preset and each report has 100% real ticks.

| Symbol | Previous → new trades | Exact Orders/Deals | Net unchanged $ | BE / time exits | EMA / spread skips |
| --- | --- | --- | --- | --- | --- |
| EURUSD | 47 → 47 | IDENTICAL | 50.15 | 23 / 2 | 72 / 0 |
| GBPUSD | 49 → 49 | IDENTICAL | -27.16 | 22 / 0 | 66 / 2 |
| USDJPY | 41 → 41 | IDENTICAL | 61.24 | 23 / 2 | 74 / 0 |

Every Orders and Deals field is identical, not just the trade count or final balance. The independently reconstructed audit rows are also identical: entry/exit times and prices, SL/TP, lots, budgets/native loss ratios, BE timestamps/counts and exits. Skip counts and incomplete-range days match; there are no execution issues. Profit numbers are regression fingerprints, not an assessment of a new strategy.

[All 137 comparisons](all_137_trade_comparison.csv), [summary JSON](regression_results.json), and native reports: [EURUSD](EURUSD/EURUSD.htm), [GBPUSD](GBPUSD/GBPUSD.htm), [USDJPY](USDJPY/USDJPY.htm). Each folder retains the actual preset, agent/tester logs, Orders/Deals and independent audit. The separate recovery-harness run includes three explicitly labelled fixture trades and injected halt state; it is not a production performance comparison.
