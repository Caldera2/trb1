# Break-even and entry research plan

Registered 30 November 2026 before examining any strategy results from the proposed July–December 2025 research window.

## Data separation

The intended development window is 1 July–31 December 2025 (tester end exclusive 1 January 2026). Saved tester configurations inspected to date start in 2026 except the ongoing Jan–June 2025 VWAP test. Absence of a saved configuration is not proof no one has ever inspected these prices; treat this as a project-record inventory, not a universal claim of blindness. EURUSD, GBPUSD and USDJPY run separately on Headway real ticks, with identical coverage within each pair and variant.

The later 2026 dates have already been inspected in earlier studies and cannot be called an untouched holdout. The independent final evaluation is therefore reserved for **1 December 2026 through 31 May 2027**, end exclusive 1 June 2027, when that future period actually exists and after the candidate and its thresholds are locked. Do not infer a pass from the development window. Data availability, platform behavior, costs and future broker specifications remain to be verified.

## Fixed variants

Use the frozen `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` EA and its exact per-pair frozen presets, 0.5% equity risk, 1 session entry, 2% daily guard, M5, $993 independent account per pair, 1:1000 leverage, real ticks and a fixed 250 ms tester execution delay. Enable no news filter; keep EMA on, 10-point buffer, 2R target and hard exit as in the saved baseline. No optimized parameters. Broker spreads and modeled swaps apply; tester commission is the recorded broker setting. Stress each completed trade by an additional hypothetical $7 per standard lot round trip; report native and stressed values separately. This fixed cost is a sensitivity test, not proof of actual commission or slippage.

Run only these arms, with every other input identical:

1. Break-even off: `InpBreakEven=false`, `InpBreakEvenR=1.0` (trailing stays off).
2. Baseline: `InpBreakEven=true`, `InpBreakEvenR=1.0`.
3. Earlier break-even: `InpBreakEven=true`, `InpBreakEvenR=0.5`.
4. Later break-even: `InpBreakEven=true`, `InpBreakEvenR=1.5`.
5. One preselected entry idea: baseline break-even and `InpRangeFilter=true`; fixed existing bounds `InpRangeMinATR=0.05`, `InpRangeMaxATR=0.80`, calculated against the last closed daily ATR. This is the only entry candidate tested here.

Do not optimize these levels or filter thresholds after examining the results. If required M1/ticks or indicator warm-up are missing, classify the affected run inconclusive; do not silently change the time frame, date or tick model. All variants must have equal per-symbol bar/tick counts and matching native inputs except the declared input(s).

## Report and decision

For every arm and symbol, report positive-net wins, negative-net losses and exactly-zero trades; win rate with all closed trades in the denominator; average positive win and negative loss; expectancy per closed trade; net after broker costs and after the additional stress; and native relative equity drawdown. Match successful SL-modification events to position IDs and final deals to report how many positions that received a break-even stop later closed with positive net P/L; report unknown when event attribution is incomplete. Separately count positions stopped at the moved stop and whether eventual profit is positive, zero or negative. Do not infer what a stopped trade would have earned if it had remained open.

The screen requires at least 150 baseline closed trades pooled across the three independent accounts, candidate retention of at least 75% of baseline entries for the entry filter, and a positive pooled stressed net at least $25 above baseline. No pair may have a relative equity drawdown more than 1 percentage point above baseline, and no entry/protection or order-management errors may increase. Candidate selection uses stressed expectancy and drawdown as well as win rate, never win rate alone. These are research screening thresholds, not statistical guarantees. Report every arm; no live or demo deployment follows from this screen. A prospective pass requires the untouched final window and separately authorized demo-forward verification.

## Other entry hypotheses, not tested or selected here

- Spread / initial-stop ratio: reject only if spread exceeds a fixed 15% of the intended initial stop distance, determined using the current pre-send bid/ask and the already-built range stop. Existing absolute spread cap remains. It can remove costly tight-stop trades and also exclude valid breakouts. Avoid future data by using only the spread and initial stop available before sending.
- Strong directional candle: require the closed M5 breakout candle's body to be at least half its full high-low range and close in the outer quarter in the breakout direction. This can remove weak breakouts and miss reversals that then trend. Use the completed signal candle only; do not use the next candle's price to decide.

Both hypotheses require their own preregistration and genuinely untouched holdout before evaluation; they are not part of this experiment's five-arm result.
