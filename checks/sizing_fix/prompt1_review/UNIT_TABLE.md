# Prompt 1: sizing unit table

**51 distinct native cases passed: 37 allocations and 14 correct minimum-lot blocks.** This includes the unchanged 32 forex/gold cases, 18 crypto cases (three distances in both directions per symbol), and the USDJPY final-verification step-down boundary. The first 32 and boundary rows reuse completed native tests of the exact unchanged installed build. The 18 crypto rows were executed for this review in a calculation-only MQL5 script using the same ORB_Sizing.mqh helper as the EA. No crypto backtest or order was run.

Admission uses native loss ≤ budget with no tick/cash tolerance. Blocked cases have no allocated volume or ratio; they pass only when the native minimum-lot loss exceeds budget. The boundary case uses its distinct $2.188407 budget to prove the new final-loss check reduces an initial 0.07 candidate to 0.06.

| Symbol | Side | SL distance in price | Budget $ | Lots | Native loss $ | Ratio | Check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | BUY | 0.00010 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| EURUSD | SELL | 0.00010 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| EURUSD | BUY | 0.00053 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| EURUSD | SELL | 0.00053 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| EURUSD | BUY | 0.00100 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| EURUSD | SELL | 0.00100 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| EURUSD | BUY | 0.01000 | 4.96500000 | BLOCK | — | — | PASS |
| EURUSD | SELL | 0.01000 | 4.96500000 | BLOCK | — | — | PASS |
| GBPUSD | BUY | 0.00010 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| GBPUSD | SELL | 0.00010 | 4.96500000 | 0.49000000 | 4.90000000 | 98.6908% | PASS |
| GBPUSD | BUY | 0.00053 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| GBPUSD | SELL | 0.00053 | 4.96500000 | 0.09000000 | 4.77000000 | 96.0725% | PASS |
| GBPUSD | BUY | 0.00100 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| GBPUSD | SELL | 0.00100 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| GBPUSD | BUY | 0.01000 | 4.96500000 | BLOCK | — | — | PASS |
| GBPUSD | SELL | 0.01000 | 4.96500000 | BLOCK | — | — | PASS |
| USDJPY | BUY | 0.05000 | 4.96500000 | 0.15000000 | 4.69000000 | 94.4612% | PASS |
| USDJPY | SELL | 0.05000 | 4.96500000 | 0.15000000 | 4.69000000 | 94.4612% | PASS |
| USDJPY | BUY | 0.11400 | 4.96500000 | 0.06000000 | 4.28000000 | 86.2034% | PASS |
| USDJPY | SELL | 0.11400 | 4.96500000 | 0.06000000 | 4.27000000 | 86.0020% | PASS |
| USDJPY | BUY | 0.50000 | 4.96500000 | 0.01000000 | 3.13000000 | 63.0413% | PASS |
| USDJPY | SELL | 0.50000 | 4.96500000 | 0.01000000 | 3.12000000 | 62.8399% | PASS |
| USDJPY | BUY | 1.00000 | 4.96500000 | BLOCK | — | — | PASS |
| USDJPY | SELL | 1.00000 | 4.96500000 | BLOCK | — | — | PASS |
| XAUUSD | BUY | 1.00000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | SELL | 1.00000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | BUY | 3.00000 | 4.96500000 | 0.01000000 | 3.00000000 | 60.4230% | PASS |
| XAUUSD | SELL | 3.00000 | 4.96500000 | 0.01000000 | 3.00000000 | 60.4230% | PASS |
| XAUUSD | BUY | 4.00000 | 4.96500000 | 0.01000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | SELL | 4.00000 | 4.96500000 | 0.01000000 | 4.00000000 | 80.5639% | PASS |
| XAUUSD | BUY | 10.00000 | 4.96500000 | BLOCK | — | — | PASS |
| XAUUSD | SELL | 10.00000 | 4.96500000 | BLOCK | — | — | PASS |
| ETHUSD | BUY | 1.00000 | 4.96500000 | 4.96000000 | 4.96000000 | 99.8993% | PASS |
| ETHUSD | SELL | 1.00000 | 4.96500000 | 4.96000000 | 4.96000000 | 99.8993% | PASS |
| ETHUSD | BUY | 7.42000 | 4.96500000 | 0.66000000 | 4.89000000 | 98.4894% | PASS |
| ETHUSD | SELL | 7.42000 | 4.96500000 | 0.66000000 | 4.90000000 | 98.6908% | PASS |
| ETHUSD | BUY | 1000.00000 | 4.96500000 | BLOCK | — | — | PASS |
| ETHUSD | SELL | 1000.00000 | 4.96500000 | BLOCK | — | — | PASS |
| SOLUSD | BUY | 0.10000 | 4.96500000 | 4.96000000 | 4.96000000 | 99.8993% | PASS |
| SOLUSD | SELL | 0.10000 | 4.96500000 | 4.96000000 | 4.96000000 | 99.8993% | PASS |
| SOLUSD | BUY | 0.38000 | 4.96500000 | 1.30000000 | 4.94000000 | 99.4965% | PASS |
| SOLUSD | SELL | 0.38000 | 4.96500000 | 1.30000000 | 4.94000000 | 99.4965% | PASS |
| SOLUSD | BUY | 60.00000 | 4.96500000 | BLOCK | — | — | PASS |
| SOLUSD | SELL | 60.00000 | 4.96500000 | BLOCK | — | — | PASS |
| BTCUSD | BUY | 100.00000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| BTCUSD | SELL | 100.00000 | 4.96500000 | 0.04000000 | 4.00000000 | 80.5639% | PASS |
| BTCUSD | BUY | 200.00000 | 4.96500000 | 0.02000000 | 4.00000000 | 80.5639% | PASS |
| BTCUSD | SELL | 200.00000 | 4.96500000 | 0.02000000 | 4.00000000 | 80.5639% | PASS |
| BTCUSD | BUY | 1000.00000 | 4.96500000 | BLOCK | — | — | PASS |
| BTCUSD | SELL | 1000.00000 | 4.96500000 | BLOCK | — | — | PASS |
| USDJPY | SELL | 0.05000 | 2.18840700 | 0.06000000 | 1.87000000 | 85.4503% | PASS |

All fixtures use hypothetical entry/SL prices with actual broker specifications. They do not establish tradability or profitability. Crypto close-only mode does not prevent these read-only profit calculations. [All 51 rows](UNIT_all_51.csv), [new 18 native crypto rows](crypto_units_native.csv), [native harness](ORB_Prompt1_Crypto_Units.mq5), [compiler log](ORB_Prompt1_Crypto_Units.compile.log). The original EA build and all input defaults remain unchanged.
