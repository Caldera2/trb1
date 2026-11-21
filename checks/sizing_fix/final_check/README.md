# Two checks before Prompt 4 — 22 October 2026

**installed build is safe at final volume** — in percentage-risk mode, for the intended entry quote and SL, all symbols use a strict native final-volume check and downward reductions. This does not guarantee the realised loss after fills, stop slippage, gaps or costs. Fixed-lot mode intentionally bypasses the percentage budget.

**USDJPY's $0.72 difference is real, already caused by the sizing fix; it is not a table typo.** The original pre-fix report is +$61.96. Both the sizing-fix regression and Prompt 3 are +$61.24. The sole changed trade is the 19 August short: 0.06 → 0.07 lots, same entry/exit prices and times, original-SL loss −$4.29 → −$5.01. Prompt 3's word “unchanged” refers to its immediately preceding, post-fix validation. It does not mean identical to the original pre-fix report.

The installed .ex5 remains **aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17**, 131,730 bytes. No source, inputs or installed binary changed in these checks; no recompilation, tester run, chart attachment or trade was performed. Native calculation queries are read-only. [Before](build_before.json) / [after](build_after.json) identities and [account snapshot](account_after.json).

* [USDJPY line-by-line reconciliation](USDJPY_RECONCILIATION.md), [every differing field CSV](USDJPY_differences.csv), [full comparison JSON](USDJPY_line_by_line.json).
* [Installed sizing code, quoted lines, SOL result and 51-case provenance](SIZING.md).
* [Forex minimum-volume error figures and definitions](FOREX_ERROR.md), [all 137 fresh native checks](forex_minimum_method_all_137.csv).
* [Reference build and source identities](BUILD.md), [completion record](completion.json).

The 51-case table used the actual EA-shared **MQL5 sizing helper**, compiled into calculation-only scripts; it was not just a separate reference algorithm. It did not invoke the installed .ex5's private CalculateOrder function. The current SOL path is **1.30 lots / $4.94**, matching that native shared-function evidence. All 137 original forex allocations were natively within budget. The largest measured old raw-volume uplift is **1.0133% of budget on USDJPY**, before lot-step flooring; actual positive overshoot at the saved budgets is zero.

This completes the two checks and **stops before Prompt 4**, as requested. The original/current USDJPY deals differ as listed. No demo instances with final magics have been attached, no pre-start or official forward test has begun, and no future restart test has been marked passed.
