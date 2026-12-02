# ORB strategy review and break-even research

**Prepared:** 30 November 2026, Africa/Lagos.  
**Scope:** MQL5 source and README review, available tester reports/journals, one preregistered real-tick comparison, a separate modified-build smoke test, and read-only review of the connected demo. No account settings, positions, orders, installed EA, or live presets were changed.

## Findings at a glance

- The strategy's entry mechanics are clear and use closed-bar confirmation. In the new 287-trade development sample, the frozen 1R baseline made **66/287 positive trades (23.0%)**, lost **$128.87** before extra cost stress, and **$221.34** after the additional hypothetical $7/lot round-trip stress; worst single-pair relative equity drawdown was **8.33%**.
- Results vary sharply by window: an earlier 137-trade window was +$84.23 before stress, while the later 64-trade window lost about $66. The new six-month development sample lost $128.87. This is not evidence of a stable edge or public-release readiness.
- The BE logic is enabled in the source and frozen preset at 1R. The core trigger, direction, original-risk recovery, stop-only-tightening, and broker distance checks behaved as intended in source review and tests. No code defect was confirmed. I added an optional cost buffer input in the project worktree only; it defaults to zero and is not installed.
- No break-even or entry variant passed the preregistered acceptance rule. Do not apply one to the demo/live charts from these results.
- The live demo history has **15 closed ORB positions**, **7 positive**, **8 negative**, **46.7%** strict win rate, and **+$131.74** realized net over 26 Oct–23 Nov. It is a small, mixed-configuration sample with very large 0.6–0.87-lot trades, so it is not a valid comparison to the frozen 0.5%-risk backtest. Excluding the interrupted 26 Oct trade gives 6/14 wins (42.9%) and +$123.54.
- The connected account was read-only observed as Headway-Demo 5636781, USD, flat, with no pending orders, balance/equity $1,125.78. The logger's last row is 23 Nov and its record contains 117 gaps over two minutes. The actual in-memory EA inputs and Algo Trading state remain unverified.

## 1. Current ORB rules and why entries are skipped

The source builds a 30-minute opening range from complete M1 bars, by default 08:00–08:30 broker server time. With touch mode off, it acts only after a completed M5 candle closes across the buffered range boundary; an intrabar wick alone does not qualify. It enters at Ask for a buy and Bid for a sell. Default initial SL is the opposite range edge, tick-rounded outward; the 10-point input buffers the breakout threshold, not the SL. The default 2R TP is calculated from the pre-send quote-to-SL distance and rounded outward. The source defaults BE on at 1R, moves to the actual fill, and exits at session end (17:00) unless a custom exit is set. The project source currently also has `InpHoldLosingToSL=true`, which can defer an EA time/guard close while a protected position is losing.

Default filters/controls in the worktree include: closed H1 EMA-200 direction, weekday filter, maximum spread 40 points, no news/VWAP/volatility/range-size filter, 0.5% equity risk, 3 consecutive-loss halt, unlimited entry count (`InpMaxTrades=0`), and disabled daily equity-loss guard (`InpMaxDailyLoss=0`). These are source defaults, not proof of the inputs loaded on a running chart. The frozen comparison presets instead used 0.5% risk, a 2% daily equity guard, and one entry per session.

In the 1 July–31 December 2025 baseline logs (verbosity 2):

| Pair | Valid ranges logged | Trades accepted | Closed HTF EMA blocks | Spread blocks | Minimum-lot blocks | Order/stop errors |
|---|---:|---:|---:|---:|---:|---:|
| EURUSD | 131 | 99 | 145 | 0 | 0 | 0 |
| GBPUSD | 128 | 98 | 135 | 0 | 0 | 0 |
| USDJPY | 131 | 90 | 173 | 0 | 0 | 0 |

The 453 EMA blocks are logged signal/filter decisions, not 453 independent days or proven lost winners. A session with no accepted trade may simply have no qualifying closed-candle cross by cutoff; the code does not log every quiet no-cross bar. The 40-point spread cap rejected no setups in this sample. Signal-check spread medians were 8, 10, and 9 points for EURUSD, GBPUSD, and USDJPY; maxima were 28, 37, and 22. Sizing and order placement did not block entries in these three runs.

Exploratory direction breakdown (same period, not a validated effect): EURUSD buys 13/52 positive vs sells 10/47; GBPUSD buys 9/43 vs sells 12/55; USDJPY buys 17/57 vs sells 5/33. This is mixed by pair and limited by sample. A median split of initial stop distance did not produce a consistent across-pair pattern. Spread-vs-outcome differences were small/inconsistent and 21 of 287 entries lacked an exact-time join to the SIZING line (266 joined). Candle-body/close-location, regime, and blocked-signal counterfactuals are not recorded with enough detail to claim a causal relationship.

## 2. Break-even source review and code change

- **Enabled:** `InpBreakEven=true`, `InpBreakEvenR=1.0` in the worktree defaults; the frozen preset used by the comparison also enables 1R.
- **Trigger:** favorable movement reaches `initial risk × InpBreakEvenR`; a tiny floating-point tolerance handles exact-R comparisons. It is evaluated against Bid for a buy (the side used to close a long) and Ask for a sell.
- **Initial risk:** buy `actual entry − original SL`; sell `original SL − actual entry`. On restart the position uses its stable identifier and persisted R; recovery uses the original entry order's SL from history, not the currently moved SL.
- **One-way behavior:** a persisted reached flag prevents duplicate trigger transitions. The stop request only tightens; it cannot move backward. Trailing, if enabled, may tighten again after BE is installed.
- **Rejected modification:** the trigger flag is flushed before the request. The original broker SL remains if validation/request fails. Stop/freeze-distance checks gate a request; transient retcodes retry up to `InpRetries` additional attempts and later ticks can retry. A new terminal instance can recover the original R from history and state from terminal globals. The test harness simulates a rejection/restart; this is not a real broker fault test.
- **Costs:** entry-price BE protects gross price entry only. It does not dynamically cover commission, swap, fees, stop slippage, or gaps. Added configurable `InpBreakEvenCostPoints` to the project source; 0 preserves entry-price BE. Positive values offset in broker points and round away from entry. It is an estimate, not a net-profit guarantee, and must not count spread twice.
- **Protection:** the candidate still passes the existing broker stop/freeze-distance validation before `PositionModify`; original SL is left in place on rejection.

**Evidence:** the modified worktree source compiled with 0 errors/0 warnings (source SHA-256 `7a24afb6c52d80717ac6db0886ddac3681ca1681edfc862ff6fa84f22f82f519`; research-only binary SHA-256 `cf9f786e316936d08f28fa2b9fec517f3136be5ba735b0daab7a7daab399c2e0`). The synthetic test harness passed 50/50 checks across 0- and 10-point buffers, both directions, threshold boundaries, stop tightening, rejected modifications, and simulated restart; it made zero native order requests. A separate isolated tester run of the modified build on EURUSD M5, 1–31 July 2025, 100% real ticks, with a 10-point cost buffer, opened 16 eligible entries and logged six BE modifications; all six moved to exactly entry ±0.00010 as configured, with zero logged order/modify errors. That short smoke test is mechanics evidence, not a profitability result. The live terminal PID remained unchanged. The installed account binary remains the frozen `4df0ad17…f93f6d27`; it was not replaced.

Detailed pooled variant metrics and stop attribution: [BREAK_EVEN_RESULTS.md](BREAK_EVEN_RESULTS.md). Pair-level results for every arm: [PAIR_LEVEL_RESULTS.md](../be_review_2026-11-30/PAIR_LEVEL_RESULTS.md). Harness evidence: `../be_review_2026-11-30/harness_results.json`; modified-build smoke: `../be_review_2026-11-30/build/smoke_cost10/result.json`.

## 3. Entry research and ranked next candidates

The preregistered entry candidate in this screen was the existing range-size filter: require opening-range width between 0.05 and 0.80 of the last closed D1 ATR. It retained 94.8% of entries and improved stressed net by $34.34 vs 1R baseline, but still lost $187 after stress; it did **not** meet the positive-stressed-net gate. Keep it out of the demo.

Two other prior candidates are already rejected: a 20-point breakout buffer failed its criteria in earlier/recent comparisons; blocking GBPUSD shorts failed the January–June test despite improving total net, because its win-rate gain was too small and the first half regressed. Session VWAP is inconclusive because tick/M1 history downloads repeatedly failed. Do not recycle those holdout dates as fresh evidence.

For a future development screen, rank these exact untested rules:

1. **Spread/initial-stop ratio:** reject only when pre-send `(Ask−Bid) / abs(entry−initial SL) > 0.15`, retaining the existing absolute cap. This targets cost-heavy tight-stop entries; it can also reject valid breakouts. Use only the pre-send quote and already-calculated stop.
2. **Breakout candle strength:** require the completed M5 signal candle body to be at least 50% of its high-low range and its close in the outermost 25% in the breakout direction. This can filter weak closes but miss real breakouts that reverse from a wick.
3. **H1 EMA slope alignment:** in addition to the existing price-vs-EMA rule, require the last completed H1 EMA-200 to be higher than its value three completed H1 bars earlier for longs, and lower for shorts. This avoids flat/opposing trend phases but can lag reversals and reduce entries.

These are hypotheses, not selected improvements. Before any candidate run, use the frozen comparison inputs and fix a pass gate: at least 150 control trades, at least 75% trade retention, candidate net positive after the $7/lot stress and at least $25 above control, no pair drawdown more than 1 percentage point above control, and no rise in order/protection errors. No valid untouched final window is available yet; 1 Dec 2026–31 May 2027 is reserved for the prospective final evaluation after that data exists and after only one candidate is locked. Do not select on win rate alone. Report trades, positive/negative/flat, average win/loss, expectancy, net after actual and stressed costs, and pair DD for every arm.

## 4. Performance evidence and limitations

| Test window | Symbols | Trades | Strict positive rate | Net P/L | After $7/lot stress | Readout |
|---|---|---:|---:|---:|---:|---|
| 22 Jul–20 Oct 2026 baseline | 3 FX pairs | 137 | 45/137 = 32.85% | +$84.23 | +$19.13 | Positive before stress; edge almost disappears under stress |
| 21 Oct–25 Nov 2026 baseline in buffer comparison | 3 FX pairs | 64 | 13/64 = 20.31% | −$66.48 | −$88.60 | Negative on recent period |
| 1 Jul–31 Dec 2025 BE development baseline | 3 FX pairs | 287 | 66/287 = 23.00% | −$128.87 | −$221.34 | No positive robust result; max single-pair DD 8.33% |

The separate 27 Nov OOS report lists −$65.64 for the second window, while the later buffer-comparison control lists −$66.48 for the same dates and 64 trades. Raw deal-level rows are not present in the older OOS folder to reconcile the $0.84. Both are negative; do not use their exact difference to score a candidate.

### Initial stop / target screen

After the BE review, 18 additional tester runs compared a midpoint-range stop with 2R TP and the opposite-range stop with 2.5R TP, each at BE triggers of 0.5R, 1R, and 1.5R. Every arm still had 287 pooled trades over the three FX symbols, but no alternative beat its same-BE control after the $7/lot stress; every pooled stressed result remained negative. The midpoint stop's worst single-pair drawdown reached 14.13%. No minimum-lot risk rejections or broker stop-distance skips were logged for these FX runs, so the SL changes did not alter rejection counts in this sample. The earlier 1.5R TP had already raised win rate while lowering net and failed in both prior windows. No SL/TP/BE change is justified and nothing was installed. Full methods and pair results: [SL/TP study](../sl_tp_study_2026-11-30/RESULTS.md), [pair results](../sl_tp_study_2026-11-30/PAIR_RESULTS.md).

Earlier logs show XAUUSD had 0 eligible trades at 0.5% risk when the 0.01 minimum lot's native stop loss exceeded budget (example $16.67 against roughly $4.96). This is correct risk rejection; no risk increase is recommended to force gold entries.

## 5. Connected demo and forward-test readiness

Read-only MT5 data at the 30 Nov observation: account 5636781, Headway-Demo, USD; balance/equity $1,125.78; no open positions or pending orders. ORB-tagged history for 26 Oct–23 Nov has 15 closed positions, 7 wins, 8 losses, zero flats, +$131.74 net, PF 2.49, average win $31.44, average loss −$11.05. All recorded commission/swap/fee values were zero. Excluding the interrupted 26 Oct trade leaves 14 positions, 6 wins (42.9%), +$123.54. This outcome is dominated by large changed-risk positions (including 0.81, 0.84, and 0.87 lots; a 0.84-lot USDJPY position lost $47.61), not the frozen 0.5%-risk baseline; the 46.7% is descriptive only.

The minute equity logger has 6,922 valid rows from 24 Oct to 23 Nov, 117 gaps longer than two minutes, and a maximum gap of about 64 hours. Its largest sampled drawdown is 10.96% on 11 Nov (sampled equity $897.67 from a logged peak around $1,008.21). This is sampled, can understate intraday drawdown across gaps, and is not current: the last saved row is 23 Nov.

The README claims the current demo is at 5% risk, unlimited entries, daily equity limit disabled, and losing positions held to SL. The worktree source defaults differ (0.5% risk; unlimited entries and daily limit disabled; BE 1R; `HoldLosingToSL=true`). A saved frozen profile records 0.5%, one trade/session and 2% daily loss. In the visible MT5 window, account 5636781 is open, EURUSD H1 is selected, and many M5/H1 charts (including XAUUSD) exist. The chart list cannot reveal each EA's in-memory `.set` inputs; I did not open/apply chart properties. Therefore the actual live risk, daily limit, entry cap, BE setting, attached EA identities, and Algo Trading state remain unverified. This is a configuration-control blocker for a controlled demo forward test.

The exploratory feature breakdown is [ENTRY_DIAGNOSTICS.md](ENTRY_DIAGNOSTICS.md). The prepared checklist/report template is [DEMO_FORWARD_PLAN.md](../be_review_2026-11-30/DEMO_FORWARD_PLAN.md). It asks for 20 eligible weekdays, extending to at most 40 to collect 50 closed positions. That is an operational screen, not proof of profitability. Any sizing rejection below minimum lot is a valid skip, not a reason to increase risk.

## Next steps

1. Before interpreting any further demo result, read-only verify each chart's loaded EA, magic, signal timeframe, risk, BE, daily guard, consecutive-loss and entry-cap inputs. Do not change them as part of this review.
2. Keep the cost-buffer research build out of MT5. It defaults to no offset and has not been evaluated for profitability.
3. Do not deploy any entry filter or BE threshold: none passed. Lock one candidate and its criteria before the future holdout; wait for complete tick history.
4. Continue to separate controlled frozen-strategy tests from historical demo entries made under altered/risky settings.

## Evidence files

- [Break-even results](BREAK_EVEN_RESULTS.md)
- [Pair-level A/B metrics](../be_review_2026-11-30/PAIR_LEVEL_RESULTS.md)
- [Preregistered plan](../be_review_2026-11-30/RESEARCH_PLAN.md)
- [Raw 15-run results](../be_review_2026-11-30/screen_results.json)
- [Synthetic BE harness](../be_review_2026-11-30/harness_results.json)
- [Modified-build smoke result](../be_review_2026-11-30/build/smoke_cost10/result.json)
- [Demo forward checklist and log template](../be_review_2026-11-30/DEMO_FORWARD_PLAN.md)
- [OOS tester report](../oos_original_2026-10-21_to_2026-11-27/RESULTS.md)
- [Breakout buffer comparison](../breakout_confirmation_2026-11-29/RESULTS.md)
- [GBPUSD short-filter holdout](../direction_filter_2026-11-29/FINAL_RESULTS.md)
- [VWAP study](../vwap_confirmation_2026-11-29/FINAL_RESULTS.md)
- [Initial SL/TP and BE screen](../sl_tp_study_2026-11-30/RESULTS.md)



