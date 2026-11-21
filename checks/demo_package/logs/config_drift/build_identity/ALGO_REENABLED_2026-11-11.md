# Algo Trading Re-enabled — 2026-11-11

At the user's explicit request, global Algo Trading was turned back on in the already-running Headway demo terminal (account 5636781). The terminal process remained PID 24016; it was not restarted.

## Before

Read-only terminal check at 12:08:36 Lagos showed connected=true and terminal trade_allowed=false. One open position was USDJPY BUY 0.62 lots, ticket 1452969472, entry 158.928, SL 158.803, TP 159.175, floating P&L +$54.57. There were no pending orders.

## Action and verification

The MT5 window was minimized, so the first Ctrl+E attempt did not toggle the terminal. After restoring the correct Headway window to the foreground, Ctrl+E enabled Algo Trading. MT5's Python read-only terminal_info then confirmed `trade_allowed=true` at 12:13:03 Lagos. A later read at 12:14:27 again confirmed connected=true and trade_allowed=true. The visible toolbar showed its enabled green play indicator in [mt5_algo_enabled_20261111.png](mt5_algo_enabled_20261111.png).

When EA management resumed, the USDJPY stop moved to break-even at 158.928. TP remained 159.175. At 12:14:27 Lagos the position was still open at 159.153 with +$87.65 floating P&L; no pending orders were present. The $1,017.73 balance and $1,105.38 equity were read from the demo terminal.

## Configuration context

The currently loaded charts retain the audited settings: 5% risk, daily equity loss limit disabled, unlimited session entry count, and `InpHoldLosingToSL=true`; the three EA magics remain 26021201, 26021202 and 26021203. Turning Algo Trading back on permits those settings to operate. The configured entry cutoff for today's session had already passed at the time of re-enable.

No EA source, binary, input, preset or position was manually changed. The stop movement described above was the EA's response after trading was re-enabled.

Latest confirmation: 12:16:49 Lagos; terminal_trade_allowed=true, connected=true. USDJPY BUY ticket 1452969472 remained open at 0.62 lots, SL 158.928, TP 159.175, current 159.139, floating +$82.20; no pending orders. Terminal PID remained 24016.

