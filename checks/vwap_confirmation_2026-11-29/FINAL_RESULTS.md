# VWAP confirmation study — inconclusive

**Status: INCONCLUSIVE.** The candidate never reached strategy testing, so this study has no win-rate or accuracy result.

The new candidate was the frozen EA's existing session VWAP confirmation (`InpVWAPFilter=true`). It requires a long signal to close above the session M1 tick-volume VWAP and a short signal to close below it. The control used the same frozen EA and all the same inputs, with only `InpVWAPFilter=false`.

The holdout was locked before results: 2025-01-06 through 2025-06-30, with January–March and April–June stability splits. The pass criteria and the exact single-input change are recorded in [PREREGISTRATION.md](PREREGISTRATION.md) and [plan.json](plan.json).

## Why no result was produced

- First EURUSD control attempt: M1 history download reached 90%, then the Headway-Demo connection dropped at 21:09:08. MT5 timed out and reported no history for the locked range.
- First exact retry: M1 history completed, but tick history reached 60%; the connection dropped at 21:29:45 and MT5 canceled the download.
- The user requested one more exact retry. It reached 82% of tick history before the connection dropped at 22:05:22 and MT5 canceled the download.
- None of the three attempts ran the strategy over the required history. The study therefore reports no trade metrics and does not change dates or use a generated-tick model.

All three native log captures and reports are preserved under `study/full/EURUSD/control/`, `study/full/EURUSD/control/retry2/`, and `study/full/EURUSD/control/retry3/`.

## Outcome and safety

The previously tested GBPUSD short filter remains rejected. This VWAP candidate is **untested/inconclusive**, not a pass. Do not enable it in demo or live from this result.

Only research study files were added. The EA source, frozen binary, demo/live settings, and orders were not changed. The connected MetaTrader terminal remained PID 17292.

