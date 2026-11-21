# Fixed 0.01-lot mechanics check — 21 October 2026

**The requested mechanics checks passed in this tester run.** The EA opened **47 trades**, all with an opposite-range SL and an exact 2R TP. All **21 trades that reached 1R** moved their SL to entry once. The single position still open at the hard exit closed at **17:00**. There were no entries after the cutoff or repeated entries in a session, and no execution errors or rejected modifications.

This was a mechanics test using fixed volume, deliberately bypassing percentage-risk sizing. The recorded profit/loss statistics are included for traceability and were not used to assess profitability or choose parameters. EA code and source defaults were unchanged.

## Configuration and coverage

| Setting | Actual test value |
|---|---|
| Period | 22 July–20 October 2026 inclusive |
| Tester dates | 2026.07.22 to 2026.10.21, end exclusive |
| Symbol / timeframe | XAUUSD / M5 |
| Model | Every tick based on real ticks |
| History quality / ticks | **100% real ticks / 37,629,891** |
| Trading days / completed ranges | **65 / 65** |
| M5 bars | 17,845 |
| Deposit / leverage | 994.00 USD / 1:1000 |
| Input change | **InpSizing: 0 → 1** |
| Fixed volume | 0.01 lot, its source default |
| Other EA inputs | All **75** match their source defaults, including verbosity **1** |
| Session / range / cutoff / exit | Broker 08:00 / 30 minutes / 12:00 / 17:00 |
| Stops / target / break-even | Opposite range / 2R / enabled at 1R |
| Other position controls | Partial off, trailing off; default daily-loss guard remains on |

The run completed in visual mode. MT5's Skip-to control accelerated rendering while the tester still processed all ticks. The native report and raw agent log confirm successful completion. The effective tester deposit was 994.00 USD; the demo account remains at 994.04 USD.

[Native MT5 report, including Orders and Deals](fixed_001_report.htm) · [exact input preset](fixed_001_defaults.set) · [complete EA Journal](EA_Journal.txt) · [raw agent log](fixed_visual_agent.log) · [tester launcher/completion Journal](fixed_tester_journal.log).

## Mechanics verification

| Requirement | Evidence and result |
|---|---|
| SL and TP on every opening order | **47/47** opening Orders rows contain both; fill prices were matched to Deals. |
| Correct SL boundary | **47/47**: buy SL equals the day's range low; sell SL equals its range high. |
| Correct 2R target | **47/47**: distance from actual entry fill to TP is exactly twice the initial SL distance. |
| Closed-candle crossing | **47/47** confirmed against independent broker M5 candles, including the preceding close and 0.10 buffer. |
| Break-even after 1R | **21/21** eligible trades: the successful SL change matches the first historical tick reaching 1R to the Journal's one-second resolution. Long triggers use Bid; short triggers use Ask. |
| One break-even change per eligible trade | Exactly **one** successful modification on each of those 21 positions; none on the other 26, which never reached 1R before exit. |
| Stops never move against the trade | All changes tightened the SL to the actual entry price. No SL was loosened; original TP stayed unchanged. |
| Hard time exit | **1**: 8 September, order/deal 53, at **17:00:00**. Fill 4395.86 equals the Ask of the first available 17:00 tick, timestamp 17:00:00.002. |
| No entries after cutoff | **0** at or after 12:00. Actual entry times ranged from 08:35 to 10:40. |
| One trade per session | **47** distinct session tags; no tag has more than one entry. No overlapping positions. |
| No position carried past the hard exit | All 47 positions closed by 17:00 of their entry day. |
| Errors / rejected modifications | **0** found in the completed run's agent log. |

The verification reconstructed all 47 positions from the exported **94 orders and 94 trading deals**. The Deals CSV also includes the initial deposit row, for **95 rows** in that export. The separate audit examined **2,564,317 historical ticks** across the positions' lifetimes, plus the M5 confirmation candles.

All Orders and Deals: [orders.csv](orders.csv), [deals.csv](deals.csv). Per-trade checks and first-1R quotes: [trade_mechanics_audit.csv](trade_mechanics_audit.csv). Full reconstructed records: [trades.json](trades.json), [mechanics_analysis.json](mechanics_analysis.json). [Independent time-exit tick check](time_exit_and_account_check.json).

## Trade-count reconciliation and exits

There were **47 traded days out of 65**. All **18 days without an entry** had logged EMA rejections; one also had spread rejections. The complete run logged **52 EMA blocks** and **2 spread blocks**. Some occur on days that later traded, so these are rejection-event counts rather than missed-day counts. After a fill, the default one-trade limit prevents further entries that session. [Dates without entry and their logged reasons](days_without_entry.json).

| Exit type | Trades |
|---|---:|
| Original SL | 24 |
| TP | 10 |
| SL after break-even modification | 10 |
| Default daily equity-loss guard | 2 |
| Hard time exit | 1 |
| **Total** | **47** |

The unchanged **2% daily-loss guard** closed trades on **25 August** and **3 September**, before their original stops. These were expected protective market closes. The fixed-lot input bypasses percentage sizing; it does not disable that guard.

## Sample entry orders and entry deals

Times are broker-server labels. Order and Deal IDs below come from the native tables. The entry order and entry deal happen to share the same ID in these examples.

| Date / entry time | Order / deal | Side | Volume | Actual fill | Original SL | Original TP |
|---|---|---|---:|---:|---:|---:|
| 5 August 08:35:00 | 18 / 18 | Buy | 0.01 | 4144.15 | 4135.17 | 4162.11 |
| 25 August 09:10:00 | 42 / 42 | Buy | 0.01 | 4648.20 | 4623.56 | 4697.48 |
| 8 September 08:55:00 | 52 / 52 | Sell | 0.01 | 4419.38 | 4437.48 | 4383.18 |
| 14 October 08:50:00 | 86 / 86 | Sell | 0.01 | 4156.16 | 4165.95 | 4136.58 |

## Corresponding modifications and exit deals

| Entry ID | Break-even change | Exit order / deal | Exit time | Actual exit fill | Exit reason |
|---|---|---|---|---:|---|
| 18 | 08:38:36 → SL 4144.15 | 19 / 19 | 5 August 08:46:32 | 4162.26 | TP 4162.11 triggered |
| 42 | None; did not reach 1R | 43 / 43 | 25 August 11:00:42 | 4629.22 | Daily equity-loss guard |
| 52 | 09:20:10 → SL 4419.38 | 53 / 53 | 8 September **17:00:00** | 4395.86 | Hard time exit |
| 86 | 09:01:29 → SL 4156.16 | 87 / 87 | 14 October 09:08:21 | 4156.18 | Break-even SL triggered |

The native Orders table records `Price=0.00` for these market requests. The actual executed entry/exit prices above come from **Deals**, corroborated by the agent's fill records. Closing orders reduce the existing position and have blank SL/TP fields. Protection checks apply to all **opening** orders.

A stop set at entry does not guarantee a zero-currency result: the October 14 buy-to-close filled at 4156.18 after its short SL at 4156.16 triggered. This is a quote/fill difference, and the stop itself was installed at the correct entry price.

Review exact selected table rows in [sample_orders.csv](sample_orders.csv) and [sample_deals.csv](sample_deals.csv), with [matching Journal excerpts](sample_journal.log). [Visual trade and stop example](visual_started.png); [completed visual run](visual_finished.png).

## Recorded statistics — mechanics test only

| Native report field | Value |
|---|---:|
| Total trades / trading deals | 47 / 94 |
| Net P/L / final balance | -56.93 USD / 937.07 USD |
| Profit factor | 0.81 |
| Winning / losing trades | 13 / 34 |
| Win rate | 27.66% |
| Average win / average loss | 18.87 USD / -8.89 USD |
| Maximum equity drawdown | 91.49 USD (9.19%) |

These are the unchanged tester's recorded figures, not a basis for selecting a real risk setup. No parameter search, risk increase, stop-rule change or out-of-sample fitting was performed.

The demo account still has **994.04 USD** balance/equity, **no open positions and no pending orders**. [Source hash comparisons](source_integrity.json) confirm all three installed and workspace files remain unchanged. [Final native statistics screenshot](final_backtest_statistics.png). This establishes the requested mechanics under the tested data and execution model; live execution, restart recovery and notification delivery were not exercised.
