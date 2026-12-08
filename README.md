# MT5 Opening Range Breakout

The **TRB1 V4.2 — Research-Ready and Forex Execution Validated** milestone is pinned to engineering commit `036fc6c` and strategy baseline `5852791`. The research handover covers the 21-model Shadow system and the verified Headway-Demo execution fixtures. [Final milestone and handover](checks/research_readiness/handover/README.md)

The current demo uses [version 1.03 with unlimited entries on fresh signals](checks/unlimited_entries/2026-11-11/REPORT.md), retains the [disabled daily equity-loss limit](checks/daily_limit_disabled/2026-11-11/REPORT.md) and [losing-position hold policy](checks/hold_losing_to_sl/2026-11-10/REPORT.md), and keeps the three runtime charts at their approved 5% risk. One position per symbol, session cutoff, the consecutive-loss rule and order-uncertainty protection still apply. Earlier regression and demo-package evidence describes previous builds and their original 0.5% inputs.

`ORB_EA.mq5` trades the chart symbol, preserving broker suffixes. `ORB_Range_Check.mq5` prints the range for manual comparison. Both require `ORB_Common.mqh` in the terminal's `MQL5/Include/` directory. The EA also requires `ORB_Sizing.mqh` there for native final-volume risk verification. `compile.ps1` compiles both programs and the assertion script under `tests/` with MetaEditor.

The default setup builds 08:00–08:30 in **broker server time**, then waits for a fresh M5 close across the range plus 10 broker points. It risks 0.5% of equity at the opposite range boundary, targets 2R, moves SL to entry after 1R, permits repeated fresh entries with one position per symbol, stops entering at 12:00, and requests a time exit at 17:00. With `InpHoldLosingToSL=true`, that exit is deferred while a protected position is losing. Session B, partial exits, trailing, and several filters are optional. Values are starting assumptions, without profitability claims or parameter fitting.

## TRB1 V3 research

V3 adds independent strategy signals, multi-timeframe market context, quality scoring, market and limit execution, strategy-specific exits, portfolio entry limits and a performance journal. Select ENTRY_V3 (4) to test it. The legacy opening-range settings remain the default. [V3 setup, research presets and tester tools](checks/orb_v3/README.md) [V3.1 corrections and research](checks/orb_v31/README.md) [V3.2 qualification, metals presets and validation](checks/orb_v32/README.md) [V3.3 trading edge validation](checks/orb_v33/README.md)

## Install and check

1. In MT5 choose **File → Open Data Folder**. Put `ORB_EA.mq5` in `MQL5/Experts/`, `ORB_Range_Check.mq5` in `MQL5/Scripts/`, and **both** `ORB_Common.mqh` and `ORB_Sizing.mqh` in `MQL5/Include/`. Copy the ORB_V3, ORB_V31 and ORB_V32 headers alongside ORB_EA.mq5 in MQL5/Experts so MetaEditor can resolve the research modules. The [historical restart-validation package](checks/restart/ORB_restart_package.zip) contains that build's folder structure and compiled binaries. The [latest installed logging-only build](checks/logging_build/attempt_2/README.md) has a separate verified EA snapshot and manifest; use that manifest for its current identity.
2. Open each `.mq5` in MetaEditor and compile. Alternatively, run `./compile.ps1` from this folder; pass `-MetaEditor` and `-MQL5Root` when needed. The latter is the terminal's `MQL5` directory containing `Include/Trade/Trade.mqh`.
3. Verify the broker's **standard UTC offset and historical DST policy**. Defaults UTC+120 minutes and EU DST are examples. They are not detected from the computer clock. `ORB_SERVER` uses the entered server times directly; London/New York modes translate their local clock into broker time.
4. Run the range script on a completed trading date with exactly the EA's zone, opening time, range length, offset, and DST settings. Compare the printed server interval and extrema against M1 candles. The interval excludes the candle starting at range end.
5. Use Strategy Tester, then a demo account. Configure the actual spread limit and news policy before forward testing. **News filtering defaults off.** With news filtering on, calendar failure blocks entries unless manual blackout windows are supplied.

No installation on a trading chart or live-account activation is performed by the build scripts.

The completed range, DST, visual and real-tick checks on Headway-Demo are recorded in [checks/RESULTS.md](checks/RESULTS.md). The default-input backtest produced zero trades because of sizing and filter rejections. A subsequent [fixed 0.01-lot mechanics run](checks/fixed_lot_mechanics/RESULTS.md), changing only `InpSizing`, verified opening SL/TP, break-even, cutoff/session limits and the hard exit in the tester. Profitability at an accepted risk setup remains unverified.

The subsequent [EURUSD validation](checks/eurusd/RESULTS.md) used a $993 tester deposit, 0.5% equity sizing and verbosity 2 with other inputs unchanged. It verified 47 protected entries, 23 once-only BE moves and two hard exits. The [changelog](checks/eurusd/CHANGELOG.md) records an exact-R arithmetic fix and close-audit improvements; all 76 input defaults remain frozen. The [restart review](checks/eurusd/RESTART_REVIEW.md) distinguishes its successful tester simulation from an unverified real terminal outage.

The later [sizing precision fix and revalidation](checks/sizing_fix/README.md) replaces rounded minimum-lot extrapolation with a large native reference and a strict full-volume SL-loss check. All 137 old forex trades were within budget; the new three-pair regressions retain their trade counts, with one conservative USDJPY volume corrected. Gold's 47 fixed-lot trades match. Native sizing tables, eight autumn range checks, clock interpretation and manual restart procedures are included there; strategy rules and all input defaults remain frozen.

The [clock review](checks/clock/README.md) confirms the server-time anchor and historical DST calculations. The subsequent [restart and recovery checks](checks/restart/README.md) passed 122 tester assertions across cases a–g with no production source changes. A fresh compile produced 137 exactly unchanged forex trades. Actual terminal restarts and the manual demo scenarios remain unverified; the [manual test script](checks/restart/MANUAL_DEMO_TEST.md) states their conditions and expected evidence.

The later [logging-only build](checks/logging_build/attempt_2/README.md), hash `4df0ad17…`, adds the requested L1–L4 diagnostics and checked native selection restoration. It compiled 0/0, reproduced all 137 trades exactly, passed the same 122 recovery checks and paired no-send logging fixtures. Inputs and trading rules remain unchanged. No demo package or forward deployment was started by that task.

## Strategy and state

Per session and session-local date: **waiting → building range → armed → in trade → done**. With two trades allowed, a closed position can return to armed before the cutoff. A second trade requires another crossing; there is no immediate re-entry while price stays outside the same boundary. One position or pending order of any origin on the chart symbol blocks a new entry. Sessions A and B can coexist, but never stack exposure on the same symbol.

Ranges require every M1 bar in the opening interval. Missing bars, zero ranges, holidays, and unsynchronized history block entry and are retried on subsequent minutes. The confirmation candle must start at or after range end, finish before cutoff, and close above/below the buffered boundary while the previous close was on the other side. Equality and intrabar wicks do not confirm. Touch mode uses fresh **Bid** crossings to match chart-bar prices; buys execute at Ask.

All orders that open exposure carry a broker SL. Invalid stops/freeze distances are **skipped**, without widening risk. Tick-size rounding is directional; position volume rounds down. Percentage sizing estimates volume from a large `OrderCalcProfit` reference, then verifies native SL loss at the final volume and reduces it by one volume step until within budget. `OrderCalcMargin` checks free margin before each opening attempt. Sizes below the minimum lot are skipped. Verbosity 2 logs the budget, final volume and native SL loss. Risk excludes slippage, gaps, commission and swap; fixed-lot mode bypasses the percentage budget.

Break-even uses the actual fill and the original SL distance. `InpBreakEvenCostPoints` optionally offsets the requested stop by a user-supplied estimate in broker points; zero preserves the entry-price stop. A positive offset is rounded away from entry to a valid tick. The EA does not calculate commission or future swap from this input: estimate and configure them for the instrument and account. Entry spread is already reflected in the actual fill and the Bid/Ask exit-side quote; avoid counting it twice when estimating the offset. Gaps, stop slippage, swap, commission or fees can still produce a net loss. Broker stops/freeze rules can delay or reject the modification; the original broker SL remains in place. Partial exit sizes use original volume. A partial is skipped when the broker's step/minimum cannot leave a valid remaining position. Trailing starts only after break-even is installed at the broker. ATR trailing uses the last closed signal ATR; range trailing uses the original range width. Stops only tighten.

Daily equity loss is measured against account equity saved at the first observed tick of the broker day. A 2% default breach closes **this symbol and magic's positions** and latches entry off until the next broker day. Consecutive losses count completed round trips in final-close order, including their entry/exit fees and partial exits; a flat or profitable round trip resets the streak. Once the threshold is reached, the day's halt remains latched. Partial losses alone do not count as finished losing trades.

## Full EA input reference

Times are strict `HH:MM`; enums appear as dropdowns in MT5. Numerical optimization ranges/steps are in source comments and are starting search bounds, not selected parameters.

| Input | Default | Meaning |
|---|---|---|
| `InpMagic` | 26021001 | Nonzero identity, unique per instance and symbol. |
| `InpSignalTF` | M5 | Confirmation and intraday ATR timeframe, M1–H1. |
| `InpTouchEntry` | false | Use intrabar Bid crossing instead of candle close. |
| `InpRangeMinutes` | 30 | Exact M1 range duration, 1–720 minutes. |
| `InpMaxTrades` | 0 | Zero removes the session/day entry-count cap; a positive integer sets a finite cap. Fresh signals, one position per symbol, cutoff and uncertain-order protection still apply. |
| `InpBufferMode` | BUFFER_POINTS | Fixed points or signal ATR multiple. |
| `InpBufferPoints` | 10 | Nonnegative broker-point buffer. |
| `InpATRPeriod` | 14 | ATR period for signal and D1 indicators, at least 2. |
| `InpBufferATR` | 0.10 | Nonnegative closed signal ATR multiplier. |
| `InpBrokerUTCMinutes` | 120 | Broker **standard** offset from UTC; −720 to +840 minutes. |
| `InpBrokerDST` | ORB_DST_EU | NONE, EU, or US transition rule; daylight adds 60 minutes. |
| `InpSessionA` | true | Enable first session. |
| `InpZoneA` | ORB_SERVER | SERVER, UTC, LONDON, NEW_YORK wall-clock zone. |
| `InpStartA` | 08:00 | Session A opening time. |
| `InpEndA` | 17:00 | Session A end, exclusive for new entries. |
| `InpCutoffA` | 12:00 | Session A entry cutoff. |
| `InpSessionB` | false | Enable second session. |
| `InpZoneB` | ORB_NEW_YORK | Independent zone for second session. |
| `InpStartB` | 09:30 | Session B opening time. |
| `InpEndB` | 16:00 | Session B end. |
| `InpCutoffB` | 12:00 | Session B entry cutoff. |
| `InpStopMode` | STOP_RANGE | Opposite boundary, midpoint, or ATR distance from entry. |
| `InpStopATR` | 1.5 | Positive SL ATR multiplier. |
| `InpTargetMode` | TARGET_R | R multiple, range multiple, or session exit without price TP. |
| `InpTargetR` | 2.0 | Positive initial risk multiplier. |
| `InpTargetRange` | 2.0 | Positive original range width multiplier. |
| `InpBreakEven` | true | Move SL to actual fill price. |
| `InpBreakEvenR` | 1.0 | Positive initial R trigger. |
| `InpBreakEvenCostPoints` | 0.0 | Optional estimated cost buffer in broker points beyond the fill; nonnegative. Zero preserves the existing entry-price stop. |
| `InpPartial` | false | Enable one partial exit. |
| `InpPartialR` | 1.0 | Positive initial R trigger for partial. |
| `InpPartialPercent` | 50.0 | Percentage of original volume, strictly between 0 and 100. |
| `InpTrailing` | TRAIL_OFF | OFF, ATR, or RANGE; requires break-even enabled. |
| `InpTrailATR` | 1.0 | Positive trailing ATR distance multiplier. |
| `InpTrailRange` | 0.5 | Positive trailing range distance multiplier. |
| `InpHardExit` | true | Time close when enabled; `InpHoldLosingToSL` can defer it for a protected loser. |
| `InpExitTime` | empty | Session end by default, otherwise earlier HH:MM in each session's zone. |
| `InpHoldLosingToSL` | true | Defer EA closes while a valid SL exists and the position is losing. Risk limits still latch and block new entries; BE/SL/TP management continues. A deferred exit runs once the position is non-losing. |
| `InpSizing` | SIZE_EQUITY | `SIZE_EQUITY=0` for percentage risk; `SIZE_FIXED=1` for fixed lots. |
| `InpRiskPercent` | 0.5 | Equity percent at initial SL, greater than 0 and at most 5. |
| `InpFixedLots` | 0.01 | Positive fixed size, still normalized down and margin checked. |
| `InpMaxDailyLoss` | 0.0 | Zero disables the daily equity-loss halt and its closes; a positive value up to 100 enables the rule. Saved halts caused by this rule are cleared when disabled. |
| `InpMaxConsecutiveLosses` | 3 | Positive daily completed-loss threshold. |
| `InpDeviationPoints` | 20 | Broker-point execution deviation. |
| `InpRetries` | 2 | Additional attempts after definite transient rejection, 0–3. |
| `InpRetryDelayMs` | 200 | Delay between attempts, 0–500 ms. |
| `InpEMAFilter` | true | Long above / short below last closed higher-timeframe EMA. |
| `InpTrendTF` | H1 | Must be above signal timeframe when EMA is enabled. |
| `InpEMAPeriod` | 200 | EMA period, at least 2. |
| `InpVWAPFilter` | false | Independent session tick-volume VWAP direction filter; AND with EMA if both enabled. |
| `InpRangeFilter` | false | Require range width within closed daily ATR bounds. |
| `InpRangeMinATR` | 0.05 | Nonnegative minimum range / D1 ATR. |
| `InpRangeMaxATR` | 0.80 | Maximum ratio, strictly greater than minimum. |
| `InpVolatilityFilter` | false | Last closed D1 ATR within historical percentile band. |
| `InpVolatilityDays` | 60 | 5–1000 preceding daily ATR observations, excluding the tested observation. |
| `InpVolatilityLow` | 10 | Lower percentile, 0–100, strictly below upper. |
| `InpVolatilityHigh` | 90 | Upper percentile, 0–100. |
| `InpSpreadFilter` | true | Reject spread greater than configured points. |
| `InpMaxSpreadPoints` | 40 | Positive symbol-specific spread ceiling. |
| `InpNewsFilter` | false | High-impact news filter with manual fallback. |
| `InpNewsBeforeMinutes` | 30 | Pre-event block, 0–1440 minutes. |
| `InpNewsAfterMinutes` | 30 | Post-event block, 0–1440 minutes. |
| `InpNewsCurrencies` | empty | Symbol base/profit currencies; override with uppercase comma-separated codes such as `USD,EUR`. |
| `InpManualBlackouts` | empty | Semicolon-separated broker-time windows, described below. |
| `InpWeekdayFilter` | true | Enable individual day switches, evaluated in session-local date. |
| `InpMonday` | true | Allow Monday session. |
| `InpTuesday` | true | Allow Tuesday session. |
| `InpWednesday` | true | Allow Wednesday session. |
| `InpThursday` | true | Allow Thursday session. |
| `InpFriday` | true | Allow Friday session. |
| `InpSaturday` | false | Allow Saturday session. |
| `InpSunday` | false | Allow Sunday session. |
| `InpGapFilter` | false | Filter current broker D1 open vs preceding D1 close. |
| `InpGapMaxATR` | 0.50 | Positive maximum absolute gap / closed D1 ATR. |
| `InpVerbosity` | 1 | 0 errors/risk, 1 decisions, 2 all evaluated filter passes. |
| `InpPanel` | true | State, range lines, managed realized + floating P&L, equity change, loss streak. |
| `InpPush` | false | Send mobile trade-open/close notifications; needs terminal configuration. |
| `InpAlerts` | false | Popup trade-open/close alerts. |

At least one session must be enabled. Range end must precede entry cutoff; cutoff must be at or before session end. A custom hard exit must be after range end and at or before session end, and also ends entry eligibility. An end/cutoff time at or before start belongs to the following local calendar day. Sessions may last up to 24 hours. For clarity, remove unused sessions rather than changing their parameters during an open trade.

### News windows

Examples in broker server time:

```text
13:00-14:00;20:30-21:00
2026.10.21 13:00/2026.10.21 14:00;2026.10.22 09:00/2026.10.22 10:00
```

Daily and dated windows may be mixed. Daily windows can cross midnight, for example `23:30-00:30`. Bounds are `[start,end)`. These are complete block intervals: include the desired before/after padding yourself. They apply only when `InpNewsFilter=true` and always override a calendar allowance. Malformed windows fail initialization. If the calendar fails, any valid supplied manual schedule becomes the fallback; **you must supply a complete schedule for the tested dates**. Without one, entries stay blocked. Calendar results are cached for up to 60 seconds with an additional conservative minute at event boundaries. Calendar API times are server times ([MetaQuotes reference](https://www.mql5.com/en/docs/calendar/calendarvaluehistory)). Tester runs use manual schedules because online calendar queries are not available there.

### Diagnostic inputs

`InpSymbol` (empty = chart), `InpDate` (session-local date; time ignored), `InpZone`, `InpStart`, `InpRangeMinutes`, `InpBrokerUTCMinutes`, and `InpBrokerDST` mirror the EA. The script prints server start/end, candle count, high, low and width in price/points, or an explicit coverage error. It briefly retries history loading and makes no trades.

## Example starting configurations

These examples specify testing setups, not optimized recommendations. Select the broker's actual symbol, including any suffix.

| Setting | XAUUSD London test | EURUSD London test |
|---|---|---|
| Chart / signal | XAUUSD / M5 | EURUSD / M5 |
| Session A zone / start | ORB_LONDON / 08:00 | ORB_LONDON / 08:00 |
| End / cutoff | 17:00 / 12:00 London | 17:00 / 12:00 London |
| Session B | false | false |
| Range / risk / target | 30 min / 0.5% / 2R | 30 min / 0.5% / 2R |
| Buffer | BUFFER_ATR, 0.10 | BUFFER_ATR, 0.10 |
| Spread ceiling example | 50 points if point=0.01, i.e. 0.50 quote units | 20 points if point=0.00001, i.e. 0.00020 |
| Broker UTC / DST | Set from broker | Set from broker |

Check `SYMBOL_POINT`, tick size, contract size, minimum/step volume and observed spreads in the symbol specification. The same code handles 2/3/5-digit quotes and nontrivial tick sizes, without hard-coded pip values. A small account may legitimately produce no trades because the smallest lot exceeds the risk budget. Test New York gold separately using ORB_NEW_YORK and a deliberately chosen opening time; do not blend sessions and then tune to the combined equity curve.

## Assumptions

- Two independently enabled sessions are sufficient; each EA manages one chart symbol. No martingale, grid, averaging down, or variable risk escalation.
- “Closes above/below” means a **fresh crossing**; blocked crossings are consumed for that signal bar. Attach/restart does not replay a confirmation from before attachment. Touch mode first establishes a price baseline and can attempt at most once per signal bar per session.
- Daily volatility is the last **closed D1 ATR** against percentiles of the prior N closed D1 ATRs, with linear interpolation. VWAP uses closed M1 typical price and tick volume, a forex-compatible approximation. Gap uses broker daily candles.
- Stops/freeze violations skip entry. No automatic widening. Initial risk uses actual execution price and original order SL, which can differ from the estimate because of slippage.
- “Close all” means this chart symbol and magic's positions. Equity-loss monitoring includes the entire account's equity changes, including other activity. No unrelated positions are closed.
- Daily baseline is captured on first attach / first observed tick of each broker day and persisted. An existing baseline survives restart; absent state cannot recreate midnight equity while the EA was offline. Deposits, withdrawals, or unrelated account activity affect this equity rule.
- Positions are identified by magic and stable position ID; the original order restores SL and initial R. Trade counts and conservative crash reservations survive restart. Partial-close flags are persisted before execution; after an ambiguous result, the EA will not repeat that partial.
- Broker offset is supplied in minutes, including half-hour zones. EU and post-2007 US DST rules add one hour. London/New York and broker DST are calculated independently. Ambiguous/nonexistent London/NY wall times and sessions spanning a clock discontinuity are rejected. Broker-server times within a repeated broker hour cannot be uniquely resolved; use normal market-opening hours away from transitions.
- With target SESSION, time close is enforced even if `InpHardExit=false`. An enabled custom hard exit closes earlier. `InpHoldLosingToSL=true` defers these closes, daily/streak halt closes and recovery closes for a losing position that still has a broker SL. It can stay open overnight, across broker-day resets, until SL/TP or recovery to a non-losing exit quote. Missing/invalid quotes also defer a protected close. Both quote-based P&L and reported floating profit plus swap must be nonnegative before a deferred EA close is allowed. Daily/streak entry halts remain effective and persisted; BE/stop management continues where original risk is recoverable. With this option false, the previous immediate-close behavior is restored.

## Known limitations

- Compilation and functional assertions do not establish profitability or live broker compatibility. Requotes, outages, partial fills, spread expansion and gaps can exceed the planned loss. Stops cannot guarantee a fill at their price.
- Management and hard exits run on incoming symbol ticks. A closed market, disconnected terminal, or offline EA delays a time exit; the server SL remains active. Stop modifications are limited to one request per position per server second. Transient request retries are capped; subsequent ticks can retry a failed protective close.
- Restart recovery needs account deal/order history. If initial risk, session metadata or a mandatory SL cannot be recovered, the EA attempts to close that owned position, subject to `InpHoldLosingToSL` for a protected loser. A position missing its mandatory broker SL is still closed immediately. Preserve inputs, terminal globals and magic while a trade is open. Globals may expire after four weeks without access under MT5's rules.
- Netting symbols must be exclusively assigned to this EA. Another EA or manual trade that modifies the same netting position can change its ownership, volume and stops; magic numbers cannot isolate a shared net position. The EA refuses entries while any symbol position/pending order exists. Use distinct magics and avoid overlapping instances on one symbol.
- Ambiguous opening results (timeout, connection uncertainty or accepted-but-unconfirmed order) disable further entries for that session/date. The position ledger reconciles subsequent fills. A crash reservation may consume a trade slot even if no trade filled; this is intentionally conservative.
- Strict M1 coverage can reject otherwise tradable low-liquidity sessions. Missing indicator buffers block the filters that need them. Long history scans occur at initialization and deal events; normal tick processing uses cached session/indicator state. Closed-bar signals are evaluated on new signal bars; touch mode additionally evaluates fresh intrabar crossings.
- Broker policies that changed historically, pre-2007 dates, southern-hemisphere DST and nonstandard broker DST transitions require different settings/code. No automatic timezone detection, holiday database, exported news database or overnight financing model is included.
- The chart P&L is managed realized cash flows booked today plus current floating P&L/swap; an overnight position includes its full floating result. It differs from the account-equity daily-loss measurement. Separately booked account-level fees cannot always be attributed to a position.
- Mobile notifications/alerts are suppressed in Strategy Tester. Stop tightening and realized break-even do not reimburse spread, commissions or swap.

## Validation and walk-forward plan

The build and functional-check results are recorded in [tests/VALIDATION.md](tests/VALIDATION.md).

1. **Functional check first:** compile with zero errors/warnings; run `tests/ORB_SelfTest.mq5` as a script in an isolated terminal. It exercises actual shared functions with calendar transitions, US/EU mismatch weeks, overnight windows, exact range endpoints, missing minutes, and fresh-close signal boundaries. It makes no orders. Use the date diagnostic against broker M1 history for several normal, holiday and DST-boundary dates.
2. **Strategy Tester:** use **Every tick based on real ticks**, realistic starting equity/leverage, variable spreads, commission and execution delay. Allow adequate H1 EMA/D1 ATR warm-up. Verify both XAUUSD and a forex pair, then 3/5-digit and suffixed instruments where available. Review logs and chart fills; inspect skipped cases instead of assuming no trades is a defect.
3. **Risk/management scenarios:** verify initial SL on every entry, tiny-budget/minimum-lot refusal, margin refusal, large spread, frozen/stops-level rejection, daily-loss latch, consecutive round-trip losses, partial lot rounding, partial then full exit, trailing after actual BE, and the first tick after time exit. Exercise netting and hedging separately on demo/tester accounts. An unplanned outage and a restart after BE/partial must preserve the original R, count and partial state. Real connection failures/requotes require demo fault testing; assertions cannot emulate the broker.
4. **Pre-register the experiment:** fix symbol, one session, clock policy, news schedule, risk 0.5%, max daily loss, maximum trades, EMA period and cost model before looking at returns. Keep the final chronological 20–25% untouched. A starting design is 24 months in sample and 6 months out of sample, rolling forward by 6 months over at least 4–6 folds, then the untouched holdout.
5. **Limit optimization:** first vary only range length (15, 30, 45, 60 minutes), one buffer parameter, and target R (1.5, 2, 2.5). Avoid simultaneously searching all filter toggles, sessions, stop types and management rules. Choose stable neighboring parameter regions and reasonable trade counts, rather than the single highest profit. Keep risk controls and broker-time settings fixed.
6. **Report each forward fold:** net returns after costs, equity drawdown, completed-trade count, expectancy, exposure, adverse excursions and performance by month/session. Stress spreads/slippage, random execution delays, missing bars and adjacent parameter values. Reject settings whose apparent edge disappears under plausible costs or is concentrated in a handful of trades. Forward-demo the frozen configuration before considering any live use.

Repeatedly inspecting/tuning against a holdout turns it into training data. ORB ranges, filter thresholds and session choices are particularly easy to overfit. Separate the London and New York experiments, and record failed candidates as well as selected ones.

## Self-review

Handled: exclusive range endpoints; complete M1 coverage; weekend/holiday gaps; zero ranges; closed indicators; fresh crossings and stale bars; overnight session dates; independent US/EU DST; suffix/digit/tick/contract differences; downward volume rounding; stops/freeze and margin checks; definite vs ambiguous execution failures; capped retries; original-risk recovery; round-trip loss counting; partial-close persistence; daily halt persistence; protected chart-object cleanup.

Not fully validated without broker/demo runs: network loss during fills, manual intervention on a netting symbol, broker-specific stop/fill rules, delayed historical corrections, notifications, and a real terminal crash during a broker transaction. The walk-forward plan remains an evaluation procedure, not a performance result.

Implementation references: [CTrade](https://www.mql5.com/en/docs/standardlibrary/tradeclasses/ctrade), [account-currency SL valuation](https://www.mql5.com/en/docs/trading/ordercalcprofit), [trade return codes](https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes), [MetaEditor command-line compilation](https://www.metatrader5.com/en/metaeditor/help/beginning/integration_ide).
