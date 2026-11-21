# Frozen setup pre-session check — 13 November 2026

Checked at approximately **00:16 Lagos time**. The live MT5 process remained PID **26592** throughout.

## Frozen build and chart state

- The installed `ORB_EA.ex5` SHA-256 is `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`, matching the frozen v1.00 binary.
- The live `MQL5/Experts` folder contains `ORB_EA.ex5` and no `ORB_EA_Margin.ex5`.
- The prior native restoration record, completed 12 November at 22:44 Lagos, verified all 76 inputs against each frozen preset: EURUSD M5 / magic 26021201, GBPUSD M5 / 26021202, USDJPY M5 / 26021203; EMA on, risk 0.5%, daily loss limit 2%, one entry per session, three-loss halt, signal M5.
- The terminal journal shows the three frozen `ORB_EA` instances initialized on M5 at 22:32–22:33 and Algo Trading enabled at 22:42. The last `ORB_EA_Margin` initialization entries are from before that restore; there are no later margin-build entries. The next logged EA events are broker-day baseline lines, not a re-attachment.
- No source, preset, input, profile, include, or binary was changed in this pre-session check.

## Account and terminal

Read-only MetaTrader5 API snapshots before and after the Algo Trading action showed account **5636781 / Headway-Demo**, balance/equity **$1,108.90**, **zero positions**, and **zero pending orders**. The terminal stayed connected. The equity logger was still writing; the final observed row was about **6 seconds old** at verification.

## Algo Trading

The global switch was **on** before the action. With the account flat, it was turned **off** using MT5's Ctrl+E toggle, as requested for tonight. Readback confirmed `terminal_info().trade_allowed == false`; the account remained flat. This is the only live-terminal change made during this check. To reverse it, press Ctrl+E once in the Headway terminal and verify the switch is enabled.

**Trading is paused while this switch is off.** If the bot is meant to trade in the next session, re-enable Algo Trading before the entry window and verify the frozen chart inputs and all three EA smileys first. The margin build is not needed and should remain outside the live terminal.
