INVESTIGATE — interrupted live-demo session; recording resumed, no new entry window today.

Observed about 13:48–13:55 Lagos. MT5 was already running as PID 14572, connected with Algo Trading enabled. No position or pending order is currently open. The EA's entry cutoff was **11:00 Lagos**; the next scheduled first-entry opportunity is **07:35 Lagos on Thursday 29 October**, following the 07:00–07:30 opening range. The session was not reset and no order was forced.

The broker closed both morning shorts at their original SLs while the terminal was disconnected:

| Symbol | Position | Closing broker time | Closing Lagos time | Native all-in loss | Logged budget | Loss / budget |
| --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 1386152028 | 09:38:28 | 08:38:28 | 4.86 | 5.0139 | 96.930533% |
| GBPUSD | 1386131429 | 10:19:55 | 09:19:55 | 5.10 | 5.0112 | 101.772031% |

Both are within the existing **115% P5 limit**. Entry/exit commission, swap and fee are zero in native deals. The balance moved from 1002.24 to 992.28, matching the two closed positions. This is execution/cost reconciliation, not a strategy-performance judgment.

GBPUSD's quote-based native planned loss was 4.50. The 0.00005 adverse entry difference contributes 0.30 and the 0.00005 adverse SL-exit difference contributes 0.30, giving 5.10. EURUSD's planned loss and realised price loss are both 4.86, with no entry/exit price difference in the retained references. The allocation differences from budget are -0.5112 and -0.1539 respectively; the planned native amounts fit the budgets.

Native journal connection loss: **08:01:47.566 Lagos**, reauthorization **13:47:51.396**. GBPUSD first reached its actual-fill 1R Ask threshold at **09:12:14.487 broker / 08:12:14.487 Lagos**, during that outage. There is no successful BE modification line. That event remains **INVESTIGATE: management unavailable while offline**; it is not a BE PASS. EURUSD did not reach 1R in the available trade tick history, so its BE trigger is NOT EXERCISED. Both original broker SLs remained effective. All three ranges still match native M1/M5 bars by zero points.

Windows records additional Modern Standby transitions and a lid-related exit at 13:47:18. Their physical cause has not been reconfirmed for this later interval. Do not infer a charger fault or who operated the lid. At 13:53 the PC was on battery, discharging, 91%; Windows Time reported leap 3. No PC setting, resync, service or network change was made.

The separate Python recorder stopped at **11:11 Lagos** when a Windows event-log query exceeded 30 seconds. Its original failure is preserved in `observer_failure_111144UTC_preserved.json`. Only the offline collector changed: Windows readback timeout/launch errors now return explicit unavailable evidence, allowing recording to continue. A real harmless timeout probe and normal JSON readback passed; a timeout does not earn a clean-host PASS. No frozen MQL5 source, include, binary, preset or live input changed. All eight installed frozen hashes still match.

The read-only recorder resumed as PID **25136**, with deadline **16:05 Lagos**, if the PC stays running. It performs no automatic trading or protective action. The independent MT5 equity logger is separate. No startup entry, scheduled task, terminal restart, Algo Trading toggle or position modification occurred.

Today remains **NOT CLEAN / PRE_START**, and all three symbols are excluded from uninterrupted demo/tester comparisons because the later outage affected entries and management. The official start remains unqualified; no replacement start date is selected. The planned flat-account reboot test remains pending after the session and daily review; no automatic reboot is scheduled.

[Native trade reconciliation](trade_mechanics.json), [BE tick evidence](raw/BE_1386131429.json), [collector timeout verification](raw/collector_timeout_verification.json), [resumed recorder](observer_state.json), [daily report](../2026-10-28.md).
