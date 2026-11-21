# Step 2: all 137 saved forex trades

The replacement Prompt 1 also has an [explicit confirming-close reference decomposition for all 137 trades](prompt1_review/STEP2_all_137_explicit_signal_reference.csv). [Its findings](prompt1_review/README.md) distinguish Bid-close-to-fill movement, executable-quote comparison, planned TP/BE outcomes and execution differences. The native sizing ratios below remain unchanged.

**No saved forex trade had native initial SL risk above its own budget.** Minimum-lot quantization did not cause the realised forex overshoots. The old sizing was occasionally conservative: the revalidation changes one USDJPY lot and reduces its recorded profit by $0.72. EURUSD and GBPUSD are unchanged. This is a small forex sizing effect, alongside a material crypto precision defect.

| Saved run | Trades | Mean SL loss / budget | Maximum | Above 1.00 | Above 1.05 |
| --- | --- | --- | --- | --- | --- |
| EURUSD | 47 | 93.9851% | 99.8635% | 0 | 0 |
| GBPUSD | 49 | 91.3373% | 99.8904% | 0 | 0 |
| USDJPY | 41 | 93.2189% | 99.1959% | 0 | 0 |
| ALL | 137 | 92.8087% | 99.8904% | 0 | 0 |

The ratio uses **OrderCalcProfit at the actual final volume**, stored actual entry fill and original SL, divided by equity at the signal × 0.005. This is a native API calculation, not minimum-lot multiplication. See [all 137 rows and decomposition columns](STEP2_all_137_trades.csv), [summary data](STEP2_summary.json) and [reproduction code](impact.py).

These were separate, single-position tester runs. Equity before entry equals the preceding balance: there were no other open positions or entry fees. That reconstructs each signal's budget; the combined portfolio equity is not substituted. All 137 fills match the executable Ask/Bid of the first tick of the corresponding signal M5 bar, in the same logged second. The preceding closed M5 Bid close is retained separately in the CSV and is not used as an executable buy quote.

## Sizing versus slippage

The CSV reports both requested views without counting entry differences twice:

* **Sizing metric requested:** native risk using the actual entry fill minus budget. This already incorporates any entry-price change.
* **Additive decomposition for original-SL exits:** (native risk at first executable signal-bar quote − budget) + (native risk at actual entry fill − native risk at that signal quote) + (native cash loss at actual exit − native loss at original SL) + realised/native cash residual = realised loss − budget.
* The entry component is a **quote-based proxy**. Saved market Orders have `Price=0`, and no submitted request price/millisecond is stored. Exact broker execution slippage cannot be independently recovered. The proxy is $0.00 for all 137; this is not a claim that live execution slippage is zero.
* The exit cash delta includes the exit-price change and its JPY conversion/cent-quantization effect. A separate adverse price-distance column is provided. For USDJPY, USD cash conversion uses the hypothetical closing price, not today's tick value. Commission/swap and any cash rounding difference are retained in the residual.
* TP, BE-stop, guard and time exits have a different intended exit. An original-SL slippage decomposition is marked inapplicable for them, rather than treating their whole return as slippage.

These are **all five original-SL exits whose realised loss exceeded budget**:

| Symbol / date | Budget $ | Native original-SL loss $ | Sizing delta $ | Entry quote proxy delta $ | Exit cash delta $ | Realised loss $ |
| --- | --- | --- | --- | --- | --- | --- |
| GBPUSD 2026-07-22 | 4.96500 | 4.77 | -0.19500 | +0.00 | +0.54 | 5.31 |
| GBPUSD 2026-09-10 | 4.85815 | 4.83 | -0.02815 | +0.00 | +0.14 | 4.97 |
| GBPUSD 2026-09-18 | 4.92540 | 4.92 | -0.00540 | +0.00 | +0.12 | 5.04 |
| USDJPY 2026-08-11 | 5.08725 | 4.84 | -0.24725 | +0.00 | +0.26 | 5.10 |
| USDJPY 2026-09-10 | 5.09420 | 4.89 | -0.20420 | +0.00 | +0.32 | 5.21 |

GBPUSD 22 July: budget $4.965; entry 1.33798, SL 1.33851, 0.09 lot → native initial risk **$4.77**. Buy-to-close filled at 1.33857, six points/0.6 pip beyond SL → **+$0.54** loss. Thus −$0.195 sizing headroom + $0 entry quote delta + $0.54 exit delta = **+$0.345** realised budget excess; loss $5.31. This confirms the supplied explanation.

The worst EURUSD original-SL budget difference is still below budget: 5 October, $4.96 initial risk plus $0.08 exit difference = $5.04, versus its actual **$5.06175** budget. Comparing every trade with the initial account's $4.965 would misstate later risk.

The native calculations use this terminal's current Headway symbol specifications and historic stored prices. Those are the same environment as the saved tests; historical changes in contract specifications were not independently reconstructed. Actual exit-cash calculations reconcile with saved realised deals to cent precision. [MQL5 documents OrderCalcProfit as an account-currency estimate under current market conditions](https://www.mql5.com/en/docs/trading/ordercalcprofit).
