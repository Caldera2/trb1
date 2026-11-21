# Native regression results

All four required regressions passed their sizing/mechanics checks. Actual tester presets and all 76 inputs were verified from the resulting native log. Forex tests used M5, **Every tick based on real ticks (Model 4)**, $993 USD, 1:1000, zero simulated latency, percentage sizing 0.5%, verbosity 2, original distinct magics 26021101/102/103, 22 July–20 October inclusive (ToDate 21 October, exclusive). All other inputs match the frozen defaults. Every run reports 100% real ticks. No optimisation was performed.

| Symbol | Old → new trades | Lot changes | Old → new net $ | New mean ratio | New max ratio | Over budget |
| --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 47 → 47 | 0 | 50.15 → 50.15 | 93.9851% | 99.8635% | 0 |
| GBPUSD | 49 → 49 | 0 | -27.16 → -27.16 | 91.3373% | 99.8904% | 0 |
| USDJPY | 41 → 41 | 1 | 61.96 → 61.24 | 93.6138% | 99.9262% | 0 |

There are **137 sizing log lines for 137 accepted entries**. Each logged budget, final volume and full-volume native loss matches the corresponding entry and independent API audit. Every entry time/direction/price, initial SL/TP, exit time/fill/reason and BE modification time/count matches the saved forex baseline. There were no entry/modify/close errors.

## Every difference

Only **USDJPY 19 August 08:35** changes volume: 0.06 → **0.07**. Entry SELL 159.211, SL 159.325, TP 158.983; equity $1002.74, budget **$5.0137**. The old minimum-lot native loss $0.72 implies $72/lot and floors the lot to 0.06. A large-volume estimate removes that conservative cent effect: the new native full-volume check is **$5.01**, ratio **99.9262%**, and permits 0.07. It closes at the same original SL/time; the loss changes −$4.29 → **−$5.01**. This is the entire $0.72 net difference.

All later USDJPY equity/budgets consequently use $0.72 less equity / $0.0036 less risk budget. No later lot-step boundary changes. [Per-trade comparison, including every later budget](REGRESSION_all_137_trades.csv). EURUSD and GBPUSD have no lot, fill or P/L difference. Summed standalone forex net becomes **+$84.23**, versus +$84.95. This sum does not replace the old tick-level portfolio drawdown reconstruction; no new combined-portfolio drawdown was computed.

Skip counts are unchanged, including pre-existing incomplete-range days (EURUSD one, GBPUSD two, USDJPY none):

| Symbol | EMA | Spread | Min lot | Weekday | Other |
| --- | --- | --- | --- | --- | --- |
| EURUSD | 72 | 0 | 0 | 0 | 0 |
| GBPUSD | 66 | 2 | 0 | 0 | 0 |
| USDJPY | 74 | 0 | 0 | 0 | 0 |

## Fixed-lot gold regression

The earlier 47-trade gold preset used a **$994** deposit and verbosity **1**, fixed mode `InpSizing=1`, 0.01 lot, original magic 26021001. That exact preset/deposit was reused so this is comparable with the old gold test. M5 real ticks, same inclusive dates, **37,629,891 ticks**, 17,845 bars, 65 complete ranges. All 47 opening/closing fills, initial SL/TP, volumes, per-trade P/L, BE modification times and counts match. **21** once-only BE moves, **one** 17:00 time exit, **two** daily-equity guard closes, net **−$56.93**, 52 EMA / 2 spread blocks; no execution errors. No new entry after cutoff or second entry per session.

The old gold report predates the existing forex-stage close-reason tags: the current guard/time-close comments contain `ORB|DAILYLOSS` / `ORB|TIMEEXIT`. Those tags already exist in [the frozen pre-sizing source](before/ORB_EA.mq5); they were not introduced by this fix. Mechanics and cash results match. Fixed-lot P/L is retained only as a regression fingerprint.

Native reports and complete journals: [EURUSD](EURUSD/EURUSD.htm), [GBPUSD](GBPUSD/GBPUSD.htm), [USDJPY](USDJPY/USDJPY.htm), [XAUUSD](XAUUSD/XAUUSD.htm). Each folder contains Orders, Deals, actual input preset, agent/tester logs and the independent per-trade audit. [Summary data](REGRESSION_summary.json).
