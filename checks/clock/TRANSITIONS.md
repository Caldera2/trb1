# Historical transition checks

**16/16 range comparisons pass.** For EURUSD and USDJPY, all eight requested dates have the correct server [08:00,08:30) window, 30 contiguous M1 bars, six M5 bars, and exactly matching high/low. Both start and end mismatch are **0 minutes**. The 2025 dates bracket US 9 March / 2 November and EU 30 March / 26 October changes.

| Symbol | 2025 date | Server window | UTC start | M1/M5 bars | High | Low | Window mismatch, min |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 2025-03-07 | 08:00–08:30 | 06:00 | 30/6 | 1.08198 | 1.0808 | 0 |
| EURUSD | 2025-03-10 | 08:00–08:30 | 06:00 | 30/6 | 1.08448 | 1.08345 | 0 |
| EURUSD | 2025-03-28 | 08:00–08:30 | 06:00 | 30/6 | 1.07922 | 1.07856 | 0 |
| EURUSD | 2025-03-31 | 08:00–08:30 | 05:00 | 30/6 | 1.08411 | 1.08315 | 0 |
| EURUSD | 2025-10-24 | 08:00–08:30 | 05:00 | 30/6 | 1.16084 | 1.16026 | 0 |
| EURUSD | 2025-10-27 | 08:00–08:30 | 06:00 | 30/6 | 1.16318 | 1.16257 | 0 |
| EURUSD | 2025-10-31 | 08:00–08:30 | 06:00 | 30/6 | 1.15738 | 1.15669 | 0 |
| EURUSD | 2025-11-03 | 08:00–08:30 | 06:00 | 30/6 | 1.15377 | 1.15341 | 0 |
| USDJPY | 2025-03-07 | 08:00–08:30 | 06:00 | 30/6 | 147.646 | 147.42 | 0 |
| USDJPY | 2025-03-10 | 08:00–08:30 | 06:00 | 30/6 | 147.696 | 147.503 | 0 |
| USDJPY | 2025-03-28 | 08:00–08:30 | 06:00 | 30/6 | 150.846 | 150.735 | 0 |
| USDJPY | 2025-03-31 | 08:00–08:30 | 05:00 | 30/6 | 149.246 | 149.069 | 0 |
| USDJPY | 2025-10-24 | 08:00–08:30 | 05:00 | 30/6 | 153.034 | 152.889 | 0 |
| USDJPY | 2025-10-27 | 08:00–08:30 | 06:00 | 30/6 | 153.141 | 152.978 | 0 |
| USDJPY | 2025-10-31 | 08:00–08:30 | 06:00 | 30/6 | 154.096 | 153.886 | 0 |
| USDJPY | 2025-11-03 | 08:00–08:30 | 06:00 | 30/6 | 154.23 | 154.102 | 0 |

## Execution and history-limit handling

The terminal's existing **500,000-bar** chart limit excludes the March 2025 M1 windows: the initial Python request returned a clipped older-available boundary bar from June, outside the requested interval. That bar was not used as a March observation. [CopyRates documents the maximum-bar restriction](https://www.mql5.com/en/docs/series/copyrates). No production code, chart-limit preference or terminal restart was used to bypass it.

For the eight spring cases, [ORB_Clock_Range_Check.mq5](ORB_Clock_Range_Check.mq5) includes the **unchanged ORB_Range_Check.mq5 source**, renaming only its OnStart handler for invocation by a tester-only adapter. At 09:00 on each historical date it executes the actual diagnostic function and exports the underlying M1/M5 bars. Native tester maxbars is 10,000,000, and those windows are available at their historical date. The adapter uses **1-minute OHLC solely to load real historical bars**; it contains no trade calls and does not initialize ORB_EA. Each run retained the $993 deposit unchanged, all eight inputs and full native journals. [Spring diagnostic output](spring_diagnostic_experts.log), `tester_spring/` per-case logs and presets, and the adapter's 0-error/0-warning compiler log are retained.

The spring exported M1 extrema and timestamps were additionally compared with independently fetched M5 **chart-series** bars from the terminal. Both have the exact expected timestamps. For the eight autumn cases, the prior actual Navigator script executions, their M1/M5 chart exports and printed values were reused, after confirming the installed script and common-include hashes are unchanged. [Autumn actual output](autumn_diagnostic_experts.log). This distinguishes reused checks from freshly executed spring cases; none is claimed to be a manual crosshair measurement.

[Detailed CSV](transition_checks.csv), [JSON](transition_checks.json). Each symbol's `ranges/` directory holds the comparison bars.

## Future dates

As of **22 October 2026, Africa/Lagos**, dates after 25 October and 1 November have not occurred. Actual EURUSD/USDJPY range checks for **26 October** and **2 November** are **NOT YET AVAILABLE**, not passes or missing-history failures. [Future-case status](future_checks_not_available.csv). The shared-function projections for those dates were calculated separately; they are not future market observations.
