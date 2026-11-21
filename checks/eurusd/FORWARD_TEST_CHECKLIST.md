# Frozen EURUSD demo forward check — 2 to 4 weeks

Purpose: validate operation on unseen quotes and real demo execution. Do not select or tune parameters using the recorded backtest P/L.

## Freeze before starting

- EURUSD M5, percentage-equity sizing, **0.5%**, source defaults otherwise; diagnostic verbosity **2**. Preserve the tested 08:00 broker session, 30-minute range, 12:00 entry cutoff, 17:00 exit, H1 EMA 200, opposite-range SL, 2R target and 1R BE. News remains off as in the tested preset.
- Use [EURUSD_risk_default_verbose.set](EURUSD_risk_default_verbose.set). Record its hash, final EA `.ex5` hash, broker/server, symbol specification, server offset/DST policy and starting demo balance. The backtest deposit was $993; the observed existing demo balance was $994.04. Record the actual forward starting equity rather than treating these as identical.
- Use a dedicated demo chart/account context without other positions or pending orders on the symbol. Confirm ownership magic and automatic-trading permissions deliberately when starting the user's demo test. No live-chart activation was performed by this validation work.

## Week 1: routine operation

- On several days, compare the diagnostic's `[08:00,08:30)` extrema with the chart. Record missing-minute refusals; a tick-quality label does not guarantee a candle in every minute.
- For every entry, save time, side, fill, lots, original SL/TP, equity-based intended budget, initial dollar SL risk and session tag. Confirm volume rounds down, protection is present, and the initial risk stays within the configured pre-cost budget.
- Check that entries use completed fresh M5 crossings, occur before 12:00 and never repeat in a session. Log EMA/spread/sizing skips with values.
- On naturally eligible trades, confirm one BE move at/after 1R using Bid for long and Ask for short. Confirm TP remains unchanged and stops never loosen.
- At 17:00, confirm any remaining position closes on the first available tick, with `ORB|TIMEEXIT` and explicit threshold/entry/exit log fields. Preserve broker fill differences rather than rewriting them as exact stop prices.

## Week 2: controlled restart observations

- Perform the retained-state manual scenarios in [RESTART_REVIEW.md](RESTART_REVIEW.md): mid-range, before BE, after BE, and after a close before session end. Keep inputs, magic, account and terminal globals unchanged.
- Watch history synchronization, indicator readiness, permission failures, connection loss, modification rejection and broker retcodes. Record what actually occurred; label unobserved cases as unverified.
- Observe daily baseline/reset and any naturally triggered halt. The default one-trade-per-day setup cannot naturally produce three same-day losing trades, so use the tester harness for that synthetic persistence case rather than altering the frozen production inputs.

## Weeks 3–4, if continuing

- Continue the same preset and build through ordinary variation in spreads and liquidity. Do not fit changes to the equity curve.
- If a real server-offset/DST transition falls within the forward dates, repeat range and local-zone diagnostics around it. Verify the broker's actual policy; do not infer it from the PC clock.
- Continue collecting Orders, Deals, Experts/Journal logs and the trade audit fields. Mark news-calendar behavior, nonzero freeze levels, requotes and real disconnect recovery as verified only if actually observed.

## Review criteria

Review mechanics first: missing protection, oversizing, late/duplicate entries, a loosened stop, lost original R/session count, or a failed due time exit requires investigation. Preserve evidence and stop deployment changes while investigating. A proposed strategy/risk/news change becomes a separately named configuration with a new frozen test period; it does not silently replace this run.

At the end, provide the trade count/trading days, skip reasons, lot/risk distribution, actual execution failures, restart observations and a few native Orders/Deals examples. Record P/L and costs without using this short demo period to establish profitability.
