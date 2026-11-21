"""Compile recorded readbacks into the limited battery/time report."""
from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import re

ROOT = Path(__file__).resolve().parent
load = lambda name: json.loads((ROOT / name).read_text(encoding="utf-8-sig"))
before, after, final = (load(n) for n in ("before.json", "after.json", "final_readback.json"))
result, steps, gap = (load(n) for n in ("time_result.json", "time_steps.json", "recording_gap_finding.json"))
assert result["Synchronized"] and not result["PeerChanged"]
assert result["BeforePeers"] == result["AfterPeers"] == "time.windows.com,0x9"
assert re.search(r"Leap Indicator:\s*0\(", final["Status"])
assert re.search(r"Last Sync Error:\s*0\s", final["Status"])
assert before["MT5"]["ProcessId"] == after["MT5"]["ProcessId"] == final["MT5"]["ProcessId"] == 14720
for snapshot in (before, after):
    for setting in ("Sleep", "Hibernate"):
        assert re.search(r"Current DC Power Setting Index:\s*0x00000000", snapshot[setting])
assert sum(s["Command"] == "w32tm /resync" for s in steps) == 1
assert not any(s["Command"].split()[1] == "/config" or "/rediscover" in s["Command"] for s in steps)
config_reads = [s["Output"] for s in steps if s["Command"] == "w32tm /query /configuration"]
assert len(config_reads) == 2 and config_reads[0] == config_reads[1]

data = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
rows = list(csv.DictReader((data / "MQL5/Files/equity_log_2026-10.csv").open(encoding="utf-8-sig")))
last = rows[-1]
age = (datetime.now(timezone.utc) - datetime.strptime(last["utc_time"], "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)).total_seconds()
assert 0 <= age < 120 and last["connected"] == "1"
free_gib = final["Drive"]["FreeSpace"] / 1024**3
summary = {
    "checked_UTC": datetime.now(timezone.utc).isoformat(),
    "status": "APPROVED BATTERY/TIME OUTCOMES VERIFIED; OPERATIONAL FINDINGS RETAINED",
    "DC_sleep_before_after_seconds": [0, 0], "DC_hibernate_before_after_seconds": [0, 0],
    "power_change_needed": False,
    "only_successful_mutating_command": "w32tm /resync (administrator)",
    "unelevated_attempt": "Access denied; did not synchronize",
    "resync_successful": True, "last_successful_sync_Lagos": "2026-10-25 14:15:51",
    "leap_indicator": 0, "stratum": 5, "sync_error": 0,
    "source": "time.windows.com,0x9", "source_changed": False,
    "rediscovery_used": False, "cloudflare_added": False,
    "time_configuration_before_after_identical": True,
    "rollback": "No timeout or persistent time configuration change. One-time correction needs no settings rollback; do not restore the incorrect clock.",
    "direct_probe_after": "Three direct offset probes timed out; independent Windows Time status remained synchronized. No further resync or network change.",
    "MT5_PID_before_after": [14720, 14720], "MT5_actions": False,
    "MT5_data_folder_writes": False, "service_restart": False, "reboot": False,
    "startup_shortcut_changed": False,
    "logger_last_row": last, "logger_age_seconds": round(age, 1),
    "free_disk_bytes": final["Drive"]["FreeSpace"], "free_disk_GiB": round(free_gib, 2),
    "reserve_target_GiB": 20, "reserve_met": free_gib >= 20,
    "network_SSID": "Galaxy A07 1931", "network_inference": "Consistent with a Samsung phone hotspot; phone not inspected",
    "mains_connected_at_final_readback": final["Power"]["PowerOnline"],
    "battery_percent_at_final_readback": final["Battery"]["EstimatedChargeRemaining"],
    "setup_gap": gap, "real_reboot_recovery_test": "NOT EXERCISED",
    "limits": "Never idle sleep does not disable critical-battery protection, manual sleep, lid actions, power loss or crashes."
}
(ROOT / "completion.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
(ROOT / "logger_final.json").write_text(json.dumps({"observed_UTC": summary["checked_UTC"], "last_rows": rows[-3:], "age_seconds": round(age, 1)}, indent=2) + "\n", encoding="utf-8")

report = f"""# Approved battery and time check — 25 October 2026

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

Latest logger row: **{last['utc_time']} UTC / {last['broker_time']} broker**, **{age:.1f} seconds old**, connected=1, positions={last['open_positions']}, balance/equity **$994.04**. [Freshness evidence](logger_final.json).

The task does not claim a new per-chart inspection or a real reboot-recovery PASS. The deliberate no-position reboot test remains a future pre-start test after 16:00 Lagos on a weekday; no reboot was performed or scheduled here.

## Findings reported without changes

- **Disk:** MT5 data is on C:. Free space is **{free_gib:.2f} GiB** ({final['Drive']['FreeSpace']:,} bytes), below the proposed **20 GiB** reserve. No cleanup, deletion or history download occurred.
- **Connection:** current SSID **`Galaxy A07 1931`** is consistent with a **Samsung phone hotspot**, inferred from its name. Phone charging, hotspot timeout and cellular reliability are not visible from this PC. [Interface readback](wifi_interface_readback.txt).
- **Power:** at final readback, Windows detects **{'mains power' if final['Power']['PowerOnline'] else 'battery operation, not mains'}**, battery **{final['Battery']['EstimatedChargeRemaining']}%**. Plugging the charger in is a physical action; a mains connection has not been verified.
- **Unchanged earlier issues:** Wi-Fi device-level power-off checkbox remains unverified; Startup shortcut recovery remains untested. No driver, firewall, adapter, Startup or unrelated registry setting changed.

Monday still requires mains, fresh minute rows, connection and the planned range/chart check. A gap above two minutes warrants investigation; it does not by itself distinguish sleep, shutdown, detachment or connectivity/data problems. No EA input changes are proposed.

Command semantics were checked against [Microsoft's Windows Time reference](https://learn.microsoft.com/en-us/windows-server/networking/windows-time-service/Windows-Time-Service-Tools-and-Settings). Work stops after this report.
"""
(ROOT / "REPORT.md").write_text(report, encoding="utf-8")
(ROOT.parent / "CURRENT_STATUS.md").write_text(
    "# Battery/time outcomes verified — 25 October 2026\n\n"
    "DC sleep and hibernate were already Never. One approved administrator resync succeeded at 14:15:51 Lagos: leap 0, stratum 5, error 0; existing source and configuration unchanged. MT5 remains PID 14720 and the logger has a fresh row.\n\n"
    f"[Latest report]({ROOT.name}/REPORT.md). Free C: space is {free_gib:.2f} GiB, below 20 GiB. The PC was still on battery and its Wi-Fi name indicates a phone hotspot. An unclean reboot is recorded inside the prior gap; its trigger is unknown. Real reboot recovery and future overnight continuity remain untested.\n",
    encoding="utf-8")
print(json.dumps({"report": str(ROOT / "REPORT.md"), "synchronized": True, "logger_age_seconds": round(age, 1), "free_GiB": round(free_gib, 2), "MT5_PID": 14720}))
