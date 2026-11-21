# Headway-Demo server offset from real bars

**The sampled server follows EU DST: UTC+2 in winter and UTC+3 in summer.** This agrees with InpBrokerUTCMinutes=120 and InpBrokerDST=ORB_DST_EU (1).

The independent event is the regular US equity session: [Nasdaq's rulebook](https://listingcenter.nasdaq.com/assets/RuleBook/Nasdaq/rules/Nasdaq%20Equity%201.html) defines 09:30–16:00 Eastern. Actual AAPL CFD M1 bars from this same Headway-Demo server begin one minute after that open and end with the minute preceding the exchange close. UTC event times use Python IANA America/New_York, independently of ORB_Common.mqh. The offset is inferred from **last M1 bar end − exchange close UTC**, so the broker's one-minute opening delay is not mistaken for an extra minute of UTC offset.

| Date | 09:30 NY in UTC | First AAPL M1, server | Last M1 ends, server | 16:00 NY in UTC | Inferred offset |
| --- | --- | --- | --- | --- | --- |
| 2025-03-07 | 14:30 | 16:31 | 23:00 | 21:00 | UTC+2 |
| 2025-03-10 | 13:30 | 15:31 | 22:00 | 20:00 | UTC+2 |
| 2025-03-28 | 13:30 | 15:31 | 22:00 | 20:00 | UTC+2 |
| 2025-03-31 | 13:30 | 16:31 | 23:00 | 20:00 | UTC+3 |
| 2025-07-22 | 13:30 | 16:31 | 23:00 | 20:00 | UTC+3 |
| 2025-10-24 | 13:30 | 16:31 | 23:00 | 20:00 | UTC+3 |
| 2025-10-27 | 13:30 | 15:31 | 22:00 | 20:00 | UTC+2 |
| 2025-10-31 | 13:30 | 15:31 | 22:00 | 20:00 | UTC+2 |
| 2025-11-03 | 14:30 | 16:31 | 23:00 | 21:00 | UTC+2 |
| 2025-12-03 | 14:30 | 16:31 | 23:00 | 21:00 | UTC+2 |

Examples:

* **Summer, 22 July 2025:** last M1 is 22:59 server, ending 23:00. US equity close is 20:00 UTC. Offset **+180 minutes**. First bar is 16:31 server versus 13:30 UTC exchange open, reflecting the broker's one-minute delay.
* **Winter, 3 December 2025:** last M1 ends 23:00 server; equity close is 21:00 UTC. Offset **+120 minutes**. First bar is 16:31 server versus 14:30 UTC open.
* **Spring rule discrimination:** offset stays +120 on 10/28 March after the US change, then becomes +180 on 31 March after the EU change.
* **Autumn rule discrimination:** offset drops to +120 on 27 October while the US is still on DST, and stays +120 after 2 November. Thus this is the EU rule, not the US rule.

[Headway's March 2025 company notice](https://hw.online/company-news/trading-hours-change-from-march-9/) says the server changes to GMT+3 after 30 March, while US-linked instrument hours move earlier during the intervening weeks. [Its October 2025 company notice](https://hw.online/company-news/metatrader-server-time-changes-due-to-the-wintertime-shift/) says the server changes GMT+3 → GMT+2 on 26 October and lists US-stock hours 15:31–22:00, then 16:31–23:00 after the US change. Those notices corroborate the observed bars.

[Raw daily AAPL M1 exports](broker_event_bars/), [event calculations](server_offset_events.json), and [current live tick/UTC probe](current_time_probe.json) are retained. The live FX/metals probe also shows server labels approximately three hours ahead of actual UTC, allowing for a few seconds of tick age. All numeric broker labels are kept as wall-clock labels; a timezone suffix used by Python to hold those numbers is not treated as proof that a server label is UTC.

This is a minute-resolution inference from a broker CFD's exchange-linked session edges, supported by the published policy and live summer probe. It is not an independent exchange-by-exchange tick-feed audit or observation of future 2026 clock changes.
