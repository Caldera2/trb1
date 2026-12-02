# Prospective demo forward-test plan

Prepared 30 November 2026. Planning only: no prospective experiment has started and no EA or settings have been applied to the connected terminal.

## Observed account and limitations

Read-only MT5 account snapshot on 30 November: Headway-Demo account 5636781, demo/hedging, USD; balance and equity $1,125.78, no positions or pending orders, 1:1000 headline leverage, connected, terminal and account expert permissions enabled. The symbols EURUSD, GBPUSD, USDJPY and XAUUSD reported full trade mode with 0.01 minimum lot and 0.01 step at the snapshot. These are current properties, not historical guarantees. Account state can change.

The last saved `ORB_Forward_Frozen_20261116_active` chart profile, written 30 November 00:52 local time, contains EURUSD, GBPUSD and USDJPY M5 charts with magics 26021201–203, 0.5% equity risk, 2% daily equity limit, maximum three consecutive losses, maximum one entry per session, break-even on at 1R, EMA on, and M5 signal timeframe. A saved profile is not proof of the running in-memory input values; visually verify each EA's Inputs tab and attached chart before starting a test. The installed `ORB_EA.ex5` at the known data path has frozen hash `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; this does not by itself prove which binary is loaded into an already-running instance.

At $1,125.78 equity, 0.5% is about $5.63 planned initial SL loss before slippage and costs. Actual risk changes with equity. For each signal, calculate the broker's native estimated SL loss at the minimum lot. If it exceeds the budget, record a valid minimum-volume rejection; do not increase risk or round volume up. A minimum-lot position can fit on one symbol or stop distance and not another. A planned stop is not a maximum realized loss through a gap, slippage or costs.

## Before starting

1. Complete research and decide which exact build and single configuration are being tested; do not deploy a candidate merely because a development-period metric improved. Record source/include/binary hashes, compilation result and all three exported input files.
2. Confirm demo account ID, currency, margin model, broker symbols, trade mode, lot minimum/step, stop/freeze levels, commissions, server clock and DST; record observation time. Verify the three charts' actual loaded EA, M5 signal timeframe, unique magics and all risk/management values. Confirm whether the daily limit and three-loss limit are enabled rather than relying on a profile name.
3. Confirm account connection, synchronized PC clock, complete M1 opening-range history, logger operation, and the protection and management behavior on a separate test environment. Verify no unrelated EA or manual position conflicts with the selected symbols.
4. Record starting balance/equity and confirm the forward test starts only after the configuration is frozen. Use a separate log from any preparation or previous account activity. Do not change risk, filters or symbol set during the observation window; stop and document any operational or mechanics failure.

## Observation and decision rule

Predefine **20 eligible broker weekdays** across EURUSD, GBPUSD and USDJPY, extending to at most **40 eligible weekdays** to collect at least 50 closed positions. A day with missing session history, a significant connection gap or an EA restart with uncertain state is marked incomplete and reported, not silently removed. Include all eligible signals, skips and trades from the chosen start time.

Mechanics pass requires complete attributable evidence for every opened trade: correct magic and sizing, protective SL and configured TP at the broker, no duplicate/late entry contrary to the selected configuration, no stop loosening, and explainable retcodes and exits. If a protective stop is missing, duplicate entry occurs, a sizing rule is violated, or an unexplained order-management failure occurs, stop entries using the agreed operational procedure while preserving management of existing positions; record evidence and investigate. A planned SL budget is assessed before costs and slippage, and realized excess is investigated rather than automatically attributed to sizing.

At the end, report sample size and uncertainty, strict-positive win rate, wins/losses/flats, average win/loss, net and expectancy after actual costs, peak-to-trough equity drawdown based on time-stamped equity samples, missing data and operational failures. Compare against a tester rerun of the exact same dates, build and initial capital when broker tick history is available; demo and single-symbol tester accounts can differ because portfolio exposure and fills differ. At least 50 trades plus 20 complete days is a minimum for a preliminary operational review, not proof of profitability or public-release readiness. Fewer trades or missing evidence means inconclusive. Historical and prospective holdout tests and independent operational review remain necessary.

## Per-signal log template

| Field | Record |
| --- | --- |
| Server time / UTC / symbol / chart / magic | |
| Build hash / preset hash / connection and M1 coverage | |
| Range start/end / high/low / width / signal candle OHLC / direction | |
| Threshold / EMA and other filter values / bid / ask / spread | |
| Signal accepted or rejected / precise first rejection and values / retcode | |
| Equity / risk budget / minimum-lot loss / calculated volume / final native SL loss / margin | |
| Position and order IDs / intended and actual entry / lots / initial SL / TP | |
| BE trigger quote / original R / trigger time / each modify request / retcode / actual stop | |
| Exit time / exit deal price and reason / realized P&L / commission / swap / fees | |
| Session, guard and halt state / equity peak and drawdown / connection gaps | |
| Evidence paths / verdict PASS, FAIL, or NOT EXERCISED / notes | |

No crossing is recorded as a quiet session, not an order rejection; substantiate it with the range, signal bars, initialization and connection evidence.
