# Validation — 21 October 2026

MetaEditor **5.0.0.6230**, X64 Regular:

| Program | Errors | Warnings |
|---|---:|---:|
| ORB_EA.mq5 | 0 | 0 |
| ORB_Range_Check.mq5 | 0 | 0 |
| tests/ORB_SelfTest.mq5 | 0 | 0 |

The final self-test build ran in a separate portable MT5 terminal, with account trading disabled. **38 assertions passed; 0 failed.** The test script calls the actual EA/common functions and does not initialize the EA or submit any orders. See [the captured output](ORB_SelfTest.run.log).

Coverage: strict time parsing; EU/US DST boundaries; spring and autumn US/EU mismatch weeks; London/NY nonexistent and repeated hours; overnight windows; cutoff/range ordering; sessions crossing DST; percentile boundaries/interpolation; fresh long/short closes; equality, intrabar-wick, repeated-signal, stale-bar, gapped-bar and cutoff rejection; synthetic M1 range endpoints; missing-minute and holiday rejection.

All **76 EA inputs** were checked against the README reference. The compiled `.ex5` files are available beside their sources. Recompile with `compile.ps1` after edits.

Broker checks subsequently ran in the user's Headway-Demo MT5 terminal. Four range windows matched the chart, and additional New York opening windows matched across the US DST transition. A two-day visual run and a 65-trading-day XAUUSD M5 backtest completed with 100% real-tick history on the verified full period, all 76 default inputs, and zero trades. The logged entry rejections were minimum-lot sizing, EMA and spread filters. See [the broker-check report](../checks/RESULTS.md), including native reports, journals and screenshots.

Those baseline runs did not exercise management of filled positions. A subsequent [fixed 0.01-lot mechanics run](../checks/fixed_lot_mechanics/RESULTS.md), changing only `InpSizing`, opened 47 trades over the same 65 trading days. All opening orders had opposite-boundary SLs and exact 2R targets. Independent broker-tick checks confirmed one break-even move on each of the 21 trades reaching 1R, plus the single hard exit at 17:00. No late, repeated-session or overlapping entries occurred. Two trades exercised the unchanged daily equity-loss close. Native Orders/Deals exports and per-trade audit records are linked from that report.

These checks do not establish profitability under an accepted risk setup. No live order or live-chart EA activation was performed during validation. Requote/connection-failure behavior, terminal-crash recovery, notification delivery and other account-safeguard edge cases still need validation. The native tester used its zero-latency execution setting.

The subsequent [EURUSD stage](../checks/eurusd/RESULTS.md) validated the updated build with all input defaults preserved. A forex exact-1R floating-point boundary was corrected and EA-initiated close comments/logs were added. The final 100%-real-tick run used a $993 deposit, equity risk 0.5% and verbosity 2: 47 trades, no minimum-lot blocks, 23 once-only BE moves, two hard exits, no late/repeated entries and no execution errors. One session was intentionally rejected because a minute had no recorded ticks and only 29 M1 bars existed.

The combined actual-function self-test passed **54 checks, 0 failures**. The dedicated [restart harness](../checks/eurusd/tests/ORB_Recovery_Check.mq5) passed **68 checks, 0 failures**, using actual initialization/management code with test-only memory resets and explicitly synthetic prior daily/streak-halt latches. Native Deals verified the halt close comments. This simulation models retained live globals while suppressing only tester fresh-run cleanup; it does not verify a real Windows/MT5 restart or natural guard activation under the default one-trade-per-day configuration. EA, range diagnostic and both new test programs compiled with **0 errors, 0 warnings**. See the stage report for all artifacts and remaining limits.
