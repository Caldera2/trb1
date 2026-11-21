# Sizing precision defect — native testing stopped, EA unchanged

The EA's minimum-volume cash-loss estimate cannot safely be scaled as if it were exact and linear. A read-only check of native MT5 calculations demonstrates proposed volumes whose full-volume SL loss exceeds the 0.5% budget. This is a latent sizing defect; **no actual over-budget crypto order was placed in these backtests**. Actual ETHUSD/SOLUSD candidates were blocked by the unchanged spread filter.

The run-only instruction says: “If a run reveals a bug, report it with evidence and stop; do not fix it in this task.” Native testing initially stopped after this finding. The subsequent close-only addendum explicitly permitted one optional ETHUSD diagnostic with only the spread filter disabled; that separate research run rejected all 120 requests with retcode 10044 and opened no positions. See [crypto review](CRYPTO_REVIEW.md). No production source, default or binary was modified, and the sizing defect remains unresolved.

## Concrete native calculation

The recorded SOLUSD opening range on **11 September 2026**, broker SERVER 08:00–08:30, was high **99.84**, low **99.56**. Use a hypothetical buy price of **99.94** (range high plus the unchanged 10-point buffer), with SL **99.56**. This is a calculation illustration using a real range, not an observed executable Ask or confirmed historical entry.

| Quantity | Native calculation / EA formula |
| --- | --- |
| Illustration equity / risk percentage | $993 / 0.5% |
| Budget | $4.965 |
| Contract / minimum lot / step | 10 / 0.01 / 0.01 |
| Native SL-loss estimate at 0.01 lot | $0.03 |
| Raw size from the EA formula | $4.965 / ($0.03 / 0.01) = 1.655 lots |
| Downward-rounded size | 1.65 lots |
| Native SL loss recalculated at 1.65 lots | **$6.27** |
| Independent contract arithmetic | (99.94 − 99.56) × 10 × 1.65 = **$6.27** |
| Excess above budget | **$1.305**, 26.3% of the intended budget |
| Initial SL risk as % of illustration equity | **0.6314%**, rather than 0.5% |
| Current-environment margin estimate | $82.45, below $993 |

An ETHUSD example on **23 July 2026** gives the same finding: range 1925.30 / 1917.98, hypothetical buy 1925.40, SL 1917.98; minimum-lot native loss $0.07; formula-selected 0.70 lots; full-volume native SL loss **$5.19** against **$4.965**. Current margin estimate was $3.37.

The systematic read-only audit covered all complete weekday ranges from the two completed crypto runs, both directions at the default point buffer, fixed illustration equity $993. It checked **246 hypothetical arithmetic cases**: ETHUSD 128 and SOLUSD 118. Full-volume cash loss exceeded the budget beyond half-cent rounding while current margin fit in **106 cases**: ETHUSD 58 and SOLUSD 48. These counts are not actual setups, orders, trades, or native filter rejections. Other entry conditions were not bypassed in a test.

## Cause and evidence

In `ORB_EA.mq5`, `CalculateOrder` calls `OrderCalcProfit` at minimum volume around line 612, then derives `lots = budget / (minimum_loss / minimum)`. After flooring the volume, it checks limits and margin but does **not** recalculate SL loss at the final volume. Native cash precision makes the minimum-volume estimate an imperfect scaling basis. This finding relies on the observed API outputs; it does not assume undocumented internal rounding mechanics.

- [All native API observations](crypto_sizing_arithmetic_audit.json), captured **2026-10-21 22:26:39 UTC**.
- [Complete read-only reproduction script](audit_crypto_size_arithmetic.py). It calls profit/margin calculations and sends no orders; it does not attach an EA or alter inputs.
- Real ranges: [ETHUSD EA Journal](ETHUSD/EA_Journal.txt), [SOLUSD EA Journal](SOLUSD/EA_Journal.txt).
- Actual native reports: [ETHUSD](ETHUSD/ETHUSD.htm), [SOLUSD](SOLUSD/SOLUSD.htm).
- [MetaQuotes OrderCalcProfit documentation](https://www.mql5.com/en/docs/trading/ordercalcprofit) describes the account-currency estimate. The measured outputs above are the direct evidence for the inconsistency.

Both crypto native runs opened **zero** positions. ETHUSD logged 204 spread and 32 weekday rejections; SOLUSD logged 167 spread and 30 weekday rejections. Minimum checked spreads were 465 and 131 points respectively, versus the default cap of 40. Thus sizing was not reached for those accepted-weekday candidates. Current broker permissions are also CLOSEONLY, separately preventing new forward positions. No filter was disabled to force an order.

## State at stop

EURUSD, GBPUSD and USDJPY completed with 47, 49 and 41 trades. All 137 observed opening-risk, SL/TP, 2R, crossing, cutoff, single-session-entry and applicable BE checks passed; no execution errors were observed. Hard exits were observed twice on EURUSD and twice on USDJPY; GBPUSD had no surviving position at 17:00. These historical checks do not negate the separate sizing defect.

ETHUSD and SOLUSD completed with zero trades and 100% real-tick quality reported by MT5; order mechanics remain unexercised. Their incomplete M1 range windows were safely rejected. BTCUSD never initialized after three native history-preparation failures; no completed HTML or trading result exists for it. All attempts remain archived. The tester was already idle when the defect was confirmed; no running trade test needed cancellation.

The 24 prior forex diagnostic-script checks remain valid. Additional crypto native range scripts were not run after the stop; extracted M1/M5 reference bars are labeled accordingly. The combined report is a read-only reconstruction of saved baseline trades with BTC exposure unknown. The later, separately authorized spread-off diagnostic is excluded from that reconstruction.

No fix was made. A separate source change would need to verify SL loss at the final proposed volume and adjust downward until it fits, then validate the money/volume edge cases before resuming deployment checks. Portfolio guards are also absent in this frozen build. No live or demo EA was activated.
