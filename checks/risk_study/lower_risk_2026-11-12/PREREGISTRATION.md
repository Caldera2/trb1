# Lower-risk study registration

Registered UTC: 2026-11-12T18:34:05.822453+00:00

User request: more backtests to reduce money lost; user delegated the choice and said not to change the strategy. Chosen mechanism: lower only InpRiskPercent. No demo/live change, no source/build change, no change to filters, entries, SL/TP, BE, exits or guard rules.

Exactly six native cases: 0.1% and 0.25% x EURUSD, GBPUSD, USDJPY. Frozen EX5 SHA-256 4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27. All 76 frozen inputs retained except risk. $1,000 initial deposit; M5; real ticks; 22 July-20 October 2026 inclusive, ToDate 21 October exclusive; leverage 1:1000; verbosity 2; no optimization, visual or forward mode. One run per case; no iterative tuning. Use the completed 0.5% runs as the control rather than rerun them.

Hypothesis: smaller planned exposure reduces money at risk; it does not improve the entry/exit rules or prove an edge. Planned SL budgets at initial equity are $1 (0.1%), $2.50 (0.25%) and $5 (control). Actual filled losses can exceed these plans. Broker minimum volume may make some setups untradable. Report native net, equity drawdown in dollars/percent, worst realized trade/day, trade count, baseline entries retained/missing/new, and minimum-volume blocks. Reduced trade coverage must be disclosed; zero entries cannot earn a low-loss success claim. These dates have already been examined; do not present this as out-of-sample validation.

Compare both levels completely with the fixed control, then stop. Do not change a setting after inspecting results. Original research registration and outputs remain intact. Existing audit defects remain open; this study does not repair or validate their fault conditions.
