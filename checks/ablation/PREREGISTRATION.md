# Prompt 2 — tester-only staged ablation

Registered 2026-11-12 UTC before the new tester launches.

## Scope and controls

- Research terminal only: `checks/risk_study/research_terminal/` (portable and separate from the connected demo terminal).
- Symbols: EURUSD, GBPUSD, USDJPY. M5, native real ticks, period 2026-07-22 through 2026-10-20 inclusive (`ToDate=2026.10.21` exclusive), $1,000 USD deposit, 1:1000 leverage.
- One sequential tester run per symbol per stage. No optimization, forward mode, visual mode, code edits, recompilation, or parameter search.
- The live demo terminal/account must not be changed. Its PID is recorded before/after the research run.
- Step 0 reuses the immediately preceding exact v1.04-as-deployed native runs in `checks/margin_entry_100/2026-11-12/backtests/`. They already used the three captured 78-input presets, specified symbols/period/deposit/leverage/model and 100% real ticks. Their source and reports are retained unmodified.
- All new cases use the exact step presets saved beside each case. v1.04 remains the deployed tester binary. The v1.03 and v1.00 artifacts are copied/hash-verified in the isolated research terminal; v1.03 is inventory-only because Prompt 2 defines no v1.03 run step.

## Registered order

0. v1.04 as deployed: margin sizing $100, EMA off, daily limit off, entry cap unlimited, hold losing trades to SL on.
1. v1.04: sizing switched to equity risk 0.5%.
2. v1.04: entry cap set to one.
3. v1.04: daily equity limit set to 2%.
4. v1.04: hold-losing-to-SL set false.
5. v1.04: EMA filter set on.
6. Frozen v1.00 with the original frozen per-symbol presets as the control.

Stages 1–5 are cumulative and change only the named inputs from the preceding stage. Stages 5 and 6 are compared trade by trade.

## Reporting definitions

- Per-pair equity drawdown is read from each native tester report.
- “Combined” is an additive summary of the three independent $1,000 runs, not a shared-account simulation. Combined cash drawdown is the sum of the three native per-pair maximum drawdown amounts; percentage is that sum divided by $3,000 and is labelled a conservative additive summary. It does not model shared margin, concurrent position sizing, or a common daily guard.
- Worst day is the lowest sum of closed-trade P/L by broker exit date. Longest losing streak is the longest chronological run of losing closed trades; ties on exit timestamp are ordered by symbol name.
- A trade is counted as held past 17:00 server if its exit is later than 17:00 on its entry date. A trade is counted as held over a weekend if a Saturday or Sunday falls between entry and exit. The union is reported as well.
- The effect table compares each stage with the preceding stage; positive reductions mean smaller drawdown/worst loss.
- Results are descriptive for this historical window and are not evidence of an edge or a forecast.
