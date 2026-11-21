# Date-matched demo versus tester comparison

**Decision dated 26 October:** exclude **2026-10-26 for all three pairs** because the session was interrupted and rebuilt after startup. Native trade/mechanics evidence is retained. [Recorded exclusions](comparison_exclusions.json) are enforced by the offline comparison tool: a requested range containing an excluded date stops with NOT_COMPARABLE. Do not remove the exclusion just to obtain a comparison. See [host qualification](HOST_QUALIFICATION.md) for the conditional official start.

`tools/compare_trades.py` is offline and uses Python's standard library. It reads the normalized CSV schema from DAILY_EXPORT and compares one entry per symbol/session/broker date. It reports side, entry timestamp/price, original SL/TP, lots, logged budget/native loss, exit timestamp/price/reason and net profit, with numeric **demo minus tester** differences.

Saved coverage is **22 July–20 October 2026 inclusive**, all three pairs, build **4df0ad17…f93f6d27**. `baseline/trades.csv` contains **137 real reference trades plus explicit no-entry rows**; `baseline/metadata.json` declares complete-day coverage. It was normalized from current attempt-2 native Orders/Deals and SIZING logs. Exit/BE annotations from the earlier restart trade audit were cross-matched to the current unchanged native tables. The automated reference has no stored signal-candle close; market-exit slippage has no independent request quote. Those fields remain blank. The complete source Orders, Deals and EA journals are retained per symbol.

Self-check example, from the package directory:

```powershell
python tools/compare_trades.py --demo baseline/trades.csv --tester baseline/trades.csv --tester-metadata baseline/metadata.json --from 2026-07-22 --through 2026-10-20 --out verification/self_comparison.csv
```

This should report **137 SAME trade rows**. No-entry rows ensure coverage; they are not invented trades. For actual comparisons, point `--demo` to the cumulative reconciled demo ledger. Statuses are SAME, DIFFERENT, DEMO_ONLY, TESTER_ONLY or INCOMPLETE_EVIDENCE; missing fields are named even when another field differs. This is a difference report, not an automatic mechanics PASS. A shared demo account's evolving equity, costs and execution can produce legitimate differences from isolated fixed-deposit tester runs: inspect the budgets and execution context rather than forcing equal lots.

## November requires a fresh tester reference

The July–October baseline **must not** be used to judge November. The tool exits 2 with NOT_COMPARABLE, and writes no comparison for out-of-coverage dates, wrong hash, unverified input/date provenance, missing symbols/days or unreviewed no-trade rows. Duplicate entries per session also stop comparison for investigation. Do not merely edit metadata dates or label old deals as November.

After the demo dates have elapsed and broker real-tick history exists:

1. Hold weekly reruns for the **official period from 2 November**. After a week or two, obtain three fresh native tester runs covering **the same requested broker dates**, the frozen **4df** binary and all 76 validated trading inputs, once real-tick history has downloaded. Use the recorded **demo equity at that comparison period's start as the tester deposit**, not the old $993 baseline by default; retain the actual value and timestamp. Record exact symbol, M5/real ticks, complete date coverage, commissions and history quality. Shared portfolio equity can still make per-symbol lots diverge, so judge sizing against logged budgets. Do not change official demo charts/presets to run these; use an isolated tester installation or schedule it without disturbing active management. No such runs were started by this task.
2. Save each native HTML report, actual Inputs `.set`, Orders/Deals and tester agent Journal, plus the installed binary hash. Verify all 76 inputs; use the matching final demo magic if testing the exact demo identity. If retaining validation magics, explicitly record that sole ownership-label difference in provenance. Compare behavior by symbol/session/date, not by identical deal ticket or magic between independent runs.
3. Normalize the fresh native trade rows into `tester_same_dates/trades.csv` using DAILY_EXPORT's field definitions and the same template. Tester Journal payloads already contain broker timestamps; `extract_experts.py --tester --date YYYY-MM-DD ...` accepts old or final magics for research extraction. Cross-check entry/exit counts and sums with the native reports. Add a `TESTER_NO_TRADE` status row for each verified complete symbol/day without an entry. Missing-history days do not qualify as complete. Reconcile all trades spanning the requested boundaries.
4. Copy `templates/fresh_tester_metadata.json`; set **from/through** to the actual complete inclusive broker dates. After verification only, set `broker_dates_verified` and `all_76_inputs_verified` true. Populate `complete_days` with every verified `YYYY-MM-DD:SYMBOL` pair, all three symbols for every requested day (including reviewed market-closed weekends). Record evidence file paths, actual magics and costs/deposit alongside the template fields. A blank/false template intentionally does not pass the comparison gate.
5. Run, for example:

```powershell
python tools/compare_trades.py --demo daily/OFFICIAL/trades.csv --tester tester_same_dates/trades.csv --tester-metadata tester_same_dates/metadata.json --from 2026-11-02 --through 2026-11-06 --out comparisons/2026-11-02_to_2026-11-06.csv
```

The CSV's `date` is the **entry broker date**. Carryover exits update the original trade row, with closing dates retained. For a still-open trade leave exit fields blank and retain INCOMPLETE_EVIDENCE until reconciled; do not drop it to improve agreement. Never mix pre-start entries into the official cohort. Same-date baseline creation is future work, not a completed validation claim in this package.
