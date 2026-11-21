# One-week EA Journal and filter isolation — 21 October 2026

The EA initializes, builds the opening ranges and reaches **armed**. It detects valid closed-candle crossings. On the observed October 14 crossings, weekday, spread and EMA checks all pass, then order sizing rejects volume below the broker's minimum. This evidence identifies a risk-sizing constraint; it does not establish a breakout or initialization bug.

No EA/include code, compiled programs or source defaults were changed. Only Strategy Tester inputs changed between the runs described below. Deposit, risk percentage, stop rules and lot sizing remained unchanged.

## Actual EA Journal

Read [the complete one-week EA Journal](baseline_EA_Journal.txt), [the October 14 excerpt](2026-10-14_EA_Journal.txt), or [the full raw agent log including inputs](baseline_verbose_agent.log). These are actual MT5 output, extracted from the successful visual run. The full-week plain-text file contains **55 EA lines**. The [visual screenshot](oct14_panel.png) shows **armed**, the high/low lines and the Journal's passing filters followed by the sizing rejection.

Representative October 14 output, with only the repeated EA identity prefix omitted here:

```text
2026.10.14 08:30:00 ORB|0|20261014 range high=4165.95 low=4156.89 server [2026.10.14 08:00,2026.10.14 08:30)
2026.10.14 08:50:00 PASS session weekday
2026.10.14 08:50:00 PASS spread points
2026.10.14 08:50:00 PASS closed higher-timeframe EMA
2026.10.14 08:50:00 ORB|0|20261014 confirmed close crossing SHORT
2026.10.14 08:50:00 BLOCK risk-sized volume below broker minimum; never round risk upward
```

The same three filters pass at **09:25**, followed by another confirmed short crossing and the same minimum-lot block.

The README's maximum verbosity is **2**. Verbosity **1 already includes rejection decisions**; level 2 adds passes for evaluated filters. This visual run used 2, confirmed by the actual inputs printed in the raw log.

## Period and isolation runs

All runs cover **12–16 October 2026 inclusive**, five trading days. The tester end date is **17 October 00:00 exclusive**, so Friday is included. Symbol XAUUSD, M5, every tick based on real ticks, deposit **994 USD**, leverage 1:1000, risk **0.5%**, no optimization. The visual baseline processed **2,691,984 ticks and 1,375 M5 bars**, ending at **994.00 USD**. Each isolation run uses the same period and data.

| Tester input change, besides verbosity 2 | Trades | Minimum-lot blocks | EMA blocks | Spread blocks |
|---|---:|---:|---:|---:|
| Baseline: source defaults | 0 | 5 | 6 | 0 |
| Spread filter off only | 0 | 5 | 6 | 0 |
| EMA filter off only | 0 | 11 | 0 | 0 |
| Weekday filter off only | 0 | 5 | 6 | 0 |
| EMA, spread, weekday and hard exit off together | 0 | 11 | 0 | 0 |

The isolation runs are nonvisual; the baseline is visual. The actual inputs of every completed run are checked against its explicit 76-input preset. The native isolation reports show **100% real ticks**, **zero trades** and **zero deals**. All five opening ranges complete in every run. These counts are logged events, not unique days. See [machine-readable comparisons](analysis.json).

Disabling these four switches does **not** disable the minimum-volume and risk checks in `CalculateOrder`. Therefore zero trades with those switches off does not, by itself, establish a bug in the core crossing logic. Here all 11 crossings reach the minimum-lot rejection once EMA filtering is disabled.

Native reports and raw journals:

- Spread off: [report](spread_off.htm), [agent log](spread_off_agent.log), [tester Journal](spread_off_tester.log).
- EMA off: [report](ema_off.htm), [agent log](ema_off_agent.log), [tester Journal](ema_off_tester.log).
- Weekday off: [report](weekday_off.htm), [agent log](weekday_off_agent.log), [tester Journal](weekday_off_tester.log).
- All four switches off: [report](all_requested_off.htm), [agent log](all_requested_off_agent.log), [tester Journal](all_requested_off_tester.log).

## Why sizing rejects the October 14 signals

The following values were independently read from the broker's historical ticks at the first tick of each signal bar. `order_calc_profit` calculates the minimum-lot SL loss using the broker's contract specification. This audit submits no orders. See [the numerical audit](oct14_tick_and_sizing_audit.json).

| Server time | Bid / Ask | Spread | Short SL | Loss at 0.01 lot | Available risk | Raw lot size |
|---|---|---:|---:|---:|---:|---:|
| 14 October 08:50 | 4156.16 / 4156.53 | 37 points | 4165.95 | $9.79 | $4.97 | 0.00507661 |
| 14 October 09:25 | 4155.11 / 4155.47 | 36 points | 4165.95 | $10.84 | $4.97 | 0.00458487 |

The broker minimum and volume step are **0.01 lot**. Both calculated volumes round down to **0.00** at that step. Rounding up to 0.01 would exceed the selected risk budget, so the unchanged EA rejects the order before sending a trade request. This explains the absence of order/deal records and broker execution retcodes for these crossings.

Across all **11** evaluated crossings in the week, actual first-tick spreads were **34–37 points** ($0.34–$0.37 on this two-digit symbol). All 11 passed the 40-point spread check. All 11 minimum-lot losses were greater than $4.97. [Every crossing's spread, close, stop and sizing calculation](all_crossing_spreads_and_sizing.csv). Raising the spread cap would not remove these sizing rejections in this week.

## October 14 session trace

The times below follow the actual source logic, corroborated by range and crossing logs and the visual panel. State assignments themselves are not individually printed by this unchanged EA.

1. `InpZoneA=0` is **ORB_SERVER**, so session clock inputs map directly to broker time.
2. Before 08:00, the session is waiting. From 08:00 it builds the range over `[08:00,08:30)`, excluding the 08:30 candle.
3. At **08:30**, complete M1 data produces high **4165.95**, low **4156.89**. The state becomes **armed**. The visual panel and lines confirm this state.
4. A signal candle must begin at or after 08:30 and close beyond the range plus the **0.10** buffer. The earliest eligible confirmation is 08:35. At **08:50**, the 08:45–08:50 candle has closed at **4156.19**, below the buffered lower boundary **4156.79**. The EA prints the passing checks, confirmed short crossing and sizing block above.
5. At **09:25**, another short crossing passes the same checks and is blocked by sizing.
6. At **12:00**, the entry deadline is reached and the session becomes done for new entries.
7. The session end and hard exit are **17:00**. There is no open position to close in this run.

An empty `InpExitTime` is handled correctly in this code: `g_exit` starts at **-1**; empty text bypasses HH:MM parsing; `ORB_MakeWindow` uses the session end when `exit_min < 0`. Thus `exit_time=17:00` and `EntryDeadline=min(12:00,17:00)=12:00`. [Read-only source trace](2026-10-14_source_trace.json).

## Errors and remaining limits

The first visual launch encountered **tester agent authorization error** before EA initialization. Retrying authorized the local agent and the visual run completed successfully. [Launcher Journal excerpt](launcher_journal.log). This transient launcher failure is separate from the successful EA run and its sizing decisions.

No EA initialization errors or trade execution retcodes were found in the successful runs. Since no positions opened, SL/TP placement on actual fills, break-even modification and time exits with an open position remain untested. No strategy fix or increase in risk was made to force trades.

At completion, tester inputs were restored to the baseline preset with **verbosity 2**, all original filters and hard exit enabled, and visual mode on. No additional test was started. The tester Journal was left visible. The demo still had **994.04 USD** balance/equity, no open positions and no pending orders. Hash comparisons confirmed all three workspace and installed source files were unchanged from the preceding checks. [Source integrity and final account observations](source_integrity_and_account.json).
