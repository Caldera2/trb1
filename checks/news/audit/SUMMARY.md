# News audit summary — 18 November 2026

- Frozen installed build verified: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`. No trading/configuration/build changes or backtest.
- Live news filtering is off on EURUSD, GBPUSD and USDJPY. The enabled filter uses currency-matched **high-importance** calendar events and manual broker-time intervals, solely to gate new entries. It does not add news-specific position management.
- **Correction to the attachment:** tester mode explicitly disables native calendar calls. With news on and no manual list, entries are **blocked**, with an unavailable/no-fallback log. A nonempty manual list allows entries outside its intervals, even if that list is incomplete or expired.
- **Manual capacity:** the documented input maximum is **236 characters**, allowing **six dated windows**. A three-month list with more than six distinct dated intervals cannot fit. No CSV reader exists in this build. [MetaQuotes input limit](https://www.mql5.com/en/docs/basis/variables/inputvariables).
- The calendar path compares raw server timestamps; it does not call the session's explicit UTC/DST conversion. Historical archives require normalization because exports use the server's current DST offset. [MetaQuotes calendar archive warning](https://www.mql5.com/en/book/advanced/calendar/calendar_cache_tester).
- No verified enabled-filter fixture, harness or live test was found. The 137-trade regression and 122-check harness used news off.
- **Unresolved data item:** USD/EUR/GBP/JPY history depth, monthly counts and gaps are **UNMEASURED**. Local MCP authentication returned 401, and the Calendar view exposed zero rows without an audited historical query. These are not zero event counts.

See [REPORT.md](REPORT.md) for exact parsing, source lines, failure/cache behavior, worked release-time example, validation effort and access limitations. Stop point: audit only; no options implemented.
