# Native sizing unit table

**Latest table:** see the [51-case replacement-Prompt-1 table](prompt1_review/UNIT_TABLE.md) for multiple stop distances on every crypto symbol. The original 35 primary cases and one boundary case below remain retained evidence from the earlier scope.

**35 primary cases passed: 27 allocations within budget and 8 correct minimum-lot blocks.** EURUSD, GBPUSD, USDJPY and XAUUSD each have four stop distances in both directions. Each crypto symbol has exactly one distinct fixture; there were no crypto backtests. These are synthetic entry/SL fixtures evaluated against real broker symbol specifications, not recommendations or observed strategy signals.

The script includes the **same ORB_Sizing.mqh function called by the EA**, and independently calls OrderCalcProfit again at the returned volume. It never submits orders. Each admitted case passes native loss / budget ≤ 1.00, with **no tick or money tolerance**. A minimum-lot block passes only when native minimum-lot loss exceeds budget. A blocked row has no allocated risk or meaningful ratio.

| Symbol | Side | Entry | SL | Budget $ | Lots | Native SL loss $ | Ratio | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | BUY | 1.14000000 | 1.13990000 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| EURUSD | SELL | 1.14000000 | 1.14010000 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| EURUSD | BUY | 1.14000000 | 1.13947000 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| EURUSD | SELL | 1.14000000 | 1.14053000 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| EURUSD | BUY | 1.14000000 | 1.13900000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| EURUSD | SELL | 1.14000000 | 1.14100000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| EURUSD | BUY | 1.14000000 | 1.13000000 | 4.96500000 | BLOCK | — | — | PASS |
| EURUSD | SELL | 1.14000000 | 1.15000000 | 4.96500000 | BLOCK | — | — | PASS |
| GBPUSD | BUY | 1.33800000 | 1.33790000 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| GBPUSD | SELL | 1.33800000 | 1.33810000 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| GBPUSD | BUY | 1.33800000 | 1.33747000 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| GBPUSD | SELL | 1.33800000 | 1.33853000 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| GBPUSD | BUY | 1.33800000 | 1.33700000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| GBPUSD | SELL | 1.33800000 | 1.33900000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| GBPUSD | BUY | 1.33800000 | 1.32800000 | 4.96500000 | BLOCK | — | — | PASS |
| GBPUSD | SELL | 1.33800000 | 1.34800000 | 4.96500000 | BLOCK | — | — | PASS |
| USDJPY | BUY | 160.00000000 | 159.95000000 | 4.96500000 | 0.15000000 | 4.69000000 | 94.4612% | PASS |
| USDJPY | SELL | 160.00000000 | 160.05000000 | 4.96500000 | 0.15000000 | 4.69000000 | 94.4612% | PASS |
| USDJPY | BUY | 160.00000000 | 159.88600000 | 4.96500000 | 0.06000000 | 4.28000000 | 86.2034% | PASS |
| USDJPY | SELL | 160.00000000 | 160.11400000 | 4.96500000 | 0.06000000 | 4.27000000 | 86.0020% | PASS |
| USDJPY | BUY | 160.00000000 | 159.50000000 | 4.96500000 | 0.01000000 | 3.13000000 | 63.0413% | PASS |
| USDJPY | SELL | 160.00000000 | 160.50000000 | 4.96500000 | 0.01000000 | 3.12000000 | 62.8399% | PASS |
| USDJPY | BUY | 160.00000000 | 159.00000000 | 4.96500000 | BLOCK | — | — | PASS |
| USDJPY | SELL | 160.00000000 | 161.00000000 | 4.96500000 | BLOCK | — | — | PASS |
| XAUUSD | BUY | 4000.00000000 | 3999.00000000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | SELL | 4000.00000000 | 4001.00000000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | BUY | 4000.00000000 | 3997.00000000 | 4.96500000 | 0.01000000 | 3.00000000 | 60.4230% | PASS |
| XAUUSD | SELL | 4000.00000000 | 4003.00000000 | 4.96500000 | 0.01000000 | 3.00000000 | 60.4230% | PASS |
| XAUUSD | BUY | 4000.00000000 | 3996.00000000 | 4.96500000 | 0.01000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | SELL | 4000.00000000 | 4004.00000000 | 4.96500000 | 0.01000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | BUY | 4000.00000000 | 3990.00000000 | 4.96500000 | BLOCK | — | — | PASS |
| XAUUSD | SELL | 4000.00000000 | 4010.00000000 | 4.96500000 | BLOCK | — | — | PASS |
| ETHUSD | BUY | 1925.40000000 | 1917.98000000 | 4.96500000 | 0.66000000 | 4.89000000 | 98.4894% | PASS |
| SOLUSD | BUY | 99.94000000 | 99.56000000 | 4.96500000 | 1.30000000 | 4.94000000 | 99.4965% | PASS |
| BTCUSD | BUY | 60000.00000000 | 59900.00000000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |

## Final-check step-down boundary

A separate USDJPY fixture exercises the new reduction loop with actual native calculations, rather than only checking cases where the first candidate fits. SELL 160.000 → SL 160.050, reference 100 lots / $3124.02 loss, budget **$2.188407**. The estimate initially floors to **0.07**, but its native loss is **$2.19**, above budget. The shared function reduces it to **0.06**, native loss **$1.87**, ratio **85.4503%**. **PASS**. This adds one forex case, for **36 distinct cases total**; no extra crypto scenario was added.

[Primary CSV](UNIT_table.csv), [actual script output](UNIT_actual_experts.log), [shared-function harness](ORB_Sizing_Units.mq5), [boundary CSV](UNIT_boundary.csv), [boundary fixture](final_check_boundary_fixture.json), [boundary harness](ORB_Sizing_Boundary.mq5). Both harnesses compiled with 0 errors/0 warnings. Their CSVs are written by native MQL5 execution in the installed terminal.

The strongest remaining limit is execution: final-volume native sizing is checked **before the request**, at its intended quote and SL. A different entry fill, stop slippage, gaps, commissions or swaps can make realised loss exceed that estimate. Fixed-lot mode deliberately does not enforce the percentage budget.
