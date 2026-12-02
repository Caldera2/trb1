# Prospective observation plan: no deployment authorized

Prepared 30 November 2026. Previously examined backtest dates are development data. The final future window reserved in the earlier studies, 1 December 2026–31 May 2027, does not yet exist in full. No new candidate is validated by the current screen.

## Required preparation

After explicit approval to start, verify the actual demo account and each loaded chart input, EA identity, M5 signal timeframe, symbol mapping and unique magic. Do not infer loaded settings from README defaults or a saved profile. The current worktree and frozen presets differ. Record hashes and the complete input exports for the chosen frozen control. Risk 0.5%, one session trade, daily guard 2%, three-loss halt, EMA on, range-edge stop, 2R TP and 1R BE are the reference configuration; changes need a separate decision. This plan does not authorize restoring, attaching, modifying or restarting a running instance.

Check minimum/step volume, native planned SL loss at final volume, stops/freeze distance, tick size, margin, account currency, commission, server clock and full M1 range coverage. A minimum-lot risk rejection is a correct skip. Do not increase risk or use fixed lots to manufacture entries. Verify continuous minute equity recording and recent logger rows before the session; the last earlier review found a stale logger and gaps.

## Observation and evidence

Observe the approved frozen control for 20 complete broker weekdays, extending to at most 40 to collect at least 50 closed positions. Choose and record the exact start/end before starting; do not backfill an official start. Tag every coverage gap, restart or missing signal datum. Review operational completeness weekly, without tuning filters from interim P/L. This is a preliminary mechanics/data-quality check, not proof of profitability.

Record shadow acceptance for both registered hypotheses at each fresh eligible closed-bar signal, before its outcome. For the cost ratio, record simultaneous Bid/Ask, initial rounded SL, executable quote, ratio and decision; for timing record SERVER time and the 10:00 cutoff decision. Do not submit extra orders or attach research variants. Shadow-rejected baseline trades are observable outcomes, but replacement entries, compounding, portfolio guard interactions and their P/L cannot be inferred exactly from this shadow process. A full independent tester rerun of the same prospective dates is needed once ticks are available.

| Evidence field | Capture |
|---|---|
| Identification | Server/UTC time, pair, magic, build/preset hashes, account type/currency |
| Range and signal | Range endpoints/high/low, complete M1 bar count, closed signal and previous candle OHLC, cross threshold/direction |
| Features known at signal | Closed D1 ATR and range/ATR, closed H1 EMA level/slope, signal body/range and close location, Bid/Ask/spread, initial SL and spread/stop ratio |
| Decisions | Every original filter decision/reason, both shadow decisions, day/session slot and guard state |
| Entry and sizing | Equity/budget, minimum-lot loss, final volume/native SL loss, intended entry/SL/TP, order/position IDs, actual fill, retcode |
| Management and exit | Original R, BE threshold/first quote, modify attempts/retcodes/actual SL, exit deal reason and price |
| Costs and account path | Profit, commission, swap, fee, planned vs realized loss; minute balance/equity/peak/DD and gaps |
| Attribution | Control loss avoided/winner missed under each shadow rule, unknown replacements, supporting logs and verdict |

## Decisions fixed in advance

Any missing protective SL, duplicated/late entry, sizing violation, unexplained stop loosening or lost halt state is a mechanics failure requiring review with evidence. Stop new entries using an explicitly approved method that preserves management of open positions; this document performs no action. Gaps or unverified inputs are incomplete evidence, never PASS.

At the end, report all signals, skips, trades, W/L/zero and strict-positive WR, average win/loss, expectancy, actual costs, native/modelled cost stress, minute-sampled equity DD and coverage. At least 20 complete days and 50 trades supports only preliminary operation review. Do not promote a filter if this minimum is missing or if native research parity fails.

For strategy evidence, apply the already registered native screen gate (>=150 control trades, >=75% retained, >=3pp stressed WR gain, positive stressed net >=$25 better, no higher pair DD or average stressed loss, no error increase) to a locked candidate on an untouched final interval. This is a screening threshold, not a significance guarantee; report uncertainty and all tried candidates. If neither current candidate passes exploratory screening, observe the control and collect missing features without installing either filter. Consider a separately specified redesign rather than another threshold search if future locked tests remain negative.
