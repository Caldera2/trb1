# Approx. $5 stop-risk sizing for demo — 11 November 2026

## Applied

Changed only `InpRiskPercent` on the existing EURUSD, GBPUSD and USDJPY `ORB_EA` chart instances, from `5.0` to `0.45`. Each chart's magic number remains 26021201, 26021202 and 26021203 respectively. The EA build was not changed.

The live account uses equity-based percentage sizing (`InpSizing=0`), not a fixed-dollar risk input. At the pre-change equity of **$1,109.66**, 0.45% corresponds to **$4.99347** planned loss at the stop. The account later read **$1,113.94**, which makes the next sizing budget about **$5.01273**. The dollar amount therefore moves with account equity; this setting targets roughly $5 per new trade rather than enforcing a permanent $5 cap.

The three native input readbacks contain 77 inputs each. A comparison of before and after confirms that `InpRiskPercent` is the only changed input on each chart. `InpMaxTrades=0` (unlimited count), `InpMaxDailyLoss=0` (daily limit disabled), `InpHoldLosingToSL=true`, filters, stops, targets, sessions and all other settings are unchanged.

## Existing position during the change

The USDJPY position (ticket 1452969472, 0.62 lots) was open with its stop at entry and TP at 159.175 when the change began. The risk input affects future sizing only. It was not modified or closed by a trade request from this change. Subsequent read-only deal history shows it exited at TP 159.175 for **+$96.21**. At the final readback the account was connected, Algo Trading permission was enabled, there were no open positions and no pending orders.

The terminal log also records a brief client-side Algo Trading disable at 12:12:47–12:13:02 Lagos, during which stop-modification requests were rejected; the EA logged the SL improvement after Algo Trading was enabled again. This preceded the risk-input change. Current terminal permission is enabled.

## Evidence

- `EURUSD_before.set`, `GBPUSD_before.set`, `USDJPY_before.set`: native inputs before.
- `EURUSD_after.set`, `GBPUSD_after.set`, `USDJPY_after.set`: native inputs after.
- `*_FIVE_DOLLAR_045.set`: exact UTF-16 presets loaded into the existing charts.
- `runtime_ui.py`: input export, preset creation and deployment/readback procedure.

No source, binary, global risk limit, trade count or Algo Trading setting was changed by this task. No order request was sent.
