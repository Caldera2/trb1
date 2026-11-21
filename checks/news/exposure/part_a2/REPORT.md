# Scheduled-release overlap: frozen ORB baseline

18 November 2026. Descriptive analysis of the same 137 trades, 22 July–20 October 2026 (65 weekdays). **Part B, the 15:00-exit variant, is CANCELLED. Zero new backtests.** No EA source, binary, preset or live-terminal/account change was made; this task used saved trade/tick files and official web schedules.

The retrieved timed records identify releases during 16 trades, which ended +$66.20; 78 trades with no listed timed match ended +$4.08, and 43 have unknown timing and ended +$13.95. These are descriptive groups, not a news-effect estimate. One of the ten fixed adverse windows contains a timed release. One unique SL exit follows a listed release within ten minutes.

**Coverage prevents a firm answer about the wider morning pattern.** Destatis historical releases were not retrieved; Eurostat historical records supply dates but are marked all-day; historical ECB statistical coverage and some Japanese series are incomplete. No listed match must not be read as news-free. In particular, the four EURUSD windows around 09:00 cannot test the German-release hypothesis with this catalog.

## Population, clocks and definitions

| Pair | Trades | Net USD | Relevant release currencies |
| --- | --- | --- | --- |
| EURUSD | 47 | +50.15 | EUR / USD |
| GBPUSD | 49 | −27.16 | GBP / USD |
| USDJPY | 41 | +61.24 | JPY / USD |
| Combined | 137 | +84.23 | Union; each trade checked against its own pair |

All dates lie within European and US summer time. Broker standard UTC+120 plus EU DST gives UTC+180 throughout this sample. Saved tick epochs are broker-wall labels, as established in [research_probe.json](../research_probe.json); the analysis subtracts three hours before comparing actual UTC instants. UK 07:00 BST = 06:00 UTC = 09:00 broker = 07:00 Lagos. US 08:30 EDT = 12:30 UTC = 15:30 broker = **13:30 Lagos** in this sample. Japan 08:30 JST = 23:30 UTC on the preceding date = 02:30 broker. October 25 and November 1 transitions are outside this sample.

Flags are independent: before entry is [entry−30 minutes, entry); during is [entry, exit); before SL is [exit−10 minutes, exit], evaluated only on broker-comment SL exits, including break-even stops. The last comparison is therefore conditioned on an SL exit; its loss-heavy outcomes are not a causal finding. Saved tick-matched milliseconds determine boundaries, while official schedules generally specify only the minute. Schedule timestamps do not measure publication delivery or market latency.

An exact timed match takes YES. Otherwise a date-only release whose possible local-day interval intersects the flag yields UNKNOWN TIME. NO LISTED TIMED MATCH means neither was found in the retrieved catalog; missing-source gaps still apply. Win rate counts strictly positive realised net; zero is not a win. R = realised net / original SIZING native_SL_loss at final volume, matched by entry time, volume and initial SL for 137/137 trades. R inherits the printed loss amount's rounding. Full stops and break-even exits use the broker SL comment and original protection prices. There are 69 full stops, 23 break-even stops, 41 TPs and four other/time exits. A five-minute marked P/L change can exceed a trade's eventual loss.

## Overlap comparisons

Every nonempty cell below is retained. SMALL means fewer than ten observations; empty matched groups have no rate estimate. Worst USD and worst R are separate minima and can refer to different trades; their IDs are in [overlap_comparison.csv](overlap_comparison.csv). No significance tests were run. Counts, nets and hours reconcile to the frozen baseline.

### Release in the 30 minutes before entry

| Pair | Group | N | Net $ | Win % | Avg R | Full SL | BE SL | Worst $ | Worst R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | Listed timed match | 0 | +0.00 | — | — | 0 | 0 | — | — |
| EURUSD | No listed timed match | 8 SMALL | +19.37 | 50.0 | +0.497 | 4 | 0 | -5.00 | -1.035 |
| EURUSD | Unknown time | 39 | +30.78 | 35.9 | +0.164 | 20 | 5 | -5.06 | -1.053 |
| GBPUSD | Listed timed match | 5 SMALL | +5.12 | 20.0 | +0.203 | 1 | 3 | -4.30 | -1.000 |
| GBPUSD | No listed timed match | 42 | -23.12 | 23.8 | -0.101 | 24 | 8 | -5.31 | -1.113 |
| GBPUSD | Unknown time | 2 SMALL | -9.16 | 0.0 | -1.000 | 2 | 0 | -4.76 | -1.000 |
| USDJPY | Listed timed match | 0 | +0.00 | — | — | 0 | 0 | — | — |
| USDJPY | No listed timed match | 36 | +51.02 | 38.9 | +0.294 | 17 | 5 | -5.21 | -1.065 |
| USDJPY | Unknown time | 5 SMALL | +10.22 | 40.0 | +0.407 | 1 | 2 | -4.32 | -1.000 |
| COMBINED | Listed timed match | 5 SMALL | +5.12 | 20.0 | +0.203 | 1 | 3 | -4.30 | -1.000 |
| COMBINED | No listed timed match | 86 | +47.27 | 32.6 | +0.120 | 45 | 13 | -5.31 | -1.113 |
| COMBINED | Unknown time | 46 | +31.84 | 34.8 | +0.140 | 23 | 7 | -5.06 | -1.053 |

### Release during the trade

| Pair | Group | N | Net $ | Win % | Avg R | Full SL | BE SL | Worst $ | Worst R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | Listed timed match | 2 SMALL | +12.95 | 100.0 | +1.468 | 0 | 0 | +0.77 | +0.155 |
| EURUSD | No listed timed match | 8 SMALL | +19.37 | 50.0 | +0.497 | 4 | 0 | -5.00 | -1.035 |
| EURUSD | Unknown time | 37 | +17.83 | 32.4 | +0.094 | 20 | 5 | -5.06 | -1.053 |
| GBPUSD | Listed timed match | 11 | +44.98 | 63.6 | +0.994 | 3 | 1 | -5.31 | -1.113 |
| GBPUSD | No listed timed match | 36 | -62.98 | 11.1 | -0.394 | 22 | 10 | -4.97 | -1.040 |
| GBPUSD | Unknown time | 2 SMALL | -9.16 | 0.0 | -1.000 | 2 | 0 | -4.76 | -1.000 |
| USDJPY | Listed timed match | 3 SMALL | +8.27 | 66.7 | +0.676 | 1 | 0 | -4.65 | -1.029 |
| USDJPY | No listed timed match | 34 | +47.69 | 38.2 | +0.283 | 16 | 5 | -5.21 | -1.065 |
| USDJPY | Unknown time | 4 SMALL | +5.28 | 25.0 | +0.246 | 1 | 2 | -4.32 | -1.000 |
| COMBINED | Listed timed match | 16 | +66.20 | 68.8 | +0.994 | 4 | 1 | -5.31 | -1.113 |
| COMBINED | No listed timed match | 78 | +4.08 | 26.9 | -0.007 | 42 | 15 | -5.21 | -1.065 |
| COMBINED | Unknown time | 43 | +13.95 | 30.2 | +0.057 | 23 | 7 | -5.06 | -1.053 |

### Release in the ten minutes before an SL exit

| Pair | Group | N | Net $ | Win % | Avg R | Full SL | BE SL | Worst $ | Worst R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | Listed timed match | 0 | +0.00 | — | — | 0 | 0 | — | — |
| EURUSD | No listed timed match | 4 SMALL | -19.63 | 0.0 | -1.014 | 4 | 0 | -5.00 | -1.035 |
| EURUSD | Unknown time | 25 | -95.04 | 0.0 | -0.809 | 20 | 5 | -5.06 | -1.053 |
| EURUSD | Not an SL exit | 18 | +164.82 | 100.0 | +1.926 | 0 | 0 | +0.77 | +0.155 |
| GBPUSD | Listed timed match | 1 SMALL | -5.31 | 0.0 | -1.113 | 1 | 0 | -5.31 | -1.113 |
| GBPUSD | No listed timed match | 35 | -109.47 | 0.0 | -0.692 | 24 | 11 | -5.04 | -1.040 |
| GBPUSD | Unknown time | 2 SMALL | -9.16 | 0.0 | -1.000 | 2 | 0 | -4.76 | -1.000 |
| GBPUSD | Not an SL exit | 11 | +96.78 | 100.0 | +2.007 | 0 | 0 | +7.80 | +2.000 |
| USDJPY | Listed timed match | 0 | +0.00 | — | — | 0 | 0 | — | — |
| USDJPY | No listed timed match | 22 | -83.27 | 0.0 | -0.784 | 17 | 5 | -5.21 | -1.065 |
| USDJPY | Unknown time | 3 SMALL | -4.36 | 0.0 | -0.336 | 1 | 2 | -4.32 | -1.000 |
| USDJPY | Not an SL exit | 16 | +148.87 | 100.0 | +1.930 | 0 | 0 | +4.94 | +1.051 |
| COMBINED | Listed timed match | 1 SMALL | -5.31 | 0.0 | -1.113 | 1 | 0 | -5.31 | -1.113 |
| COMBINED | No listed timed match | 61 | -212.37 | 0.0 | -0.746 | 45 | 16 | -5.21 | -1.065 |
| COMBINED | Unknown time | 30 | -108.56 | 0.0 | -0.774 | 23 | 7 | -5.06 | -1.053 |
| COMBINED | Not an SL exit | 45 | +410.47 | 100.0 | +1.947 | 0 | 0 | +0.77 | +0.155 |

GBPUSD has the broadest retrieved timed coverage: its 11 during-release trades ended +$44.98, versus −$62.98 for 36 with no listed match, with two unknown-time trades at −$9.16. This association does not show that releases improved trades. Holding time affects the chance of overlap, and these are already-inspected, small, correlated samples.

## Ten fixed adverse windows and nearby releases

Selection and five-minute marked P/L changes are unchanged from Part A. The compact table shows any timed release inside the window; **all ten nearest-before and nearest-after names, agencies, timestamps, source links and distances are in [TEN_WINDOWS.md](TEN_WINDOWS.md)** and [the CSV](ten_adverse_windows_release_neighbours.csv). Distances are measured before the window start and after its end, not from entry. Same-day untimed events cannot be ordered as exact neighbours.

| Trade | Date | Broker window | Marked Δ $ | Timed release inside |
| --- | --- | --- | --- | --- |
| EURUSD:80 | 2026-10-06 | 10:10:38.093–10:15:38.093 | -7.70 | None in retrieved timed records |
| EURUSD:68 | 2026-09-24 | 09:01:18.423–09:06:18.423 | -5.92 | None in retrieved timed records |
| EURUSD:72 | 2026-09-29 | 08:58:23.851–09:03:23.851 | -5.83 | None in retrieved timed records |
| USDJPY:32 | 2026-08-25 | 11:19:50.912–11:24:50.912 | -5.64 | None in retrieved timed records |
| GBPUSD:38 | 2026-08-21 | 08:58:28.225–09:03:28.225 | -5.34 | ONS retail sales + public sector finances, 09:00 |
| EURUSD:70 | 2026-09-28 | 09:05:21.352–09:10:21.352 | -5.28 | None in retrieved timed records |
| EURUSD:86 | 2026-10-09 | 11:09:51.817–11:14:51.817 | -5.12 | None in retrieved timed records |
| EURUSD:74 | 2026-10-01 | 09:49:49.417–09:54:49.417 | -5.11 | None in retrieved timed records |
| EURUSD:76 | 2026-10-02 | 08:58:11.868–09:03:11.868 | -4.97 | None in retrieved timed records |
| GBPUSD:80 | 2026-10-01 | 10:43:31.540–10:48:31.540 | -4.88 | None in retrieved timed records |

Five windows start between 08:58 and 09:05 broker. Of those, GBPUSD on 21 August straddles the 09:00 release; the other four are EURUSD with missing German historical coverage. The single USDJPY window has partial Japanese-series coverage. This neither confirms nor rules out the proposed broader morning-news explanation.

## Every SL exit within ten minutes of a listed release

One unique trade: **GBPUSD:2, 22 July 2026**, entry 08:45:01.707, SL exit 09:00:00.137 broker, 0.09 lots, realised **−$5.31 / −1.113R** against logged initial SL risk $4.77. The official 07:00 BST schedule maps to 09:00 broker; the exit was 0.137 seconds after that scheduled minute. This is temporal alignment, not evidence about release transmission or causation. [ONS published calendar](https://www.ons.gov.uk/releasecalendar?after-day=21&after-month=7&after-year=2026&before-day=21&before-month=10&before-year=2026&release-type=type-published&limit=100&sort=date-oldest).

The four matching publication records at that one instant are Consumer price inflation, UK: June 2026; its time series; Producer price inflation, UK: June 2026 including services, April to June 2026; and its time series. They are **not four separate stopped trades**. All rows and snapshot references are in [SL_exits_within_10m_of_listed_release.csv](SL_exits_within_10m_of_listed_release.csv). Other SL exits without an exact match include unknown-time or incomplete-coverage cases, as the comparison table shows.

## Entry hours and scheduled-release counts

The following covers every hour with an entry. Full SL, BE SL and total SL are separate. Release columns count all relevant timed publication records in that broker hour over **all 65 weekdays**, including days without a trade; distinct instants collapse simultaneous records within the selected currency set. They are not the number of trade overlaps. The 74 GBP records at 09:00 collapse to 14 instants. Untimed records are excluded, so EUR morning zeros are coverage gaps, not evidence of no releases. [entry_hour_table.csv](entry_hour_table.csv) retains all 24 hours for each pair and the combined union.

| Pair | Hour | Trades | Full SL | BE SL | All SL | Net $ | Timed records / instants |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 08:00 | 14 | 8 | 1 | 9 | +10.35 | 0 / 0 |
| EURUSD | 09:00 | 27 | 15 | 2 | 17 | +15.24 | 0 / 0 |
| EURUSD | 10:00 | 4 | 1 | 1 | 2 | +17.00 | 0 / 0 |
| EURUSD | 11:00 | 2 | 0 | 1 | 1 | +7.56 | 0 / 0 |
| GBPUSD | 08:00 | 14 | 10 | 2 | 12 | -28.84 | 0 / 0 |
| GBPUSD | 09:00 | 23 | 11 | 6 | 17 | +4.67 | 74 / 14 |
| GBPUSD | 10:00 | 10 | 5 | 2 | 7 | +1.31 | 0 / 0 |
| GBPUSD | 11:00 | 2 | 1 | 1 | 2 | -4.30 | 133 / 53 |
| USDJPY | 08:00 | 19 | 9 | 1 | 10 | +42.17 | 6 / 6 |
| USDJPY | 09:00 | 16 | 8 | 5 | 13 | -9.45 | 0 / 0 |
| USDJPY | 10:00 | 5 | 1 | 0 | 1 | +28.52 | 0 / 0 |
| USDJPY | 11:00 | 1 | 0 | 1 | 1 | +0.00 | 0 / 0 |
| COMBINED | 08:00 | 47 | 27 | 4 | 31 | +23.68 | 6 / 6 |
| COMBINED | 09:00 | 66 | 34 | 13 | 47 | +10.46 | 74 / 14 |
| COMBINED | 10:00 | 19 | 7 | 3 | 10 | +46.83 | 0 / 0 |
| COMBINED | 11:00 | 5 | 1 | 3 | 4 | +3.26 | 133 / 53 |

## Sources, coverage and reproducibility

Every event has a saved source snapshot, SHA-256, official local date, time/zone where supplied, UTC/broker conversion where supportable, currency, timing basis and retrieval date **18 November 2026**. The catalog has 689 records, 511 timed and 178 date-only, including a one-day pad on each side for nearest-neighbour lookups. Hour counts use only July 22–October 20 weekdays. Multiple bulletins/time-series records at one instant are retained and disclosed. No secondary calendar or impact classification was used.

| Named source | Retrieved coverage / limitation |
| --- | --- |
| [BLS](https://www.bls.gov/schedule/2026/07_sched_list.htm) | July–October monthly selected-release lists; official New York clocks. |
| [BEA](https://www.bea.gov/news/schedule/full) | Full 2026 news/data schedule as retrieved; New York clocks. |
| [Federal Reserve](https://www.federalreserve.gov/newsevents/2026-july.htm) | Four monthly statistical/policy calendars, including FOMC statements, associated press conferences, minutes and Beige Book. Approximate/date-only G.20 entries remain untimed. |
| [ONS](https://www.ons.gov.uk/releasecalendar) | All three published-calendar pages for the padded dates; statistical bulletins and time-series publications, with official clocks. |
| [BoE MPC](https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates) | 30 July / 17 September, with the official noon publication rule; not a general BoE statistical-release census. |
| [Eurostat](https://ec.europa.eu/eurostat/news/release-calendar) | Historical dates recovered from its calendar feed. All returned records are marked allDay=true, so embedded 11:00Z values are not asserted as exact publication times. |
| [ECB](https://www.ecb.europa.eu/press/govcdec/mopo/html/index.en.html) | 23 July / 10 September decisions and press conferences. Historical general/statistical calendar incomplete; upcoming view starts after the study. Old URL returned 404 and direct linked-page fetch timed out. Clock labels interpreted as Frankfurt CET/CEST, using the calendar's local-time convention. |
| [Destatis](https://www.destatis.de/SiteGlobals/Forms/Suche/Termine/EN/Terminsuche_Formular.html) | Historical schedule NOT retrieved. Readable calendar shows upcoming November dates; text search does not establish historical completeness. General 08:00 guidance and ICS midnight placeholders are not imputed to unknown events. |
| [BoJ](https://www.boj.or.jp/en/mopo/mpmsche_minu/) | 31 July / 18 September decisions have dates, no fixed clocks. Scheduled minutes, Opinions and Outlook publications also retained, with official timing footnotes. |
| [Statistics Bureau Japan](https://www.stat.go.jp/english/data/) | Partial historical series: labour, CPI, family income/expenditure, savings, household economy, retail prices, population, annual business. Official series-standard times are qualified as in-principle clocks; migration/services/consumption-trend history incomplete. |

The Japanese PDF date tables and release-time footnotes were rendered and visually checked; PNGs and original PDFs are in sources/. Source retrieval failures and exact coverage are retained in [source_coverage.json](source_coverage.json). Missing clocks are NULL, with possible UTC day intervals, rather than invented instants.

Reproduction from saved files only: run build_catalog.py, analyse_overlaps.py and write_report.py in that order using the existing Python environment. Fetching sources again is not required. Catalog construction reads archived official schedules; the analysis imports no MT5 trading client. [release_catalog.csv](release_catalog.csv) / [JSON](release_catalog.json), [trade_overlap_flags.csv](trade_overlap_flags.csv), [risk_denominator_trace.csv](risk_denominator_trace.csv), [VERIFICATION.json](VERIFICATION.json) preserve the full audit trail.

Verification: 39 checks passed, including all 137 SIZING matches, baseline reconciliation, fixed-window preservation, snapshot hashes and three clock examples. Saved frozen EA binary/source and all three preset hashes match their recorded references. The live installed binary was not accessed by this task, so this is not a new terminal-state certification.

## Limits

This is a small, repeatedly inspected historical sample, with several very small matched cells and incomplete historical source/timing coverage. Schedules were retrieved retrospectively and may reflect later revisions. The named official agencies do not cover all market releases, and their listings do not rank impact. Unscheduled news and speeches are not covered. Japanese standard release times can change; the scheduled minute does not prove exact dissemination time. Outcomes assume the baseline's zero commissions and include three correlated pairs from separate symbol runs, not an executable portfolio replay. Longer-lived trades have more opportunity to overlap a release, and SL proximity conditions on the outcome. No significance test, causal claim, filter-performance estimate, 15:00-exit counterfactual or recommendation to change the live configuration is made.

Study complete within retrieved coverage. Part B remains cancelled. No new backtest, strategy change, build or live-terminal action was performed.
