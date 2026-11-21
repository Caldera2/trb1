# PC readiness audit — 24 October 2026

**INVESTIGATE — closing the lid sleeps this PC, updates are unpaused with a 07:00–08:00 gap in active hours, MT5 has no configured startup recovery, disk reserve is low, and the adapter power-off checkbox could not be verified.**

**Read-only audit completed. Nothing was changed:** no power setting, registry value, service, scheduled task, clock, Windows Update option, MT5/chart/EA/input, or Algo Trading switch. Files were written only in `checks/pc_readiness/`. Commands under “Proposed changes” are recommendations, **not commands that were run**. No elevation or reboot was attempted.

The machine is an **HP EliteBook 840 G8**, Windows 11 Pro **26200**. Windows time zone is **W. Central Africa Standard Time / UTC+1**, matching Africa/Lagos. The detailed snapshot was captured at **20:40:35 UTC / 21:40:35 Lagos on 24 October**; follow-up probes were made afterward. This is a snapshot, not a guarantee for 2–4 weeks.

## 1. Power

Active plan: **Balanced**, GUID `381b4222-f694-41f0-9685-ff5bb260df2e`.

| Setting | Mains / AC | Battery / DC | Assessment |
| --- | --- | --- | --- |
| Idle sleep | **Never** (0 seconds) | **Never** (0 seconds) | Correct for staying awake |
| Hibernate after | **Never** (0) | **2,147,483,647 seconds** (~68 years) | DC is a large finite timeout, not literal Never; no practical 4-week expiry |
| Display off | **Never** | **Never** | Screen stays on; display-off and sleep are separate settings |
| **Lid close** | **Sleep** | **Sleep** | Confirmed operational blocker if the lid is closed; overrides the Never idle timeout |
| Disk idle timeout | **30 seconds** | **30 seconds** | Power-saving setting, not proof that MT5 stops; optional latency precaution below |
| USB selective suspend | **Enabled** | **Enabled** | Not a proven current network fault; current Wi-Fi adapter is PCI, not USB |
| Wireless power mode | **Maximum Performance** | **Medium Power Saving** | Mains is suitable; battery mode has additional power saving |
| Hibernate feature | Available | Available | Manual/other power actions can still hibernate despite a Never idle timeout |

`powercfg /a` reports **S0 Low Power Idle (Network Connected)**, Hibernate and Fast Startup supported. Traditional S3 and hybrid sleep are unavailable; the plan's hybrid-sleep flag is therefore not evidence of functioning S3 sleep. Live battery telemetry showed **AC online, charging, 98%**. Keep both laptop and hotspot powered. **Until an approved lid-policy change, keep the lid open.**

The normal `/query` hid the lid setting; the read-only `/qh` query exposed its actual AC/DC values. `powercfg /requests` requires elevation and could not be read; this does not invalidate the explicit timeout/lid values above.

Evidence: `readiness_snapshot.json` → `power`; `power_network_probes.json` → `lid_hidden`, `battery_live`.

## 2. Windows Update and restarts

- Stored active hours are **08:00 to 01:00 the following day, Lagos time**. Thus **07:00–08:00 on a weekday is outside active hours**, even though it is inside the requested 07:00–16:00 operating window.
- **Feature updates are not paused; quality updates are not paused** (`PausedFeatureStatus=0`, `PausedQualityStatus=0`). Update services are available/running. No WindowsUpdate/AU policy keys were present in the inspected local policy paths.
- Windows Update COM reports **RebootRequired=false**. Windows Update, CBS and Orchestrator reboot-required registry indicators were absent.
- There **is** a pending file operation involving `C:\Windows\System32\gamingservicesproxy_16.dll.0`. This is a separate app-file cleanup indicator; it does **not** establish a Windows Update-mandated reboot.
- No exact scheduled restart time was exposed by the accessible tasks/settings. The accessible `WindowsUpdate\Scheduled Start` task is enabled/Ready, with no reported next-run time. This is not a guarantee that Windows cannot dynamically schedule a restart. The automatic/manual active-hours adjustment mode was not independently established.
- Recent update events include successful discovery of **55 updates** and some earlier check/download failures. That count is a historical scan result, not a claim that all 55 are currently pending installation.

**Could a restart occur automatically during 07:00–16:00? Yes: current settings do not rule it out, particularly 07:00–08:00.** Active hours normally steer restarts, while enforced deadlines can override them; no future deadline or restart time can be guaranteed from this snapshot. Microsoft documents both the [active-hours controls](https://support.microsoft.com/en-us/windows/deployment/updates-lifecycle/keep-your-pc-up-to-date-with-active-hours) and [deadline behavior](https://learn.microsoft.com/en-us/windows/deployment/update/update-policies).

Evidence: `readiness_snapshot.json` → `updates`, `update_tasks`, `update_events`; `followup_snapshot.json` → `relevant_policy`.

## 3. Time synchronization

| Check | Finding |
| --- | --- |
| Current W32Time state | **Stopped**, startup **Manual** |
| Configured source | **time.windows.com,0x9**, Type NTP |
| Current source/status/last-success field | `w32tm /query` cannot return these while stopped: **0x80070426** |
| Most recent successful-sync evidence in the queried System events | **24 Oct 19:28:25 Lagos**, Event 35: time service synchronizing with time.windows.com; Event 37 at **19:28:07** reports valid data |
| Automatic sync tasks | `SynchronizeTime` and `ForceSynchronizeTime` both enabled/Ready; last results 0, last runs **19:27:55** and **21:13:21** respectively |
| Current read-only NTP probe | **4 replies / 5 attempts**, offsets **−2.3666 to −2.4606 seconds**, one timeout |

The stopped service **does not mean automatic synchronization is absent**: enabled tasks and recent successful-source events provide contrary evidence. Task success alone is not the exact time of a successful clock adjustment. The Event 35 time is the latest observed synchronization evidence, not a recovered `/status` LastSuccessfulSyncTime field. The signed offsets are reported without inferring a trading failure from them. Probe details are in `ntp_probe.txt`.

Recommendation: review/recheck sync before Monday; optionally make W32Time automatic and resynchronize after approval, outside trading hours. No source replacement or clock adjustment was performed. Microsoft documents that [`/stripchart` measures offset and `/resync` changes synchronization state](https://learn.microsoft.com/windows-server/networking/windows-time-service/windows-time-service-tools-and-settings?tabs=config).

## 4. MT5 launch, recovery and storage

- Running binary: `C:\Program Files\MetaTrader 5\terminal64.exe`; observed command line contains just that binary. The process was already running; the audit did not launch or connect to MT5 through its API.
- **No matching MT5/Headway startup command, Run/RunOnce entry, Startup-folder shortcut, or scheduled task was found** in the inspected machine/current-user locations.
- `AutoAdminLogon` is **0**; the current-user `RestartApps` setting was absent. A reliable automatic relaunch after reboot is **not configured/proven**. The command line alone cannot distinguish a past manual launch from app recovery.
- A proposed per-user Startup shortcut would start MT5 **after the user signs in**. It would not make this PC recover trading before login after an unattended reboot. No automatic sign-in/password storage is proposed.

| Storage | Measured value |
| --- | ---: |
| MT5 data folder | **3.129 GiB**, **1,947 files** |
| Data folder | `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075` |
| C: total | **237.34 GiB** |
| C: free | **13.76 GiB**, about **5.80%** |

The directory size is a recursive file-length sum, not allocated disk size. Existing tick/history caches and future same-date tester downloads can consume the reserve; this audit did not estimate future download sizes. **20 GiB free is a proposed operating reserve, not an MT5 vendor minimum.** No cache, report or personal file was deleted. Existing startup state does not prove the expected charts/permissions would restore after reboot; that requires a separately authorized process-restart review.

Evidence: `readiness_snapshot.json` → `mt5`; `followup_snapshot.json` → `restart_apps`, `auto_signin`.

## 5. Network and adapter power

- Active connection: **Wi-Fi to `Galaxy A07 1931`**, consistent with a phone hotspot; Intel Wi-Fi 6 AX201 160MHz, 2.4 GHz / 802.11n, **92%** signal at capture, reported link **72.2 Mbps**. These are snapshot radio/link values, not guaranteed Internet throughput or uptime.
- IPv4 address **10.187.211.148**, gateway and DNS **10.187.211.183**. Gateway ping: **3/3 replies**, **1–40 ms**, no loss in this short probe.
- `hw.online` DNS resolved successfully through the PC's configured resolver. This is the broker's website name, not proof that the MT5 trade server uses that DNS name.
- An established socket owned by the running MT5 process used **91.98.124.199:1950**. A separate TCP connection probe to that actual peer **succeeded**. Reverse DNS returned `static.199.124.98.91.clients.your-server.de`. Peer ICMP did not reply; a failed ping is not a failed broker route when TCP succeeds. This probe checks transport reachability, not trading permission or application authentication.
- The adapter's **“Allow the computer to turn off this device to save power”** state is **UNVERIFIED**. `Get-NetAdapterPowerManagement` failed with “A device attached to the system is not functioning”; the matching WMI power-enable instance was not exposed. Network traffic itself worked, so the diagnostic failure is not proof of a failed adapter.
- Exposed driver properties: **Sleep on WoWLAN Disconnect Disabled**, **MIMO Power Save Auto SMPS**, **Transmit Power Highest**. Those do not establish the unverified power-off checkbox. Plan-level wireless saving is Maximum Performance on AC / Medium on battery.
- Phone charging, cellular data allowance, hotspot timeout/battery saver and failover are **not observable from this PC audit**. Keep the phone powered and confirm its hotspot timeout/energy settings manually; continuous connectivity for four weeks is not proven by one successful probe.

Evidence: `readiness_snapshot.json` → `network`, `adapter_power`, `wmi_adapter_power`; `power_network_probes.json`.

## Proposed changes — approval required; none executed

**A1 — Lid policy / explicit DC hibernate timeout.** Recommended before leaving the laptop unattended. Administrator commands if approved:

```powershell
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /setdcvalueindex SCHEME_CURRENT SUB_SLEEP HIBERNATEIDLE 0
powercfg /setactive SCHEME_CURRENT
```

Why: prevents closing the lid from sleeping the machine and makes the DC idle-hibernate timeout explicitly Never. Idle sleep is already Never; no change to those timeouts is needed. This does not disable critical-battery protection or the hibernate feature itself.

**A2 — Update window / limited pause.** In **Settings → Windows Update → Advanced options → Active hours**, choose **Manually, 06:00–18:00 Lagos**. For an uninterrupted full official four-week run through Friday **27 November**, consider **Settings → Windows Update → Pause updates → 5 weeks**, and verify an actual resume date **on/after 28 November 2026**. A four-week pause beginning 24 October would end too early. Record the resume date and plan supervised maintenance outside trading hours. This delays security/quality updates; it is a bounded pause, not a recommendation to disable update services. Microsoft documents a [35-day pause window](https://learn.microsoft.com/en-us/windows/deployment/update/windows-update-client-policies). Active hours alone are not an absolute restart block.

**A3 — Clock maintenance.** Recent task-based sync exists, so this is an optional improvement/recheck rather than proof the clock has never synchronized. If approved for persistent service operation:

```powershell
Set-Service -Name W32Time -StartupType Automatic
Start-Service -Name W32Time
w32tm /resync
w32tm /query /status /verbose
w32tm /query /source
```

Why: make startup/rechecking less dependent on a stopped trigger-start service and reduce the observed offset. Keep the existing configured peer unless a subsequent read-only check identifies a problem. Resynchronization can adjust the clock, so approval and outside-session timing matter.

**A4 — MT5 launch after sign-in.** Proposed per-user Startup shortcut, with no account credentials in it:

```powershell
$mt5StartupPath = Join-Path ([Environment]::GetFolderPath('Startup')) 'MetaTrader 5.lnk'
$mt5StartupShortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($mt5StartupPath)
$mt5StartupShortcut.TargetPath = 'C:\Program Files\MetaTrader 5\terminal64.exe'
$mt5StartupShortcut.WorkingDirectory = 'C:\Program Files\MetaTrader 5'
$mt5StartupShortcut.Save()
```

Why: starts the existing installation after sign-in. This remains dependent on an interactive sign-in after reboot; an unattended reboot without login would still interrupt the test. No restart/launch/recovery test belongs to this read-only audit.

**A5 — Optional mains power-saving precautions.** These are not confirmed causes of an outage. If approved, avoid disk-idle transitions and USB suspend on AC:

```powershell
powercfg /setacvalueindex SCHEME_CURRENT SUB_DISK DISKIDLE 0
powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0
powercfg /setactive SCHEME_CURRENT
```

For **battery Wi-Fi** Maximum Performance, the exact optional command is:

```powershell
powercfg /setdcvalueindex SCHEME_CURRENT 19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a 0
powercfg /setactive SCHEME_CURRENT
```

These settings use more power. For the unverified device checkbox: **Device Manager → Network adapters → Intel Wi-Fi 6 AX201 160MHz → Properties → Power Management → “Allow the computer to turn off this device to save power”**; inspect it and, if enabled and approved, clear it. If that tab is absent, leave the state unverified; do not force an unsupported registry change. Avoid commands that restart the network adapter during a session.

**A6 — Storage and hotspot checks.** Review **Settings → System → Storage → Temporary files**, with **Downloads and personal files excluded**. Produce an exact candidate list/size before approving any deletion; no blanket cleanup command is proposed. Seek a 20 GiB reserve before large weekly real-tick downloads. On the phone, inspect Mobile Hotspot settings for auto-off/timeout and battery saver and keep it charging; these settings have not been changed or verified here.

## Review procedure from here

- **Prompt A is complete and awaits approval of named PC changes.** No change is pre-approved by this report.
- **From Monday 26 October**, daily Prompt B after **17:00 server / 16:00 Lagos**, read-only. The 26 October range diagnostic can be run **any time after 08:30 server**, not only at 07:30 Lagos. No Saturday trading-day PASS is invented.
- **From Friday 6 November**, weekly Prompt C outside weekday **08:00–17:00 server**, using the same dates/build/settings and period-start demo equity. No tester run was started in this audit.
- No audit or future review changes ORB source, inputs or presets. Frozen build remains **4df0ad17…f93f6d27**. Problems must be reported rather than repaired during daily review.

## Evidence and limitations

All observations are retained in `readiness_snapshot.json`, `followup_snapshot.json`, `power_network_probes.json`, `time_history.json`, `ntp_probe.txt`; collection script is `collect_readiness.ps1`. Non-elevated access prevented reading power requests; the adapter management provider failed; some protected dynamically scheduled update behavior remains unobservable. Missing evidence is explicitly unverified, not PASS. No user password, wireless key or auto-sign-in secret was read or stored.
