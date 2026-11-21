# Limited PC readiness verification — 25 October 2026

**INVESTIGATE: Windows Time currently reports not synchronized; Wi-Fi device-level power-off permission remains unverified. No new system settings were changed.** The power and update outcomes were already in place from the earlier approved changes.

## Approved outcomes and readback

| Outcome | Current evidence | Result |
| --- | --- | --- |
| No automatic sleep / hibernate on AC | Active Balanced plan: STANDBYIDLE=0, HIBERNATEIDLE=0 | Verified Never / Never |
| Disk spin-down / USB suspend on AC | DISKIDLE=0; USB selective suspend=0 | Verified Never / Disabled |
| Display | VIDEOIDLE=0 | Existing value retained |
| Wi-Fi device “allow computer to turn off” | Named adapter power query returns “A device attached to the system is not functioning”; the exact Wi-Fi PnP ID has no MSPower_DeviceEnable match | Unverified; no setting, driver or adapter state changed |
| Windows Update | Both feature and quality pause flags=1, expiry 29 Nov 2026 01:17:09 UTC / 02:17 Lagos; manual active hours 06:00–18:00 | Paused beyond 2 November |
| Pending update restart | Windows Update RebootRequired=false; CBS RebootPending=false | No update/CBS reboot request observed |
| Other pending operations | Gaming Services DLL and Edge cleanup paths listed in PendingFileRenameOperations | Reported; not a scheduled reboot and not executed by this task |
| Windows Time startup/service | Automatic / Running; existing time.windows.com,0x9 peer | Verified |
| Windows Time synchronization | Leap Indicator 3, stratum 0, error “no time data”; last successful sync 11:30:06 Lagos | Not synchronized at check |
| Fresh source probe | Five successful replies: +0.664 to +0.790 seconds | Source reachable; current probe under one second |

No forced resync was run. The service's older phase value is +2.749 seconds, but fresh direct probes are below the user's one-second threshold. No source, service, firewall, network credential, driver or registry setting was changed to work around the unsynchronized state. This does not claim the ongoing time service is healthy merely because a direct probe succeeded.

Read commands and raw values are retained in [power_readback.json](power_readback.json), [system_before.json](system_before.json), [time_probe_before.txt](time_probe_before.txt), [time_status_current.txt](time_status_current.txt), [network_power_read.json](network_power_read.json) and [wifi_power_exact_match.json](wifi_power_exact_match.json). `SUB_USB` was not accepted as an alias; the read was repeated successfully using its documented GUID. No mutation followed the failed query.

## Clock-change evidence

| Saved sample UTC | Broker column | Difference |
| --- | --- | --- |
| 24 Oct 18:37:30 | 24 Oct 21:37:30 | +3 hours |
| 25 Oct 01:44:53 | 25 Oct 03:44:53 | +2 hours |

The CSV columns therefore show the expected seasonal offsets before and after the change. **There are no samples immediately bracketing 01:00 UTC** because of the previously documented recording gap; the exact rollover was not observed and earns no PASS. The sampled clock is not a substitute for Monday's chart/range verification.

The Experts file has no lines in the 01:45–02:15 Lagos window around the change. The three ORB initializations at 02:42–02:44 and logger initialization at 02:44 correspond to the separately approved restoration. No subsequent reinitialization or error appeared in the scan. Lack of log lines during the gap is missing coverage, not proof of successful rollover behavior. [Boundary CSV](equity_clock_boundary.csv), [passive snapshot](terminal_clock_before.json), [init/error scan](experts_reinitializations_errors.txt).

## MT5 continuity and limits

No clicks, keypresses, chart selection, terminal API connection, process launch/restart, Algo Trading action or write to the MT5 data folder was performed. The terminal remains PID **14720**, started 24 October, with active profile `ORB_Forward_Frozen_20261025`. The read-only saved profile contains the three ORB bindings and USDCAD logger; the latest actual native four-instance inspection was at **06:54 Lagos**, with no later reinitialization/error found.

A current logger row is under two minutes old, connected=1, balance/equity **$994.04**, open positions **0**. [Final snapshot](completion.json) records its exact timestamp and age. Pending orders and live per-chart attachments were not independently queried again because this approval prohibits MT5 interaction; earlier native/API verification found four instances and zero orders. This check made no account or trading change. No per-change before/after trade-state test is claimed, because there were **zero new changes**.

## Earlier changes outside this narrower list

These are historical actions, not new actions under this approval:

- A per-user **MetaTrader 5.lnk Startup entry** was created under the earlier broader Prompt A approval. It remains present and was not launched, changed or removed here. It does not satisfy a tested unattended reboot-recovery path. [Readback](prior_startup_entry_readback.json).
- That earlier approval also changed lid-close AC/DC to Do nothing, DC hibernation to Never, and DC Wi-Fi plan power mode to Maximum Performance. No battery-only setting was changed here.
- Four frozen instances were restored and a native profile saved under the user's separate “Verify and restore frozen instances” instruction. No part of that restoration was repeated now.

The current instruction says to report unlisted items rather than change them. Consequently no rollback was inferred or executed. Earlier before/after commands and original values remain in [the prior change record](../changes_2026-10-25/CHANGES.md).

## Other findings and Monday

The PC was **on battery at 75%** during this verification. Keep it connected to mains for the trading session. The Wi-Fi device checkbox, phone hotspot power settings, and requested 20 GiB disk reserve remain unverified/unmet; no driver work, network reset, deletion, installation or cleanup was attempted. Existing Edge/Gaming Services pending file operations were left untouched.

Monday's schedule remains: check before **07:00 Lagos**, range **07:00–07:30**, EURUSD history/chart comparison after **07:30**, cutoff **11:00**, hard exit **16:00**, then daily Prompt B review. The latest no-touch instruction means no MT5 diagnostic was run today or scheduled automatically. Do not change any EA input or source. Official trade counting still starts **2 November**.

There is no new change to undo. This verification stops with the findings above.
