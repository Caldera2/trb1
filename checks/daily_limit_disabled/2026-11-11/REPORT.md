# Daily equity-loss limit disabled — 11 November 2026

ORB_EA **1.02** is installed on EURUSD, GBPUSD and USDJPY, with **`InpMaxDailyLoss=0`**. This disables the account-equity daily trigger, its entry halt and its forced close action. Previously saved daily-equity halts for today were cleared by the EA itself. Other halt causes are retained. No position was manually closed and no replacement order was submitted by the deployment tools.

Native before/after input exports compare all **231 input values**: the three daily-limit settings changed from 2% to zero; the other **228 values** match. Risk remains **5%**, hold-losing-to-SL remains enabled, and magics remain 26021201/26021202/26021203. SL/TP, BE, filters, session cutoff, one-trade-per-session count and the separate three-consecutive-loss rule remain in force. Clearing the daily halt does not reset an already-used session trade slot.

The daily limit also defaults to zero in source. Any positive value up to 100 re-enables it; negative values remain invalid. Daily baseline/equity logging continues. At initialization and during management, a disabled daily guard clears only `HALT_DAILY_LOSS`, and an explicit daily-halt close request is rejected when disabled.

## Validation and deployment

- Production and test compilation: **0 errors, 0 warnings**.
- **23 targeted checks passed**, zero failures. Actual EA functions run against wholly virtual positions; every execution call in the EA and Trade library is intercepted. No native order request is made.
- Checks cover disabled drawdown triggers for BUY and SELL, suppression of daily closes even on profitable positions, clearing restored and in-memory daily halts, retaining baselines and unrelated halt causes, and continued session, missing-SL and break-even behavior.
- A native read-only snapshot before deployment showed USDJPY position **1452647900**, BUY **0.84** lots, SL **158.803**, TP **159.079**. The post-deployment snapshot at **07:54:55 Lagos** shows the same ticket, volume, entry, SL and TP. Balance remains **$973.12**; floating P&L changed with the market. No pending orders exist. All three daily halt flags are zero, with their **$972.91** baselines retained.
- All three ORB instances and the USDCAD equity logger remain attached. No terminal restart or Algo Trading toggle was used. Native input dialogs were closed after verification.

Installed binary SHA-256: `6c12cf12a181f588deab9cd45ce39850cb7877f7591dd23329ebc29a2b381bb0`.

[Build manifest and input comparisons](build_manifest.json), [source diff](source.diff), [test result](unit_result.txt), [before snapshot](before_runtime.txt), [after snapshot](after_runtime.txt), [reproducible verification](verify.py).

The prior v1.01 source/binary is preserved in `before/`. UTF-16 `*_before.set`, `*_NO_DAILY.set` and independently saved `*_after.set` files preserve the exact settings. This intentional policy change has targeted verification; no historical profitability regression is claimed. A positive `InpMaxDailyLoss` restores the daily rule, including an immediate trigger if current equity is already past that threshold. No rollback was performed.
