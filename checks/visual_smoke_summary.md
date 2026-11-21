# Visual Strategy Tester check — 19–20 October 2026

Installed ORB_EA, XAUUSD M5, Every tick based on real ticks, all 76 source defaults, USD account, leverage 1:1000, local agent only. The requested deposit was 994.04 to match the demo; MT5 used an effective deposit of **994.00 USD**, as shown in its journal.

The test completed: **1,092,510 ticks**, **550 M5 bars**, **2 trading days**, **0 trades**, final balance **994.00 USD**. The balance/equity stayed flat. Profit factor, win rate and average winning/losing trade are undefined with no completed trades.

Observed:

- Range completed at 08:30 server time on both dates.
- The 20 October lines were high **4144.25**, low **4132.16**, matching the diagnostic and chart readings.
- State changed from waiting to armed, then done after the entry cutoff.
- A short crossing was evaluated at **08:35 on 20 October**, after the 08:30–08:35 candle closed. No intrabar-touch entry was observed.
- **7 entry attempts were blocked by the broker minimum lot**, and **2 crossings were blocked by the higher-timeframe EMA**.
- The minimum lot is 0.01; at a 0.5% risk budget, the account could risk approximately 4.97 USD per trade. The stops on these two dates required more risk even at the minimum lot, so the EA refused the trade.

SL/TP placement, break-even changes, maximum trade count after a fill, and closing an open position at the hard exit could not be exercised because no orders were opened. No parameters were changed to force entries.

Screenshots: `screenshots/visual_smoke_running.png`, `screenshots/visual_smoke_second_range.png`, and `screenshots/visual_smoke_finished.png`. Full run journal: `visual_smoke_agent.log`.
