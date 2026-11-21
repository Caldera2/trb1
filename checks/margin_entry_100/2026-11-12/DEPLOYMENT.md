# Demo deployment — $100 entry-margin sizing

Completed **12 November 2026, 22:09 Lagos time** on demo account **5636781 / Headway-Demo**.

## Installed and verified

- Program: `ORB_EA_Margin` v1.04, installed separately; the original `ORB_EA` source and binary remain present and unchanged.
- SHA-256 of installed `.ex5`: `1853beb69c66949c82b734bf3de85beaabbb224b6f4857cbfbf32f574d2e742e`
- The three chart instances have 78 inputs each. Each has `InpSizing=2`, `InpEntryMargin=100.0`, its existing magic, and every other captured input matching the pre-install values.
- EURUSD M5 — magic `26021201`; GBPUSD M5 — `26021202`; USDJPY H1 — `26021203` (signal timeframe remains M5).
- Existing Algo permissions remained enabled. The global Algo Trading button was not toggled.
- Broker logs show the explicit broker offset and `ENTRY MARGIN MODE: 100.00 USD per entry` on all three instances.
- Account before and after: balance/equity **$1,108.90**, connected, **0 positions and 0 pending orders**. No order was forced.
- Equity logger continued writing after deployment.
- The new build refuses non-demo accounts outside Strategy Tester and requires a USD account.

## Backtests

Separate single-symbol tests used $1,000 starting balance, 1:1000 leverage, M5 real ticks, 22 July–20 October 2026. They are **not** a combined three-pair portfolio test.

| Pair | Trades | Net | Profit factor | Max equity drawdown | Ending balance | Planned SL loss range | Worst closed trade |
|---|---:|---:|---:|---:|---:|---:|---:|
| EURUSD | 124 | $930.54 | 1.27 | 59.44% | $1,930.54 | $28.05–$113.03 | -$112.14 |
| GBPUSD | 64 | -$955.48 | 0.61 | 96.31% | $44.52 | $29.93–$143.56 | -$144.30 |
| USDJPY | 109 | $545.42 | 1.12 | 50.97% | $1,545.42 | $29.91–$337.51 | -$337.51 |

**$100 is margin reserved as collateral, not the maximum loss.** The test stopped out for as much as $337.51 on one USDJPY trade, and the GBPUSD run nearly exhausted its $1,000 balance. The positive EURUSD and USDJPY totals do not offset the severe drawdowns or establish a reliable edge.

The existing demo settings were preserved: risk-percent input `0.45` (inactive in margin mode), EMA filter off, daily equity-loss limit disabled, entry cap unlimited, three-loss streak setting, and hold-losing-to-SL on. These settings permit repeated entries; this install did not add a daily-loss cap or an entry limit.

## Evidence

- `DEPLOYMENT.json` — terminal/account state, chart verification, hashes, initialization log lines and logger row.
- `activation/*_after.set` — exported post-install inputs for the three charts.
- `RESULTS.md`, `summary.csv`, `results.json` — tester results and sizing analysis.
- `builds.json`, `ORB_EA_Margin.compile.log`, `ORB_Margin_Test.compile.log`, `SOURCE.diff` — build and source evidence.
