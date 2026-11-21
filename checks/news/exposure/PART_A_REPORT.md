# Part A — US 08:30 ET exposure in the frozen baseline

18 November 2026. Descriptive analysis only; 22 July–20 October 2026 inclusive.

**Nine of 137 trades (6.57%) were open at 15:30 broker, across eight dates. Three trades (2.19% of all trades) overlapped an 08:30 statistical-release day in the named BLS/BEA/Federal Reserve Board schedules. The nine trades eventually made +$46.94; the three release-day trades made +$15.51. These totals are not news-attributable profits and do not estimate a 15:00-exit variant.**

The sample contains relatively few positions at this particular clock window. That alone does not establish whether an earlier exit helps: much of their eventual profit was already floating beforehand, and the full 15:00 exit experiment has not run.

## Baseline and exposure summary

| Pair | Trades | Baseline net | Held 15:30 | % | Held trades eventual net | Held on named-release days | Those trades eventual net |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 47 | +50.15 | 3 | 6.38 | +20.51 | 1 | +12.18 |
| GBPUSD | 49 | -27.16 | 0 | 0.00 | +0.00 | 0 | +0.00 |
| USDJPY | 41 | +61.24 | 6 | 14.63 | +26.43 | 2 | +3.33 |
| COMBINED | 137 | +84.23 | 9 | 6.57 | +46.94 | 3 | +15.51 |

The saved final regression reconciles exactly to EURUSD **47 / +50.15**, GBPUSD **49 / −27.16**, USDJPY **41 / +61.24**, combined **137 / +84.23**. These are existing native runs, not newly executed controls. The older USDJPY +61.96 / combined +84.95 reconstruction was not used. Frozen research binary and all three frozen preset hashes matched before analysis; see [input_manifest.json](input_manifest.json).

## Every position held across 15:30

All times below are broker time. 'No named release' means no matching 08:30 statistical release in the defined agency scope; it does not mean no US news.

| Date | Pair / entry order | Side / lots | Entry | Exit | Eventual net | 08:30 named-source release |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-07-29 | USDJPY:6 | buy 0.05 | 09:00:00 | 15:57:04 | +9.64 | No named release |
| 2026-08-13 | USDJPY:20 | buy 0.05 | 09:10:00 | 15:49:11 | -4.65 | BLS: Producer Price Index for July 2026 |
| 2026-08-28 | USDJPY:36 | buy 0.08 | 11:55:00 | 15:57:22 | +0.00 | No named release |
| 2026-09-01 | EURUSD:42 | sell 0.07 | 09:30:00 | 17:00:00 | +0.77 | No named release |
| 2026-09-11 | EURUSD:52 | sell 0.06 | 10:50:01 | 15:30:01 | +12.18 | BLS: Consumer Price Index for August 2026; BLS: Real Earnings for August 2026 |
| 2026-09-18 | USDJPY:54 | buy 0.02 | 10:40:00 | 17:00:00 | +4.94 | No named release |
| 2026-10-12 | EURUSD:88 | sell 0.04 | 11:10:01 | 17:00:00 | +7.56 | No named release |
| 2026-10-12 | USDJPY:74 | buy 0.07 | 10:05:01 | 17:00:00 | +8.52 | No named release |
| 2026-10-14 | USDJPY:76 | buy 0.03 | 08:45:00 | 15:31:44 | +7.98 | BLS: Consumer Price Index for September 2026; BLS: Real Earnings for September 2026 |

## Tick-based unrealised P&L snapshots

USD, rounded to cents. A dash means the trade had already closed; it is not a zero profit. Snapshot quotes are the last recorded executable bid/ask at or before the exact instant. The 15:30 mark may consequently be the last pre-release quote, rather than the first tick after the release. Full statuses, milliseconds and quote ages are retained for all **137** trades in [part_a_all_137_trades.csv](part_a_all_137_trades.csv).

| Date / pair | 15:20 | 15:30 | 15:35 | 15:45 | 16:00 | Change 15:25→16:00 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-07-29 USDJPY | +7.57 | +7.88 | +7.69 | +8.24 | — | +2.01 |
| 2026-08-13 USDJPY | -0.31 | -1.73 | -1.85 | -2.10 | — | -4.43 |
| 2026-08-28 USDJPY | +1.70 | +0.90 | +1.45 | +1.40 | — | -0.95 |
| 2026-09-01 EURUSD | +6.65 | +6.93 | +7.21 | +7.28 | +6.30 | -0.07 |
| 2026-09-11 EURUSD | +6.42 | +3.78 | — | — | — | +6.90 |
| 2026-09-18 USDJPY | +4.84 | +5.41 | +4.40 | +4.86 | +2.82 | -2.85 |
| 2026-10-12 EURUSD | +5.48 | +7.60 | +7.44 | +5.68 | +7.36 | -0.04 |
| 2026-10-12 USDJPY | +6.75 | +8.30 | +8.34 | +7.81 | +8.69 | +0.35 |
| 2026-10-14 USDJPY | +3.14 | +1.42 | — | — | — | +4.84 |

For the interval change, a closed trade contributes its actual realised net, while an open trade contributes its floating P&L. This avoids discarding a TP or SL occurring during the interval. Trades closed before 15:25 have zero change over that interval.

| Scope | EURUSD | GBPUSD | USDJPY | Combined |
| --- | --- | --- | --- | --- |
| Trades held at 15:30 | +6.79 | +0.00 | -1.03 | +5.76 |
| All 137 baseline trades | +6.79 | +0.00 | +1.42 | +8.21 |

The three held trades on named-release days changed by **+7.31** from 15:25 to 16:00. Again, this is a time-window description, not a causal estimate.

## Ten largest adverse rolling five-minute changes while open

Windows are ranked by the most negative change in liquidatable USD P&L. Each start/end lies inside the open position. The nominal start is exactly five minutes before the end; the mark uses the latest prior quote, whose timestamp and age are in the CSV. This differs from a candle's high-to-low range, a stop-loss cash amount and a final trade loss.

| Date / pair / order | Nominal start | End | P&L change | Signed move, pips | Named-release day? |
| --- | --- | --- | --- | --- | --- |
| 2026-10-06 EURUSD:80 | 10:10:38.093 | 10:15:38.093 | -7.70 | -15.40 | Yes |
| 2026-09-24 EURUSD:68 | 09:01:18.423 | 09:06:18.423 | -5.92 | -7.40 | Yes |
| 2026-09-29 EURUSD:72 | 08:58:23.851 | 09:03:23.851 | -5.83 | -5.30 | No named release |
| 2026-08-25 USDJPY:32 | 11:19:50.912 | 11:24:50.912 | -5.64 | -10.00 | No named release |
| 2026-08-21 GBPUSD:38 | 08:58:28.225 | 09:03:28.225 | -5.34 | -8.90 | No named release |
| 2026-09-28 EURUSD:70 | 09:05:21.352 | 09:10:21.352 | -5.28 | -4.80 | No named release |
| 2026-10-09 EURUSD:86 | 11:09:51.817 | 11:14:51.817 | -5.12 | -6.40 | No named release |
| 2026-10-01 EURUSD:74 | 09:49:49.417 | 09:54:49.417 | -5.11 | -7.30 | No named release |
| 2026-10-02 EURUSD:76 | 08:58:11.868 | 09:03:11.868 | -4.97 | -7.10 | Yes |
| 2026-10-01 GBPUSD:80 | 10:43:31.540 | 10:48:31.540 | -4.88 | -12.20 | No named release |

**All ten windows occurred before 15:25 broker.** A release later on the same date does not make an earlier move a release reaction. These observations do not establish how many losses an earlier daily exit would remove. See [ten_largest_adverse_5min.csv](ten_largest_adverse_5min.csv) and the all-trade table for every trade's maximum.

## Release-source rule and complete daily clock table

Mark a day only if an official BLS, BEA or Federal Reserve **Board** schedule lists a statistical release at exactly **08:30 America/New_York**. Speeches, other times, regional Fed surveys and other agencies are outside this named-source rule. No claim of 'high impact' is inferred from a source or time. This is not an exhaustive calendar of US news.

The parsed schedules contain **28 release records on 21 dates** in the sample. All selected events and URLs are in [official_0830_releases.csv](official_0830_releases.csv); source coverage, method and snapshot hashes are in [official_releases.json](official_releases.json). The workstation received HTTP 403 on a direct BLS fetch; the official pages were successfully read with the web tool and source-linked line snapshots were saved in `release_sources/`. No secondary calendar was substituted.

Sources: [BLS July](https://www.bls.gov/schedule/2026/07_sched_list.htm), [August](https://www.bls.gov/schedule/2026/08_sched_list.htm), [September](https://www.bls.gov/schedule/2026/09_sched_list.htm), [October](https://www.bls.gov/schedule/2026/10_sched_list.htm); [BEA full schedule](https://www.bea.gov/news/schedule/full); Federal Reserve Board [July](https://www.federalreserve.gov/newsevents/2026-july.htm), [August](https://www.federalreserve.gov/newsevents/2026-august.htm), [September](https://www.federalreserve.gov/newsevents/2026-september.htm), [October](https://www.federalreserve.gov/newsevents/2026-october.htm). No Board statistical release was scheduled for 08:30 in those monthly sections. Other scheduled times and speeches are excluded.

The held release-day trades were USDJPY on **13 August** (PPI), EURUSD on **11 September** (CPI/Real Earnings), and USDJPY on **14 October** (CPI/Real Earnings), as shown in the BLS monthly schedules above.

There are **91 calendar rows / 65 weekdays** in [daily_clock_relation.csv](daily_clock_relation.csv), including the named-source release flag, all release names/URLs, baseline entry count and 15:30 position count for every date. Throughout this entire window:

| Clock relation | Value |
| --- | --- |
| New York | UTC−4 / EDT |
| Broker | UTC+3 / EU summer |
| Broker minus New York | +7 hours |
| 08:30 New York | 12:30 UTC = 15:30 broker = 13:30 Lagos |

The EU change is **25 October 2026** and the US change **1 November 2026**, both after the study ends. There is no mismatch week inside this window. On 26–30 October, 08:30 New York would instead map to 14:30 broker; from 2 November it maps to 15:30 again. Those later dates are explanatory only and are excluded from all study metrics.

## Data checks and limits

- **137/137 entry and 137/137 exit prices** matched the executable side of a recorded tick in the native report second. No exit-time fallback was needed. Maximum observed gap between in-position ticks: **47.477 seconds**. Maximum age of a sampled anchor quote, including 15:25: **3.690 seconds**.
- This broker's returned tick epoch fields carry broker wall-clock labels in these records. The explicit probe matched the known entry at the report label; subtracting three hours did not. The current tick was also labelled two hours ahead of UTC in November. All 137 entry/exit quote matches validated that convention. UTC objects used for API requests are carriers for those labels, not a claim that the report time is real UTC. See [research_probe.json](research_probe.json).
- Longs mark to Bid and shorts to Ask. EURUSD/GBPUSD P&L uses the USD contract calculation. USDJPY uses simultaneous inverse conversion: Ask for JPY proceeds, Bid for JPY liabilities. Floating marks are reconstructed estimates, not a recorded historical account-equity field. The maximum absolute reconstructed exit-versus-deal residual was **$0.00550** for USDJPY, consistent with cent-level rounding/conversion differences; EURUSD/GBPUSD residuals were negligible. Full residuals and raw precision are preserved.
- All saved deal commissions and swaps were zero. Future costs, spread/slippage differences and revised or unavailable history can change results. Native deal fills and realised profit are retained rather than replaced by a theoretical stop or TP fill.
- The combined figures merge fixed trades from three independent single-symbol runs, each originally sizing from its own $993 account. They do not rerun shared-account sizing, margin, simultaneous execution or guard interactions.
- The sample is small, already inspected and restricted to three forex pairs. Release schedules were obtained retrospectively in November, not from a point-in-time archive from before each trade. The named-source scope omits other 08:30 agencies, regional Fed surveys, other release times and unscheduled news. No causal link or trading edge is claimed.
- A daily 15:00 exit would also affect positions on days without a named 08:30 release. Neither the nine-position count nor the 15:25→16:00 marking substitutes for that counterfactual test.

## Stopping point

**Part A is delivered first. Part B is NOT STARTED.** No variant, control backtest, preregistration for the variant, parameter sweep, EA-source edit or compilation occurred. Part B remains pending review of these descriptive tables. Its preregistration must precede its first variant run and the three fresh controls must pass before the variant; none is claimed here.

The separate portable research terminal was started with an empty chart profile and automated trading disabled, its executable/data path and demo identity were asserted before reading ticks, and it was closed gracefully after retrieval. The installed live terminal remained **PID 13000**, with its original start time. No live chart, EA, input, preset, profile, Algo switch, order or position was changed by this task. See [research_launch.json](research_launch.json) and [research_cleanup.json](research_cleanup.json).
