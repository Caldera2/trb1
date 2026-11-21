# Frozen build and basket risk scope

The run-only attachment takes precedence over earlier instructions to add optional guards. No production source, binary, strategy rule or default was changed in this basket task. `environment_before.json` records the installed files, sizes, UTC modification times and SHA-256 hashes. All match the current project and the previously compiled/validated build. That build's compile results were 0 errors / 0 warnings; recompilation was not needed for this run-only task.

## Risk scope

`ORB_EA.mq5:285` saves each instance's daily baseline from **whole-account equity**, including floating P&L. The reset is broker-server midnight, on that instance's first subsequent tick. Persistence keys include server, account, symbol and magic (`OnInit`, line 1021). They are separate between instances.

`ManagePositions`, line 875, compares whole-account equity against that instance's saved baseline minus 2%. It latches that instance until its next broker day, and closes **only that symbol/magic's positions** (`ManagedSelected`, line 204). Other account activity can therefore trigger an instance's guard. This is not a purely per-symbol 2% loss budget, and multiplying it by six does not describe the trigger. It is also not an atomic account-wide liquidation/halt: each instance has its own baseline, tick timing, latch and closing scope. An offline instance cannot act. Independent single-symbol tests do not validate that concurrent behavior.

`RefreshHistory`, line 217, computes consecutive net losing round trips for owned symbol/magic positions, including closing commission/swap/fees, and orders them by final close time. The streak resets each broker day. The default maximum of one trade in the one enabled session makes a three-loss intraday streak unreachable in these tests. A native report's cross-day consecutive-loss statistic is a different measure. The earlier recovery harness tested injected retained latches, not naturally occurring basket-wide loss triggers.

`InpPortfolioRiskCapPercent` and `InpAccountWideDailyLoss` **do not exist in this frozen build**. They cannot be enabled with a preset. No shared lock or reservation enforces aggregate risk before concurrent entries. The proposed account-wide mode and cap are assessed hypothetically in `COMBINED.md`; implementation requires a separate authorized code task. `SymbolBusy`, line 573, prevents adding to an already occupied chart symbol regardless of magic, but does not limit exposure across different symbols.

## Units, stops, prices and sizing

`Evaluate`, line 691, multiplies the fixed entry buffer by the symbol's `_Point`. `EntryFilters`, line 487, measures `(Ask-Bid)/_Point`; 40 points is 0.00040 on the five-digit pairs, 0.040 on USDJPY and **0.40 on all three two-digit crypto symbols**. No forex pip or gold price increment is hardcoded in order arithmetic. Pips in the CSV are reporting units only; crypto uses broker points.

`PriceFloor` / `PriceCeil`, lines 537–539, align protection to `SYMBOL_TRADE_TICK_SIZE` and normalize digits. Long SL rounds down and short SL up; TP rounds outward. `MinStopDistance`, line 547, conservatively uses the larger stops/freeze level times point plus one tick. Default SL is the opposite range boundary; the 10-point buffer is an entry threshold, not an SL buffer. Default TP is twice **entry-to-SL** distance.

`CalculateOrder`, line 583, obtains minimum-lot SL loss in account currency with `OrderCalcProfit`, derives the 0.5% equity size, and rounds **down** by broker volume step. It rejects sizes below minimum rather than increasing risk. Contract size, profit currency and currency conversion are delegated to MT5. `OrderCalcMargin`, line 627, checks required USD margin against free margin, so account headline leverage does not override symbol margin rules. It does not reserve margin across chart instances.

`RiskMultipleReached`, line 867, uses the executable closing side (Bid for a long; Ask for a short). Its numerical tolerance is one ten-millionth of a tick. `ImproveStop`, line 847, can only tighten the stop; original risk remains in persistent state after break-even. Defaults disable partial exits and trailing, so these runs do not exercise them.

The USDJPY run also confirms why cash-conversion precision must be audited rather than copying a current tick value. For USD base/deposit currency, hypothetical JPY P&L is converted at the hypothetical closing price (the initial SL for the risk estimate). The native API rounds its cash result to account currency cents. On 19 August at 08:35, entry 159.211, SL 159.325, equity $1,002.74 and budget $5.0137, minimum-lot loss rounded to $0.72: the EA chose 0.06 lots. Unrounded arithmetic alone would allow 0.07. Actual initial mathematical SL risk at 0.06 was $4.2931; the native stop closing deal was -$4.29. This was conservative quantization, not an over-budget trade. All 41 observed USDJPY trades passed the mathematical initial-risk budget check. Details are in `USDJPY/trade_audit.csv` and `JPY_conversion_probe.json`. Price-distance 2R on USDJPY need not be exactly 2R in USD cash after different closing-price conversions and execution costs.

Independent reconciliation of all 41 actual USDJPY closing profits against closing-price conversion matches within $0.005 rounding (maximum difference $0.004945668). `JPY_cash_reconciliation.json` records every comparison, supporting the conversion used in the quote replay.

## Crypto session and broker restrictions

The code imposes its configured 08:00–08:30 range, 12:00 entry cutoff and 17:00 hard exit; it does not infer an exchange opening or require a daily market closure. An 08:00 anchor on continuous crypto is a separate experiment from a forex opening range. Strict complete M1 coverage is still required. Weekend ticks can build ranges, but the default weekday filter rejects Saturday/Sunday entries (`WeekdayAllowed`, line 462).

An empty `InpExitTime` leaves `g_exit=-1`, and `ORB_MakeWindow` in `ORB_Common.mqh:135` falls back to the configured session end. `ManagePositions` closes a due position on its first available tick at/after 17:00. An offline terminal or a symbol with no tick cannot guarantee a 17:00 fill. Broker-side SL/TP persist independently. A 17:00 target alone does **not** prove no swap: actual Deals swap and the broker's rollover schedule must be checked; no crypto trade means no crypto swap/exit execution was tested.

At the initial snapshot Headway reported all three crypto symbols as `SYMBOL_TRADE_MODE_CLOSEONLY`, with calculation mode 5 (`FOREX_NO_LEVERAGE`). Current quotations existed after selecting them in Market Watch. Existing quotes/history do not imply permission to open new positions. Exact symbol names are retained; no substitute or specification override is used.

MetaQuotes documents the [trade/calculation modes](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants), [account-currency profit calculation](https://www.mql5.com/en/docs/trading/ordercalcprofit), and [margin calculation](https://www.mql5.com/en/docs/trading/ordercalcmargin). The latter evaluates a proposed order independently of existing positions/orders; the EA separately compares its result to free margin. These sources explain the API semantics; recorded broker/tester artifacts supply the measured values.

## Runner adaptation

**Subsequent finding:** the read-only crypto arithmetic audit exposed a sizing precision defect in the minimum-volume scaling described above. On a real SOLUSD range with a hypothetical buffered entry, the formula selects 1.65 lots for a $4.965 budget while native full-volume SL loss is $6.27. None of the crypto native runs placed an order, and the 137 actual forex entries stayed within their initial budgets. These are distinct findings. Further native testing stopped; no fix was made. See `BUG_REPORT.md` and `crypto_sizing_arithmetic_audit.json`. Final-volume SL loss must be verified in a separate source change before treating the general sizing calculation as budget-safe.

MT5 build 6230 accepted the documented `/config:` parameters, including `Leverage=1:1000`, Model 4 and explicit `.set` filenames. July 22 through October 20 inclusive is represented by `FromDate=2026.07.22` and exclusive `ToDate=2026.10.21`. All displayed historical times are broker wall-clock labels.

The first EURUSD CLI run with `ShutdownTerminal=1` completed but wrote no automatic HTML report. Its full logs are retained in `EURUSD/cli_shutdown_attempt/`. The identical test was repeated solely to retain/export its native report. Subsequent `_used.ini` files set `ShutdownTerminal=0`. Forex runs and the first BTC attempt used `/config:`; after an IPC startup timeout, later crypto attempts kept MT5 open and applied the same frozen configuration/preset through native tester controls. Actual launch method and failures are recorded per attempt. A preload failure is not a zero-trade strategy result, and no stale Backtest HTML was exported for it. All original requested configs remain. These are collection adaptations, not changes to trading settings. [Official startup configuration documentation](https://www.metatrader5.com/en/terminal/help/start_advanced/start).

Installed EA: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`, **131,184 bytes**, modified **2026-10-21 18:02:54.301684 UTC**. SHA-256 `41c2bdc38624f0114dd3f05704bbed2a4291068001df9ca02225dc1bd16a33bf` matches the previously compiled validated build/current source manifest; the source/include hashes are recorded in `environment_before.json`. The final manifest checks that those production files remain unchanged.

## Close-only rejection handling addendum

The later optional ETHUSD diagnostic disabled only the spread filter and confirmed 120 tester rejections with code 10044, zero accepted orders, and one request per fresh M5 signal bar. Definite rejection released the session slot: subsequent requests occurred in the same one-trade session. Generic transient retry exhaustion and ambiguous outcomes were not induced.

There is no explicit SYMBOL_TRADE_MODE preflight in ORB_EA or its installed CTrade::PositionOpen path. The EA preserves the numeric retcode, but its description reads "unknown retcode 10044"; the native Trades journal supplies "Only position closing is allowed". This is a reporting limitation and a missing preflight check, not a source fix in this task. See CRYPTO_REVIEW.md for timestamps, runtime/static distinctions and the source locations.
