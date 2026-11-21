# Session clock and autumn range checks

`InpZoneA=0` is **ORB_SERVER**, not a city. Its 08:00 label remains 08:00 broker-server time. InpBrokerUTCMinutes=120 is the **standard** offset; InpBrokerDST=1 is **ORB_DST_EU**, adding 60 minutes during EU DST. ORB_Common.mqh uses the last Sunday in March/October at 01:00 UTC. This is an explicit rule, not inferred from the PC clock or tester TimeGMT.

| Date/season, under configured EU broker rule | Broker offset | SERVER 08:00 in UTC | In London | NY 09:30 in server time |
| --- | --- | --- | --- | --- |
| Summer / 24 October 2026 | +03:00 | 05:00 | 06:00 BST | 16:30 |
| 25–31 October 2026 | +02:00 | 06:00 | 06:00 GMT | 15:30 |
| From 1 November 2026 | +02:00 | 06:00 | 06:00 GMT | 16:30 |

The 08:00 server anchor therefore remains **06:00 London local time** in both seasons with these aligned EU/London rules. It is two hours before an 08:00 London-local anchor; it does not shift relative to London in this configuration. The US change affects New York conversion, including the disabled Session B, but does not shift the default SERVER anchor. These values were executed through the actual shared clock functions; see [CLOCK_UNIT lines](UNIT_actual_experts.log).

[Headway's published 2025 notice](https://hw.online/company-news/metatrader-server-time-changes-due-to-the-wintertime-shift/) explicitly says its server moved GMT+3 → GMT+2 on the European 26 October change, before the US change on 2 November. [GOV.UK](https://www.gov.uk/when-do-the-clocks-change) lists 25 October for the 2026 UK change; [NIST](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst) lists 1 November for the 2026 US change. The 2026 broker transitions have **not happened yet** at this validation's 22 October local date; the mapping above is the configured projection, corroborated by the broker's 2025 notice, not an observation of future server ticks.

Default schedule remains range **[08:00,08:30)**, cutoff **12:00**, session end **17:00**, all in SERVER time. Empty InpExitTime parses to the sentinel −1 and ORB_MakeWindow uses the session end, so the default hard exit is **17:00**, not 00:00. No anchor, input or time code was changed.

## Actual unchanged ORB_Range_Check execution

The installed Navigator script was run for both requested symbols on all four requested dates, ORB_SERVER, 08:00, 30 minutes, +120 standard and EU DST. Its printed results match independently exported broker M1 and M5 **chart series**. Each case has 30 contiguous M1 bars and six M5 bars; all eight highs/lows and window labels match.

| Symbol | 2025 date | Server window | M1 / M5 bars | High | Low | Mismatch |
| --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 2025-10-24 | 08:00–08:30 | 30 / 6 | 1.16084 | 1.16026 | None |
| EURUSD | 2025-10-27 | 08:00–08:30 | 30 / 6 | 1.16318 | 1.16257 | None |
| EURUSD | 2025-10-31 | 08:00–08:30 | 30 / 6 | 1.15738 | 1.15669 | None |
| EURUSD | 2025-11-03 | 08:00–08:30 | 30 / 6 | 1.15377 | 1.15341 | None |
| USDJPY | 2025-10-24 | 08:00–08:30 | 30 / 6 | 153.034 | 152.889 | None |
| USDJPY | 2025-10-27 | 08:00–08:30 | 30 / 6 | 153.141 | 152.978 | None |
| USDJPY | 2025-10-31 | 08:00–08:30 | 30 / 6 | 154.096 | 153.886 | None |
| USDJPY | 2025-11-03 | 08:00–08:30 | 30 / 6 | 154.23 | 154.102 | None |

2025 conversions: 24 October SERVER08 = 05 UTC; 27/31 October and 3 November = 06 UTC. NY09:30 maps 16:30 / 15:30 / 15:30 / 16:30 server respectively, across the EU/US mismatch week. SERVER ranges remain at 08:00 on all dates, as intended by that enum.

[Actual Experts output](diagnostic_experts.log), [machine-readable comparisons](range_results.json), [Experts screenshot](autumn_experts_screen.png). The per-symbol `ranges/` folders retain each M1/M5 CSV and reference/verified JSON. This is a numeric comparison with the chart's underlying broker bars, **not a claimed manual crosshair measurement**. The historical broker bar labels contain no independent UTC feed; agreement alone cannot prove the UTC offset. The published broker rule supplies that corroboration.
