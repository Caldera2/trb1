# Runtime review, 1 December 2026 Lagos

The live demo settings are frozen and enabled. The equity recorder is absent. These are separate findings; stale equity logging is not evidence that the ORB instances stopped.

## Verified terminal and loaded inputs

Read-only API snapshot at 2026-11-30 23:32:11 UTC (1 December 00:32 Lagos): account 5636781, Headway-Demo, USD demo, hedging; connected, terminal Algo Trading allowed, account trading and expert permissions true. Balance/equity/free margin $1,125.78; no open positions or pending orders. Main terminal PID 4852 unchanged. API access used only initialize-to-existing-terminal, terminal/account information, positions/orders reads and shutdown of the Python connection.

The global Experts list showed exactly three attached programs: ORB_EA on EURUSD M5, GBPUSD M5 and USDJPY M5. The selected EURUSD H1 chart without an EA is a different chart, not the trading instance. All three per-EA Common-tab Allow Algo Trading checkboxes were checked. Actual loaded inputs were saved to new files through Properties > Inputs > Save, and each Properties dialog was canceled; no loaded values were applied or changed.

All 228 values (76 per pair) match the frozen presets numerically/textually. Magics 26021201/202/203, risk 0.5%, EMA on, BE enabled at 1R, daily loss 2%, one entry/session, three-loss halt, M5 signal period, UTC standard offset 120 with EU DST, SERVER 08:00 range, 12:00 cutoff, empty explicit exit with 17:00 session-end fallback. Full input-by-input comparisons and hashes: runtime/snapshot.json. This is loaded-input evidence, not a guess from defaults or a saved profile.

Installed EA remains SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`. Current uncommitted workspace source and README were preserved; their hashes are recorded in the snapshot. No binary, preset, profile, chart, account, order or risk change was made.

## Exact equity logger failure chain

The November CSV ends at UTC 2026-11-23 10:26:00 / broker 12:26:00. It has not recorded the following week. The global Experts list currently has no Equity_Logger.

Original 23 November terminal and Experts logs show:

1. Logger was running on USDCAD M5 for account 5636781.
2. At 11:26:42 Lagos (10:26:42 UTC), an account switch caused logger deinit reason 6 and reload.
3. Its init then read account 6533241, server Headway-Demo, **empty currency**, and logged `EQUITY_LOGGER ERROR account identity unavailable or contains CSV delimiters last_error=0`.
4. Logger returned INIT_FAILED (terminal reports code 1), deinitialized reason 8, and was removed. The account subsequently failed authorization. The logs establish the sequence, not who requested the switch.
5. Later restarts initialize the three ORB instances but no logger.

The logger's source, checks/demo_package/equity_logger/Equity_Logger.mq5 lines 182–198, validates account identity before starting its timer and returns INIT_FAILED when identity is unavailable. Its OnTimer therefore cannot recover this startup case. This is a confirmed operational startup weakness. The other chat owns a separately isolated, non-deployed recovery draft and tests. No installed logger or historical CSV was changed.

## Current entry interpretation and limits

Recent Nov30 initialization and broker-day baseline lines show equity $1,125.78, with no observed init failure. Nov30 attachments occurred after the SERVER 12:00 entry cutoff, so lack of an entry after those attachments is consistent with the session gate. The current snapshot alone does not establish every earlier signal or rejection, nor prove that a valid signal will always open a trade. A transient first-tick data retry weakness is under separate review; saved live logs have not established its frequency or that it caused the recent quiet charts.

A recorded network disconnect around Nov30 23:04 Lagos was followed by reauthorization/synchronization. The current connection is up, but this is not proof of continuous uptime. Because the logger is absent, recent intraday equity drawdown and complete minute-by-minute coverage cannot be certified. A working chart and a flat account cannot fill that evidence gap.

## Action boundary

Reattaching or replacing the logger is a deployment/chart change and was deliberately not performed. No strategy research result can repair missing live equity evidence. After review, the user must explicitly authorize logger restoration if desired. Entry studies remain isolated; no variant is installed automatically. The other chat's retry draft needs native whole-EA parity and restart regression beyond its mock harness before adoption.

Evidence: runtime/*_loaded.set, runtime/snapshot.json, runtime/log_evidence.json and capture_runtime_evidence.py. Raw logs and CSV remain in place.

## Separate background-process interference

After the six tester cases finished, the isolated portable terminal reopened without our runner. A read-only process snapshot traced PID 23220 to parent Python PID 17364, running `C:\Users\HP\OneDrive\Desktop\trading bot\scripts\run_autonomous_demo_forward.py` from a different project. That script calls `mt5.initialize()` without an explicit path at line 310. The parent relationship confirms who launched that terminal process; automatic selection of the last-used terminal is a probable explanation, not a complete audit of that project's behavior.

At initial discovery no external Python task was stopped or edited. An earlier idle isolated process (26440) was closed after the peer released tester ownership, before this external parent relationship was discovered; it reopened, which led to the diagnosis. There will be no further cleanup of externally relaunched instances. Exclusive future ownership of this tester cannot currently be assumed.

All six saved tester reports have verified inputs, native completion and full tick-count reconciliation, and three exact frozen controls. No evidence shows external alteration of those reports or inputs, but the process discovery prevents any broad claim that no other software accessed MT5 during the work. Current account state and unchanged PID are point-in-time evidence, not a full account-change audit. This task did not submit orders or change trading settings. Inspecting the external script is not certification of its safety or authorization to change it.

## Follow-up after approved scanner pause

The peer subsequently obtained explicit user approval to pause and resume the scanner for dedicated isolated checks. Its recorded results show logger lifecycle mocks 13/13 and one native EURUSD July 2025 baseline/retry parity comparison with 16 trades, identical orders/deals and bar/tick counts. OPERATIONAL_FOLLOWUP.json records this chat's independent report comparison. These checks do not validate actual logger CSV/account-switch behavior or a full EA/restart regression.

The peer reports scanner PID17364 resumed as the same running process, with its latest report in research mode and entries disabled. After resumption the scanner spawned a terminal from the dedicated tester path (PID14624). This is consistent with unqualified initialization selecting a recent terminal; the original terminal selection has not been restored or independently confirmed. The peer left that child undisturbed, and this chat performed no terminal actions. Do not describe this as complete environment restoration. No installed EA/logger, account, chart or risk setting was changed as part of these checks.

## Recovery follow-up

Subsequent read-only auditing identified18 historical recovery-failure safety-closes in the frozen control reports. A history-reconciliation timing weakness is probable but not proven as their cause; three delayed-acceptance trades recovered normally. This is distinct from the earlier first-tick signal-data retry and the logger startup failure. The new reconciliation prototype is incomplete for delayed original-order SL history. See checks/recovery_safety_audit_2026-12-01/REPORT.md and DRAFT_REVIEW.md. Correct loaded settings and parity do not establish production readiness; no corrective installation or runtime change was made.
