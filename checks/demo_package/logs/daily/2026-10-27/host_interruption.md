INVESTIGATE — 27 October is NOT CLEAN: sleep/hibernate interruption and missing session coverage. No mechanics halt identified so far.

This is an interim finding, recorded after the PC resumed at about 10:26 Lagos. The full Prompt B mechanics review remains due after 16:00; the read-only recorder is active through 16:05 if the PC remains running.

- Logger gap: **06:38:26–10:26:12 Lagos (3:47:46)**, spanning the opening range and the 07:00 session boundary.
- Windows records Modern Standby at 06:38:53 (Screen Off Request), a lid-related transition at 06:38:57, network disconnection during standby, and **Hibernate from Sleep - Standby Battery Budget Exceeded** at 09:03:30. Resume includes a lid-related event at about 10:26:05. The user subsequently confirmed closing the lid and unplugging the PC while travelling; the event labels alone do not identify the person.
- Native MT5 connection loss at **07:00:39.094**, reauthorization **10:26:17.748**; another brief access-point change at 10:26:49–10:26:51. MT5 PID **14020 is unchanged**; no reboot observed today.
- At 10:27: PC on battery, 89%. Phone charging and hotspot auto-off disabled were confirmed by the user before the session. Do not infer a charger or phone fault.
- Windows Time now reports **leap 0, stratum 5**, source time.windows.com; last successful synchronization 10:26:28. No agent resync or time-setting change occurred.
- After reconnection the EA rebuilt the ranges: EURUSD **1.11679/1.11643**, GBPUSD **1.33347/1.33295**, USDJPY **157.833/157.699**. All agree with complete native M1/M5 bars by **0 points**. No extra native range script was run today.
- Current native ledger: **no opening trades, no positions, no pending orders**, equity 1002.24. The current failed host gate does not itself establish a mechanics failure. No Algo Trading toggle or manual account action was taken.

**Start decision:** the originally required four clean days, 27–30 October, can no longer all pass. Official counting on 2 November is **not qualified** under that gate. Delay or a VPS followed by its own clean qualification are the existing options; no replacement start date or migration is selected here. The 27 October interrupted day is excluded from comparisons, with raw mechanics evidence retained.

**26 October baseline lines (Lagos):**

| Pair | First start | After restart | Baseline at both |
| --- | --- | --- | --- |
| EURUSD | 08:48:57.404 | 09:00:01.107 | 994.04 |
| GBPUSD | 08:48:58.478 | 09:00:01.107 | 994.04 |
| USDJPY | 08:48:57.400 | 09:00:01.182 | 994.04 |

[Exact six lines](yesterday_baseline_lines.txt). None is zero. The user confirmed Sunday evening's shutdown and Monday morning's restart were intentional. Monday's separate 16:31 restart remains unconfirmed and is outside today's qualification session.

[Raw evidence](host_interruption.json), [Windows power events](raw/power_events_session_interruption.json), [daily report](../2026-10-27.md). No input, preset, source, binary, global variable, PC setting or trading control was changed. Wednesday's deliberate no-position reboot test remains pending; today's sleep/resume is not that test.

User clarification recorded 2026-10-27T09:52:16.960725+00:00: lid closure and unplugging were intentional while travelling. This explains the interruption; it does not restore missing samples or make the day clean. No unexplained reboot, phone fault or charger fault is inferred from this event. [Exact confirmation](travel_interruption_confirmation.json).


After-session reconciliation — recorded 2026-10-27T19:28:13.680914+01:00

**INVESTIGATE / NOT CLEAN.** Native deal history contains **zero opening trades** for 27 October; account equity/balance is 1002.24, and there are **no current positions or orders**. All three daily ranges match native M1/M5 bars by zero points; all eight installed frozen hashes match. There are 36 recorded mechanics rows: {'NOT EXERCISED': 21, 'PASS': 6, 'INVESTIGATE': 9}. No mechanics FAIL was identified; unexercised trade behavior is not a PASS.

The session-overlapping logger gaps were **06:38:26–10:26:12 Lagos (3:47:46)** and **14:05:08–18:54:46 Lagos (4:49:38)**. 142 minute samples within the session are flagged disconnected. The morning lid closure/unplugging was confirmed by the user as travel-related. A separate Explorer power-off request at **14:05:58** and the afternoon sleep/hibernate are recorded; their intent is unconfirmed. Do not infer it from Explorer alone.

The old read-only recorder did not survive that power action and did **not** write the planned 16:05 final report. Its stale running flag was reconciled after confirming the process was absent. This final review was completed late at the user's follow-up, without relaunching MT5 or changing any settings. MT5 itself was already running as PID **14572**, started 18:54:36, connected with Algo Trading enabled. Four expected initialization lines and positive 1002.24 day baselines appear at 18:54; no zero baseline is shown. The PC is currently plugged in and charging.

Tomorrow's next **pre-start demo** session is Wednesday **28 October**: range **07:00–07:30 Lagos**, entries possible **07:35 until before 11:00**, hard exit **16:00**. An entry requires a natural eligible signal and passing filters. The official counting start remains unqualified; no replacement date has been selected. The separately planned Wednesday reboot test remains unexercised.

[Final evidence](FINAL_RECONCILIATION.json), [full daily report](../2026-10-27.md), [36 rule rows](review_final.json), [afternoon events](raw/afternoon_evening_windows_events.json). No source, binary, preset, input, chart/EA attachment, global variable, PC setting, account order or trading control was changed.
