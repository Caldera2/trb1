# Battery health check — 25 October 2026

The HP EliteBook 840 G8 reports **74.2% of design capacity**: 39,328 mWh full-charge capacity against 53,015 mWh design capacity, with **392 charge cycles**. That is a **25.8% reported capacity shortfall**, not a definitive measurement of chemical wear: HP battery-health management can deliberately reduce reported usable capacity, and its BIOS setting could not be read without elevation. No setting was changed.

Windows reports **Status OK**, but this is not an HP diagnostic PASS. No HP Windows diagnostic/support application was found, and no software installation or restart was performed.

At **06:46:47 Lagos**, the computer detects external power, is actively charging at approximately **27.2 W**, and reports **66%** charge, up from 65% at 06:45:28. Thus charging is working at this observation.

The Windows recent-usage history records 85% on AC at 06:44:36 and 65% at 06:45:28. This abrupt reading change can be a gauge/reporting correction; it does not establish that this energy was actually consumed. It leaves the earlier blinking-orange symptom unresolved. Capacity loss alone does not prove the battery requires replacement.

The next diagnostic, if the blinking or abrupt percentage changes persist, is HP Battery Check: it distinguishes Passed, Calibrate, Weak and hardware-failure outcomes. Calibration should follow a diagnostic recommendation rather than be inferred from this report. The UEFI route requires a planned restart, so it was not attempted while MT5 remains running.

Sources: [HP testing and calibration](https://support.hp.com/gb-en/document/ish_2268927-1713329-16), [HP Battery Health Manager](https://support.hp.com/us-en/document/ish_10601598-10601583-16).

Evidence: [native Windows report](battery-report.html), [initial snapshot](battery_snapshot.json), [follow-up](battery_followup.json), [summary](health_summary.json). All actions were read-only apart from writing these report files. Power settings, drivers, firmware and MT5 were left unchanged.
