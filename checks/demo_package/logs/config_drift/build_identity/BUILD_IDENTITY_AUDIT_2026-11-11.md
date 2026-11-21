# Installed Build and Configuration Drift Audit

Captured 2026-11-11. Current terminal/account readback: 11:52:01 Lagos (UTC+1). The audit operations used only read calls against MT5 and made no source, binary, chart, EA, preset, profile, order, position, or terminal-setting change. The later write times observed on MT5 profile files are documented in §5; their cause is unknown. The global Algo Trading control had already been turned off in the separately authorized halt step before this audit began.

## 1. Build identity

| File | Installed SHA-256 | Installed size | Modified (UTC) | Frozen reference | Result |
|---|---|---:|---|---|---|
| `ORB_EA.ex5` | `9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256` | 147,228 bytes | 2026-11-11 07:42:11.675 | `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` (140,802 bytes) | Different; installed version 1.03 |
| `ORB_EA.mq5` | `3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6` | 63,159 bytes | 2026-11-11 07:40:11.636 | `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837` (59,769 bytes) | Different |
| `ORB_Common.mqh` | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` | 6,212 bytes | 2026-10-21 11:52:24.645 | Same | Identical |
| `ORB_Sizing.mqh` | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` | 2,233 bytes | 2026-10-21 23:07:12.405 | Same | Identical |

The installed `CalculateOrder` function body is byte-for-byte equivalent to the frozen source body; its shared sizing include is also identical. The source diff is in [ORB_EA.mq5.diff](snapshot_20261111_103902/ORB_EA.mq5.diff). The later executable was not the binary used for the frozen 137-trade regression; that regression evidence applies to the 4df0… build only.

Build progression, using preserved manifests: v1.01 added the hold-to-SL behavior (`cd642bc3702fd62c1a7585736c19a7896aab8fed511c10b6bdc723509068f506`); v1.02 disabled the daily equity cap (`6c12cf12a181f588deab9cd45ce39850cb7877f7591dd23329ebc29a2b381bb0`); v1.03 made the per-session trade count unlimited (current hash above). The supplied v1.01, v1.02 and v1.03 compile logs each report 0 errors and 0 warnings. Their change-specific harnesses recorded 32/0, 23/0 and 22/0 checks/failures respectively; these are not profitability regressions.

## 2. Extra input and behavior

The extra live input is `InpHoldLosingToSL`, type `bool`, default `true`, defined at source line 61. It did not exist in the 76-input frozen build. The source has its decision helper at line 853 and invokes it in the managed close and position-management paths (notably lines 873–875, 1024 and 1031).

With this input true, the EA defers its own close requests for an SL-protected position while it is losing or a valid quote is unavailable. This covers risk-halt and hard-time-exit close paths. It does not cancel or move the broker-side SL or TP, and does not suppress a take-profit. Break-even/stop-management logic remains reachable while Algo Trading is enabled. A missing-SL position is not protected by this rule. The implementation was Codex's design choice for the user's explicit request, “i dont want it to close a losing trade before its SL”; that request specified the behavior, not this input name or exact mechanism.

## 3. Attribution and live input comparison

Each chart had 77 loaded inputs: the original 76 plus `InpHoldLosingToSL=true`. Compared with the matching frozen `.set`, each symbol differs on three original fields and has that one extra field:

| Input | Frozen | Loaded on EURUSD / GBPUSD / USDJPY | Attribution |
|---|---:|---:|---|
| `InpRiskPercent` | 0.5 | 5.0 | User instruction “use 5% risk”; applied by GUI on 2026-11-05. Reinitialization evidence: EURUSD 10:12:24.413, GBPUSD 10:15:57.809, USDJPY 10:16:04.837 Lagos. Source default remains 0.5. |
| `InpMaxDailyLoss` | 2.0 | 0.0 | User instruction “remove daily limits”; zero-disabled behavior added in v1.02. Reinitialized 2026-11-11 07:54:32.038 / 07:54:35.722 / 07:54:39.746 Lagos. |
| `InpMaxTrades` | 1 | 0 | User instruction asking for infinite daily entries; v1.03 implements 0 as unlimited per session/local date, with one position per symbol and fresh-signal requirements still enforced. Reinitialized 2026-11-11 08:43:59.226 / 08:44:02.940 / 08:44:06.723 Lagos. |
| `InpHoldLosingToSL` | absent | `true` | User requested that losing trades not be closed before SL; Codex introduced this input in v1.01. Source first modified 2026-11-10 17:30:36 UTC; installed compile at 17:54:49 UTC; live reinitializations 19:03:43.710, 19:03:50.212 and 19:16:18.669 Lagos. |

The three user instructions and four deviations are attributable in the visible conversation and version evidence. Local Codex session JSONL records for this project were not available in the inspected folders, so exact user-message timestamps could not be independently recovered; times above are source, compile, manifest, or live activation times as labelled.

The row-by-row comparison contains all 76 frozen inputs for each symbol and the additional field in [all_loaded_inputs_vs_frozen.csv](snapshot_20261111_103902/all_loaded_inputs_vs_frozen.csv). Native loaded-input readbacks are [EURUSD](snapshot_20261111_103902/eurusd_loaded_inputs.set), [GBPUSD](snapshot_20261111_103902/gbpusd_loaded_inputs.set) and [USDJPY](snapshot_20261111_103902/usdjpy_loaded_inputs.set). In total: 228 original comparisons, 9 differing values (three per chart), and 3 extra-input instances. The other 73 of the original 76 inputs match on each chart.

## 4. Guards and trading status

| Control | Loaded value | Assessment |
|---|---:|---|
| Daily equity loss limit (`InpMaxDailyLoss`) | 0% | Disabled by the code's zero-is-disabled rule |
| Per-session entry count (`InpMaxTrades`) | 0 | Unlimited; a fresh signal and one-position-per-symbol rule remain |
| Consecutive-loss threshold (`InpMaxConsecutiveLosses`) | 3 | Present and active in EA logic; reconstructed completed streak at audit: EURUSD 0, GBPUSD 0, USDJPY 1, so it had not reached threshold |
| Global terminal Algo Trading | Off | Readback confirms no EA trade requests are currently permitted by this terminal setting. It is not an EA input. |

At 11:52:01 Lagos, account 5636781 was connected with balance $1,017.73 and equity $1,040.74. One position remained open: USDJPY BUY, ticket/identifier 1452969472, 0.62 lots, entry 158.928, current 158.987, SL 158.803, TP 159.175, floating P&L +$23.01. Read-only `OrderCalcProfit` at the original SL returned -$48.80. No pending orders were present. Broker-side SL and TP were still attached. Because global Algo Trading is off, EA-driven break-even/stop changes and time exits cannot be relied on while it remains off; the broker-side attached orders remain in place.

The terminal process was still PID 24016 (started 2026-11-10 18:25:49 local); it was not restarted. The Python API calls were limited to initialize, terminal/account/position/order reads and `order_calc_profit`, followed by Python API shutdown. No order-send, close, or modify call was made.

## 5. Saved profiles, shortcut and frozen presets

Terminal configuration records `ProfileLast=ORB_Forward_Frozen_20261025`. The Startup shortcut `MetaTrader 5.lnk` targets `C:\Program Files\MetaTrader 5\terminal64.exe`, has no arguments, and has working directory `C:\Program Files\MetaTrader 5`; it does not name a profile itself. Therefore this audit establishes the last-profile pointer and shortcut target, but does not claim a restart was tested.

The current `ORB_Forward_Frozen_20261025` profile has three ORB_EA chart bindings (EURUSD, GBPUSD, USDJPY; `expertmode=1`) and the USDCAD `Equity_Logger` binding. The three ORB chart files were last written 2026-11-11 10:19:09 UTC (11:19:09 Lagos). Each stores 77 inputs and matches the latest native GUI input readback: 5% risk, daily limit 0, entry cap 0, and `InpHoldLosingToSL=true`, with the correct magics. The common terminal config points `ProfileLast` to this profile. Thus the saved profile now contains the current changed setup; the label “Frozen” does not describe its settings. The startup shortcut itself has no profile argument, and no restart was performed, so automatic reload behavior remains untested.

The current chart files were written after the earlier 10:39 Lagos snapshot; their change cause cannot be attributed from these files. Codex did not write or edit profile/chart files during this audit. The earlier `profile_inputs.json` and copied `.chr` files preserve that earlier, stale profile snapshot. The separate `Default` profile files retain the older frozen 0.5% / 2% / 1 settings. Current profile hashes, exact saved inputs and bindings are in [profile_state_current_20261111.json](profile_state_current_20261111.json).

The three original frozen `.set` files remain intact: EURUSD SHA-256 `bcbd0f02b33e484f7465d19e46185fa612a5ce06cfe0ac3280659bbe937ee7b8`; GBPUSD `a524fad58fc41570548e8fd8ea76fdb9c5f0806e1a55a78d24e1432fd999f256`; USDJPY `40554f1adee60a2122ef72a952a6c24cbb478aa438e6de61d8547bcf196aa32f`. Details are in [frozen_presets_identity.json](snapshot_20261111_103902/frozen_presets_identity.json).

## 6. Nine-entry ledger since 24 October

Risk is the sizing budget as a percentage of the equity used/derived by the EA. Closed results are net of recorded costs; the open row's current floating P&L is shown separately.

| Date (Lagos) | Symbol | Side | Risk | Lots | Exit | Net USD | Note |
|---|---|---|---:|---:|---|---:|---|
| 2026-10-26 | EURUSD | Sell | 0.5% | 0.04 | TP | +8.20 | |
| 2026-10-28 | GBPUSD | Sell | 0.5% | 0.06 | SL | -5.10 | |
| 2026-10-28 | EURUSD | Sell | 0.5% | 0.09 | SL | -4.86 | |
| 2026-11-10 | USDJPY | Sell | 5% | 0.60 | Daily guard | -19.37 | |
| 2026-11-11 | EURUSD | Sell | 5% | 0.81 | Daily guard | -0.81 | |
| 2026-11-11 | GBPUSD | Sell | 5% | 0.51 | Daily guard | +1.02 | |
| 2026-11-11 | USDJPY | Buy | 5% | 0.84 | SL | -47.61 | |
| 2026-11-11 | EURUSD | Sell | 5% | 0.87 | TP | +92.22 | Same-session entry #2 |
| 2026-11-11 | USDJPY | Buy | 5% | 0.62 | Open at capture | — | Same-session entry #2; +$13.65 floating at capture |

The EURUSD and USDJPY second entries on 2026-11-11 are the two same-session re-entries. The full ledger, including sizing budgets, original stops, exit prices/comments and evidence locations, is [nine_entry_ledger.csv](snapshot_20261111_103902/nine_entry_ledger.csv) and [nine_entry_ledger.json](snapshot_20261111_103902/nine_entry_ledger.json).

## 7. Evidence and scope

Supporting readbacks and source copies are in [snapshot_20261111_103902](snapshot_20261111_103902/). The live status capture is [terminal_readonly_20261111_latest.json](terminal_readonly_20261111_latest.json). [audit_summary.json](snapshot_20261111_103902/audit_summary.json) records the comparison counts and audit boundary.

The audit actions changed no source, binary, input, preset, profile, order, position, chart, MT5 setting or MT5 data file. MT5 profile files were observed with a later write time during the audit interval; that change is documented above, and its cause could not be attributed to the audit actions. No restoration was performed: the account was not flat, and the instruction required stopping after the read-only findings.



