# MT5 broker checks — 21 October 2026

The range diagnostic matched the chart on all four dates. The real-tick backtest completed with **zero trades**. The main obstacle was position sizing: the 0.5% risk budget was too small for the broker's minimum lot at the evaluated entry prices and stop distances. The EMA and spread filters also rejected crossings. Profitability and management of filled trades remain unverified.

Follow-up: [one-week visual Journal and filter isolation](week_diagnosis/DIAGNOSIS.md), with the complete EA text output, individual filter-off tests and numerical reconstruction of the October 14 sizing rejections. EA code and source defaults remained unchanged.

Subsequent mechanics check: [fixed 0.01-lot run](fixed_lot_mechanics/RESULTS.md). Changing only `InpSizing` produced 47 protected entries; the requested SL/TP, break-even, cutoff, session-count and hard-exit checks passed in the tester. The zero-trade baseline statistics below remain the result of the original percentage-risk configuration.

## Test settings and data coverage

Installed `ORB_EA`, XAUUSD M5, **Every tick based on real ticks**, no optimization, zero-latency tester execution, USD, leverage 1:1000. All **76 inputs matched the source defaults**; the comparison found no discrepancies. The opening window was **08:00–08:30 broker server time**, not a London 08:00 session. During this test period it corresponds to 06:00–06:30 London time.

The demo balance was **994.04 USD**. MT5 used **994.00 USD** as the effective tester deposit. The risk and sizing inputs were unchanged.

| Run | Included server dates | Trading days / completed ranges | Ticks | History quality | Trades |
|---|---|---:|---:|---|---:|
| Original three-month period | 21 July–20 October 2026 | 66 / 66 | 37,930,364 | 98% real ticks | 0 |
| Verified real-tick period | 22 July–20 October 2026 | 65 / 65 | 37,629,891 | **100% real ticks** | **0** |

Both runs end at 21 October 00:00, exclusive. The tester journal says real tick history begins on **22 July**, so the original run included a first day without real ticks. Excluding 21 July resolved the coverage gap. The 65-day count agrees with the independently collected broker D1 dates and all 65 range-completion records. The verified run generated 17,845 M5 bars.

Native reports: [verified real-tick report](real_ticks_verified.htm), [original three-month report](full_three_months.htm). The verified test was repeated after MT5 restarted so its results could be exported; tick count, range count, skip counts and final balance matched the preceding run.

## Requested statistics

| Metric | Verified real-tick run |
|---|---:|
| Total trades | **0** |
| Net profit | 0.00 USD |
| Final balance | 994.00 USD |
| Maximum equity drawdown | 0.00 USD (0.00%) |
| Maximum balance drawdown | 0.00 USD (0.00%) |
| Profit factor | Undefined; MT5 displays 0.00 |
| Win rate | Undefined; no completed trades |
| Average win / average loss | Undefined / undefined |

Flat equity with no exposure does not establish the strategy's drawdown or profitability when trading.

## Journal and skipped entries

| Logged block reason | Verified 65-day run | Original 66-day run |
|---|---:|---:|
| Risk-sized volume below broker minimum | **108** | 109 |
| Closed higher-timeframe EMA filter | **72** | 72 |
| Spread limit | **5** | 5 |

These are counts of logged rejection events, not distinct trading days. There were **no accepted entries**, no SL modifications and no position time exits. No execution errors or broker retcodes were found in either run's captured journal.

The verified journal contains these rejection messages:

```text
BLOCK risk-sized volume below broker minimum; never round risk upward
BLOCK closed higher-timeframe EMA
BLOCK spread points
```

The broker minimum and volume step are both **0.01 lot**. XAUUSD contract size is 100 ounces per lot, so 0.01 lot represents one ounce. A 0.5% risk budget on 994 USD is approximately **4.97 USD**. On **63 of the verified 65 days**, the opening range width alone exceeded the loss this budget could support at minimum volume, before allowing for a breakout beyond the range and spread. On the other two dates, 28 and 31 July, the actual evaluated entries also failed sizing or EMA checks. The EA correctly refused to round the risk upward.

See [every logged skipped entry](skipped_setups.csv), [journal excerpts](journal_findings.log), [verified run journal](real_ticks_verified_export_agent.log), [original run journal](full_three_months_agent.log), [machine-readable analysis](verified_test_analysis.json), and [opening range widths](period_opening_ranges.csv).

## Range diagnostic and daylight saving

The installed script was run from Navigator on the actual XAUUSD M5 chart. Its printed extrema matched independent M1/M5 history and the chart crosshair readings for all six M5 candles per opening window.

| Server date | Opening range high | Opening range low | Result |
|---|---:|---:|---|
| 6 March 2026 | 5121.90 | 5108.79 | Match |
| 9 March 2026 | 5133.02 | 5117.56 | Match |
| 22 July 2026 | 4130.23 | 4123.46 | Match |
| 20 October 2026 | 4144.25 | 4132.16 | Match |

Additional New York 09:30 runs straddled the US daylight-saving change: 6 March mapped to broker 16:30, and 9 March to broker 15:30. Both ranges matched the independent M5 readings. See [range verification and screenshots](range_verification.md) and [actual Experts output](range_diagnostic_experts.log).

MT5's chart history cap was increased from 100,000 to 500,000 bars and the terminal restarted to obtain complete March M1 windows. This setting remains at 500,000.

## Visual check and remaining limits

The 19–20 October visual run processed **1,092,510 ticks** with two completed ranges. The displayed lines matched the diagnostic, including 4144.25 / 4132.16 on 20 October. The first evaluated short crossing that day was at **08:35**, after the 08:30–08:35 signal candle closed. The panel moved through waiting, armed and done at the cutoff. There were seven minimum-lot blocks and two EMA blocks, with no trades.

Because no orders opened, the visual run could not verify **SL/TP placement on fills, one break-even move per trade, or closing an open position at the hard time exit**. Those checks remain outstanding. See [visual observations](visual_smoke_summary.md) and [range-lines screenshot](screenshots/visual_smoke_second_range.png).

The final account check confirmed the demo still had balance/equity **994.04 USD**, with **zero open positions and zero pending orders**. Testing did not submit live orders. [Account and symbol observations](account_and_symbol_check.json).
