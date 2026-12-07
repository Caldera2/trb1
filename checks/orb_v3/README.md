# TRB1 V3 research

[Native validation](VALIDATION.md) | [Current V3.1 implementation and research](../orb_v31/README.md)

Select **ENTRY_V3 (4)** on an M5 chart or in MT5 Strategy Tester. Each qualifying setup can trade on its own. V3 evaluates both directions independently and selects one opportunity per symbol. Modes 0-3 and their input defaults remain available. The bundled EURUSD, GBPUSD and USDJPY presets are research starting points at 0.5% modeled stop risk per trade. V3 order submission on a chart requires a demo account and an explicit change to InpV3AllowDemo. The Strategy Tester can submit simulated orders with that input off.

## Build and launch

- Place ORB_EA.mq5 and the four ORB_V3*.mqh headers together in MQL5/Experts. Place ORB_Common.mqh and ORB_Sizing.mqh in MQL5/Include. Compile with MetaEditor or use the repository compile.ps1 against an MT5 MQL5 directory with the standard library and those two includes.
- Load a symbol's preset, verify the broker clock and symbol suffixes, and update InpV3SMTSymbol to the broker's exact comparison symbol. A blank comparison symbol skips SMT. The presets use GBPUSD for EURUSD, EURUSD for GBPUSD, and an inverse EURUSD comparison for USDJPY. These are research hypotheses about instrument relationships.
- For isolated demo observation, attach the EA with InpV3AllowDemo=false and collect the MQL5/Files journal. For order-execution forward testing, use a separate demo account with the same portfolio settings on each chart and enable Algo Trading and InpV3AllowDemo. Record the account mode, server, symbols, costs, presets and start date before the comparison.

[EURUSD preset](presets/EURUSD.set) | [GBPUSD preset](presets/GBPUSD.set) | [USDJPY preset](presets/USDJPY.set)

## Signal generation and execution

D1, H4 and H1 identify directional structure. H4 and H1 dealing-range midpoints contribute to retracement scoring. The liquidity map uses confirmed pivots, equal-level clusters, previous daily and weekly highs and lows, the ORB boundaries and the most recent complete 20:00-00:00 New York range. M15 forms order blocks and FVGs and detects higher-timeframe raids. M5 times setup confirmations. Optional M1 confirmation applies to market submissions. The engine uses closed candles and timestamps liquidity at confirmation.

The regime classifier prioritizes news, low volatility, the opening hour following the completed range, potential reversal, range, pullback and trend. News and low volatility block entry. Other regimes affect each strategy's score. News filtering uses the existing calendar and manual blackout controls. With InpNewsFilter enabled in Strategy Tester, supply the historical blackout schedule. The bundled historical presets leave the filter off.

Scores range from 0 to 100 and are calculated from direction and location, market structure, liquidity, zone quality, displacement, timing and reward relative to risk. Model weights and small offsets to InpV3Score live in ORB_V3_Signals.mqh. They are research rules. The highest score takes priority, with reward-to-risk and a stable setup identifier resolving ties. Opposing scores within InpV3ConflictPoints block the entry. A failed eligibility check can leave another qualified candidate available in the selected direction.

| Strategy | Entry | Initial invalidation and objective |
|---|---|---|
| ORB | Market after a fresh close beyond the buffered range | Opposite range edge, then external liquidity |
| Momentum | Market after a fresh ORB and directional displacement | Prior candle extreme, then nearest liquidity |
| Breakout retest | Market after a bounded retest and close back through the buffered boundary | Retest candle extreme, then external liquidity |
| Continuation | Market on a closed break from a compact consolidation | Consolidation extreme, then nearest liquidity |
| FVG | Limit at consequent encroachment, the center of a newly formed three-candle gap | Far edge of the FVG, then nearest liquidity |
| Order block | Limit at the center of the opposing candle before displacement | Block extreme, then nearest structural liquidity |
| OTE | Limit at the center of the 62-79% retracement zone | Impulse origin, then expansion or intervening liquidity |
| Sweep/MSS | Market after a liquidity raid, displacement and first FVG rejection, or M15 raid with M5 structure break | Swept wick, then external liquidity |
| Silver Bullet | Sweep/MSS confirmation in a New York Silver Bullet window | Swept wick, then available session liquidity |
| IFVG | Market on first rejection after an opposing FVG flips | Flipped gap edge, then nearest liquidity |
| Breaker | Market on first rejection after a prior block flips | Breaker edge, then closest structure |
| Power of Three | Market on the opening-range distribution break after an opposite raid | Manipulation wick, then session liquidity |
| SMT | Market on local liquidity penetration that the aligned peer fails to confirm | Local extreme, then external liquidity |
| Judas Swing | Market after a London-opening Asian liquidity raid and reclaim | Raid wick, then session liquidity |
| Turtle Soup | Market after a false break of external or equal liquidity | Raid wick, then external liquidity |
| Market Maker Buy/Sell Models | Market after compression, external raid, displacement and first rebalance | External raid wick, then external liquidity |
| Balanced Price Range | Limit at the midpoint of overlapping opposing FVGs | Overlap edge, then nearest liquidity |
| Volume imbalance | Limit at the midpoint of an open-to-prior-close gap with overlapping wicks | Prior candle extreme, then external liquidity |
| Rejection block | Market after a large rejection wick at a mapped raid | Rejection wick, then external liquidity |
| Mitigation block | Market after first rejection of a displaced block with a higher low or lower high | Mitigation edge, then external liquidity |

The first 12 strategies use the original InpMulti inputs. InpV3AdvancedMask controls the last nine entries individually. A value of 511 enables all advanced entries. An intervening liquidity level can cap any target. With no mapped level in the direction, the engine uses a strategy-related R target. The minimum reward-to-risk check includes the configured cost estimate. A large spread, stale quote, failed trigger, late chase, invalid broker stop distance, duplicate setup or expired deadline disqualifies the trade. Limit orders require broker-side specified expiration. Market fills and pending trigger fills remain subject to broker execution and quote movement. [MetaTrader limit-order documentation](https://www.mql5.com/en/docs/standardlibrary/tradeclasses/ctrade/ctradebuylimit)

## Position management and portfolio risk

The EA stores the setup ID, originating strategy, direction, price levels, deadline, partial milestones, trail threshold and policy settings before submission. Broker attribution, terminal global variables and position history are used for reconciliation after a restart. The actual fill and initial stop define R. Each model has its own scale-out thresholds near 1R and 2R and a runner threshold near 3R. Break-even uses the configured broker-point cost estimate. Trailing uses the latest M5 swing confirmed after entry and its ATR buffer. Management also checks structural invalidation, stagnation, opposing M5 and M15 structure, target completion and session expiry. Stop adjustments only tighten existing protection. Volume steps and the broker's minimum size can prevent a partial. V3's setup and session exits can close a protected losing position.

Each chart shares an account-level lock and intent record with V3 charts in the same terminal. The engine considers existing account positions and pending orders, including orders from other EAs and manual trades. It caps the count, modeled loss to stops and aggregate risk shared by either currency. A separate daily equity latch blocks entries and cancels pending V3 orders. Multiple terminal installations have independent locks. A send with an ambiguous broker result blocks new V3 submissions until matching history or an active order reconciles it. If a request cannot be reconciled automatically, inspect the broker's orders and deals before clearing the account's logged Intent global in MT5. Existing broker stops and targets remain active during a terminal outage.

## Demo execution verification

Verify the broker calendar or manual blackout schedule with InpNewsFilter enabled. Capture a qualifying market order and a server-expiring limit on the separate demo account. Verify the broker stop, target, setup ID and order timestamps against the signal journal. Include a two-chart risk-cap case and a terminal restart with a managed position, then verify that the original protection and completed partial stages are recovered. Compare fills, spread, rejection rates and net outcomes with the historical test under the same preset. Keep a prospective date and sample-size target in the run notes.

## Research and performance report

The CSV journal records qualified, filtered, conflicted, occupied and executed opportunities, plus realized positions with broker P&L and estimated initial R. An occupied opportunity provides a counterfactual entry record for further research. A fill or return cannot be inferred from that row alone. Aggregate each test arm separately because test periods and positions can overlap.

- Run tools/run_trb1_v3.py with a compiled V1.05 baseline and the candidate, an isolated portable MT5 terminal with accessible Headway real ticks, and a fresh writable output directory. The runner uses 250 ms execution delay, disables chart trading, checks the legacy order and deal tables, and audits entry protection, trade attribution and observed stop modifications. The runner uses Python 3.10 or later, psutil and the repository report parser.
- The walk-forward option evaluates score floors 60, 65 and 70 on an earlier window, then applies the selected value only to a later test window. Selection requires at least 15 completed positions and ranks by net expectancy. The original 65 is used when no candidate meets the minimum. The separate December 2026 to May 2027 holdout was reserved before V3.
- Generate the strategy dashboard from the tester output with tools/trb1_v3_report.py. It groups by run, strategy, symbol, direction and regime. The CSV includes opportunity and disposition counts, broker net P&L, expectancy, profit factor, realized drawdown, mean net R and cost stress. Supply the stress per original lot in the account's currency.

```powershell
python tools/run_trb1_v3.py --terminal <portable-terminal> --baseline <V105.ex5> --candidate <V3.ex5> --output .validation/v3_study --period later --arms v105 legacy v105multi v3 --walk-forward
python tools/trb1_v3_report.py .validation/v3_study --output .validation/v3_dashboard --stress-per-lot 7
```
