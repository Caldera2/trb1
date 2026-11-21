# Code trace — exact unchanged production files

References below refer to the current [EA](../../ORB_EA.mq5) and [shared clock include](../../ORB_Common.mqh). The matching installed hashes are in [before.json](before.json) and [after.json](after.json).

| Location | Behavior |
| --- | --- |
| ORB_Common.mqh:6–7 | ORB_SERVER=0, ORB_UTC=1, ORB_LONDON=2, ORB_NEW_YORK=3; ORB_DST_EU=1, US=2. |
| ORB_EA.mq5:28–36 | Broker standard offset 120 minutes, EU DST; Session A zone SERVER and 08:00 start / 17:00 end / 12:00 cutoff. |
| ORB_Common.mqh:34–46 | EU daylight interval starts/ends on the last Sundays in March/October at 01:00 UTC; US uses second Sunday March 07:00 UTC / first Sunday November 06:00 UTC. |
| ORB_Common.mqh:49–58 | Effective broker offset = standard + 60 if its rule is active. Server = UTC + effective offset; FromServer iterates UTC = server − effective offset. Thus configured summer is +180, winter +120. |
| ORB_Common.mqh:62–74 | London uses EU DST (+60/0); New York uses US DST (−240/−300). SERVER returns the server wall time directly. |
| ORB_Common.mqh:77–95 | LocalToServer returns SERVER labels unchanged. For city zones it first finds UTC and then applies the broker offset. Nonexistent/repeated city wall times are rejected; the direct SERVER branch has no city conversion. |
| ORB_EA.mq5:190, 1001–1003 | Exit sentinel initially −1. Nonempty exit parses HH:MM; empty input retains −1. Start/end/cutoff strings parse into minutes. |
| ORB_EA.mq5:327–343 | UpdateSessions obtains date in each session zone and calls ORB_MakeWindow with that zone, parsed schedule, range length and exit sentinel. It also retains the previous session date for overnight handling. |
| ORB_Common.mqh:112–130 | Builds local start/end/cutoff/exit, translates each to server time, rejects a window crossing a clock discontinuity, and sets range_end = start + range minutes. At line 121, empty exit (−1) uses the session end. |
| ORB_EA.mq5:303–304, 644–651, 705 | EntryDeadline is the earlier of cutoff and hard exit when enabled; new entries are gated against it. |
| ORB_EA.mq5:349–360 | After range end, builds the closed M1 range from the scheduled interval. |
| ORB_EA.mq5:798–817, 903–905 | Saves/recovers the position's scheduled exit and attempts its hard close on the first available managed tick at/after that time. |
| ORB_EA.mq5:466–486 | Applies the session-local weekday filter; default Saturday/Sunday are off. |

The default SERVER anchor stays 08:00 even if the UTC/DST inputs are changed; those inputs are not a way to move an ORB_SERVER session to London. They supply UTC/city conversion and discontinuity checks. That is why matching a SERVER range with a SERVER chart alone cannot establish the absolute UTC offset: the independent exchange-linked bar check is required.

The default completed range is [08:00,08:30), entry cutoff 12:00, exit 17:00 **server**. The interval excludes the M1 candle starting at 08:30. Empty InpExitTime correctly falls back to 17:00. As usual, an EA time exit requires a tick and an operational terminal/connection; it is not an offline broker timer.

[ORB_Clock_Probe.mq5](ORB_Clock_Probe.mq5) runs the actual ORB_MakeWindow and conversion functions without loading the EA. It produced 39 windows (SERVER/London/New York across 13 dates), all independently matched against IANA Europe/Helsinki, Europe/London and America/New_York with **zero-minute** conversion differences. Helsinki is used only as an independent +2/EU timezone reference, not an assumption about the broker's physical location. [Native rows](clock_windows_native.csv), [verified rows](clock_windows_verified.csv). The probe and tester adapter compiled 0 errors / 0 warnings. Production source was not recompiled or changed because no miscalculation was proven.
