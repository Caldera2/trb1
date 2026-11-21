# MT5 and Windows read-only check — 16 November 2026

Observed approximately 08:58–09:06 Africa/Lagos (UTC+1). Verdict: **INVESTIGATE — strategy instances execute, but automated entries are paused by the global Algo Trading switch.**

Final readback at **09:06:11 Lagos** still shows Algo Trading **Off**, PID **17068**, no accepted opening log today, and a fresh **09:05:34 Lagos** equity sample showing zero positions, zero margin, balance/equity **1108.90**, and connected status. Evidence saved alongside this report: `runtime_snapshot.json`, `connector_block_event.xml`, `terminal_20261116_snapshot.log`, `experts_20261116_snapshot.log`, and `equity_latest_rows.csv`.

## Windows block

Windows Code Integrity event **3077**, record **119675**, at **08:47:44 Lagos**, names `MetaTrader5/_core.cp311-win_amd64.pyd`, loaded by Python 3.11. The enforced policy is **VerifiedAndReputableDesktop**, GUID `{0283ac0f-fff1-49ae-ada1-8a933130cad6}`. Requested signing level is 2; validated level is 1; status is `0xc0e90002`. A paired 3033 event reports the same file.

`Get-AuthenticodeSignature` reports **NotSigned**, with no signer certificate. The read-only registry value `HKLM/SYSTEM/CurrentControlSet/Control/CI/Policy/VerifiedAndReputablePolicyState` is **1**, meaning Smart App Control is on in enforcement mode. This confirms why the Python connector cannot load; the error is not evidence that the MQL5 EA has been blocked. The runtime logs below demonstrate EA initialization and signal evaluation inside MT5.

Microsoft documentation: [Smart App Control overview](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/overview), [event meanings](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations), [state values](https://learn.microsoft.com/en-us/windows/apps/develop/smart-app-control/test-your-app-with-smart-app-control).

The Python API was not used for current account readback. Windows accessibility, terminal logs, installed files and the equity recorder supplied the observations instead. No security policy was changed, no package was replaced, and no trade or terminal control was invoked. The policy listing utility returned access denied; that did not prevent identification from the enforcement event and registry readback.

## Current terminal and account observations

- MT5 PID **17068**, started **08:47:56 Lagos**, responding. Window title identifies **5636781 / Headway-Demo / Demo Account / Hedge**.
- Windows accessibility reports the global **Algo Trading** button's toggle state as **Off**, at **09:01:58 Lagos**. `config/common.ini` also has `[Experts] Enabled=0`.
- The native Trade tab is selected. Current position evidence is the minute logger: **zero positions**, balance **1108.90**, equity **1108.90**, margin **0.00**, connection **1**, at **09:02:34 Lagos** (CSV UTC `2026.11.16 08:02:34`, broker `2026.11.16 10:02:34`).
- Latest observed native synchronization at **08:55:04 Lagos** reports **0 positions and 0 orders**. No subsequent order acceptance appears in today's inspected journal/Experts logs. A current API enumeration of pending orders remains unavailable.
- Each EA's broker-day equity baseline for `20261116` is **1108.90**, not zero. At that equity the frozen 0.5% planned stop-loss budget would be **5.5445 USD**. No current SIZING execution is claimed because the permission gate runs first.
- Equity logger resumed after today's terminal restart and produced fresh minute rows. Filesystem LastWriteTime initially appeared stale; the appended row timestamps are stronger evidence of recorder activity.

## Frozen build and settings

Installed root: `C:/Users/HP/AppData/Roaming/MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/`.

| Installed file | Observed SHA-256 | Frozen match |
| --- | --- | --- |
| MQL5/Experts/ORB_EA.ex5 | `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` | Yes; 140802 bytes |
| MQL5/Experts/ORB_EA.mq5 | `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837` | Yes; 59769 bytes |
| MQL5/Include/ORB_Common.mqh | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` | Yes |
| MQL5/Include/ORB_Sizing.mqh | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` | Yes |
| MQL5/Experts/Equity_Logger.ex5 | `622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384` | Yes |

The selected saved profile is `ORB_Forward_Frozen_20261113_restored`. Its three expert charts, last saved at 08:38:03 today and subsequently loaded on restart, each contain exactly **76 inputs** matching the corresponding frozen UTF-16 `.set` file: **228/228 equal, no extra inputs**. This is a comparison of saved chart inputs, supported by the subsequent native initialization logs; it is not a fresh export from live Inputs dialogs.

| Symbol | Magic | Saved chart period | Signal period | Input differences |
| --- | ---: | --- | --- | ---: |
| EURUSD | 26021201 | M5 | M5 | 0 |
| GBPUSD | 26021202 | M5 | M5 | 0 |
| USDJPY | 26021203 | **M15** | M5 | 0 |

Confirmed settings include EMA H1/200 on, equity risk 0.5%, daily limit 2%, one entry per session, 3-loss halt, spread cap 40 points, weekday filter on, server range 08:00–08:30, cutoff 12:00, hard exit with empty exit override falling back to session end 17:00, TP 2R, break-even at 1R, verbosity 2. There is no hold-losing-to-SL input in the installed frozen source or saved frozen inputs.

USDJPY chart timeframe changed M5 → H1 → H4 → M15 at approximately 08:30 Lagos, causing initialization lines. It loaded as M15 after restart. Installed source uses `InpSignalTF` for `CopyRates` at line 770, current signal bar at 773 and 1143, and ATR at 1122. The source contains no `_Period`, `Period()` or `PERIOD_CURRENT` dependency. Position management is called on each tick at 1149. Thus M15 is a deviation from the chart display setup, while the configured M5 signal timing remains in use. No timeframe or chart change was performed during this audit.

Important source identity distinction: the workspace root `ORB_EA.mq5` is an archived research variant, hash `3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6`, and differs from the installed frozen source. Strategy conclusions here use the installed source and manifest, not that workspace variant. No compilation occurred.

## Observed strategy operation today

All three instances initialized successfully with explicit broker offset **120 minutes / ORB_DST_EU** and the expected magic numbers. After restart, temporary `M1 coverage 0/30` messages resolved into the same opening ranges at 08:49 Lagos:

| Symbol | Range high | Range low | Broker window |
| --- | --- | --- | --- |
| EURUSD | 1.10214 | 1.10140 | [08:00, 08:30) |
| GBPUSD | 1.32116 | 1.32051 | [08:00, 08:30) |
| USDJPY | 159.498 | 159.367 | [08:00, 08:30) |

Native Experts examples (journal prefix times are Lagos, embedded session times are broker):

```text
08:54:59.104 ORB [GBPUSD / 26021202] PASS session weekday
08:54:59.104 ORB [GBPUSD / 26021202] PASS spread points actual=7.00 max=40.00
08:54:59.104 ORB [GBPUSD / 26021202] PASS closed higher-timeframe EMA
08:54:59.104 ORB [GBPUSD / 26021202] ORB|0|20261116 confirmed close crossing SHORT
08:54:59.105 ORB [GBPUSD / 26021202] Trading permission unavailable
08:59:59.729 ORB [USDJPY / 26021203] PASS spread points actual=10.00 max=40.00
08:59:59.729 ORB [USDJPY / 26021203] PASS closed higher-timeframe EMA
08:59:59.729 ORB [USDJPY / 26021203] ORB|0|20261116 confirmed close crossing LONG
08:59:59.729 ORB [USDJPY / 26021203] Trading permission unavailable
```

Installed `ORB_EA.mq5` lines **716–718** explicitly return when terminal, EA or account trade permissions are unavailable. The current global Off state explains these skips. The frozen sizing path at **682–691** calls `ORB_RiskVolume` and logs the budget, final volume and native SL loss; the installed sizing include checks `OrderCalcProfit` at the final volume and reduces it until it fits. The installed target calculation at **660–674** uses the opposite range boundary as SL and outward-rounded 2R TP. This is source/configuration evidence, not proof of today's fills, SL/TP placement or break-even: those have not been exercised today.

## Operational coverage

Today's native journal records system-shutdown termination at **08:38:02**, restart at **08:48:15**, and connection losses around **08:26:16**, **08:33:28**, **08:52:45** and **08:55:02 Lagos**, followed by reconnections. The logger's inspected rows show a disconnected sample at **08:53:34** and restored connection at **08:54:34**. Therefore today does not meet the agreed uninterrupted clean-day rule. This audit does not identify who initiated the shutdown.

Free drive C space at the last inspection: **8717602816 bytes**, approximately **8.12 GiB**, below the earlier 20 GiB reserve. No cleanup was performed.

The verified conclusion is: **the frozen strategy code and saved inputs match the validated reference; the bot processes ranges and signals, but its global trading permission is off.** Current execution mechanics cannot be revalidated until a naturally occurring authorized trade is observed. No build, input, preset, profile, chart period, Algo switch, security setting or account state changed during this audit.
