# Host qualification decision — 26 October 2026

**27 October interim result: NOT CLEAN.** The logger gap from **06:38:26 to 10:26:12 Lagos (3:47:46)** overlaps the qualification window and opening range. Windows records Modern Standby, a lid-related transition, and battery-budget hibernation; native MT5 records a session-time connection loss. No reboot was observed. The original requirement that **all four 27–30 October days be clean is no longer achievable**, so a 2 November official start is not qualified under that gate. Delay or VPS/new clean qualification remains to be selected; no substitute start date, migration, setting change or trading action is authorized by this finding. [Evidence](logs/daily/2026-10-27/host_interruption.md). The complete after-session mechanics review remains due after 16:00.

This is the user's operational start gate. It changes no strategy rule, EA input, binary, global variable or trading control.

**26 October is INTERRUPTED / PRE_START / EXCLUDED FROM COMPARISONS** for EURUSD, GBPUSD and USDJPY. Retain the trade, range, sizing, BE and cost evidence. The user confirmed Sunday's shutdown and Monday's restart were intentional. That explains those requests, but does not make the missed opening range an uninterrupted session. A 26 October INVESTIGATE verdict is not itself a mechanics halt. Any actual mechanics FAIL or valid equity drawdown above 12% still follows PASS_FAIL.md.

## Four-day qualification

Assess **Tuesday 27 through Friday 30 October**, each separately:

- The logger must cover **07:00–16:00 Lagos / 08:00–17:00 server** with no gap **greater than 120 seconds**. Preserve samples just before/at the start and at/after the end so boundary gaps cannot be hidden.
- There must be **no unplanned restarts** on the qualification days. Record all restart events and distinguish the specifically planned Wednesday test from any unexplained event. Never infer intent from Explorer alone; keep user confirmation where needed.
- **User clarification dated 27 October:** there must also be **no disconnect during 07:00–16:00 Lagos**. Check both logger connection flags and native terminal connection-loss lines, including drops shorter than the logger's one-minute cadence. Observer errors require investigation. The earlier two-condition wording is superseded by this explicit third condition.
- Record the existing morning checks: mains power, connection, four expected instances, a recent logger row, and time status. A continuous CSV alone does not prove the phone is powered or that every sample was connected/fresh. Missing evidence for any qualification condition remains INVESTIGATE, not PASS. Report overnight interruptions separately from the defined session window. This gate does not waive any separate mechanics or P11 evidence rule.
- Keep raw disconnected/uninitialized logger rows, but do not treat startup zero equity as an actual loss. Report excluded rows and missing coverage separately.

Use [HOST_QUALIFICATION.csv](logs/HOST_QUALIFICATION.csv). All four dates start **PENDING**. No future day is pre-approved or counted clean.

**If all four days are clean:** the earliest official count starts Monday **2 November**. Otherwise **delay the official start or move to a VPS**, then start only after that host's own clean week. No VPS purchase, migration, automatic restart or delayed start date has been selected here. Do not begin official counting on a host that keeps dropping.

## Wednesday test

**Wednesday 28 October, after 16:00 Lagos**, only when no position or pending order is open: perform the deliberate reboot/login/recovery test as separately controlled pre-start work. Verify the four frozen programs, final magics, positive day baseline, connected state, fresh minute samples, protection/ownership as applicable and no duplicate deals. Record exact before/after times and native log lines. Do not force-close a position to make the test possible, change presets or reset globals. A planned test is not a PASS until observed. No reboot is scheduled by this document.

## Daily clock and power observations

Compare the PC clock with **time.is once per day** for the next few days and record the displayed offset and uncertainty. A page-load failure is NOT MEASURED. On 27 October the user authorized an administrator `w32tm /resync` only if the measured offset is more than a few seconds; this does not authorize any source, service or network change. The 27 October reading was 0.6 seconds behind (reported accuracy ±0.676 seconds), so no resync was attempted. Keep the PC on mains; phone charging/hotspot timeout must be checked on the phone. The user confirmed Monday's afternoon battery interval was intentional unplugging; no charger fault was inferred.

The first BE observation was approximately **4 seconds** from the first qualifying broker tick to the PC-timestamped success line. Retain it as a watch item; the unsynchronized PC clock means it is not a precise measurement of network latency. Report repeats without retuning the EA.

The frozen EA itself uses broker **TimeCurrent**, so PC-clock drift does not directly retime its cutoff/exit. The PC clock still matters to timestamp alignment in the monitoring evidence. [Source check](CLOCK_SOURCE.md).
