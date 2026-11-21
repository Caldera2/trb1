# Root cause and scope

The replacement Prompt 1 has a fresh [same-stop native SOL calculation at six volumes](prompt1_review/SOL_same_stop_multiple_volumes.csv), including 0.01, 0.10, 1.00, 1.30, 1.65 and 100 lots. [Review findings](prompt1_review/README.md). No further production code change was needed.

The defect is confirmed in the frozen `before/ORB_EA.mq5`: native minimum-volume calculation at **612**, per-lot extrapolation at **616**, and final flooring at **619**. The exact original block (611–619) is:

```cpp
      double loss=0;
      if(!OrderCalcProfit(direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,_Symbol,minimum,entry,sl,loss) || loss>=0)
         return Filter(false,"OrderCalcProfit unavailable/invalid");
      minimum_loss=-loss;
      budget=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
      lots=budget/(minimum_loss/minimum);
   }
   double raw_lots=lots;
   lots=VolumeFloor(MathMin(lots,maximum));
```

The actual native loss is quantized in account currency at the tiny reference volume. Scaling that result by lot count amplifies its relative error. This is observed native calculation behavior; it is not established that every symbol uses simple nearest-cent rounding. SOL's $0.038 → $0.03 difference is greater than half a cent, so a blanket half-cent bound would be unsupported.

Native SOL counterexample, saved from the original investigation: BUY 99.94, SL 99.56, contract 10, minimum lot 0.01. Exact linear loss at minimum = (99.94−99.56) × 10 × 0.01 = **$0.038**. Native minimum loss = **$0.03**. Old per-lot estimate $3; $4.965 / $3 → floor **1.65 lots**, whose actual full-volume native loss is **$6.27** (126.2840% of budget). The entry/SL fixture was derived from a historical SOL range; it was not a filled trade or proof of an actual breakout.

The new shared native unit fixture reproduces the $0.03 minimum calculation and returns **1.30 lots / $4.94**, ratio 99.4965%. ETH's single fixture returns 0.66 / $4.89; BTC's returns 0.04 / $4.00. Crypto symbols remain research-only/close-only in the account snapshot, with no new crypto backtests or spread changes.

## Minimal correction

`ORB_Sizing.mqh` is a new calculation-only shared helper. It obtains a valid large reference volume (the broker's step-aligned maximum), derives raw volume from native loss there, floors down, clamps max/volume limit, and calls native OrderCalcProfit at the final candidate. If that loss exceeds budget it decrements by one exact volume step until admitted or below minimum. It never steps upward. The final cash comparison is strict, with no tick tolerance. Missing/invalid calculations block sizing.

The EA calls this helper only for percentage-equity sizing and logs budget, final volume, native loss, intended entry/SL and currency at verbosity 2. The existing minimum-lot rejection text remains. Fixed-lot flooring, SL/TP, margin checks, signals, filters, daily/restart behavior, retries and all 76 input definitions are unchanged. No portfolio cap, account-wide guard inputs, crypto permission preflight or retcode-decoder change was added.

Review [the exact EA diff](source.diff), [shared helper](../../ORB_Sizing.mqh), [native unit table](UNIT_TABLE.md), [saved-trade impact](STEP2_IMPACT.md), and [regression results](REGRESSION.md). The source backup and before/after manifests preserve build provenance.
