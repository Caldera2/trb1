# Approved battery and time check — 25 October 2026

**The two approved outcomes are verified.** Battery sleep and hibernate were already Never. One administrator resync succeeded. All persistent time configuration is unchanged; no other system setting or MT5 state was changed.

| Item | Before | Action / exact command | Verified after | Undo |
| --- | --- | --- | --- | --- |
| Battery sleep | DC STANDBYIDLE=0 | Read `powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE`; no write needed | Never (0) | No change to undo |
| Battery hibernate | DC HIBERNATEIDLE=0 | Read `powercfg /query SCHEME_CURRENT SUB_SLEEP HIBERNATEIDLE`; no write needed | Never (0) | No change to undo |
| Time | Leap 3, stratum 0, sync error 1 | **`w32tm /resync`**, administrator, once successfully executed | **Leap 0, stratum 5, error 0**, last successful sync **14:15:51 Lagos** | One-time clock correction; no persistent setting to undo. Do not restore the incorrect time |
| Source/configuration | `time.windows.com,0x9` | No configuration command needed | Same source; configuration readbacks identical | No change to undo |

The first unelevated request was denied by Windows (`0x80070005`) and did not synchronize. After the user accepted UAC, the first actual administrator resync succeeded. **No `/rediscover`, Cloudflare addition, service restart or reboot was needed.** [Before](before.json), [exact commands](time_steps.json), [helper result](time_result.json), [final independent readback](final_readback.json).

The subsequent optional direct offset probe timed out three times. Independent Windows Time status still showed leap 0 / stratum 5 / error 0. This verifies a successful current synchronization, not continuous network reliability. No further resync or network change was attempted. [Probe](ntp_probe_after.txt).

## Recording gap and reboot evidence

The missing interval remains **24 Oct 18:37:30 UTC to 25 Oct 01:44:53 UTC: 7:07:23**. It is a setup operational interruption with missing evidence, never a PASS.

Windows records **Kernel-General 12 at 24 Oct 21:06:48 Lagos** (OS startup), then **Kernel-Power 41 at 21:06:52** (unclean reboot), inside the gap. This establishes an unclean reboot, but cannot distinguish crash, power loss or forced reset. Sleep alone is not established as the cause. The later MT5 start lacked four-instance initialization until the separately authorized restoration. [Power events](overnight_power_events.json), [gap finding](recording_gap_finding.json).

DC idle sleep and hibernate were already zero at the start of this task. Never idle timeouts do not prevent critical-battery protection, manual sleep, lid actions, power loss or crashes. Lid, display and all other settings were left unchanged.

## MT5 and logger

MT5 remained **PID 14720** with the same start time. No UI action, terminal API connection, relaunch, chart/profile/EA/input/preset/logger/Algo Trading change or data-folder write occurred. No order or position action occurred. Startup was not changed.

Latest logger row: **2026.10.25 13:19:56 UTC / 2026.10.25 15:19:56 broker**, **23.2 seconds old**, connected=1, positions=0, balance/equity **$994.04**. [Freshness evidence](logger_final.json).

The task does not claim a new per-chart inspection or a real reboot-recovery PASS. The deliberate no-position reboot test remains a future pre-start test after 16:00 Lagos on a weekday; no reboot was performed or scheduled here.

## Findings reported without changes

- **Disk:** MT5 data is on C:. Free space is **12.05 GiB** (12,936,732,672 bytes), below the proposed **20 GiB** reserve. No cleanup, deletion or history download occurred.
- **Connection:** current SSID **`Galaxy A07 1931`** is consistent with a **Samsung phone hotspot**, inferred from its name. Phone charging, hotspot timeout and cellular reliability are not visible from this PC. [Interface readback](wifi_interface_readback.txt).
- **Power:** at final readback, Windows detects **battery operation, not mains**, battery **64%**. Plugging the charger in is a physical action; a mains connection has not been verified.
- **Unchanged earlier issues:** Wi-Fi device-level power-off checkbox remains unverified; Startup shortcut recovery remains untested. No driver, firewall, adapter, Startup or unrelated registry setting changed.

Monday still requires mains, fresh minute rows, connection and the planned range/chart check. A gap above two minutes warrants investigation; it does not by itself distinguish sleep, shutdown, detachment or connectivity/data problems. No EA input changes are proposed.

Command semantics were checked against [Microsoft's Windows Time reference](https://learn.microsoft.com/en-us/windows-server/networking/windows-time-service/Windows-Time-Service-Tools-and-Settings). Work stops after this report.
