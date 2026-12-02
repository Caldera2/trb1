# Entry and filter diagnostics

This is an exploratory breakdown of the 1 July–31 December 2025 frozen 1R baseline (287 closed positions across three independent pair tests). It is not a preregistered causal study of these features, so do not use it to select a live filter.

## Logged skip reasons

| Pair | EMA blocks | Spread blocks | Minimum-volume blocks | Entries |
|---|---:|---:|---:|---:|
| EURUSD | 145 | 0 | 0 | 99 |
| GBPUSD | 135 | 0 | 0 | 98 |
| USDJPY | 173 | 0 | 0 | 90 |

The 453 EMA blocks are log decisions when a candidate signal met the time and spread checks but failed the closed higher-timeframe EMA direction rule. They are not trade outcomes; blocked trades have no realized P/L. No spread or sizing rejections occurred in these three runs. Non-entry sessions with no confirmed close crossing are not individually logged as skips.

## Direction and spread, by pair

Net is after tester-reported costs and before the separate hypothetical $7/lot stress. Spread joins use the spread check with the exact SIZING timestamp; 266 of 287 trades joined, so 21 are omitted from spread comparisons. Low/high spread is split at the pair's median among joined trades.

| Pair | Side | Trades | Positive | Win rate | Net |
|---|---|---:|---:|---:|---:|
| EURUSD | Buy | 52 | 13 | 25.0% | +$4.37 |
| EURUSD | Sell | 47 | 10 | 21.3% | −$31.40 |
| GBPUSD | Buy | 43 | 9 | 20.9% | −$21.50 |
| GBPUSD | Sell | 55 | 12 | 21.8% | −$52.89 |
| USDJPY | Buy | 57 | 17 | 29.8% | +$5.48 |
| USDJPY | Sell | 33 | 5 | 15.2% | −$32.93 |

| Pair | Median / max signal-check spread (points) | Low-spread n / win rate / avg net | High-spread n / win rate / avg net |
|---|---:|---:|---:|
| EURUSD | 8 / 28 | 52 / 28.8% / +$0.18 | 40 / 20.0% / −$0.84 |
| GBPUSD | 10 / 37 | 57 / 22.8% / −$0.46 | 34 / 20.6% / −$1.16 |
| USDJPY | 9 / 22 | 52 / 26.9% / −$0.02 | 31 / 25.8% / −$0.77 |

Every joined signal spread was below the 40-point cap. High-spread trades had lower average net in each pair, but win-rate differences were small outside EURUSD, groups are split at a sample median, and there were no spread-rejected trades. This is a reason to test spread relative to stop size, not evidence that a chosen threshold will improve results.

## Stop distance split

Splitting trades around each pair's median entry-to-initial-SL distance did not give a consistent result across pairs:

| Pair | Median stop distance | At/below median: n / win rate / avg net | Above median: n / win rate / avg net |
|---|---:|---:|---:|
| EURUSD | 0.00087 | 46 / 23.9% / −$0.58 | 46 / 26.1% / +$0.06 |
| GBPUSD | 0.00103 | 46 / 23.9% / −$0.48 | 45 / 20.0% / −$0.97 |
| USDJPY | 0.172 | 43 / 18.6% / −$0.95 | 40 / 35.0% / +$0.39 |

## What the data cannot establish

- All accepted entries passed the EMA, so their results cannot compare EMA-pass and EMA-blocked outcomes.
- The journal doesn't persist full signal-candle OHLC and range-vs-ATR ratios in a joinable per-trade record. Candle shape and exact range regime need bar data reconstruction before testing.
- Direction, spread, and stop-distance groups are descriptive; they are not adjusted for day, volatility, or overlapping USD exposure.
- Previous GBPUSD-short and 20-point breakout-buffer candidates failed their own gates. They remain rejected. The VWAP comparison remains inconclusive from missing downloaded history.
