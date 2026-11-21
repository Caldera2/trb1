# More demo entries — EMA filter disabled — 11 November 2026

## Applied

Disabled `InpEMAFilter` on the existing EURUSD, GBPUSD and USDJPY `ORB_EA` charts. Each chart still has 77 inputs; native before/after exports show that `InpEMAFilter` is the only changed input on each chart. Magics remain 26021201, 26021202 and 26021203.

The spread filter, weekday/session rules, entry cutoff, stop/target management and 0.45% equity risk setting remain enabled/unchanged. `InpMaxTrades=0` remains unlimited and `InpMaxDailyLoss=0` remains disabled. The EA still requires a fresh valid breakout signal and permits one open position per symbol; the consecutive-loss halt remains active. No order was placed, no position was changed and no source or binary was changed.

Disabling the EMA filter broadens the entries the EA may accept, but does not guarantee a trade. At the final check around 15:14 Lagos, the account was connected, Algo Trading was enabled, equity was $1,113.94, with no open positions or pending orders. The 11:00 Lagos cutoff had already passed, so the changed filter applies to the next eligible session.

At current equity, 0.45% is about $5.01 planned stop risk per trade. If all three pairs have positions at once, planned stop risk can total about $15 before costs or slippage. This setting change means future demo results no longer use the EMA-filtered strategy from the prior baseline.

## Evidence

- `*_before.set`: native inputs before.
- `*_after.set`: native input readbacks after.
- `*_EMA_OFF.set`: exact UTF-16 presets loaded on the charts.
- `runtime_ui.py`: export, preset and apply/readback procedure.
