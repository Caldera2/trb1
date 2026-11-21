# SOLUSD: NOT EXERCISED: zero trades; sizing arithmetic FAIL

<!-- crypto-addendum -->
**Research only, not tradable on this account.** Latest trade mode: CLOSEONLY. No SOL order was attempted with default spread filtering; tester permission handling remains unexercised. See [crypto review](../CRYPTO_REVIEW.md).

<!-- end-crypto-addendum -->

Actually run: installed frozen ORB_EA, magic 26021106, M5, Model 4 real ticks, 22 July–20 October 2026 inclusive, $993 USD, 1:1000, nonvisual. All 76 actual inputs match the saved preset; only magic and verbosity differ from production defaults. Percentage sizing remains 0.5%. Dates and historical timestamps below are broker wall-clock labels. Native report: [SOLUSD.htm](SOLUSD.htm).

**Separate read-only sizing arithmetic FAIL:** 48 hypothetical cases exceeded the budget beyond half-cent cash rounding while their current margin estimate fit. These are not actual signals/orders or filter rejections. Actual native trades remain zero. See [bug evidence](../BUG_REPORT.md); no fix was applied.

History: **100% real ticks**, 26,196 bars, 3,899,075 ticks; 91 days with D1 history, 65 eligible weekdays; 75 complete ranges. Missing M1 windows: 16 logged rejections. Report quality is the native metric, not a guarantee of one bar per minute.

| Measured result | Count |
| --- | --- |
| Trades | 0 |
| Net wins / losses / exactly zero net | 0 / 0 / 0 |
| Break-even stop moves / BE-stop exits | 0 / 0 |
| Hard exits / daily-loss closes | 0 / 0 |
| EMA / spread / minimum-lot rejections | 0 / 167 / 0 |
| Weekday / other filter rejections | 30 / 0 |
| Recorded ticks audited while positions open | 0 |

Rejection counts are first failing filters at confirmed candidate crossings, not rejected trading days. Range coverage skips are separate. Later filters/sizing are not reached when an earlier filter rejects. BE-stop exits are identified from a moved entry stop; spread/gaps can leave a small net loss, so they are not the same as zero-net trades.

**Broker restriction:** current trade mode is CLOSEONLY. Quotes/history exist, but the current account cannot open new positions in this exact symbol. No mode override or substitute was used.

| Broker specification | Value |
| --- | --- |
| Exact name / Market Watch | SOLUSD / selected |
| Digits / point / tick size | 2 / 0.01 / 0.01 |
| Tick value profit / loss USD (snapshot) | 0.1 / 0.1 |
| Contract / minimum / step / maximum lot | 10.0 / 0.01 / 0.01 / 100.0 |
| Stops / freeze (points) | 0 / 0 |
| Calculation mode / margin currency | 5 / SOL |
| Current margin at minimum lot, buy / sell USD | 0.55 / 0.54 |

Margin/tick values above describe the recorded current broker environment. USDJPY tick value changes with conversion quotes. Historical risk audit uses historical conversion. Crypto mode 5 ignores headline leverage; separate margin rates may apply. Full snapshots and timestamps are in `symbol_specification.json` and `sizing_margin_example.json`.

The unchanged 40-point spread cap is **0.40000 price units**, 72.73% of the median observed opening range (0.55000). Candidate spread checks: 167; min/median/max 131.0 / 132.0 / 142.0 points; 167 spread rejections. No order mechanics were exercised; spread filtering occurs before EMA, sizing and margin. These are measurements, not a proposal to change the cap.

| Verification | Result |
| --- | --- |
| Initial SL risk within percentage budget | NOT EXERCISED |
| SL and TP on every exposure-opening order | NOT EXERCISED |
| Exact 2R TP from actual entry | NOT EXERCISED |
| BE once, never loosening, at first recorded 1R tick | NOT EXERCISED |
| Hard exit at first available tick at/after 17:00 | NOT EXERCISED: no position survived to 17:00 |
| No entry after 12:00 / second entry in session | NOT EXERCISED: zero entries |
| Closed M5 fresh crossing / correct range SL | NOT EXERCISED |
| No execution errors or failed broker retcodes | No runtime errors observed; order requests NOT EXERCISED |
| No minimum-lot sizing blocks | NOT EXERCISED: sizing not reached on accepted entries |
| Range diagnostic / M1 / M5 comparison | NOT RUN: further native diagnostics stopped after sizing defect; bar references only |
| Daily-loss guard / consecutive-loss guard naturally triggered | NOT EXERCISED |

Closing orders reduce exposure and legitimately do not establish a new SL/TP. The protection check applies to every opening order, not to closing requests. No production fix was made.

Read-only bar references were extracted after the stop; the actual crypto diagnostic script was not run. These do not verify shared-include output.

| Date | Zone/start | M1 bars | M1 high/low | M5 high/low |
| --- | --- | --- | --- | --- |
| 2026-07-22 | ORB_SERVER 08:00 | 30 | 78.07 / 77.51 | 78.07 / 77.51 |
| 2026-08-20 | ORB_SERVER 08:00 | 30 | 85.07 / 84.81 | 85.07 / 84.81 |
| 2026-09-15 | ORB_SERVER 08:00 | 30 | 101.31 / 100.58 | 101.31 / 100.58 |
| 2026-10-20 | ORB_SERVER 08:00 | 30 | 105.27 / 104.77 | 105.27 / 104.77 |
| 2026-03-06 | ORB_SERVER 08:00 | 30 | 87.96 / 87.66 | 87.96 / 87.66 |
| 2026-03-09 | ORB_SERVER 08:00 | 30 | 84.3 / 83.69 | 84.3 / 83.69 |
| 2026-03-06 | ORB_NEW_YORK 09:30 | 30 | 85.37 / 83.95 | 85.37 / 83.95 |
| 2026-03-09 | ORB_NEW_YORK 09:30 | 30 | 85.69 / 84.66 | 85.69 / 84.66 |

Sizing illustration from recorded crossing 2026.08.27 08:50:00, selected by range width nearest the median: high 101.37, low 100.82; buy entry 103.01, SL 100.82, 2R target 107.39000. On fixed illustration equity $993 the risk budget is $4.965; minimum-lot SL loss $0.22, raw lots 0.22568182, downward-rounded 0.22. The EA sizing formula returns 0.22 lots with mathematical initial SL risk $4.82. Recorded spread 133 points; spread filter rejects. This illustration does not bypass any filter in the actual test. Current-environment margin estimate for the rounded size: 11.33 USD; this is not a historical margin replay.

Lot distribution: none.

No sample trades exist. Orders/deals exports are retained with headers; the Deals table contains the initial deposit only.

P&L for reference only: net 0.00 USD; profit factor 0.00; maximum equity drawdown 0.00 (0.00%); win rate 0 (0.00%); average win/loss 0.00 / 0.00 USD. These values were not used to choose symbols, settings or strategy changes.

With zero trades, profit factor, win rate and average trade statistics are undefined; native zero values above are display placeholders.

Cannot verify here: live broker fills/requotes/slippage; outages or actual chart detach/restart; disabled news filter; disabled partial/trailing; historical changes to broker contract/margin permissions. Crypto zero-trade runs cannot verify crypto order protection, BE, time exit or absence of swap on a crypto position. All recorded forex swaps were zero only if shown in `deals.csv`; no promise is made for future rollover charges.

Timestamped coverage anomalies (safe range skips):

```text
2026.07.24 08:30:01   ORB [SOLUSD / 26021106] ORB|0|20260724 M1 coverage 28/30 (history unavailable or missing minutes)
2026.07.25 08:31:22   ORB [SOLUSD / 26021106] ORB|0|20260725 M1 coverage 25/30 (history unavailable or missing minutes)
2026.07.26 08:30:11   ORB [SOLUSD / 26021106] ORB|0|20260726 M1 coverage 27/30 (history unavailable or missing minutes)
2026.07.27 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260727 M1 coverage 29/30 (history unavailable or missing minutes)
2026.08.01 08:30:01   ORB [SOLUSD / 26021106] ORB|0|20260801 M1 coverage 24/30 (history unavailable or missing minutes)
2026.08.08 08:30:02   ORB [SOLUSD / 26021106] ORB|0|20260808 M1 coverage 26/30 (history unavailable or missing minutes)
2026.08.09 08:30:51   ORB [SOLUSD / 26021106] ORB|0|20260809 M1 coverage 28/30 (history unavailable or missing minutes)
2026.08.10 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260810 M1 coverage 29/30 (history unavailable or missing minutes)
2026.08.11 08:30:03   ORB [SOLUSD / 26021106] ORB|0|20260811 M1 coverage 26/30 (history unavailable or missing minutes)
2026.08.14 08:30:04   ORB [SOLUSD / 26021106] ORB|0|20260814 M1 coverage 29/30 (history unavailable or missing minutes)
2026.08.15 08:30:00   ORB [SOLUSD / 26021106] ORB|0|20260815 M1 coverage 26/30 (history unavailable or missing minutes)
2026.08.16 08:30:32   ORB [SOLUSD / 26021106] ORB|0|20260816 M1 coverage 27/30 (history unavailable or missing minutes)
2026.08.17 08:30:03   ORB [SOLUSD / 26021106] ORB|0|20260817 M1 coverage 27/30 (history unavailable or missing minutes)
2026.08.30 08:30:18   ORB [SOLUSD / 26021106] ORB|0|20260830 M1 coverage 28/30 (history unavailable or missing minutes)
2026.09.13 08:30:02   ORB [SOLUSD / 26021106] ORB|0|20260913 M1 coverage 26/30 (history unavailable or missing minutes)
2026.10.04 08:30:01   ORB [SOLUSD / 26021106] ORB|0|20261004 M1 coverage 29/30 (history unavailable or missing minutes)
```

First spread rejection:

```text
2026.07.22 09:05:00   ORB [SOLUSD / 26021106] BLOCK spread points actual=133.00 max=40.00
```
