# Frozen ORB news-filter audit

18 November 2026. Scope: read-only review; no backtest or new fixture run.

**The live news filter is off. The enabled filter blocks new entries only. In the tester it explicitly skips calendar calls and blocks entries unless a valid manual list exists; it does not silently behave like the filter-off baseline. The frozen build has no historical-event file reader.**

The source review and existing-evidence review are complete. **Live calendar history depth, monthly event counts and data gaps remain UNMEASURED** because authenticated calendar access could not be established. A zero-row Calendar view is not evidence of zero events or of missing historical data.

## Identity and current evidence

Reviewed source: [verified ORB_EA.mq5](../../logging_build/attempt_2/verified_build/ORB_EA.mq5), rather than the different research source at the workspace root. All EA line references below refer to that verified file.

| Artifact | SHA-256 |
| --- | --- |
| Verified and installed ORB_EA.ex5, 140,802 bytes | `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` |
| Verified and installed ORB_EA.mq5, 59,769 bytes | `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837` |
| Installed ORB_Common.mqh | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` |
| Installed ORB_Sizing.mqh | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` |

These identities match [the existing build manifest](../../logging_build/attempt_2/build_manifest.json). Terminal PID **13000**, Headway-Demo account **5636781**, remained running. Today's Experts log has `News filter disabled by input` for all three forex instances at **03:04:08 Lagos**. The saved startup profile and frozen presets have `InpNewsFilter=false`, before/after **30/30**, currencies empty, manual list empty. Those numbers describe existing settings, not a recommendation.

## 1. Selection, currencies and manual parsing

Inputs are at **88–92**. News logic is at **391–463**.

1. `NewsAllowed(now)` immediately returns true if `InpNewsFilter` is false (**437**). Manual blackouts do not operate with that switch off.
2. An active manual interval blocks first, independently of the calendar cache (**438**).
3. An unexpired cached decision is returned (**439**); otherwise the next expiry is set to `now+60` (**440**).
4. An empty `InpNewsCurrencies` uses `SYMBOL_CURRENCY_BASE + "," + SYMBOL_CURRENCY_PROFIT` (**441–443**). For standard metadata this selects EUR/USD, GBP/USD and USD/JPY respectively. An explicit list replaces that default; it does not add to it.
5. The list is comma-separated and whitespace is trimmed per code. Validation requires exactly three uppercase ASCII letters per returned code (**1089–1096**). It does not verify that each code is supported by the calendar and does not deduplicate codes.
6. For each currency the only event-value query is:

```mql5
// 450
CalendarValueHistory(values,now-InpNewsAfterMinutes*60,
                     now+InpNewsBeforeMinutes*60+60,NULL,codes[i]);
```

`NULL` means no country restriction, so all countries matching that currency can contribute. The EA does not call `CalendarCountryById`, `CalendarCountries` or a country-specific selection function. The official [CalendarValueHistory reference](https://www.mql5.com/en/docs/calendar/calendarvaluehistory) documents the currency/country filters and negative error result.

7. `CalendarEventById` retrieves each returned value's event definition (**454–455**). Only `CALENDAR_IMPORTANCE_HIGH` blocks (**456–457**). Low, moderate and unset importance do not. There is no additional test for sector, event type, forecast surprise, actual value, `impact_type` or `time_mode`; date-only and tentative events receive no special handling.
8. Before/after inputs are validated in the inclusive range **0–1440 minutes** (**1073–1074**). This is a validation constraint, not a recommended setting.

### Manual syntax

`ParseBlackouts` runs during validation even when the news switch is off (**1088**). Returned items must be valid or initialization fails with `Malformed manual blackout input`, followed by the generic invalid-input failure (**1088, 1104**).

| Form | Exact example | Interpretation |
| --- | --- | --- |
| Daily | `13:00-14:00` | Broker wall time every day, start included and end excluded. |
| Daily across midnight | `23:30-00:30` | Late evening or early morning; the parser supports this wrap. |
| Absolute | `2026.11.06 15:00/2026.11.06 16:00` | Literal broker timestamps, start included and end excluded. |
| Multiple intervals | `13:00-14:00;2026.11.06 15:00/2026.11.06 16:00` | Union of semicolon-separated intervals. |

The examples explain syntax only. Each daily item is exactly **11 characters**, with two strict `HH:MM` values and unequal endpoints (**411–413**). Each absolute endpoint is exactly **16 characters**, must round-trip through `StringToTime`/`TimeToString`, and the end must be later than the start (**400–407**). Outer whitespace is trimmed; this does not permit arbitrary internal spacing. Absolute intervals can span days. No event ID, currency or importance is attached to a manual interval.

Manual intervals already describe the complete blocked period. `InpNewsBeforeMinutes` and `InpNewsAfterMinutes` do **not** expand them. Daily intervals follow broker wall time through the year. Absolute intervals receive no UTC conversion or explicit DST ambiguity check. The source adds intervals to a dynamic array without an explicit interval-count or total-length check (**415**), and does not sort, merge or deduplicate them.

The practical input limit comes from MT5: a string input value can contain `254 - parameter_name_length` characters. `InpManualBlackouts` is **18 characters**, so its documented maximum is **236 characters**. A canonical dated interval is 33 characters; six plus separators use **203**, while seven use **237** and exceed the limit. At most **19** canonical daily intervals fit. These are arithmetic conclusions from [MetaQuotes' input-variable limit](https://www.mql5.com/en/docs/basis/variables/inputvariables), not a new terminal boundary test.

Consequently, a three-month event list fits only if it reduces to **six or fewer dated intervals**. Six broad multi-day intervals could cover months, but would also block the intervening trading time and would not represent a normal event-specific policy. A complete list requiring more than six dated windows cannot be supplied through this input as documented.

## 2. Effects on entries, existing positions and logs

The sole call to `NewsAllowed` is in `EntryFilters` (**491**), after weekday and spread checks and before EMA and other filters. `Evaluate` calls this only after a qualifying crossing, then calls `OpenTrade` if filters pass (**794–798**). No-crossing candles and crossings rejected by an earlier filter need not produce any news log.

**An event rejection does not itself consume the session's accepted-trade slot.** It records that bar's evaluation before the filter (**795**); it does not queue a delayed entry when the blackout ends. A later entry still needs a new qualifying crossing. The trade reservation occurs later in `OpenTrade` (**726–745**). News is not rechecked inside that function's bounded retry loop.

`ManagePositions` (**956–1005**) never calls the news filter. Break-even, configured partial/trailing behavior, hard exits, missing-SL safety exits and the daily/streak guards remain independent. There is no news-driven close, stop tightening, stop widening, suspension of break-even or cancellation of pending orders. `OnTick` calls management before signal evaluation (**1149–1154**). Calendar queries are synchronous in the entry path; any latency effect was not measured in this audit.

`Filter` logs blocks at verbosity **1** and passes at **2** (**111–115**). There is no separate news-log rate limiter. The **60-second cache reduces calendar queries, not log calls**: each news evaluation can print the cached reason again.

| Situation | Exact log text after the normal ORB prefix |
| --- | --- |
| Switch off at initialization | `News filter disabled by input` |
| Inside a manual interval | `BLOCK manual news blackout` |
| Calendar succeeds; relevant high event near | `BLOCK high-impact calendar window` |
| Calendar succeeds; no blocking high event | `PASS high-impact calendar window` |
| Calendar unavailable; a manual list exists; outside its intervals | `PASS calendar unavailable: manual blackout fallback` |
| Calendar unavailable; no manual list | `BLOCK calendar unavailable and no manual fallback` |

The messages identify neither the event nor its time, currency, country, error number or cache age. `ResetLastError` is called (**449**) but its value is not logged or examined. The cache can keep a pass or block for almost another minute across a calendar boundary; it is not an exact continuously reevaluated 30/30 window. Active manual intervals are checked before the cache.

The source queries `[now-after, now+before+60]` and separately tests `event_time-before <= now <= event_time+after+60` (**450, 457**). These two conditions and cache reuse must be considered together: the extra minute in the predicate alone does not prove every freshly queried event blocks for a full extra minute after release, because the query's lower bound can already exclude it.

## 3. Tester, errors, empty results and fallback

MetaQuotes documents that calendar functions cannot run in the tester ([official AlgoBook](https://www.mql5.com/en/book/advanced/calendar)). This EA goes further: **`available=!MQLInfoInteger(MQL_TESTER)` at 444**, and the currency loop runs only while available at **445**. It never attempts the native calendar calls in tester mode.

| Mode / result | Manual list | Decision outside active manual intervals |
| --- | --- | --- |
| Filter off, live or tester | Any valid list | Pass immediately; list ignored by `NewsAllowed`. |
| Filter on, tester | Empty | **Block**, with unavailable/no-fallback reason. |
| Filter on, tester | Nonempty and parsed | **Pass** with manual-fallback reason. Active manual intervals block first. |
| Filter on, live; all queries return nonnegative counts | Empty or nonempty | Block only on a returned relevant high event, or an active manual interval. |
| Filter on, live; a value query returns negative or event lookup fails | Empty | **Block**. |
| Same live failure | Nonempty and parsed | **Pass** outside the manual intervals. |
| Filter on, live; queries succeed with zero values | Empty or nonempty | **Pass**; there is no calendar-completeness check. |

Thus a tester run with only `InpNewsFilter=true` and the frozen empty manual list would not reproduce the news-off baseline; qualifying entries reaching this gate would be rejected. Manual blackouts can work in the tester without native calendar access, but their enabled behavior has not been validated here.

The fallback only checks **`ArraySize(g_blackouts)>0` at 460**. It does not verify that the list covers the test dates, all relevant currencies, all events or even the current month. An expired or incomplete list can therefore authorize entries when the calendar is unavailable. A later currency/event lookup failure can also override a high-impact event already found earlier in the loop: `blocked` is ignored when `available` becomes false. The manual interval check still blocks if it covers now. These are source findings, not reproduced runtime incidents, and no fix was applied.

A nonnegative result is treated as successful; there is no further error, completeness, freshness or missing-month check. An empty successful query is not distinguished from a legitimately quiet window.

## 4. Clock handling and a worked example

`now` comes from **`TimeCurrent()`** in initialization and `OnTick` (**1127, 1140**). Calendar functions and event values use the broker server's timezone, as documented in [CalendarValueHistory](https://www.mql5.com/en/docs/calendar/calendarvaluehistory). The news path compares those values directly.

**There is no news-time conversion through `ORB_ToServer`, `ORB_FromServer`, `InpBrokerUTCMinutes`, `InpBrokerDST` or the session's city zone.** Manual strings are also interpreted directly as broker timestamps. Session conversion is different: `ORB_Common.mqh` **34–58** implements EU/US DST and explicit UTC/server conversion, used by `ORB_MakeWindow` and related session functions. It does not normalize historical calendar records for the news filter.

Known-release example: the BLS schedule lists **Employment Situation, 6 November 2026, 08:30 Eastern Time** ([official November schedule](https://www.bls.gov/schedule/2026/11_sched.htm)). Under the validated offset rules:

| Clock | Timestamp |
| --- | --- |
| New York, after the US autumn change | 2026-11-06 08:30 EST, UTC−5 |
| UTC | 2026-11-06 13:30 |
| Broker, after the EU autumn change | 2026-11-06 15:30, UTC+2 |
| Lagos | 2026-11-06 14:30, UTC+1 |

If the live calendar supplies that release as **15:30 broker** and marks it high, an evaluation at **15:15 broker** with the existing 30/30 inputs queries **14:45–15:46** and the event satisfies the blocking predicate. This is a worked source/clock calculation, **not an observed terminal calendar record or a new EA execution test**; its calendar event ID and importance were not retrieved.

Historical-export trap: [MetaQuotes explains](https://www.mql5.com/en/book/advanced/calendar/calendar_cache_tester) that calendar history is returned using the server's **current** timezone/DST, rather than necessarily the broker offset on the historical event date. An export taken in UTC+2 can put a summer UTC event one hour earlier than its historical UTC+3 chart timestamp. Feeding those values straight into historical quote comparisons can misalign the filter. A future archive would need the export-time offset recorded, a UTC representation, and conversion to the historical broker offset. The existing news function does none of that. Manual timestamps must already be correct for each historical broker date.

## 5. Existing test coverage

**Enabled news-filter coverage: NO verified evidence found.** This is distinct from the already-tested disabled path.

- All three final regression presets in `checks/logging_build/attempt_2/{EURUSD,GBPUSD,USDJPY}/basket_*.set`, **58–62**, have news off and manual list empty. Their 137 entries do not test calendar or manual rejection.
- The **122-check** restart result is successful, but its preset at `checks/logging_build/attempt_2/harness/EURUSD/basket_EURUSD.set:58` also has news off. The harness resets news globals at **50–53**; that is not a news test assertion.
- The logging fixtures cover **28 candidate checks** and corresponding controls, but no fixture asserts `NewsAllowed`, `ManualBlocked` or `ParseBlackouts`. Their existence does not establish enabled news coverage.
- `tests/ORB_SelfTest.mq5` exercises `ORB_HHMM`, DST, session construction, crossings and ranges. `ORB_HHMM` is a shared primitive used by daily blackouts, but the script does not call the blackout parser, manual checker or news decision function. It is indirect coverage only.
- The saved `.set`/run-evidence search found no `InpNewsFilter=true`/`=1`, nonempty manual list, or enabled-filter decision log establishing a historical news-filter test. Today's live log explicitly says the filter is disabled on all three instances.

No fixture, self-test, harness or tester run was executed for this audit. Untested includes failure fallback, empty-calendar behavior, event-boundary cache effects, dated/manual boundary rules and historical calendar DST normalization.

## 6. Options and validation effort — no implementation or parameter recommendation

| Option | Frozen binary support | Work and validation implications |
| --- | --- | --- |
| A small manual list | Supported, subject to the 236-character input limit | No new executable/hash. Requires tested syntax, interval boundaries, correct broker dates/DST, frozen variant settings, data completeness evidence and a separately specified comparison. More than six distinct dated windows do not fit. |
| Full historical CSV/cache | **Not supported**: no filename input, `FileOpen`, `FileRead` or `tester_file` path exists in the verified EA | An export alone cannot feed this binary. A separate research implementation would need a reader, time normalization and defined missing-file/data behavior. New source and executable hashes; disabled-news regression against all three pairs; enabled-news/data fixtures; restart/cache/halt checks; tester comparison under a policy set before results. |
| Embedded historical event list | Not present | Also a source/build change and new hash. Removes an external file dependency but still needs the same time, completeness, event and regression validation. |
| News-aware position management | Not present | Requires an explicitly chosen behavior for existing exposure, timing and failure handling before implementation. Any close or stop behavior changes management and needs a new hash, order/deal regression, news fixtures, BE/exit/guard interaction checks and restart/idempotency tests. |

For a CSV/cache, the necessary data contract includes event/value IDs, currency/country, importance, time mode, normalized event UTC, raw source timestamp and source/export offset, retrieval/as-of time and coverage boundaries. There is no need for actual/forecast values to implement a schedule-only blackout, and a later revised schedule must not be represented as information known earlier. Completeness, deduplication, partial retrievals and date-only/tentative events need explicit treatment. Historical monthly counts alone do not prove the list is complete.

The existing 137-trade equality check would be a **news-off control** for any future code change. A news-on variant intentionally removes some entries; requiring it to retain identical trades would defeat the test. The existing restart harness would be rerun and supplemented for restored event data, missing/stale data and calendar/cache boundaries. No numerical acceptance rule, window size or event policy is chosen by this audit.

## 7. Live calendar history and gaps

| Currency | Earliest historical event | High-impact events per month | Gaps |
| --- | --- | --- | --- |
| USD | UNMEASURED | UNMEASURED | NOT ASSESSED |
| EUR | UNMEASURED | UNMEASURED | NOT ASSESSED |
| GBP | UNMEASURED | UNMEASURED | NOT ASSESSED |
| JPY | UNMEASURED | UNMEASURED | NOT ASSESSED |

Read-only access findings:

1. No registered MT5/calendar connector tool was available in this session's tool catalog.
2. The already-running local service `http://127.0.0.1:22346/mcp` returned **HTTP 401 Unauthorized** on MCP initialization. A second initialization using the already-saved local credential value also returned 401. No tool-list or calendar-value request succeeded. No credential was printed, copied into this report, regenerated or changed.
3. Native Calendar tab **10521** exposed **0 rows / 8 columns** during a brief read at about **10:18 Lagos**. Its date/currency/importance filters were not changed or validated, so this result cannot establish zero events or any historical gap. The previously selected **Trade** tab was restored and verified.
4. No calendar-reading EA/script was created, compiled or attached, and no security/configuration change was made to obtain access.

Therefore **no successful live `CalendarValueHistory` audit call occurred**, and no measured history depth or monthly count is claimed. This is the outstanding deliverable, not a calendar-quality failure. A later authorized data retrieval would need authenticated read access or a separately approved read-only exporter, with per-currency date-range results, errors/truncation and unique high-impact value counts retained as evidence. Public calendars were used only for the named clock example, never as a substitute for this terminal's data.

The attachment's GBPUSD slippage example was not reconciled against an event timestamp in this audit. No causal attribution of that trade's loss to news is made.

## Changes and stopping point

Only the requested report/evidence files under **`checks/news/audit/`** were written. MT5's chart, EA, input, preset, profile, Algo Trading and timeframe settings were not changed. No order, position modification, MT5 restart, source edit, compilation or backtest was performed. Calendar was briefly viewed and Trade restored. The binary remains the reference hash above. The live configuration continues to have the news filter off.

The options are documented only. No implementation or next test is started.
