# Frozen demo restoration — 13 November 2026

Completed **12 November 2026, 22:44:38 Lagos time**. The active terminal remained PID `26592`; no restart was issued.

## Result

The installed frozen v1.00 executable is SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` (**140,802 bytes**). Its source is SHA-256 `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837` (**59,769 bytes**). Neither file was recompiled.

| Chart | Magic | Inputs | Verified preset values |
|---|---:|---:|---|
| EURUSD M5 | 26021201 | 76 | EMA on; risk 0.5%; daily limit 2%; one entry; loss streak 3; signal M5; server start 08:00; offset +120; EU DST on; verbosity 2 |
| GBPUSD M5 | 26021202 | 76 | Same frozen values |
| USDJPY M5 | 26021203 | 76 | Same frozen values; chart changed from H1 to M5 |

Each post-apply input export matches its frozen `.set` file exactly, with no extra input. Chart-level Algo permission is enabled on each instance. The global Algo Trading switch is now on.

The terminal log has an explicit `broker offset 120 minutes, ORB_DST_EU` initialization line for each chart and no initialization failures. Each daily baseline reads **$1,113.94** versus current equity **$1,108.90** (a **$5.04 / 0.45%** difference), so it is nonzero and close to current equity. I did not edit global variables or reset the day's baseline.

The account is connected and flat after restoration: balance/equity **$1,108.90**, no open positions or pending orders. No manual order was sent. The equity logger remains attached and its latest CSV row was **47.8 seconds old** at final verification.

## Archive and files

The v1.03 and v1.04 `.mq5`/`.ex5` files were copied and SHA-256 verified in `checks/archive/v103_v104_20261113/` before removal from the terminal. The new archive contains four files and `ARCHIVE.json`.

The terminal now has only frozen `ORB_EA.ex5` and `.mq5` among `ORB_EA*` expert source/binary files. The MQL5 Includes and logger were left untouched; `ORB_Margin.mqh` remains in Includes because the instruction explicitly said not to touch includes.

## Profile

Saved a new 46-chart profile as `ORB_Forward_Frozen_20261113_restored`; it contains the three frozen M5 EA charts and the USDCAD equity logger. The older `ORB_Forward_Frozen_20261025` profile was not overwritten or deleted. `config/common.ini` still reports `ProfileLast=ORB_Forward_Frozen_20261025`; the active chart instances in the running terminal are the restored frozen ones. I did not load/switch profiles after Save As.

## Evidence

- `before.json` — required pre-restoration hashes, inputs, profile and flat account state.
- `after.json` — final account, EA, logger, profile and hash state.
- `settings/*_after.set` — post-apply input exports.
- `attach_verified.json` — per-chart preset verification.
- `checks/archive/v103_v104_20261113/ARCHIVE.json` — prior source/binary archive hashes.
