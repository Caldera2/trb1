# $100 entry-margin sizing — 12 November 2026

The user chose approximately $100 margin reserved to open each trade, with variable SL risk, for demo and backtesting. The earlier fixed-cash-risk ideas were replaced before any such build/run was created.

A separate v1.04 demo/tester-only program was built from the actual v1.03 source. All 77 captured demo inputs are retained except InpSizing=2; InpEntryMargin=100 is the new 78th input. EMA remains off, entry count unlimited, daily equity-loss limit disabled, consecutive-loss limit 3, hold-losing-to-SL on. Source entry and exit rules were not changed. The original EA and frozen manifest are preserved.

## Native backtests

Each symbol was simulated independently with $1,000 USD, leverage 1:1000, M5 real ticks, 22 July–20 October 2026 inclusive (65 weekdays). These use the current demo rules and therefore differ from earlier frozen-strategy risk comparisons. They are not a shared-account portfolio simulation.

| Pair | Trades | Net USD | PF | Maximum relative equity drawdown | Final balance USD | Estimated margin range USD | Planned SL-loss range USD | Worst trade USD |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| EURUSD | 124 | +930.54 | 1.27 | 59.44% | 1930.54 | 98.86–100.00 | 28.05–113.03 | -112.14 |
| GBPUSD | 64 | -955.48 | 0.61 | 96.31% | 44.52 | 98.66–99.98 | 29.93–143.56 | -144.30 |
| USDJPY | 109 | +545.42 | 1.12 | 50.97% | 1545.42 | 100.00–100.00 | 29.91–337.51 | -337.51 |

## Sizing verification

The native calculation-only harness passed 22 checks. All 234 native input comparisons match their presets. All 297 logged allocations have positive estimated standalone margin <=$100. Entry orders carry SL and TP. There are no matched EA error/failed/retcode/ambiguous lines in these three strategy journals. Each report states 100% real ticks.

The helper searches the broker volume steps using OrderCalcMargin, verifies the final volume and rounds down to an affordable step. It assumes standalone margin is nondecreasing with volume; the native harness checks affordability and the next step on this broker. Existing free-margin and symbol-exposure checks still apply. If there is insufficient free margin the setup is skipped rather than silently funding less than the selected sizing.

Margin is collateral, not maximum loss. The percentage-risk input is inactive in margin mode. Actual broker margin can change slightly with quotes/fills and account margin rules. SL loss changes with stop distance, volume, conversion, fills and costs; it is disclosed separately in MARGIN_SIZING lines. The positive backtest totals do not make the observed drawdowns acceptable or establish an edge.

## Demo installation

Installation status and native before/after input exports are recorded separately in DEPLOYMENT.json/DEPLOYMENT.md after completion. The original binaries and presets remain available for rollback. This new build refuses non-demo accounts outside Strategy Tester and requires USD for dollar-margin sizing. It is not authorized for real-money use.

The four earlier audit defects are not repaired by this feature. Existing manual stop/review rules and equity monitoring remain applicable; the logger does not automatically halt trading. This report does not claim a clean official forward-test restart or compatibility with the frozen manifest.

## Evidence

SOURCE.diff, source/, builds.json, native compile logs, PREREGISTRATION.md and its original hash document the change. before_inputs.json contains the actual captured v1.03 settings. Each backtests/<symbol>/ folder contains its config, UTF-16 preset, native HTML, agent/tester logs, orders/deals/trades and margin-sizing CSV. The unit harness contains no order submission or position modification functions.
