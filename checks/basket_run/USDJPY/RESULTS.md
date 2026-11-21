# USDJPY: PASS observed mechanics

Actually run: installed frozen ORB_EA, magic 26021103, M5, Model 4 real ticks, 22 July–20 October 2026 inclusive, $993 USD, 1:1000, nonvisual. All 76 actual inputs match the saved preset; only magic and verbosity differ from production defaults. Percentage sizing remains 0.5%. Dates and historical timestamps below are broker wall-clock labels. Native report: [USDJPY.htm](USDJPY.htm).

History: **100% real ticks**, 17,940 bars, 18,511,959 ticks; 65 days with D1 history, 65 eligible weekdays; 65 complete ranges. Missing M1 windows: 0 logged rejections. Report quality is the native metric, not a guarantee of one bar per minute.

| Measured result | Count |
| --- | --- |
| Trades | 41 |
| Net wins / losses / exactly zero net | 16 / 20 / 5 |
| Break-even stop moves / BE-stop exits | 23 / 7 |
| Hard exits / daily-loss closes | 2 / 0 |
| EMA / spread / minimum-lot rejections | 74 / 0 / 0 |
| Weekday / other filter rejections | 0 / 0 |
| Recorded ticks audited while positions open | 1,119,648 |

Rejection counts are first failing filters at confirmed candidate crossings, not rejected trading days. Range coverage skips are separate. Later filters/sizing are not reached when an earlier filter rejects. BE-stop exits are identified from a moved entry stop; spread/gaps can leave a small net loss, so they are not the same as zero-net trades.

| Broker specification | Value |
| --- | --- |
| Exact name / Market Watch | USDJPY / selected |
| Digits / point / tick size | 3 / 0.001 / 0.001 |
| Tick value profit / loss USD (snapshot) | 0.6323470826667342 / 0.6323870714787108 |
| Contract / minimum / step / maximum lot | 100000.0 / 0.01 / 0.01 / 100.0 |
| Stops / freeze (points) | 0 / 0 |
| Calculation mode / margin currency | 0 / USD |
| Current margin at minimum lot, buy / sell USD | 1.0 / 1.0 |

Margin/tick values above describe the recorded current broker environment. USDJPY tick value changes with conversion quotes. Historical risk audit uses historical conversion. Crypto mode 5 ignores headline leverage; separate margin rates may apply. Full snapshots and timestamps are in `symbol_specification.json` and `sizing_margin_example.json`.

The unchanged 40-point spread cap is **0.04000 price units**, 45.98% of the median observed opening range (0.08700). Candidate spread checks: 115; min/median/max 9.0 / 10.0 / 30.0 points; 0 spread rejections. These are measurements, not a proposal to change the cap.

| Verification | Result |
| --- | --- |
| Initial SL risk within percentage budget | PASS: 41 checked |
| SL and TP on every exposure-opening order | PASS: 41/41 |
| Exact 2R TP from actual entry | PASS: 41/41 |
| BE once, never loosening, at first recorded 1R tick | PASS: 23 moves; all 41 trades checked |
| Hard exit at first available tick at/after 17:00 | PASS: 2 observed |
| No entry after 12:00 / second entry in session | PASS: 41 entries checked |
| Closed M5 fresh crossing / correct range SL | PASS: 41 checked |
| No execution errors or failed broker retcodes | PASS: none observed |
| No minimum-lot sizing blocks | PASS: zero |
| Range diagnostic / M1 / M5 comparison | PASS: 8/8 match; any data rejections listed below |
| Daily-loss guard / consecutive-loss guard naturally triggered | NOT EXERCISED |

Closing orders reduce exposure and legitimately do not establish a new SL/TP. The protection check applies to every opening order, not to closing requests. No production fix was made.

Range checks used the actual installed `ORB_Range_Check` script: four dates across the test period plus 6/9 March outside the period, bracketing the US DST change. Additional New York 09:30 checks map to broker 16:30 before and 15:30 after that change. Default SERVER 08:00 remains 08:00. July–October 20 contains no US DST transition. Printed output and independent broker M1/M5 CSVs are under `ranges/`.

| Date | Zone/start | Broker start | High | Low | Result |
| --- | --- | --- | --- | --- | --- |
| 2026-07-22 | ORB_SERVER 08:00 | 08:00 | 163.189 | 163.16 | MATCH |
| 2026-08-20 | ORB_SERVER 08:00 | 08:00 | 158.68 | 158.533 | MATCH |
| 2026-09-15 | ORB_SERVER 08:00 | 08:00 | 154.91 | 154.671 | MATCH |
| 2026-10-20 | ORB_SERVER 08:00 | 08:00 | 158.253 | 158.154 | MATCH |
| 2026-03-06 | ORB_SERVER 08:00 | 08:00 | 157.906 | 157.774 | MATCH |
| 2026-03-09 | ORB_SERVER 08:00 | 08:00 | 158.646 | 158.365 | MATCH |
| 2026-03-06 | ORB_NEW_YORK 09:30 | 16:30 | 158.016 | 157.642 | MATCH |
| 2026-03-09 | ORB_NEW_YORK 09:30 | 15:30 | 158.455 | 158.194 | MATCH |

Sizing illustration from recorded crossing 2026.08.10 09:15:00, selected by range width nearest the median: high 158.387, low 158.3; buy entry 158.427, SL 158.3, 2R target 158.68100. On fixed illustration equity $993 the risk budget is $4.965; minimum-lot SL loss $0.80, raw lots 0.06206250, downward-rounded 0.06. The EA sizing formula returns 0.06 lots with mathematical initial SL risk $4.81. Recorded spread 10 points; spread filter passes. This illustration does not bypass any filter in the actual test. Current-environment margin estimate for the rounded size: 6.0 USD; this is not a historical margin replay.

Lot distribution: 0.09: 3 trades, 0.11: 3 trades, 0.05: 2 trades, 0.03: 6 trades, 0.07: 7 trades, 0.13: 1 trades, 0.12: 2 trades, 0.14: 1 trades, 0.06: 8 trades, 0.08: 3 trades, 0.04: 2 trades, 0.02: 2 trades, 0.1: 1 trades.

Ten sample trades (or all, if fewer); dollar risk is the initial SL estimate before gaps/fees/slippage. Intended budget varies with each standalone run's equity.

| Entry broker time | Side/lots | Entry / SL / TP | SL distance | Budget / SL risk USD | Exit reason |
| --- | --- | --- | --- | --- | --- |
| 2026.07.23 10:05:00 | buy 0.09 | 163.169 / 163.081 / 163.345 | 8.80 pips | 4.9650 / 4.8565 | TP |
| 2026.07.28 10:50:00 | buy 0.11 | 163.805 / 163.734 / 163.947 | 7.10 pips | 5.0146 / 4.7699 | TP |
| 2026.07.29 09:00:00 | buy 0.05 | 163.51 / 163.352 / 163.826 | 15.80 pips | 5.0629 / 4.8362 | TP |
| 2026.07.30 09:00:00 | buy 0.09 | 163.554 / 163.462 / 163.738 | 9.20 pips | 5.1111 / 5.0654 | TP |
| 2026.07.31 09:05:00 | sell 0.03 | 160.498 / 160.748 / 159.998 | 25.00 pips | 5.1625 / 4.6657 | BE stop |
| 2026.08.05 09:40:00 | sell 0.07 | 157.6 / 157.714 / 157.372 | 11.40 pips | 5.1623 / 5.0598 | Initial SL |
| 2026.08.06 08:45:00 | sell 0.13 | 157.719 / 157.78 / 157.597 | 6.10 pips | 5.1370 / 5.0260 | Initial SL |
| 2026.08.07 09:00:00 | sell 0.12 | 158.331 / 158.395 / 158.203 | 6.40 pips | 5.1118 / 4.8486 | Initial SL |
| 2026.08.11 09:20:02 | buy 0.14 | 159.24 / 159.185 / 159.35 | 5.50 pips | 5.0873 / 4.8371 | Initial SL |
| 2026.10.12 10:05:01 | buy 0.07 | 158.447 / 158.332 / 158.677 | 11.50 pips | 5.1901 / 5.0843 | ORB|TIMEEXIT |

P&L for reference only: net 61.96 USD; profit factor 1.71; maximum equity drawdown 40.92 (3.95%); win rate 21 (51.22%); average win/loss 7.09 / -4.35 USD. These values were not used to choose symbols, settings or strategy changes.

Cannot verify here: live broker fills/requotes/slippage; outages or actual chart detach/restart; disabled news filter; disabled partial/trailing; historical changes to broker contract/margin permissions. Crypto zero-trade runs cannot verify crypto order protection, BE, time exit or absence of swap on a crypto position. All recorded forex swaps were zero only if shown in `deals.csv`; no promise is made for future rollover charges.

