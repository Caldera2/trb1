# USDJPY: $61.96 versus $61.24

The comparison covers every field in all 82 Orders and 83 Deals rows (82 trading deals plus the initial deposit), including time, price, volume, profit, commission, swap and comment. No rows are missing or reordered.

| Stage | Net USD | Final balance USD |
| --- | --- | --- |
| basket_run | 61.96 | 1054.96 |
| sizing_fix | 61.24 | 1054.24 |
| restart | 61.24 | 1054.24 |

The original files are [basket_run Orders](../../basket_run/USDJPY/orders.csv) and [Deals](../../basket_run/USDJPY/deals.csv); the post-fix files are [sizing_fix Orders](../USDJPY/orders.csv) and [Deals](../USDJPY/deals.csv); the Prompt 3 files are [restart Orders](../../restart/USDJPY/orders.csv) and [Deals](../../restart/USDJPY/deals.csv).

Only this round trip changes:

| Record | Broker time | Original | Post-fix / Prompt 3 |
| --- | --- | --- | --- |
| Entry order/deal 26 | 2026-08-19 08:35:00 | SELL 0.06 at 159.211 | SELL 0.07 at 159.211 |
| Exit order/deal 27 | 2026-08-19 08:56:13 | BUY 0.06 at 159.325; P/L −4.29 | BUY 0.07 at 159.325; P/L −5.01 |
| Initial protection | same entry | SL 159.325; TP 158.983 | SL 159.325; TP 158.983 |
| Entry / exit comment | same times | ORB|0|20260819 / sl 159.325 | identical |

CSV line references are one-based including the header: Orders lines 26/27 change Volume only; Deals line 27 changes Volume only; Deals line 28 changes Volume, Profit and Balance. The 57 subsequent/during-exit Balance fields (Deals lines 28–84 inclusive) are each $0.72 lower. Those are the propagated account balance, not 57 additional differing trade outcomes. Every other time, price, direction, comment and per-deal profit is identical. Commission and swap are unchanged at zero.

At that signal equity was $1002.74 and the 0.5% budget was $5.0137. The old minimum-lot native loss was $0.72 at 0.01, producing a $72/lot estimate and a floored 0.06 lot. Removing that conservative cent effect permits 0.07: native SL loss $5.01, below $5.0137. It exits at the same original SL; −$5.01 − (−$4.29) = **−$0.72**. Later risk budgets are $0.0036 smaller, with no other changed lot-step choice.

The immediately preceding [sizing-fix regression](../REGRESSION.md) already documented this exact change. Its CSV files and Prompt 3's CSV files are **byte-identical**, Orders and Deals. Thus the Prompt 3 net of **$61.24 is correct** and must not be changed to $61.96. The baseline needs to be stated explicitly: unchanged **from the post-sizing-fix run**, not from the original pre-fix report.

[All field differences](USDJPY_differences.csv) include Balance propagation; [full line-by-line checks and file hashes](USDJPY_line_by_line.json). The original/current difference is listed here and work stops before Prompt 4.
