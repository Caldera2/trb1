# Forex correctness review

Review applies to the final installed EA build identified by [final_build_manifest.json](final_build_manifest.json). All 76 input defaults match the preserved pre-change source. The current account is USD-denominated and uses hedging accounting. EURUSD was backtested; USDJPY received a code/specification review and arithmetic regression checks, not a full backtest.

## Points, pips and ticks

| Broker specification | EURUSD | USDJPY |
|---|---:|---:|
| Digits | 5 | 3 |
| Point | 0.00001 | 0.001 |
| Tick size | 0.00001 | 0.001 |
| Conventional pip | 0.00010 | 0.010 |
| Default 10-point entry buffer | 1 pip | 1 pip |
| Default 40-point spread cap | 4 pips | 4 pips |
| Contract size per lot | 100,000 EUR | 100,000 USD |
| Minimum / step / maximum volume | 0.01 / 0.01 / 100 lots | 0.01 / 0.01 / 100 lots |
| Broker stops / freeze levels | 0 / 0 points | 0 / 0 points |

Actual broker values are saved in [symbol_specifications.json](symbol_specifications.json). USDJPY's USD tick value depends on the JPY/USD conversion quote and differs slightly between profit and loss. The EA does not assume EURUSD's $10-per-pip-per-lot relationship for other symbols.

- [Evaluate, ORB_EA.mq5:691](../../ORB_EA.mq5:691): a fixed buffer is `InpBufferPoints * _Point`. ATR buffers are already price distances. The buffer applies to the crossing threshold; it is not added to the opposite-boundary SL.
- [PriceFloor, ORB_EA.mq5:537](../../ORB_EA.mq5:537) and [PriceCeil:539](../../ORB_EA.mq5:539): prices align to `SYMBOL_TRADE_TICK_SIZE`, then normalize for the symbol's digits. Long SLs round downward, short SLs upward; TP rounding is outward.
- [CalculateOrder:583](../../ORB_EA.mq5:583): range/midpoint/ATR stops and both TP modes use price distances. Default SL is the opposite range boundary. Default TP is twice the actual entry-to-SL distance, not twice the high-minus-low range width.
- [RiskMultipleReached:867](../../ORB_EA.mq5:867) and [ManagePositions:875](../../ORB_EA.mq5:875): long progress uses Bid and short progress uses Ask. Initial risk is preserved. The arithmetic tolerance is only `tick_size * 1e-7`; an entire tick below the R threshold remains below it. This corrects an observed exact-1R floating-point boundary without changing the 1R input.
- [ImproveStop:847](../../ORB_EA.mq5:847): candidates align to tick size; a change smaller than approximately one tick is not submitted, and SL can only tighten. Original TP is retained.
- [ManagePositions:875](../../ORB_EA.mq5:875): ATR/range trailing distances are price amounts; trailing begins only after break-even is installed. Trailing and partial exits remain off in the requested backtest, so their live execution was not tested.

The spread check divides `(Ask-Bid)` by `_Point`, and the recheck uses the same units. [EntryFilters:487](../../ORB_EA.mq5:487), [CalculateOrder:586](../../ORB_EA.mq5:586). The new log names the units explicitly, for example `PASS spread points actual=7.00 max=40.00`: 7 broker points is **0.7 pip**, not 7 pips, on EURUSD.

## Percentage-risk sizing and margin

[CalculateOrder:612](../../ORB_EA.mq5:612) asks `OrderCalcProfit` for the account-currency loss at the broker's minimum volume between the executable entry quote and initial SL. This lets MT5 apply symbol contract rules, tick size/value and currency conversion. The EA does not hardcode a forex or gold cash-per-point formula.

The raw size is `equity * risk_percent / 100 / (minimum_lot_SL_loss / minimum_lot)`. It caps at the broker maximum and [VolumeFloor:541](../../ORB_EA.mq5:541) rounds downward to volume step. A result below the broker minimum is **rejected**, never raised to minimum. A nonzero directional volume limit can further reduce size. Because [SymbolBusy:573](../../ORB_EA.mq5:573) rejects existing positions or pending orders on this symbol, this EA does not add exposure on top of them.

[CalculateOrder:627](../../ORB_EA.mq5:627) uses `OrderCalcMargin` and compares the result with current free margin. No unavailable or insufficient-margin case occurred in the production EURUSD run; refusal logic was reviewed, not stress-tested against a broker rejection.

### Worked example: a 15-pip range, $993 equity

The budget is **993 × 0.5% = $4.965**. For a 15-pip opening range from **1.10000 to 1.10150**, suppose the executable buy entry is **1.10160**, one pip above its high. This example uses the default 10-point buffer as the extra distance; a real closed-candle signal and spread can place entry farther away.

- SL: **1.10000**; entry-to-SL distance: **16 pips**.
- Broker `OrderCalcProfit` loss at 0.01 lot: **$1.60**.
- Raw lots: **4.965 / 160 = 0.03103125**.
- Downward-rounded volume: **0.03 lot**.
- Initial SL risk: **$4.80**, within $4.965.
- Default 2R TP from that illustrative entry: **1.10480**.
- `OrderCalcMargin` for 0.03 lot returned **$3.30** on this account's specification.

If the stop distance itself were only 15 pips, 0.03 lot would risk $4.50. It is the actual executable entry-to-SL distance, rather than range width alone, that determines size. [Broker API example results](sizing_example.json).

The sample-trade table uses each trade's actual entry equity, so its intended budget changes as balance changes. Initial SL risk excludes fees, swaps, gaps and fill differences; realized SL loss can differ from that initial calculation.

## Stops and freeze validation

[MinStopDistance:547](../../ORB_EA.mq5:547) takes the larger stops/freeze level in **points**, converts it to price, and adds one tick as a conservative margin. [StopsValid:554](../../ORB_EA.mq5:554) compares long protection against Bid and short protection against Ask. Zero TP is permitted only by the session-target mode; the tested default R-target mode requires and received a nonzero TP.

The current broker reports zero stops and freeze levels on both reviewed forex symbols; the extra one-tick allowance still applies. Nonzero freeze-level rejection was not exercised against the broker. Applying the maximum freeze/stops distance to opening protection is conservative; it can skip an otherwise broker-valid order. It was preserved as an existing validation choice.

## Gold assumptions and findings

No gold-specific symbol, contract size, dollar distance, pip conversion or digit count is hardcoded in the trading calculations. `_Symbol` preserves the actual broker symbol/suffix. The default entry buffer, spread cap and deviation are broker-point amounts, so their economic meaning changes between symbols; this is explicit unit behavior, not evidence that the defaults are optimal for forex.

One numerical issue was found and corrected: an exact EURUSD 1R boundary could compare just below 1R in binary arithmetic. Logging gaps were also corrected as requested. [Changelog](CHANGELOG.md). There were no changes to strategy rules or input defaults.

**PASS:** observed 5-digit EURUSD sizing, prices, initial protection and break-even calculations. **PASS (review/arithmetic only):** 3-digit USDJPY unit handling and exact-R/one-tick-below regression examples. **NOT VERIFIED:** full USDJPY execution, alternative contract specifications, netting-account execution, broker requotes and nonzero freeze-level behavior.
