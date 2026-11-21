# Frozen-instance restoration — 25 October 2026

**Restored and verified:** EURUSD M5 / 26021201, GBPUSD M5 / 26021202, USDJPY M5 / 26021203, and Equity_Logger on USDCAD M5. The user explicitly authorized “Verify and restore frozen instances” after the read-only readiness investigation.

The native before-audit found **31 charts and no attached experts**. The after-audit finds **exactly four experts**, with the other 27 charts retained. Each ORB preset was loaded in its native dialog, exported before acceptance and compared across all 76 values. Allow Algo Trading was checked for each; global Algo Trading remains enabled. [Before](charts_before.csv), [after](charts_after.csv), [EURUSD](EURUSD_input_verification.json), [GBPUSD](GBPUSD_input_verification.json), [USDJPY](USDJPY_input_verification.json).

All six frozen ORB files and the three original UTF-16 presets are unchanged; the separate logger source and binary also match their frozen hashes. EA: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; logger: `622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384`. No compilation, strategy change, test order or Strategy Tester run was performed. [Frozen verification](frozen_verification.json), [logger hashes](logger_hash_verification.json).

## Runtime evidence

All three new initialization lines state explicit broker offset **120 minutes / ORB_DST_EU** and broker-day equity baseline **$994.04**. The logger printed init, restored peak **994.04000000**, and ready. Exact native lines, including the PC's Lagos timestamps, are retained in [initialization_lines.txt](initialization_lines.txt).

The logger resumed at **2026.10.25 01:44:53 UTC / 02:44:53 Lagos**, preserving its **$994.04** running peak. **6 consecutive fresh samples** were verified at exact 60-second spacing through **2026.10.25 01:49:53 UTC**. [Runtime analysis](logger_runtime.json), [raw CSV snapshot](equity_log_after.csv). These are weekend account samples; the stale last-quote timestamp across the clock rollback does not establish fresh forex quotes. Monday's post-change range/clock check remains pending.

The last previous row was **2026.10.24 18:37:30 UTC / 24 Oct 19:37:30 Lagos**. The interval to the first restored row is **7:07:23**. It remains a recording gap and earns no PASS. The cause of the earlier loss of attachments is not established; saving a profile does not prove that cause. No historical row was filled in or removed.

The read-only account check confirms **5636781 / Headway-Demo / demo / USD**, **$994.04** balance/equity, connected, **zero positions and zero pending orders**. [Account snapshot](account_after.json).

## Saved recovery profile

The native File → Profiles → Save As action saved and selected **`ORB_Forward_Frozen_20261025`**. The native status bar and checked Profiles menu confirm it is active. All **31 chart files** are on disk, including exactly the expected four expert bindings, enabled expert mode, and **228 matching ORB inputs**. The previous Default files were backed up before saving. [Profile verification](profile_verification.json), [native menu screenshot](profile_menu_verified.png), `profile_before_Default/`, `profile_saved_ORB_Forward_Frozen_20261025/`.

To recover manually if needed, select File → Profiles → `ORB_Forward_Frozen_20261025`, then verify Algo Trading, the three final magics, fresh initialization lines and minute samples. Do not load Default expecting the restored bindings. A saved profile and active selection are verified; the next process start's automatic profile selection is not. The existing Startup shortcut still launches MT5 after Windows sign-in and was not modified here.

The same MT5 process **14720** remained running; there was **no terminal or Windows restart**. This restoration does not count as any natural-trade restart case, mid-range recovery, guard/streak recovery, BE, protection, exit or SIZING test. No positions were open.

Monday **26 October**, after **08:30 server / 07:30 Lagos**, perform the EURUSD range-versus-chart check. Record the first natural SIZING and protection checks and actual closed-deal costs when available. Pre-start evidence remains separate from official counting on **2 November**. No source/input retuning or pass/fail threshold amendment was made.
