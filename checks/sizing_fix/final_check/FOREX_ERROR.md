# Minimum-volume method: forex error at the 137 saved stops

The question has two different numerical answers. **Actual final-volume overshoot at the 137 saved budgets is zero.** The minimum-volume estimate can still distort the raw, unrounded allocation before intentional lot-step flooring. The largest measured positive raw distortion is **1.0133% of budget on USDJPY**; the largest absolute raw distortion is **1.2829%**, also USDJPY, and conservative (negative).

| Symbol | Trades | SL pips | Max raw uplift | Max absolute raw distortion | Max actual SL risk / budget | Actual positive overshoot |
| --- | --- | --- | --- | --- | --- | --- |
| EURUSD | 47 | 3.8–12.4 | 0.0000% | 0.0000% | 99.8635% | 0.0000% |
| GBPUSD | 49 | 4.9–19.4 | 0.0000% | 0.0000% | 99.8904% | 0.0000% |
| USDJPY | 41 | 5.5–36.9 | 1.0133% | 1.2829% | 99.1959% | 0.0000% |

EURUSD/GBPUSD's raw distortion is zero to the displayed precision (floating noise below 0.000000001 percentage points). The actual broker min volume/step is 0.01 on each symbol. Every emulated old-method final volume exactly matches the original saved volume; every newly queried native final loss matches the previously saved native risk. No realised exit loss or slippage is included in this table.

For each saved entry/SL pair, using its own actual budget B:

* m = native loss at minimum volume v_min.
* c = native loss at the broker's large, valid reference volume / reference volume.
* Old estimate per lot c_min = m / v_min; old raw volume = B / c_min.
* Raw risk distortion (% of B), before flooring = `100 * (c / c_min − 1)`.
* Actual sizing error after the original flooring/clamps = `100 * (native_loss(old_final_lots) / B − 1)`; positive overshoot is max(0, that value).

The raw figure measures amplification of the minimum-lot cash quantization, without treating deliberate step-rounding under-allocation as a precision defect. It uses a large native reference to minimise its own quantization. These are maxima across the **137 supplied prices/stops and saved budgets**, not a mathematical guarantee for different budgets, future quotes/specifications, or arbitrary narrower stops. No universal half-cent rounding assumption is made. Native estimates use the current account environment; the equality with all saved native final losses is explicitly checked. [Native API documentation](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercalcprofit_py).

USDJPY maximum uplift: 7 August 09:00 SELL, entry 158.331, SL 158.395 (6.4 pips), budget $5.11185. Minimum 0.01 loss $0.40 implies $40/lot; a large reference gives $40.4053/lot. Raw risk would be 1.01325% above budget before flooring. The actual original allocation floors to 0.12; native SL loss is $4.85, only 94.8776% of budget, so there is no actual overshoot.

USDJPY largest absolute distortion: 11 August 09:20:02 BUY 159.240, SL 159.185 (5.5 pips), budget $5.08725. Minimum loss $0.35 implies $35/lot versus large-reference $34.551/lot, a raw risk difference of −1.282857% of budget. Actual 0.14-lot native loss is $4.84, 95.1398% of budget.

The claim that the forex minimum-volume error is always below 1% is therefore too broad: the observed raw positive error reaches 1.0133%, and the absolute conservative distortion reaches 1.2829%. Nonetheless, **none of the 137 original final allocations exceeds budget**, and the installed corrected method now explicitly checks native loss at its final volume. [All native per-trade calculations](forex_minimum_method_all_137.csv), [summary and worst-case rows](forex_minimum_method_summary.json).
