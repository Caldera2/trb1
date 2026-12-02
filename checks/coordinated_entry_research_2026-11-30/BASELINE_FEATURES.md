# Newly recorded baseline signal features

All 287 control trades were paired chronologically with the immediately preceding accepted native feature event, checked by broker date and direction. Every feature was computed at signal time from completed bars. Later outcomes are attached solely for descriptive attribution. Candidate thresholds were already locked before these groups were calculated.

| Pair | Registered feature gate | Baseline group | Trades | Native WR | Native net | Stressed net |
|---|---|---|---:|---:|---:|---:|
| EURUSD | candle_pass | true | 76 | 19.74% | $-63.33 | $-90.98 |
| EURUSD | candle_pass | false | 23 | 34.78% | $36.30 | $28.11 |
| EURUSD | slope_pass | true | 91 | 24.18% | $-25.89 | $-58.72 |
| EURUSD | slope_pass | false | 8 | 12.50% | $-1.14 | $-4.15 |
| GBPUSD | candle_pass | true | 61 | 21.31% | $-39.46 | $-58.22 |
| GBPUSD | candle_pass | false | 37 | 21.62% | $-34.93 | $-46.62 |
| GBPUSD | slope_pass | true | 92 | 21.74% | $-65.46 | $-94.37 |
| GBPUSD | slope_pass | false | 6 | 16.67% | $-8.93 | $-10.47 |
| USDJPY | candle_pass | true | 55 | 23.64% | $-15.77 | $-31.10 |
| USDJPY | candle_pass | false | 35 | 25.71% | $-11.68 | $-22.53 |
| USDJPY | slope_pass | true | 80 | 25.00% | $-19.67 | $-43.12 |
| USDJPY | slope_pass | false | 10 | 20.00% | $-7.78 | $-10.51 |

These are groups of baseline trades, not candidate strategy backtests: suppressing a signal can allow a later crossing, and different realized equity changes lot sizing. The native candidate reruns are authoritative for their full path. Passing the existing price-vs-EMA filter does not imply positive EMA slope; the tests keep that original rule and examine slope as an additional condition.

baseline_signal_features.csv includes closed-D1-ATR/range ratio, signal body and close location, closed H1 EMA1/EMA4, direction, entry/exit, volume and native P/L. No extra range/ATR or time-bin thresholds were selected from this dataset. Previously blocked original signals still lack realized outcomes. The features reduce a prior evidence gap, but the dates remain examined development data.
