# Approved PC changes — 25 October 2026

**PC settings applied and verified.** The separate stale-recorder issue was subsequently addressed under the user's explicit “Verify and restore frozen instances” authorization. All four frozen instances and fresh minute samples are now verified; see the restoration update below. No strategy source, binary or preset changed, and MT5 was not restarted.

Authorization: user's **“i have approved prompt A”**, followed by acceptance of Windows UAC for the limited Windows Time step. The prior read-only audit remains in `../READINESS.md`; it describes the earlier state. All times here are Africa/Lagos (UTC+1) unless explicitly UTC.

## Applied and verified

| Approved item | Before | Verified result |
| --- | --- | --- |
| A1 — lid close, AC/DC | Sleep / Sleep | **Do nothing / Do nothing** |
| A1 — DC idle hibernate | 2,147,483,647 seconds | **Never (0)** |
| A5 — disk idle, AC | 30 seconds | **Never (0)**; DC remains 30 seconds |
| A5 — USB selective suspend, AC | Enabled | **Disabled**; DC remains enabled |
| A5 — Wi-Fi power mode, DC | Medium power saving | **Maximum Performance**; AC was already Maximum Performance |
| Idle sleep / display off | Never on AC/DC | Preserved; no unnecessary change |
| A2 — active hours | Automatically adjusted, stored 08:00–01:00 | **Manual 06:00–18:00 Lagos** |
| A2 — feature and quality update pause | Unpaused | **Both paused until 29 November 2026, 02:17 Lagos** (`01:17:09Z`) |
| A3 — Windows Time | Manual / Stopped | **Automatic / Running**, automatic time remains enabled |
| A3 — NTP source and synchronization | Existing time.windows.com peer; stopped-status query unavailable | Peer **unchanged**; successful sync **02:23:42, 25 Oct**, **Leap Indicator 0**, **Stratum 5**, **Last Sync Error 0** |
| A4 — MT5 launch after sign-in | No Startup entry | Verified per-user **MetaTrader 5.lnk**, pointing to the existing terminal; **not launched by the change** |

Windows Update UI, stored pause dates and effective `PausedFeatureStatus=1` / `PausedQualityStatus=1` agree. The pause covers the proposed full official four-week period ending Friday 27 November; plan supervised updates after the pause. Windows Update reports no reboot currently required. The existing Windows service/update deadlines and other possible reboot causes are not an unconditional uptime guarantee.

The Startup shortcut has no credentials or arguments and targets `C:\Program Files\MetaTrader 5\terminal64.exe`. **It starts MT5 only after Windows sign-in.** Automatic sign-in remains disabled; this is not recovery before login after an unattended reboot. Current MT5 PID **14720**, started Saturday at **21:08:20 Lagos**, stayed unchanged throughout these changes. No MT5 launch/restart or Algo Trading toggle was sent.

## Time synchronization verification

Windows initially denied the service configuration to the non-elevated process. The user accepted the normal Windows UAC prompt for `apply_time_admin.ps1`, limited to A3. Service startup/state changed as approved.

The first command printed “no time data” despite returning exit code zero. That was **not** accepted as proof of synchronization; the raw helper result's success field reflects its original exit-code check only. A direct server probe then returned offsets between **−0.0152 and +0.0516 seconds**. Windows Settings → Date & time → Sync now subsequently confirmed success, and `w32tm /query /status /verbose` showed a synchronized stratum-5 source and error zero. The final status, not the initial exit code, is authoritative. No NTP peer, time zone or EA time input was changed.

Evidence: [final status](time_status_after.txt), [Settings result](time_settings_verified.json), [service readback](time_service_after.json), [system readback](verified_system_state.json). No additional service changes are queued.

## Storage and remaining manual checks

- **No files were deleted.** The read-only older-than-seven-days scan of the user Temp and Windows Temp folders found **1,146 files / 16.49 MiB** (one inaccessible area). These do not provide the roughly 6 GiB additional reserve sought. [Exact candidate list](cleanup_candidates.json).
- Windows' Temporary files page offered about **11.8 MB selected cache files**, overlapping rather than additive to the folder scan. It also displayed **Downloads 875 MB** and **Recycle Bin 1.59 GB**; those are excluded from cleanup and were not removed. No “Remove files” or “Cleanup system files” action was executed. [UI inventory](storage_ui_candidates.json).
- C: retains about **13.88 GiB free**, still below the proposed **20 GiB** reserve. This reserve is an operational preference, not a vendor minimum. Larger cleanup needs an explicit reviewed candidate list; no project, MT5 history or validation evidence was removed.
- Wi-Fi's available device-properties view exposed General/Driver/Details/Events, with **no Power Management tab**. The device-level power-off checkbox remains **unverified**; no unsupported registry workaround or adapter reset was performed. Approved plan-level Wi-Fi power settings are verified. [Inspection](adapter_property_inspection.json).
- The phone hotspot's charging, auto-off and battery-saver settings still require a check on the phone. They cannot be changed or certified from this PC view.

## Newly observed terminal readiness issue

The current MT5 process was already running before these approved changes. Its terminal journal records a start on **24 October at 21:08:41 Lagos**, after the earlier successful attachment evidence. The latest available equity row is **24 October 18:37:30 UTC / 19:37:30 Lagos**, and no new ORB/logger init lines were found after that later terminal start. No 25 October Experts log was present when checked.

Read-only inspection found chart windows still present, including **USDCAD M1**. It does **not** prove the expected four programs are currently attached. The cause of the stale recorder/current attachment state has not been established. This is a readiness investigation, not a claim that the frozen strategy logic is defective.

**Do not treat the system as fully ready for Monday until the four expected instances and fresh equity samples are verified.** The user was asked separately whether to verify/restore the four frozen instances, because current review instructions prohibit chart/EA changes. No such restoration was included in the PC-setting authorization. The old initialization lines do not establish current operation.

Evidence: [read-only chart-window observation](terminal_readonly_observation.json). The original frozen EA and logger hashes and all frozen presets remain unchanged. Current build remains `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; logger remains `622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384`.

## Backups and rollback information

Before/after power values, applied command exit codes, original service state, Startup shortcut readback, screenshots and update readback are saved alongside this report. Original values: lid AC/DC **1/1**, DC hibernate **2147483647**, AC disk **30**, AC USB **1**, DC Wi-Fi **2**; active hours were automatic; W32Time was Manual/Stopped; no matching Startup entry was found in the audit. Restoring these or resuming updates would be new changes requiring instruction. No rollback was performed.

## Restoration update — separate explicit authorization

The user approved “Verify and restore frozen instances.” Native inspection confirmed 31 charts with no experts; the three ORB instances and USDCAD logger were restored with their exact approved settings. All 228 loaded and saved-profile inputs matched; six ORB hashes and both logger files are unchanged. The logger resumed 60-second samples with its $994.04 peak. The active native profile is `ORB_Forward_Frozen_20261025`. PID 14720 remained running; no terminal/Windows restart occurred. The historic recording gap remains missing evidence, and its cause is unknown. The earlier investigation above is preserved as the before-state.

[Restoration report and evidence](../../demo_package/restore_2026-10-25/RESTORATION.md). Monday range/first-trade checks and actual-restart mechanics are still pending. Storage, adapter and phone checks listed above are unchanged.
