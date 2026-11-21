# Installed final-volume sizing check

## 1. Installed build and send path

**Yes, for percentage-equity sizing.** The installed binary's SHA-256 is aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17. Its source and both includes match the Prompt 3 compile manifest and workspace byte for byte. Build provenance, source inspection and the saved actual EA sizing logs support this conclusion; this is not an executable decompilation or a direct call into a private .ex5 function. [Build identities](BUILD.md).

CalculateOrder uses the quote obtained for that attempt and calls the helper with its final intended SL:

```text
ORB_EA.mq5:608:    double budget=0,minimum_loss=0,final_loss=0,raw_lots=InpFixedLots;
ORB_EA.mq5:609:    lots=InpFixedLots;
ORB_EA.mq5:610:    if(InpSizing==SIZE_EQUITY)
ORB_EA.mq5:611:    {
ORB_EA.mq5:612:       budget=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
ORB_EA.mq5:613:       ORB_SIZE_RESULT result=ORB_RiskVolume(_Symbol,direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,
ORB_EA.mq5:614:                                           entry,sl,budget,raw_lots,lots,minimum_loss,final_loss);
ORB_EA.mq5:615:       if(result==ORB_SIZE_INVALID) return Filter(false,"OrderCalcProfit unavailable/invalid");
ORB_EA.mq5:616:       if(result==ORB_SIZE_LIMIT) return Filter(false,"symbol volume limit below minimum");
ORB_EA.mq5:617:       if(result==ORB_SIZE_MINIMUM) return Filter(false,StringFormat(
ORB_EA.mq5:618:          "risk-sized volume below broker minimum; never round risk upward mode=%s raw=%.8f rounded=%.8f min=%.8f step=%.8f risk_budget=%.2f min_SL_loss=%.2f currency=%s",
ORB_EA.mq5:619:          EnumToString(InpSizing),raw_lots,lots,minimum,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),budget,minimum_loss,AccountInfoString(ACCOUNT_CURRENCY)));
ORB_EA.mq5:620:       Log(2,StringFormat("SIZING budget=%.8f final_volume=%.8f native_SL_loss=%.8f entry=%s SL=%s currency=%s",
ORB_EA.mq5:621:                         budget,lots,final_loss,DoubleToString(entry,_Digits),DoubleToString(sl,_Digits),AccountInfoString(ACCOUNT_CURRENCY)));
```

The helper obtains risk per lot from the step-aligned maximum reference volume. Its minimum-volume profit query records the minimum-loss diagnostic; it is **not** the per-lot divisor used for candidate sizing:

```text
ORB_Sizing.mqh:19:    double reference=NormalizeDouble(MathFloor(maximum/step+1e-9)*step,8),profit=0;
ORB_Sizing.mqh:20:    if(reference<minimum || !OrderCalcProfit(type,symbol,reference,entry,sl,profit) ||
ORB_Sizing.mqh:21:       !MathIsValidNumber(profit) || profit>=0) return ORB_SIZE_INVALID;
ORB_Sizing.mqh:22:    raw=budget*reference/(-profit);
ORB_Sizing.mqh:23:    if(!MathIsValidNumber(raw) || !OrderCalcProfit(type,symbol,minimum,entry,sl,profit) ||
ORB_Sizing.mqh:24:       !MathIsValidNumber(profit) || profit>0) return ORB_SIZE_INVALID;
ORB_Sizing.mqh:25:    minimum_loss=-profit;
ORB_Sizing.mqh:26:    lots=NormalizeDouble(MathFloor(MathMin(raw,maximum)/step+1e-9)*step,8);
ORB_Sizing.mqh:27:    if(lots<minimum) return ORB_SIZE_MINIMUM;
ORB_Sizing.mqh:28:    double limit=SymbolInfoDouble(symbol,SYMBOL_VOLUME_LIMIT);
ORB_Sizing.mqh:29:    if(limit>0 && lots>limit) lots=NormalizeDouble(MathFloor(limit/step+1e-9)*step,8);
```

The final-volume admission and reduction loop is explicit:

```text
ORB_Sizing.mqh:30:    if(lots<minimum) return ORB_SIZE_LIMIT;
ORB_Sizing.mqh:31:    while(lots>=minimum)
ORB_Sizing.mqh:32:    {
ORB_Sizing.mqh:33:       if(!OrderCalcProfit(type,symbol,lots,entry,sl,profit) ||
ORB_Sizing.mqh:34:          !MathIsValidNumber(profit) || profit>0) return ORB_SIZE_INVALID;
ORB_Sizing.mqh:35:       final_loss=-profit;
ORB_Sizing.mqh:36:       if(final_loss<=budget) return ORB_SIZE_OK; // Strict cash budget; no price-tick tolerance.
ORB_Sizing.mqh:37:       // Integer step index avoids a floating subtraction that fails to decrease.
ORB_Sizing.mqh:38:       lots=NormalizeDouble((MathRound(lots/step)-1)*step,8);
ORB_Sizing.mqh:39:    }
ORB_Sizing.mqh:40:    return ORB_SIZE_MINIMUM;
```

Native loss must satisfy `final_loss <= budget`, with no price/cash tolerance. An invalid native calculation blocks. If reductions go below minimum, the existing minimum-lot rejection is returned. Margin is checked on the admitted lots at ORB_EA.mq5:630–632. On every retry OpenTrade calls CalculateOrder at line 653 before PositionOpen at line 656; a retry therefore recalculates the quote, sizing and margin. Fixed-lot mode at line 623 intentionally does not enforce percentage-risk sizing.

[OrderCalcProfit documentation](https://www.mql5.com/en/docs/trading/ordercalcprofit) describes a pre-trade estimate in account currency under the current market environment. This check covers the intended quote/SL. A different fill, stop execution, gap, commission or swap can change realised loss. It is not a guarantee of realised loss matching budget.

## 2. Why the earlier statements differ

The bug report describes [the archived pre-fix source](../before/ORB_EA.mq5): line 612 calculates minimum-lot loss, line 616 scales from that loss, and line 619 floors the result without a final native-loss check. That version was changed during the **original sizing fix**. The [exact diff](../source.diff) adds ORB_Sizing.mqh and replaces the extrapolation with the verified helper. [Original changelog](../CHANGELOG.md).

The later **replacement Prompt 1 review** says no code change was needed because that fix was already installed. It means no **additional** change in that review; it does not mean the original defect was left in place. The review reused completed regressions and extended native unit coverage. Prompt 3 recompiled the same corrected source, then repeated the three forex regressions. [Three-build chronology](BUILD.md).

## 3. What produced the 51-case unit table

The table was produced by actual MQL5 calls to **ORB_RiskVolume from the same ORB_Sizing.mqh used by the EA**, followed by a second native OrderCalcProfit at the returned volume. It was not generated solely by reimplementing the sizing formula in Python. It also did **not** call the full EA CalculateOrder or invoke a private function inside the installed .ex5.

* 32 forex/gold rows: [ORB_Sizing_Units.mq5](../ORB_Sizing_Units.mq5), include line 3, helper call line 12. These rows reuse completed native execution.
* 18 crypto rows: [ORB_Prompt1_Crypto_Units.mq5](../prompt1_review/ORB_Prompt1_Crypto_Units.mq5), include line 3, helper call line 22. These were executed for the replacement Prompt 1 review.
* One reduction-boundary row: [ORB_Sizing_Boundary.mq5](../ORB_Sizing_Boundary.mq5), include line 3, helper call line 8. Candidate 0.07 has native loss $2.19 above $2.188407; the helper reduces to 0.06 / $1.87.

The merged [51-case table](../prompt1_review/UNIT_all_51.csv) contains exactly these 32 + 18 + 1 rows: 37 admitted, 14 minimum-lot blocks, all PASS. All scripts compile the helper as their own program; those 51 executions predate the Prompt 3 recompilation. The helper hash is unchanged. We do not present them as 51 calls newly executed inside aa42da3f. [Source/output hashes and row-membership checks](unit_51_provenance.json).

## 4. SOLUSD fixture from 11 September

For supplied range high 99.84, low 99.56, proposed BUY 99.94, SL 99.56 and budget $4.965, the installed source's percentage-sizing path returns **1.30 lots**, native SL loss **$4.94**, ratio **99.4965%**. The historical range is a calculation fixture, not proof of an actual entry or tradability on this close-only account.

The max reference is 100 lots with native loss $380, giving raw 1.306578947… and initial floored candidate 1.30. Native checking admits 1.30 immediately. The old minimum result is $0.03; its 1.65-lot choice has native loss $6.27 and would fail the current check.

This answer is supported by the earlier actual native shared-helper execution: [unit CSV SOL row](../UNIT_table.csv) and [Experts output](../UNIT_actual_experts.log), which print `lots=1.30000000 native=4.94000000`. The unchanged helper is now installed. In this read-only check, fresh native profit queries independently verify the same path and $4.94 loss; [raw values and method disclosure](SOLUSD_installed_source_path.json). No trade/backtest was submitted and the installed .ex5's private function was not called directly.

## 5. Forex sizing error and conclusion

[FOREX_ERROR.md](FOREX_ERROR.md) separates the maximum raw scaling distortion from actual final-volume risk at the 137 saved budgets. All original final allocations are within budget. Maximum raw uplift is 1.0133% on USDJPY, before flooring; its largest absolute distortion is 1.2829%, conservative. Those are measured values at the saved prices/specifications, not a bound on all future trades.

**installed build is safe at final volume** — strict native intended-SL admission applies to all symbols in percentage mode, including the seven-symbol unit fixtures; old precision amplification is no longer the allocation rule. No production change was made here. Future fills and fixed-lot risk remain separate from this conclusion.
