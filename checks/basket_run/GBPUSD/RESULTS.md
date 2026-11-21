# GBPUSD: PASS observed mechanics; hard exit not exercised

Actually run: installed frozen ORB_EA, magic 26021102, M5, Model 4 real ticks, 22 July–20 October 2026 inclusive, $993 USD, 1:1000, nonvisual. All 76 actual inputs match the saved preset; only magic and verbosity differ from production defaults. Percentage sizing remains 0.5%. Dates and historical timestamps below are broker wall-clock labels. Native report: [GBPUSD.htm](GBPUSD.htm).

History: **100% real ticks**, 18,688 bars, 8,983,900 ticks; 65 days with D1 history, 65 eligible weekdays; 63 complete ranges. Missing M1 windows: 2 logged rejections. Report quality is the native metric, not a guarantee of one bar per minute.

| Measured result | Count |
| --- | --- |
| Trades | 49 |
| Net wins / losses / exactly zero net | 11 / 30 / 8 |
| Break-even stop moves / BE-stop exits | 22 / 11 |
| Hard exits / daily-loss closes | 0 / 0 |
| EMA / spread / minimum-lot rejections | 66 / 2 / 0 |
| Weekday / other filter rejections | 0 / 0 |
| Recorded ticks audited while positions open | 461,415 |

Rejection counts are first failing filters at confirmed candidate crossings, not rejected trading days. Range coverage skips are separate. Later filters/sizing are not reached when an earlier filter rejects. BE-stop exits are identified from a moved entry stop; spread/gaps can leave a small net loss, so they are not the same as zero-net trades.

| Broker specification | Value |
| --- | --- |
| Exact name / Market Watch | GBPUSD / selected |
| Digits / point / tick size | 5 / 1e-05 / 1e-05 |
| Tick value profit / loss USD (snapshot) | 1.0 / 1.0 |
| Contract / minimum / step / maximum lot | 100000.0 / 0.01 / 0.01 / 100.0 |
| Stops / freeze (points) | 0 / 0 |
| Calculation mode / margin currency | 0 / GBP |
| Current margin at minimum lot, buy / sell USD | 1.34 / 1.34 |

Margin/tick values above describe the recorded current broker environment. USDJPY tick value changes with conversion quotes. Historical risk audit uses historical conversion. Crypto mode 5 ignores headline leverage; separate margin rates may apply. Full snapshots and timestamps are in `symbol_specification.json` and `sizing_margin_example.json`.

The unchanged 40-point spread cap is **0.00040 price units**, 78.43% of the median observed opening range (0.00051). Candidate spread checks: 117; min/median/max 7.0 / 8.0 / 81.0 points; 2 spread rejections. These are measurements, not a proposal to change the cap.

| Verification | Result |
| --- | --- |
| Initial SL risk within percentage budget | PASS: 49 checked |
| SL and TP on every exposure-opening order | PASS: 49/49 |
| Exact 2R TP from actual entry | PASS: 49/49 |
| BE once, never loosening, at first recorded 1R tick | PASS: 22 moves; all 49 trades checked |
| Hard exit at first available tick at/after 17:00 | NOT EXERCISED: no position survived to 17:00 |
| No entry after 12:00 / second entry in session | PASS: 49 entries checked |
| Closed M5 fresh crossing / correct range SL | PASS: 49 checked |
| No execution errors or failed broker retcodes | PASS: none observed |
| No minimum-lot sizing blocks | PASS: zero |
| Range diagnostic / M1 / M5 comparison | PASS: 8/8 match; any data rejections listed below |
| Daily-loss guard / consecutive-loss guard naturally triggered | NOT EXERCISED |

Closing orders reduce exposure and legitimately do not establish a new SL/TP. The protection check applies to every opening order, not to closing requests. No production fix was made.

Range checks used the actual installed `ORB_Range_Check` script: four dates across the test period plus 6/9 March outside the period, bracketing the US DST change. Additional New York 09:30 checks map to broker 16:30 before and 15:30 after that change. Default SERVER 08:00 remains 08:00. July–October 20 contains no US DST transition. Printed output and independent broker M1/M5 CSVs are under `ranges/`.

| Date | Zone/start | Broker start | High | Low | Result |
| --- | --- | --- | --- | --- | --- |
| 2026-07-22 | ORB_SERVER 08:00 | 08:00 | 1.33851 | 1.33816 | MATCH |
| 2026-08-20 | ORB_SERVER 08:00 | 08:00 | 1.36112 | 1.36049 | MATCH |
| 2026-09-15 | ORB_SERVER 08:00 | 08:00 | 1.34856 | 1.34823 | MATCH |
| 2026-10-20 | ORB_SERVER 08:00 | 08:00 | 1.33357 | 1.33321 | MATCH |
| 2026-03-06 | ORB_SERVER 08:00 | 08:00 | 1.33596 | 1.33523 | MATCH |
| 2026-03-09 | ORB_SERVER 08:00 | 08:00 | 1.33403 | 1.33198 | MATCH |
| 2026-03-06 | ORB_NEW_YORK 09:30 | 16:30 | 1.33516 | 1.33285 | MATCH |
| 2026-03-09 | ORB_NEW_YORK 09:30 | 15:30 | 1.33825 | 1.33634 | MATCH |

Sizing illustration from recorded crossing 2026.08.04 09:15:01, selected by range width nearest the median: high 1.3426, low 1.34209; buy entry 1.34284, SL 1.34209, 2R target 1.34434. On fixed illustration equity $993 the risk budget is $4.965; minimum-lot SL loss $0.75, raw lots 0.06620000, downward-rounded 0.06. The EA sizing formula returns 0.06 lots with mathematical initial SL risk $4.50. Recorded spread 10 points; spread filter passes. This illustration does not bypass any filter in the actual test. Current-environment margin estimate for the rounded size: 8.06 USD; this is not a historical margin replay.

Lot distribution: 0.09: 2 trades, 0.06: 12 trades, 0.04: 8 trades, 0.1: 2 trades, 0.02: 1 trades, 0.07: 9 trades, 0.05: 11 trades, 0.08: 2 trades, 0.03: 2 trades.

Ten sample trades (or all, if fewer); dollar risk is the initial SL estimate before gaps/fees/slippage. Intended budget varies with each standalone run's equity.

| Entry broker time | Side/lots | Entry / SL / TP | SL distance | Budget / SL risk USD | Exit reason |
| --- | --- | --- | --- | --- | --- |
| 2026.07.22 08:45:01 | sell 0.09 | 1.33798 / 1.33851 / 1.33692 | 5.30 pips | 4.9650 / 4.7700 | Initial SL |
| 2026.07.23 09:40:04 | sell 0.06 | 1.33787 / 1.33863 / 1.33635 | 7.60 pips | 4.9384 / 4.5600 | BE stop |
| 2026.07.27 10:05:00 | sell 0.04 | 1.33444 / 1.33553 / 1.33226 | 10.90 pips | 4.9384 / 4.3600 | TP |
| 2026.07.29 09:25:00 | sell 0.10 | 1.32949 / 1.32998 / 1.32851 | 4.90 pips | 4.9825 / 4.9000 | Initial SL |
| 2026.07.30 09:15:00 | sell 0.02 | 1.3336 / 1.33554 / 1.32972 | 19.40 pips | 4.9580 / 3.8800 | Initial SL |
| 2026.07.31 09:10:00 | buy 0.04 | 1.34546 / 1.34436 / 1.34766 | 11.00 pips | 4.9384 / 4.4000 | Initial SL |
| 2026.08.03 08:45:01 | buy 0.07 | 1.34768 / 1.34699 / 1.34906 | 6.90 pips | 4.9165 / 4.8300 | Initial SL |
| 2026.08.04 09:15:01 | buy 0.06 | 1.34284 / 1.34209 / 1.34434 | 7.50 pips | 4.8923 / 4.5000 | TP |
| 2026.08.05 09:05:00 | buy 0.06 | 1.34582 / 1.34504 / 1.34738 | 7.80 pips | 4.9373 / 4.6800 | Initial SL |
| 2026.08.06 08:50:01 | buy 0.06 | 1.34624 / 1.34553 / 1.34766 | 7.10 pips | 4.9139 / 4.2600 | Initial SL |

P&L for reference only: net -27.16 USD; profit factor 0.78; maximum equity drawdown 56.18 (5.58%); win rate 19 (38.78%); average win/loss 5.09 / -4.13 USD. These values were not used to choose symbols, settings or strategy changes.

Cannot verify here: live broker fills/requotes/slippage; outages or actual chart detach/restart; disabled news filter; disabled partial/trailing; historical changes to broker contract/margin permissions. Crypto zero-trade runs cannot verify crypto order protection, BE, time exit or absence of swap on a crypto position. All recorded forex swaps were zero only if shown in `deals.csv`; no promise is made for future rollover charges.

Timestamped coverage anomalies (safe range skips):

```text
2026.09.08 08:30:00   ORB [GBPUSD / 26021102] ORB|0|20260908 M1 coverage 28/30 (history unavailable or missing minutes)
2026.10.08 08:30:01   ORB [GBPUSD / 26021102] ORB|0|20261008 M1 coverage 29/30 (history unavailable or missing minutes)
```

First spread rejection:

```text
2026.09.11 09:00:00   ORB [GBPUSD / 26021102] BLOCK spread points actual=81.00 max=40.00
```
