# Range verification — 21 October 2026

Broker: Headway-Demo; XAUUSD, M5 chart; 30-minute range. Default session is 08:00 server time.

The installed `ORB_Range_Check` script was run from Navigator on the actual MT5 chart. Its Experts output was compared with independent M1/M5 history aggregation and the chart crosshair/status-bar readings for all six M5 candles. All extrema matched to the symbol's 0.01 price precision.

| Server date | High | Low | M1 bars | M5 bars | Crosshair match |
|---|---:|---:|---:|---:|---|
| 2026-03-06 | 5121.90 | 5108.79 | 30 | 6 | yes |
| 2026-03-09 | 5133.02 | 5117.56 | 30 | 6 | yes |
| 2026-07-22 | 4130.23 | 4123.46 | 30 | 6 | yes |
| 2026-10-20 | 4144.25 | 4132.16 | 30 | 6 | yes |

The interval `[08:00,08:30)` excludes the 08:30 candle. Chart screenshots, M1/M5 CSVs and `chart_crosshair_reference.json` preserve the observations. The script output is in `range_diagnostic_experts.log`.

## US DST transition

Additional diagnostic runs used New York 09:30 and broker standard UTC+120 minutes with EU DST. These matched independent M5 extrema:

| Session date | New York start | Broker interval | High | Low |
|---|---|---|---:|---:|
| 2026-03-06 | 09:30 | 16:30–17:00 | 5131.23 | 5082.25 |
| 2026-03-09 | 09:30 | 15:30–16:00 | 5109.66 | 5066.20 |

The US transition between these dates shifts the New York opening one hour earlier in broker time while Europe remains on standard time. The current observed broker offset is UTC+3. The standard UTC+2 and EU DST settings agree with [Headway's published server-time change notice](https://hw.online/company-news/metatrader-server-time-changes-due-to-the-wintertime-shift/).

MT5 initially capped accessible M1 history at 100,000 bars, producing incomplete March requests. The limit was raised to 500,000 and MT5 restarted; all four windows then had complete consecutive M1 coverage. The diagnostic inputs were restored to ORB_SERVER / 08:00 afterward.

The two-day visual tester displayed range lines at 4144.25 and 4132.16 on 20 October, matching the standalone diagnostic. See `screenshots/visual_smoke_second_range.png`.
