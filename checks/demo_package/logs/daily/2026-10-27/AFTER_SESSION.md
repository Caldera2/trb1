INVESTIGATE — logger gap >120 seconds in session; session disconnect or unavailable terminal; restart/sleep event requires classification; no automatic intent inference; mechanics evidence needs review

2026-10-27, AFTER_SESSION, PRE_START. Captured 19:28:14 Lagos.

Host clean-day result: **NOT CLEAN**. Window 07:00–16:00 Lagos / 08:00–17:00 server (UTC+2). A future or incomplete session cannot PASS.

The 26 October baseline question is closed: the six 08:48/09:00 lines all show **994.04**, none zero. User confirmed the Sunday shutdown and Monday morning restart were intentional. See [exact lines](2026-10-27/yesterday_baseline_lines.txt).

Morning clock: time.is showed 0.6 seconds behind, accuracy ±0.676 seconds; resync attempted=False. Windows Time service status is retained separately in system_preflight.json/system_final.json. The user confirmed that the phone was charging and hotspot auto-off was disabled before the session.

Logger latest sample age: 24.7 s. Session gaps >120 s: 2; disconnected samples: 142; native journal connection-loss lines: 9.
Overnight since yesterday 16:00 Lagos: gaps >120 s=2; disconnected samples=35. Exact intervals are retained in equity_review.json, separately from the later qualification window.

Native open positions: 0; pending orders: 0. No position was opened, closed or modified by this recorder.

- EURUSD: range [1.11679, 1.11643]; matches=True; skip counts {}.
- GBPUSD: range [1.33347, 1.33295]; matches=True; skip counts {}.
- USDJPY: range [157.833, 157.699]; matches=True; skip counts {'closed higher-timeframe EMA': 1}.

Valid day samples=557; sampled high/low=1002.24/1002.24; phase peak=1002.24000000; maximum sampled phase DD=0.1478639651520601047036726212%. Disconnected/uninitialized rows excluded from equity metrics and retained raw.

[Evidence and all mechanics rows](2026-10-27/review_final.json). Unknown/unexercised cases are retained. Minute samples cannot exclude brief excursions between samples.

Wednesday 28 October's deliberate reboot test remains NOT EXERCISED: after 16:00 Lagos, with no position or pending order, verify the four frozen programs and final magics after login. No reboot has been scheduled or performed here.

The earliest official count is 2 November, conditional on all four 27–30 October days meeting the recorded clean-host gate. No source, binary, preset, input, global variable or Algo Trading change was made.


After-session reconciliation — recorded 2026-10-27T19:28:13.680914+01:00

**INVESTIGATE / NOT CLEAN.** Native deal history contains **zero opening trades** for 27 October; account equity/balance is 1002.24, and there are **no current positions or orders**. All three daily ranges match native M1/M5 bars by zero points; all eight installed frozen hashes match. There are 36 recorded mechanics rows: {'NOT EXERCISED': 21, 'PASS': 6, 'INVESTIGATE': 9}. No mechanics FAIL was identified; unexercised trade behavior is not a PASS.

The session-overlapping logger gaps were **06:38:26–10:26:12 Lagos (3:47:46)** and **14:05:08–18:54:46 Lagos (4:49:38)**. 142 minute samples within the session are flagged disconnected. The morning lid closure/unplugging was confirmed by the user as travel-related. A separate Explorer power-off request at **14:05:58** and the afternoon sleep/hibernate are recorded; their intent is unconfirmed. Do not infer it from Explorer alone.

The old read-only recorder did not survive that power action and did **not** write the planned 16:05 final report. Its stale running flag was reconciled after confirming the process was absent. This final review was completed late at the user's follow-up, without relaunching MT5 or changing any settings. MT5 itself was already running as PID **14572**, started 18:54:36, connected with Algo Trading enabled. Four expected initialization lines and positive 1002.24 day baselines appear at 18:54; no zero baseline is shown. The PC is currently plugged in and charging.

Tomorrow's next **pre-start demo** session is Wednesday **28 October**: range **07:00–07:30 Lagos**, entries possible **07:35 until before 11:00**, hard exit **16:00**. An entry requires a natural eligible signal and passing filters. The official counting start remains unqualified; no replacement date has been selected. The separately planned Wednesday reboot test remains unexercised.

[Final evidence](FINAL_RECONCILIATION.json), [full daily report](../2026-10-27.md), [36 rule rows](review_final.json), [afternoon events](raw/afternoon_evening_windows_events.json). No source, binary, preset, input, chart/EA attachment, global variable, PC setting, account order or trading control was changed.
