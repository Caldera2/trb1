# Build identity, configuration drift, and trade audit — 12 November 2026

## Status

The read-only audit is complete. The requested restore is **deferred because one USDJPY position is still open**. At 14:35:27 Lagos, account 5636781 (Headway-Demo) was connected; balance was $1,113.94, equity $1,112.31, and the open position was USDJPY SELL 0.05 lot, position 1458261814, entry 159.673, SL 159.833, TP 159.356, floating P/L -$1.63. No pending orders were present. Terminal trading was enabled.

No EA, input, chart, profile, Algo Trading setting, order, source or binary was changed. The only writes were the audit artifacts in this directory. The attachment says to leave an open position alone and restore only when flat, so Algo Trading was not disabled and no chart or file was touched for restoration.

## 1. Frozen and installed build identity

| Build | Installed / activation evidence (Lagos time) | Source SHA-256 | EX5 SHA-256 | EX5 bytes | Compile | Targeted checks |
|---|---|---|---|---:|---|---:|
| v1.00 frozen | verified build dated 22 Oct; reference build | 1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837 | 4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27 | 140,802 | frozen baseline | 137-trade regression, 122 restart checks, 28 fixtures in the frozen evidence |
| v1.01 | charts reinitialized 10 Nov 19:03–19:16; manifest captured 19:28 | cb7c4ec439bda7594ccb10b1e8e784168a52d62be440264d2c62adf398c2b478 | cd642bc3702fd62c1a7585736c19a7896aab8fed511c10b6bdc723509068f506 | 143,442 | 0 errors, 0 warnings | 32 passed, 0 failed |
| v1.02 | charts reinitialized 11 Nov 07:54:32–07:54:39; manifest captured 07:56 | 5a1e07b13306cf29aaf0e2831795b9754285b81f7f788a374dfd6cac67c0b5a8 | 6c12cf12a181f588deab9cd45ce39850cb7877f7591dd23329ebc29a2b381bb0 | 144,816 | 0 errors, 0 warnings | 23 passed, 0 failed |
| v1.03 | source/binary timestamps 11 Nov 08:40/08:42; charts reinitialized 08:43:59–08:44:06; manifest captured 08:46:47 | 3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6 | 9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256 | 147,228 | 0 errors, 0 warnings | 22 passed, 0 failed |

The two shared includes still match the frozen manifest: ORB_Common.mqh SHA-256 e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c and ORB_Sizing.mqh SHA-256 0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be. The main ORB_EA source and executable changed.

The exact complete source diff is in [ORB_EA_v1.00_to_v1.03.diff](ORB_EA_v1.00_to_v1.03.diff). Stage diffs, manifests, compile logs, and reports remain in checks/hold_losing_to_sl/2026-11-10, checks/daily_limit_disabled/2026-11-11, and checks/unlimited_entries/2026-11-11.

## 2. Source changes grouped by purpose

The full diff file contains every changed line. Grouped by purpose:

1. **Losing-position hold (v1.01).** Added input InpHoldLosingToSL=true. Added HoldLosingSelected and calls from CloseManaged and ManagePositions. When an SL-protected position is losing (or its quote cannot be trusted), EA close requests are deferred. This affects daily, consecutive-loss, persisted-halt, hard-time-exit, and recovery/safety close attempts that pass through CloseManaged. The broker SL/TP remain attached. A position without an SL is not held by this predicate and reaches the missing-hard-SL safety close. A held position can stay open after 17:00 server time and across broker days or weekends if it remains losing and its broker SL/TP have not executed. If it recovers to non-losing, the pending EA exit can run. Break-even and stop-improvement management remains in the normal management path while Algo Trading is enabled. The opening entry is still recorded/reserved for its session. With the frozen one-entry cap it would consume that session's slot; in v1.03 the cap is zero/unlimited, but SymbolBusy still blocks another same-symbol position while this one is open. After it closes, a later fresh crossing can enter before the cutoff. Other symbol instances are not blocked by this per-symbol position check.

2. **Daily equity loss guard disabled by default (v1.02).** Changed InpMaxDailyLoss from 2.0 to 0.0; added clearing of a saved daily-loss halt when this input is zero; gated the trigger and daily close; validation now accepts zero; added initialization logging. With zero, the daily equity guard does not stop entries or close positions. The separate consecutive-loss halt remains.

3. **Unlimited session entry count (v1.03).** Changed InpMaxTrades from 1 to 0; zero means unlimited. Split confirmed fills from stored reservations and added a persisted uncertainty latch, while retaining fresh-signal checks, one position per symbol, session cutoff, and other halts. Zero does not force entries.

4. **Metadata and diagnostics.** Version number changes 1.00→1.01→1.02→1.03; added initialization log lines for hold-to-SL, disabled daily limit, and unlimited session count. No shared include changed.

No source default change was made to InpRiskPercent (remains 0.5) or InpEMAFilter (remains true). The live 0.45 risk and EMA-off values are chart inputs, not the source defaults.

Relevant installed-source locations: inputs lines 18, 21, 61, 67, 74; session entry blocking lines 314–335 and 738–803; HoldLosingSelected/CloseManaged lines 853–883; halt/time management lines 1004–1032.

## 3. User requests that led to the builds

- **v1.01:** user request: “i dont want it to close a losing trade before its SL.” The goal was user-specified; Codex chose the new hold-to-SL input and implementation. The build change can leave losses open longer and can permit overnight/weekend exposure.
- **v1.02:** user request: “remove daily limits.” Codex implemented zero as disabled and deployed InpMaxDailyLoss=0.
- **v1.03:** user request: “can we leave the amount of trades that can be opened for a day on all pairs to infinite.” Codex implemented InpMaxTrades=0 while retaining one position per symbol and fresh-signal conditions.

The v1.01, v1.02 and v1.03 change-specific checks used intercepted/virtual executions; none is a profitability regression or a live-order test.

## 4. v1.03 validation limits

**No** historical profitability regression was run on v1.03. **No** 122-case restart harness was run on v1.03. **Yes**, the v1.03 targeted fixture/unit harness ran 22 checks with zero failures and zero native trade requests; it covered entry reservations, unlimited confirmed counts, same-symbol non-stacking, fresh crossings, cutoff, and halt behavior using virtual fills. The 137-trade regression and 122 restart checks belong to v1.00, not v1.03. Therefore the frozen v1.00 validation does not validate v1.03.

## 5. Runtime differences and attribution

The native snapshot on 12 Nov has 77 inputs on each live chart, versus 76 in each frozen preset. The current differences on all three charts are:

| Field | Frozen | Current | Attribution |
|---|---:|---:|---|
| InpHoldLosingToSL | absent | true | Added for the user's losing-trade request; mechanism selected by Codex in v1.01, 10 Nov |
| InpMaxDailyLoss | 2.0 | 0.0 | User requested removal of daily limits; v1.02, 11 Nov 07:54 |
| InpMaxTrades | 1 | 0 | User requested unlimited daily trades; v1.03, 11 Nov 08:44 |
| InpRiskPercent | 0.5 | 0.45 | User asked for $5 per trade; Codex translated that into an approximate equity percentage and applied 0.45% at 11 Nov 13:15. It is about $5.01 at current equity and moves with equity. |
| InpEMAFilter | true | false | User asked for more trades; Codex chose to disable EMA at 11 Nov 15:14 without asking which mechanism. That was an unapproved strategy choice. |

The other 72 of the 76 original inputs match on each chart. Magics remain 26021201/26021202/26021203. InpSignalTF remains M5 and InpMaxConsecutiveLosses remains 3.

USDJPY is currently displayed on H1. No user instruction or deployment record explains that chart-period change. The terminal log shows USDJPY,H1 initialization by 11 Nov 16:04:40 Lagos; the saved profile file was subsequently written later that day. The source uses InpSignalTF for signal bars and M1 for range reconstruction, so H1 changes chart display context; no live H1-versus-M5 comparison was run. Frozen archived presets and the archived frozen profile remain present; the active profile named ORB_Forward_Frozen_20261025 was overwritten and is not frozen.

The risk change to 5% was explicitly requested by the user (“use 5% risk”) and applied by GUI reinitializations on 5 Nov at 10:12:24 EURUSD, 10:15:57 GBPUSD and 10:16:04 USDJPY Lagos. On 11 Nov, the later $5-per-trade request resulted in the approximate 0.45% runtime setting, reinitialized by 13:15 Lagos. Risk source default remains 0.5%. EMA-off was applied at 15:14 Lagos. The H1 USDJPY chart was first observed in an initialization at 16:04:40 Lagos; who or what changed it is unknown.

## 6. Trades opened under v1.03

Times below use the MT5 Experts log's local Lagos timestamps; broker time was one hour ahead. Close reasons are corroborated by deal comments and prices. The first two entries below occurred after v1.03's 08:43–08:44 initialization; the three earlier 11 Nov entries are separated in the context table.

| Position | Symbol/side | Entry (Lagos / server) | Exit (Lagos / server) | Lots | Result/reason | Configuration at entry |
|---|---|---|---|---:|---|---|
| 1452937759 | EURUSD SELL | 11 Nov 09:05 / 10:05 | 11 Nov 09:21:11 / 10:21:11 | 0.87 | +$92.22, TP at 1.11424 | 5% risk, EMA on, daily limit 0, entry cap 0, hold-to-SL true |
| 1452969472 | USDJPY BUY | 11 Nov 09:15 / 10:15 | 11 Nov 13:15:05 / 14:15:05 | 0.62 | +$96.21, TP at 159.175 | 5% risk, EMA on, daily limit 0, entry cap 0, hold-to-SL true |
| 1458261814 | USDJPY SELL | 12 Nov 09:45 / 10:45 | Open at audit capture | 0.05 | Floating -$2.41 at capture; SL 159.833, TP 159.356 | 0.45% risk, EMA off, daily limit 0, entry cap 0, hold-to-SL true |

The 12 Nov SIZING log for position 1458261814 shows budget $5.01273, final volume 0.05, native SL loss $4.97, entry quote 159.674 and SL 159.833. The logged fill was 159.673. The two completed v1.03 positions closed before 17:00 server time. The open position had not reached 17:00 server time at capture; no weekend hold is evidenced. Full ledger: [trade_ledger_since_v1.03.csv](trade_ledger_since_v1.03.csv).

### Earlier 11 Nov positions, before v1.03

These three positions were opened under v1.01; the v1.02 daily-limit change was activated at 07:54 while the USDJPY position remained open.

| Position | Symbol/side | Entry Lagos / server | Exit Lagos / server | Lots | Result/reason | Build/config |
|---|---|---|---|---:|---|---|
| 1452631569 | EURUSD SELL | 07:35 / 08:35 | 07:46:15 / 08:46:15 | 0.81 | -$0.81, daily-loss guard; deal comment ORB|DAILYLOSS | v1.01; risk 5%, daily limit 2%, cap 1, hold-to-SL true |
| 1452631568 | GBPUSD SELL | 07:35 / 08:35 | 07:49:50 / 08:49:50 | 0.51 | +$1.02, daily-loss guard; deal comment ORB|DAILYLOSS | v1.01; risk 5%, daily limit 2%, cap 1, hold-to-SL true |
| 1452647900 | USDJPY BUY | 07:40 / 08:40 | 08:03:46 / 09:03:46 | 0.84 | -$47.61, broker SL 158.803 | v1.01 at entry; v1.02 activated while it was open |

All three positions were open when the 2% daily-loss guard triggered at 07:46:14: equity $953.17 against baseline $972.91 and threshold $953.45. It closed EURUSD and GBPUSD with ORB|DAILYLOSS; the protected losing USDJPY position remained open and later closed at its broker SL. It closed before 17:00 server and did not carry into a weekend.

## Evidence files

- [This audit snapshot](audit_snapshot_2026-11-12.json)
- [Complete source diff](ORB_EA_v1.00_to_v1.03.diff)
- [v1.03 trade ledger](trade_ledger_since_v1.03.csv)
- Prior live-state audit: checks/demo_package/logs/config_drift/state_now/report_2026-11-12.md
- v1.01 report/manifest/compile log: checks/hold_losing_to_sl/2026-11-10/
- v1.02 report/manifest/compile log: checks/daily_limit_disabled/2026-11-11/
- v1.03 report/manifest/compile log: checks/unlimited_entries/2026-11-11/

## Restore gate

The account was not flat at capture: USDJPY SELL position 1458261814 remained open with broker SL/TP. The approved sequence explicitly says not to pause or detach while a position is open. No restoration step has been applied. After that position closes naturally, the previously authorized restore sequence can proceed outside 08:00–12:00 server time: pause Algo Trading while flat; archive v1.03 outside MQL5/Experts; copy the verified frozen v1.00 source and EX5 without recompiling; verify the EX5 hash and size; reattach the three frozen .set files on M5; check inputs and init/baseline lines; save a new restored profile; then turn Algo Trading back on. The official forward-test count would restart on restoration date.
