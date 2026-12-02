# Baseline patterns: exploratory only

Data: frozen 1R BE / range SL / 2R TP, EURUSD/GBPUSD/USDJPY, 1 July–31 December 2025. Independent pair tests. The candidate thresholds were registered before generating these tables. Bins and median splits below are descriptive; they cannot validate a rule selected using these same dates.

## Entry time, broker SERVER clock

| Pair | Entry time | Trades | Win rate | Native net | Stress net | Stress expectancy |
|---|---|---:|---:|---:|---:|---:|
| EURUSD | 08:30-08:59 | 35 | 14.29% | $-36.03 | $-50.59 | -1.445 |
| EURUSD | 09:00-09:59 | 43 | 20.93% | $-19.89 | $-34.45 | -0.801 |
| EURUSD | 10:00-10:59 | 15 | 40.00% | $16.10 | $10.92 | 0.728 |
| EURUSD | 11:00-11:59 | 6 | 50.00% | $12.79 | $11.25 | 1.875 |
| GBPUSD | 08:30-08:59 | 33 | 15.15% | $-49.49 | $-60.20 | -1.824 |
| GBPUSD | 09:00-09:59 | 45 | 26.67% | $-13.20 | $-27.13 | -0.603 |
| GBPUSD | 10:00-10:59 | 17 | 23.53% | $1.70 | $-3.20 | -0.188 |
| GBPUSD | 11:00-11:59 | 3 | 0.00% | $-13.40 | $-14.31 | -4.770 |
| USDJPY | 08:30-08:59 | 41 | 29.27% | $-1.14 | $-14.02 | -0.342 |
| USDJPY | 09:00-09:59 | 33 | 24.24% | $0.58 | $-8.03 | -0.243 |
| USDJPY | 10:00-10:59 | 7 | 0.00% | $-17.63 | $-19.59 | -2.799 |
| USDJPY | 11:00-11:59 | 9 | 22.22% | $-9.26 | $-11.99 | -1.332 |

Times are SERVER times, not London-local timestamps. Earlier cutoff leaves the opening anchor unchanged. Consistency across symbols is required; a favorable bin in one pair is only a hypothesis.

## Opening range width

| Pair | Median range pips | Group | Trades | Win rate | Stress net |
|---|---:|---|---:|---:|---:|
| EURUSD | 5.80 | at_or_below_median | 52 | 23.08% | $-33.77 |
| EURUSD | 5.80 | above_median | 47 | 23.40% | $-29.10 |
| GBPUSD | 7.15 | at_or_below_median | 49 | 24.49% | $-38.69 |
| GBPUSD | 7.15 | above_median | 49 | 18.37% | $-66.15 |
| USDJPY | 12.50 | at_or_below_median | 46 | 19.57% | $-54.22 |
| USDJPY | 12.50 | above_median | 44 | 29.55% | $0.59 |

These are absolute range widths. The saved journal does not record closed D1 ATR per signal, so a range/volatility outcome claim cannot be reconstructed reliably here. The earlier native range/D1-ATR filter test is the available direct test and already failed its profitability gate.

## Spread divided by initial stop

| Pair | Exact-time joins / total | Ratio group | Trades | Native WR | Stress net |
|---|---:|---|---:|---:|---:|
| EURUSD | 92/99 | <=15% | 84 | 26.19% | $-34.87 |
| EURUSD | 92/99 | >15% | 8 | 12.50% | $-22.65 |
| GBPUSD | 91/98 | <=15% | 80 | 21.25% | $-88.51 |
| GBPUSD | 91/98 | >15% | 11 | 27.27% | $-5.87 |
| USDJPY | 83/90 | <=15% | 82 | 25.61% | $-57.26 |
| USDJPY | 83/90 | >15% | 1 | 100.00% | $8.29 |

Missing exact-time joins are excluded from this feature table, not treated as passing signals. The new native test checks the actual pre-send quote, which can differ from this earlier signal-check spread.

## Rejected and unavailable signal evidence

The baseline logs contain 145 EURUSD, 135 GBPUSD and 173 USDJPY EMA blocks. All accepted trades already passed the closed H1 EMA rule; rejected signals have no realized outcome, so they cannot be classified as avoided losers or missed winners. No spread or minimum-volume rejection occurred in this baseline. No-cross candles are not logged individually.

Signal candle bodies, close placement, and exact regime features are not persisted with every rejected signal. Their effect is unknown without a dedicated chronological bar reconstruction. Direction results change by window, and the explicitly tested GBPUSD-short filter failed; the same old direction patterns do not justify another exclusion.
