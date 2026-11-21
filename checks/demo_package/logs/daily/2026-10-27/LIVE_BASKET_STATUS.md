Live-demo continuation — 27 October 2026

The user selected **Continue live-demo testing**, rather than a Strategy Tester rerun. The fixed basket remains EURUSD, GBPUSD, USDJPY, BTCUSD, ETHUSD, SOLUSD. No symbol was substituted.

Native read-only check at **10:54:17 Lagos**:

| Symbol | Broker trade mode | Live status |
| --- | --- | --- |
| EURUSD | FULL | Existing frozen ORB instance active; magic 26021201 |
| GBPUSD | FULL | Existing frozen ORB instance active; magic 26021202 |
| USDJPY | FULL | Existing frozen ORB instance active; magic 26021203 |
| BTCUSD | CLOSEONLY | Cannot verify new live entries on this account |
| ETHUSD | CLOSEONLY | Cannot verify new live entries on this account |
| SOLUSD | CLOSEONLY | Cannot verify new live entries on this account |

MT5 connected and Algo Trading enabled; **zero positions and zero pending orders at the check**. Equity 1002.24 USD. The agent sent no order, attached no crypto EA and generated no execution retcode. Trade-mode availability is not a mechanics PASS.

Keep the existing forex instances running unchanged, with natural entries only. Last possible closed-M5 confirmation is before the **11:00 Lagos / 12:00 server cutoff**. Do not replay the missed morning signals, move the range, reset session counters, alter magics/risk/filters or force a test order. Any surviving owned position remains subject to the **16:00 Lagos / 17:00 server hard exit**. The independent logger remains on USDCAD; USDCAD is not a trading-basket addition.

Today's interrupted **NOT CLEAN / PRE_START** classification stays in place, and the day remains excluded from uninterrupted demo/tester comparisons. Continuing mechanics observations does not restart the four-day host qualification or qualify the official 2 November start.

The read-only recorder remains configured through **16:05 Lagos**, with the final Prompt B report written after the session if the PC stays running. No source, binary, preset, live input, global variable, chart attachment, trading control, PC setting or open position was changed by this check. No Strategy Tester was launched.

[Native symbol/account evidence](live_basket_recheck.json), [interruption and baseline evidence](host_interruption.md), [daily report](../2026-10-27.md).
