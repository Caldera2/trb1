# Saved backtest coverage — 12 November 2026

**The main three-pair forex baseline covers 65 trading weekdays per pair: 22 July through 20 October 2026.** That is 91 calendar days and **195 pair-days** across EURUSD, GBPUSD and USDJPY. It is the same 65 dates for each pair, not 195 different market dates.

The validated regression has 137 entries: EURUSD 47, GBPUSD 49 and USDJPY 41. It belongs to frozen v1.00, not installed v1.03.

## Saved strategy reports

| Inclusive dates actually requested | Calendar days | Weekdays | Saved strategy HTML files |
| --- | ---: | ---: | ---: |
| 21 July–20 October 2026 | 92 | 66 | 1 |
| 22 July–20 October 2026 | 91 | 65 | 21 |
| 12–16 October 2026 | 5 | 5 | 5 |
| Total files | — | — | **27** |

Tester INIs use exclusive end dates: `ToDate=2026.10.21` excludes 21 October; the one-week runs use `ToDate=2026.10.17`. Weekdays are calendar counts, not independent proof of complete tick coverage on every day. Crypto may have weekend ticks, so a forex weekday count does not describe its full possible trading calendar.

The 27 files contain **19 distinct HTML contents**. This is an artifact inventory, **not an exact count of tester executions**: repeated runs can produce identical contents, copies can create extra files, and failed/aborted runs may not leave a report. The five one-week diagnosis reports overlap the main date window; they do not add five new dates each.

The longest saved strategy window spans 92 calendar days, with at most 66 distinct weekdays across these overlapping date ranges. The main comparable three-pair baseline remains 65 weekdays.

## Other test artifacts

There are also six one-day logging-fixture HTMLs and two restart-harness HTMLs: **35 HTML test reports in total**. These are functional checks, not eight additional strategy performance runs. Clock/range diagnostics and unit cases also should not be added to strategy day counts.

ETHUSD/SOLUSD reports with no entries do not validate order mechanics. Historical crypto results remain research only under the recorded close-only restrictions. BTC history failures did not produce a completed strategy report.

**No fresh backtest was started during the code audit. No saved strategy HTML in this inventory extends into November.** Current v1.03 has targeted functional checks but no saved full strategy regression equivalent to the frozen 137-trade baseline.

Per-file dates, categories and hashes: [backtest_inventory.json](backtest_inventory.json). Audit findings: [AUDIT.md](AUDIT.md).
