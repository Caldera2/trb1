# ETHUSD: NOT EXERCISED: zero trades; sizing arithmetic FAIL

<!-- crypto-addendum -->
**Research only, not tradable on this account.** Latest trade mode: CLOSEONLY. The separate ETH spread-off diagnostic had 120 close-only rejections; baseline counts below are unchanged. See [crypto review](../CRYPTO_REVIEW.md).

<!-- end-crypto-addendum -->

Actually run: installed frozen ORB_EA, magic 26021105, M5, Model 4 real ticks, 22 July–20 October 2026 inclusive, $993 USD, 1:1000, nonvisual. All 76 actual inputs match the saved preset; only magic and verbosity differ from production defaults. Percentage sizing remains 0.5%. Dates and historical timestamps below are broker wall-clock labels. Native report: [ETHUSD.htm](ETHUSD.htm).

**Separate read-only sizing arithmetic FAIL:** 58 hypothetical cases exceeded the budget beyond half-cent cash rounding while their current margin estimate fit. These are not actual signals/orders or filter rejections. Actual native trades remain zero. See [bug evidence](../BUG_REPORT.md); no fix was applied.

History: **100% real ticks**, 26,202 bars, 7,236,884 ticks; 91 days with D1 history, 65 eligible weekdays; 76 complete ranges. Missing M1 windows: 15 logged rejections. Report quality is the native metric, not a guarantee of one bar per minute.

| Measured result | Count |
| --- | --- |
| Trades | 0 |
| Net wins / losses / exactly zero net | 0 / 0 / 0 |
| Break-even stop moves / BE-stop exits | 0 / 0 |
| Hard exits / daily-loss closes | 0 / 0 |
| EMA / spread / minimum-lot rejections | 0 / 204 / 0 |
| Weekday / other filter rejections | 32 / 0 |
| Recorded ticks audited while positions open | 0 |

Rejection counts are first failing filters at confirmed candidate crossings, not rejected trading days. Range coverage skips are separate. Later filters/sizing are not reached when an earlier filter rejects. BE-stop exits are identified from a moved entry stop; spread/gaps can leave a small net loss, so they are not the same as zero-net trades.

**Broker restriction:** current trade mode is CLOSEONLY. Quotes/history exist, but the current account cannot open new positions in this exact symbol. No mode override or substitute was used.

| Broker specification | Value |
| --- | --- |
| Exact name / Market Watch | ETHUSD / selected |
| Digits / point / tick size | 2 / 0.01 / 0.01 |
| Tick value profit / loss USD (snapshot) | 0.01 / 0.01 |
| Contract / minimum / step / maximum lot | 1.0 / 0.01 / 0.01 / 100.0 |
| Stops / freeze (points) | 0 / 0 |
| Calculation mode / margin currency | 5 / ETH |
| Current margin at minimum lot, buy / sell USD | 0.06 / 0.06 |

Margin/tick values above describe the recorded current broker environment. USDJPY tick value changes with conversion quotes. Historical risk audit uses historical conversion. Crypto mode 5 ignores headline leverage; separate margin rates may apply. Full snapshots and timestamps are in `symbol_specification.json` and `sizing_margin_example.json`.

The unchanged 40-point spread cap is **0.40000 price units**, 4.73% of the median observed opening range (8.45000). Candidate spread checks: 204; min/median/max 465.0 / 486.0 / 718.0 points; 204 spread rejections. No order mechanics were exercised; spread filtering occurs before EMA, sizing and margin. These are measurements, not a proposal to change the cap.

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
| 2026-07-22 | ORB_SERVER 08:00 | 30 | 1936.63 / 1921.31 | 1936.63 / 1921.31 |
| 2026-08-20 | ORB_SERVER 08:00 | 30 | 2256.48 / 2249.13 | 2256.48 / 2249.13 |
| 2026-09-15 | ORB_SERVER 08:00 | 30 | 2493.55 / 2477.89 | 2493.55 / 2477.89 |
| 2026-10-20 | ORB_SERVER 08:00 | 30 | 2413.47 / 2406.09 | 2413.47 / 2406.09 |
| 2026-03-06 | ORB_SERVER 08:00 | 30 | 2071.14 / 2062.3 | 2071.14 / 2062.3 |
| 2026-03-09 | ORB_SERVER 08:00 | 30 | 2011.49 / 1997.65 | 2011.49 / 1997.65 |
| 2026-03-06 | ORB_NEW_YORK 09:30 | 30 | 2013.63 / 1971.08 | 2013.63 / 1971.08 |
| 2026-03-09 | ORB_NEW_YORK 09:30 | 30 | 2029.29 / 2007.02 | 2029.29 / 2007.02 |

Sizing illustration from recorded crossing 2026.10.19 08:35:01, selected by range width nearest the median: high 2429.05, low 2420.71; buy entry 2434.52, SL 2420.71, 2R target 2462.14000. On fixed illustration equity $993 the risk budget is $4.965; minimum-lot SL loss $0.14, raw lots 0.35464286, downward-rounded 0.35. The EA sizing formula returns 0.35 lots with mathematical initial SL risk $4.83. Recorded spread 474 points; spread filter rejects. This illustration does not bypass any filter in the actual test. Current-environment margin estimate for the rounded size: 2.13 USD; this is not a historical margin replay.

Lot distribution: none.

No sample trades exist. Orders/deals exports are retained with headers; the Deals table contains the initial deposit only.

P&L for reference only: net 0.00 USD; profit factor 0.00; maximum equity drawdown 0.00 (0.00%); win rate 0 (0.00%); average win/loss 0.00 / 0.00 USD. These values were not used to choose symbols, settings or strategy changes.

With zero trades, profit factor, win rate and average trade statistics are undefined; native zero values above are display placeholders.

Cannot verify here: live broker fills/requotes/slippage; outages or actual chart detach/restart; disabled news filter; disabled partial/trailing; historical changes to broker contract/margin permissions. Crypto zero-trade runs cannot verify crypto order protection, BE, time exit or absence of swap on a crypto position. All recorded forex swaps were zero only if shown in `deals.csv`; no promise is made for future rollover charges.

Timestamped coverage anomalies (safe range skips):

```text
2026.07.25 08:30:02   ORB [ETHUSD / 26021105] ORB|0|20260725 M1 coverage 29/30 (history unavailable or missing minutes)
2026.07.26 08:30:09   ORB [ETHUSD / 26021105] ORB|0|20260726 M1 coverage 29/30 (history unavailable or missing minutes)
2026.08.01 08:30:00   ORB [ETHUSD / 26021105] ORB|0|20260801 M1 coverage 29/30 (history unavailable or missing minutes)
2026.08.08 08:30:02   ORB [ETHUSD / 26021105] ORB|0|20260808 M1 coverage 26/30 (history unavailable or missing minutes)
2026.08.09 08:30:01   ORB [ETHUSD / 26021105] ORB|0|20260809 M1 coverage 26/30 (history unavailable or missing minutes)
2026.08.11 08:30:02   ORB [ETHUSD / 26021105] ORB|0|20260811 M1 coverage 27/30 (history unavailable or missing minutes)
2026.08.15 08:30:03   ORB [ETHUSD / 26021105] ORB|0|20260815 M1 coverage 26/30 (history unavailable or missing minutes)
2026.08.16 08:30:20   ORB [ETHUSD / 26021105] ORB|0|20260816 M1 coverage 27/30 (history unavailable or missing minutes)
2026.08.30 08:30:29   ORB [ETHUSD / 26021105] ORB|0|20260830 M1 coverage 29/30 (history unavailable or missing minutes)
2026.09.13 08:30:07   ORB [ETHUSD / 26021105] ORB|0|20260913 M1 coverage 26/30 (history unavailable or missing minutes)
2026.09.26 08:30:07   ORB [ETHUSD / 26021105] ORB|0|20260926 M1 coverage 29/30 (history unavailable or missing minutes)
2026.09.27 08:30:43   ORB [ETHUSD / 26021105] ORB|0|20260927 M1 coverage 29/30 (history unavailable or missing minutes)
2026.10.04 08:30:58   ORB [ETHUSD / 26021105] ORB|0|20261004 M1 coverage 26/30 (history unavailable or missing minutes)
2026.10.10 08:30:00   ORB [ETHUSD / 26021105] ORB|0|20261010 M1 coverage 29/30 (history unavailable or missing minutes)
2026.10.11 08:30:29   ORB [ETHUSD / 26021105] ORB|0|20261011 M1 coverage 29/30 (history unavailable or missing minutes)
```

First spread rejection:

```text
2026.07.22 08:40:00   ORB [ETHUSD / 26021105] BLOCK spread points actual=485.00 max=40.00
```
