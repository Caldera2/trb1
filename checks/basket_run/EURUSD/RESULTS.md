# EURUSD: PASS observed mechanics

Actually run: installed frozen ORB_EA, magic 26021101, M5, Model 4 real ticks, 22 July–20 October 2026 inclusive, $993 USD, 1:1000, nonvisual. All 76 actual inputs match the saved preset; only magic and verbosity differ from production defaults. Percentage sizing remains 0.5%. Dates and historical timestamps below are broker wall-clock labels. Native report: [EURUSD.htm](EURUSD.htm).

History: **100% real ticks**, 18,706 bars, 6,803,321 ticks; 65 days with D1 history, 65 eligible weekdays; 64 complete ranges. Missing M1 windows: 1 logged rejections. Report quality is the native metric, not a guarantee of one bar per minute.

| Measured result | Count |
| --- | --- |
| Trades | 47 |
| Net wins / losses / exactly zero net | 18 / 26 / 3 |
| Break-even stop moves / BE-stop exits | 23 / 5 |
| Hard exits / daily-loss closes | 2 / 0 |
| EMA / spread / minimum-lot rejections | 72 / 0 / 0 |
| Weekday / other filter rejections | 0 / 0 |
| Recorded ticks audited while positions open | 394,216 |

Rejection counts are first failing filters at confirmed candidate crossings, not rejected trading days. Range coverage skips are separate. Later filters/sizing are not reached when an earlier filter rejects. BE-stop exits are identified from a moved entry stop; spread/gaps can leave a small net loss, so they are not the same as zero-net trades.

| Broker specification | Value |
| --- | --- |
| Exact name / Market Watch | EURUSD / selected |
| Digits / point / tick size | 5 / 1e-05 / 1e-05 |
| Tick value profit / loss USD (snapshot) | 1.0 / 1.0 |
| Contract / minimum / step / maximum lot | 100000.0 / 0.01 / 0.01 / 100.0 |
| Stops / freeze (points) | 0 / 0 |
| Calculation mode / margin currency | 0 / EUR |
| Current margin at minimum lot, buy / sell USD | 1.12 / 1.12 |

Margin/tick values above describe the recorded current broker environment. USDJPY tick value changes with conversion quotes. Historical risk audit uses historical conversion. Crypto mode 5 ignores headline leverage; separate margin rates may apply. Full snapshots and timestamps are in `symbol_specification.json` and `sizing_margin_example.json`.

The unchanged 40-point spread cap is **0.00040 price units**, 96.39% of the median observed opening range (0.00042). Candidate spread checks: 119; min/median/max 7.0 / 8.0 / 13.0 points; 0 spread rejections. These are measurements, not a proposal to change the cap.

| Verification | Result |
| --- | --- |
| Initial SL risk within percentage budget | PASS: 47 checked |
| SL and TP on every exposure-opening order | PASS: 47/47 |
| Exact 2R TP from actual entry | PASS: 47/47 |
| BE once, never loosening, at first recorded 1R tick | PASS: 23 moves; all 47 trades checked |
| Hard exit at first available tick at/after 17:00 | PASS: 2 observed |
| No entry after 12:00 / second entry in session | PASS: 47 entries checked |
| Closed M5 fresh crossing / correct range SL | PASS: 47 checked |
| No execution errors or failed broker retcodes | PASS: none observed |
| No minimum-lot sizing blocks | PASS: zero |
| Range diagnostic / M1 / M5 comparison | PASS: 8/8 match; any data rejections listed below |
| Daily-loss guard / consecutive-loss guard naturally triggered | NOT EXERCISED |

Closing orders reduce exposure and legitimately do not establish a new SL/TP. The protection check applies to every opening order, not to closing requests. No production fix was made.

Range checks used the actual installed `ORB_Range_Check` script: four dates across the test period plus 6/9 March outside the period, bracketing the US DST change. Additional New York 09:30 checks map to broker 16:30 before and 15:30 after that change. Default SERVER 08:00 remains 08:00. July–October 20 contains no US DST transition. Printed output and independent broker M1/M5 CSVs are under `ranges/`.

| Date | Zone/start | Broker start | High | Low | Result |
| --- | --- | --- | --- | --- | --- |
| 2026-07-22 | ORB_SERVER 08:00 | 08:00 | 1.14095 | 1.14069 | MATCH |
| 2026-08-20 | ORB_SERVER 08:00 | 08:00 | 1.16775 | 1.16731 | MATCH |
| 2026-09-15 | ORB_SERVER 08:00 | 08:00 | 1.15375 | 1.1534 | MATCH |
| 2026-10-20 | ORB_SERVER 08:00 | 08:00 | 1.12344 | 1.12317 | MATCH |
| 2026-03-06 | ORB_SERVER 08:00 | 08:00 | 1.1609 | 1.16017 | MATCH |
| 2026-03-09 | ORB_SERVER 08:00 | 08:00 | 1.15686 | 1.15512 | MATCH |
| 2026-03-06 | ORB_NEW_YORK 09:30 | 16:30 | 1.15737 | 1.15531 | MATCH |
| 2026-03-09 | ORB_NEW_YORK 09:30 | 15:30 | 1.15871 | 1.15698 | MATCH |

Sizing illustration from recorded crossing 2026.09.24 08:45:00, selected by range width nearest the median: high 1.13845, low 1.13804; sell entry 1.13788, SL 1.13845, 2R target 1.13674. On fixed illustration equity $993 the risk budget is $4.965; minimum-lot SL loss $0.57, raw lots 0.08710526, downward-rounded 0.08. The EA sizing formula returns 0.08 lots with mathematical initial SL risk $4.56. Recorded spread 9 points; spread filter passes. This illustration does not bypass any filter in the actual test. Current-environment margin estimate for the rounded size: 9.1 USD; this is not a historical margin replay.

Lot distribution: 0.05: 7 trades, 0.08: 10 trades, 0.07: 9 trades, 0.13: 1 trades, 0.09: 5 trades, 0.1: 3 trades, 0.11: 5 trades, 0.12: 1 trades, 0.06: 3 trades, 0.04: 3 trades.

Ten sample trades (or all, if fewer); dollar risk is the initial SL estimate before gaps/fees/slippage. Intended budget varies with each standalone run's equity.

| Entry broker time | Side/lots | Entry / SL / TP | SL distance | Budget / SL risk USD | Exit reason |
| --- | --- | --- | --- | --- | --- |
| 2026.07.27 09:05:00 | buy 0.05 | 1.14098 / 1.14011 / 1.14272 | 8.70 pips | 4.9650 / 4.3500 | Initial SL |
| 2026.07.29 09:10:01 | sell 0.08 | 1.13949 / 1.1401 / 1.13827 | 6.10 pips | 4.9432 / 4.8800 | TP |
| 2026.07.31 09:05:04 | buy 0.07 | 1.15101 / 1.15034 / 1.15235 | 6.70 pips | 4.9924 / 4.6900 | BE stop |
| 2026.08.03 09:00:00 | buy 0.07 | 1.15362 / 1.15297 / 1.15492 | 6.50 pips | 4.9924 / 4.5500 | Initial SL |
| 2026.08.04 10:20:01 | buy 0.07 | 1.15112 / 1.15047 / 1.15242 | 6.50 pips | 4.9690 / 4.5500 | Initial SL |
| 2026.08.05 09:40:00 | buy 0.05 | 1.15386 / 1.15296 / 1.15566 | 9.00 pips | 4.9459 / 4.5000 | Initial SL |
| 2026.08.06 09:05:00 | buy 0.07 | 1.15492 / 1.15425 / 1.15626 | 6.70 pips | 4.9234 / 4.6900 | Initial SL |
| 2026.08.10 08:55:00 | buy 0.08 | 1.15535 / 1.1548 / 1.15645 | 5.50 pips | 4.8999 / 4.4000 | BE stop |
| 2026.08.12 10:00:00 | buy 0.08 | 1.15359 / 1.15301 / 1.15475 | 5.80 pips | 4.8995 / 4.6400 | TP |
| 2026.10.12 11:10:01 | sell 0.04 | 1.11945 / 1.12066 / 1.11703 | 12.10 pips | 5.1552 / 4.8400 | ORB|TIMEEXIT |

P&L for reference only: net 50.15 USD; profit factor 1.44; maximum equity drawdown 46.58 (4.50%); win rate 21 (44.68%); average win/loss 7.85 / -4.41 USD. These values were not used to choose symbols, settings or strategy changes.

Cannot verify here: live broker fills/requotes/slippage; outages or actual chart detach/restart; disabled news filter; disabled partial/trailing; historical changes to broker contract/margin permissions. Crypto zero-trade runs cannot verify crypto order protection, BE, time exit or absence of swap on a crypto position. All recorded forex swaps were zero only if shown in `deals.csv`; no promise is made for future rollover charges.

Timestamped coverage anomalies (safe range skips):

```text
2026.09.08 08:30:00   ORB [EURUSD / 26021101] ORB|0|20260908 M1 coverage 29/30 (history unavailable or missing minutes)
```
