# EURUSD verification — 21 October 2026

**The final EURUSD build passed the observed sizing and trade-management checks.** It opened **47 trades** with percentage-risk sizing on a **$993 tester deposit**, with no minimum-lot blocks. All 47 opening orders had correct opposite-range SLs and exact 2R TPs; all 23 positions reaching 1R moved to BE once; both positions still open at the hard exit closed on the first available 17:00 tick.

One session was correctly skipped because the opening window had only 29 M1 bars. A small exact-1R floating-point issue found by the forex audit was fixed, together with the requested close logging/comment gaps. All **76 input defaults remain unchanged**. Real terminal-outage recovery and live broker execution remain unverified.

## Use these final files

- **[Final native MT5 report](EURUSD_final_report.htm)** — EURUSD, risk sizing `InpSizing=0`, $993 deposit, verbosity 2.
- [Final full EA Journal](EA_final_Journal.txt), [raw final agent log](EURUSD_final_agent.log), [tester Journal](EURUSD_final_tester.log).
- [Orders](orders.csv), [Deals](deals.csv), [all per-trade sizing/mechanics checks](trade_audit.csv), [ten sample trades](sample_trades.csv).
- [Changelog](CHANGELOG.md), [forex code review with line references](FOREX_CODE_REVIEW.md), [restart review and manual procedures](RESTART_REVIEW.md), [2–4 week frozen demo checklist](FORWARD_TEST_CHECKLIST.md).
- Complete updated sources remain in the project root: [ORB_EA.mq5](../../ORB_EA.mq5), [ORB_Common.mqh](../../ORB_Common.mqh), [ORB_Range_Check.mq5](../../ORB_Range_Check.mq5). Their installed build is identified by [final_build_manifest.json](final_build_manifest.json).
- [Complete production source/build archive](ORB_validated_build.zip), including the shared include, matching `.ex5` files, input preset, installation notes and hashes. [Compiler result summary](compile_summary.json).

The earlier `EURUSD_report.htm`/`EURUSD_agent.log` are preserved first-build artifacts. The final report above follows the exact-R precision correction. Its trade count and recorded P/L were unchanged. No inputs were fitted to the observed results.

## Requested one-week XAUUSD confirmation

Before making the EURUSD-stage changes, the requested **12–16 October inclusive** visual test ran with **`InpSizing=1`, fixed 0.01 lots, verbosity 2 and all default EMA/spread/weekday filters on**. It produced **3 trades**, **2 BE modifications**, **0 hard-time exits**, and no execution errors, using 100% real-tick history. The earlier five sizing rejection events were repeated crossings over three distinct trading days; the one-trade limit prevents five fills from those events.

[Gold-week report](xau_week_confirmation/report.htm), [Orders](xau_week_confirmation/orders.csv), [Deals](xau_week_confirmation/deals.csv), [EA Journal](xau_week_confirmation/EA_Journal.txt). This is a separate fixed-lot mechanics test; its sizing mode is intentionally different from the EURUSD risk-sizing run.

The 10-point buffer belongs to entry confirmation. The frozen default range stop is the exact opposite boundary, without an extra buffer. The gold-week October 14 SL was therefore **4165.95**, not 4166.05.

## EURUSD configuration and coverage

| Setting | Actual value |
|---|---|
| Included broker dates | **22 July–20 October 2026** |
| Tester date fields | 2026.07.22 to 2026.10.21, end exclusive to include October 20 |
| Symbol / timeframe / model | EURUSD / M5 / Every tick based on real ticks |
| History quality / processed ticks | **100% real ticks / 6,803,321** |
| Generated M5 bars | 18,706 |
| Trading days / completed ranges | **65 / 64** |
| Deposit / currency / leverage | **993.00 / USD / 1:1000** |
| Sizing / risk | **SIZE_EQUITY=0 / 0.5%** |
| Verbosity | **2**, the sole input difference from source defaults |
| Remaining 75 inputs | Match their source defaults |
| Session / range / cutoff / hard exit | Broker 08:00 / 30 minutes / 12:00 / 17:00 |
| Trend / spread / weekday filters | Default settings, enabled |

The tester synchronized real ticks from July 22 through October 20 before execution. The native report confirms their quality. [Independent broker D1 date count](broker_trading_dates.json). This quality measure does not imply that every minute has a recorded tick.

## Per-item verification

| Item | Result | Evidence |
|---|---|---|
| Percentage-risk lots round down within budget | **PASS 47/47** | Actual fill/SL, entry equity, broker contract size and volume step independently reconstruct each lot size. |
| Minimum-lot blocks | **PASS: 0** | None in the final Journal; no volume was rounded up. |
| SL/TP on opening orders | **PASS 47/47** | Native Orders matched with actual Deals fills. |
| Opposite-boundary SL and exact 2R TP | **PASS 47/47** | Decimal-price calculation against the day's range extrema. |
| Fresh closed M5 crossing | **PASS 47/47** | Independent current/previous closed M5 candles and 10-point buffer. |
| Break-even after 1R, once, never loosening | **PASS 23/23 eligible trades** | Full position-lifetime quote review; first qualifying Bid/Ask tick matches the successful modification's logged second. Other 24 trades did not reach 1R before exit. |
| Hard time exit | **PASS 2/2 due positions** | September 1 and October 12, both at 17:00:00, both with first-available-tick fill and `ORB|TIMEEXIT`. |
| No entries at/after 12:00 | **PASS** | All native entry timestamps precede cutoff. |
| No second entry in a session or overlapping position | **PASS** | Each of the 47 opening session tags occurs once; Deals reconstruct 47 complete nonoverlapping positions. |
| Execution errors / rejected modifications / failure retcodes | **PASS: 0 found** | Final raw agent Journal. |
| Daily-loss/streak closes in the production run | **NOT EXERCISED: 0 / 0** | No natural guard-triggered closes occurred. Separate synthetic-latch tests verify restoration and close tags. |
| Actual retained-state Windows/MT5 outage | **NOT VERIFIED** | Manual procedures supplied; the recovery simulation is not a live terminal restart. |

The audit examined **394,216 recorded ticks** over the 47 positions' lifetimes, plus their confirmation candles. [Machine-readable assertions/results](audit_results.json). Native exports contain **94 orders**, **94 trading deals**, and an additional initial-deposit row in the Deals CSV.

## Skipped setups and trade count

| Logged reason/category | Count |
|---|---:|
| Minimum-lot/sizing | **0** |
| EMA | **72** |
| Spread | **0** |
| Other: incomplete opening-range M1 coverage | **1 session** |

There were 47 traded days, 17 completed-range days without a fill that had logged EMA rejections, and one incomplete-range day. Rejection counts are events, not unique days. [All 18 no-entry dates](nontrading_days.json).

On **8 September**, the 08:02 minute has **zero recorded EURUSD ticks**. The 30-minute window has 1,192 ticks overall but only 29 M1 candles. The standalone diagnostic and EA both reject it under the frozen complete-minute requirement. The six M5 bars still have matching extrema, but that does not satisfy the M1 coverage rule. No bar was invented and no range rule was relaxed. [Quote/minute audit](ranges/data_gap_check.json).

## Range diagnostic results

The installed script ran from Navigator with explicit EURUSD, 30 minutes, broker standard offset 120 and EU DST. Printed extrema were compared against independent broker M1/M5 exports.

| Date | Zone / local start | Broker window | High | Low | Result |
|---|---|---|---:|---:|---|
| 6 March | SERVER 08:00 | 08:00–08:30 | 1.16090 | 1.16017 | Match |
| 9 March | SERVER 08:00 | 08:00–08:30 | 1.15686 | 1.15512 | Match |
| 22 July | SERVER 08:00 | 08:00–08:30 | 1.14095 | 1.14069 | Match |
| 20 August | SERVER 08:00 | 08:00–08:30 | 1.16775 | 1.16731 | Match |
| 15 September | SERVER 08:00 | 08:00–08:30 | 1.15375 | 1.15340 | Match |
| 20 October | SERVER 08:00 | 08:00–08:30 | 1.12344 | 1.12317 | Match |
| 6 March | NEW_YORK 09:30 | 16:30–17:00 | 1.15737 | 1.15531 | Match |
| 9 March | NEW_YORK 09:30 | 15:30–16:00 | 1.15871 | 1.15698 | Match |
| 8 September | SERVER 08:00 | 08:00–08:30 | — | — | Expected rejection: 29/30 M1 bars |

The July–October backtest period contains no US DST transition. March 6/9 were added outside that period to straddle the March 8 US change; the New York diagnostic moves one hour in broker time while the broker remains on standard time. There were **no extrema mismatches in the eight complete windows**.

[Actual diagnostic Experts output](ranges/diagnostic_experts.log), [verified comparisons](ranges/verified_ranges.json), and the individual M1/M5 CSV files under [ranges](ranges/).

## Lot distribution and ten sample trades

Initial dollar SL risk ranged from **$4.35 to $5.06**, always within 0.5% of each trade's actual entry equity. As equity changes, the budget changes; it is not $4.965 for every later trade. Intended budget excludes fees/gaps/fill differences. The "actual initial SL risk" column below is loss at the original SL using actual entry fill and volume, not the eventual realized P/L.

| Lots | Trades |
|---:|---:|
| 0.04 | 3 |
| 0.05 | 7 |
| 0.06 | 3 |
| 0.07 | 9 |
| 0.08 | 10 |
| 0.09 | 5 |
| 0.10 | 3 |
| 0.11 | 5 |
| 0.12 | 1 |
| 0.13 | 1 |

| Date | Side | Entry | SL | TP | SL pips | Intended budget $ | Initial SL risk $ | Exit reason |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 2026-07-27 | buy | 1.14098 | 1.14011 | 1.14272 | 8.7 | 4.96500 | 4.35 | Initial SL |
| 2026-07-29 | sell | 1.13949 | 1.14010 | 1.13827 | 6.1 | 4.94325 | 4.88 | TP |
| 2026-07-31 | buy | 1.15101 | 1.15034 | 1.15235 | 6.7 | 4.99245 | 4.69 | BE stop |
| 2026-08-03 | buy | 1.15362 | 1.15297 | 1.15492 | 6.5 | 4.99245 | 4.55 | Initial SL |
| 2026-08-04 | buy | 1.15112 | 1.15047 | 1.15242 | 6.5 | 4.96900 | 4.55 | Initial SL |
| 2026-08-05 | buy | 1.15386 | 1.15296 | 1.15566 | 9.0 | 4.94590 | 4.50 | Initial SL |
| 2026-08-06 | buy | 1.15492 | 1.15425 | 1.15626 | 6.7 | 4.92340 | 4.69 | Initial SL |
| 2026-08-10 | buy | 1.15535 | 1.15480 | 1.15645 | 5.5 | 4.89995 | 4.40 | BE stop |
| 2026-09-01 | sell | 1.16020 | 1.16091 | 1.15878 | 7.1 | 5.04015 | 4.97 | ORB|TIMEEXIT |
| 2026-10-12 | sell | 1.11945 | 1.12066 | 1.11703 | 12.1 | 5.15525 | 4.84 | ORB|TIMEEXIT |

The sample is the first eight trades plus both time exits, chosen for mechanics visibility. The full [sample CSV](sample_trades.csv) also includes lot size, exact entry/exit times, order IDs, original SL/TP, first-1R quotes and realized P/L. All times are broker-server labels.

## Logging, restart and build checks

- Final close logs show reason, position ID, entry, exit fill, lots and threshold. Both production time-exit deal comments are `ORB|TIMEEXIT`.
- The self-test passed **54 checks, 0 failures**, including the former 38 tests, forex exact-R/one-tick-below regression cases, close comments and threshold context. [Actual self-test output](tests/forex_selftest.log).
- The recovery harness passed **68 checks, 0 failures**. It covered mid-range re-init, open positions before/after BE, missing position R/exit cache after BE, closed-session count, saved daily/streak latch, and the next-day reset. Its halt latches were explicitly synthetic; its close requests and resulting comments were real tester actions. [Recovery details](RESTART_REVIEW.md), [actual log](tests/recovery_agent.log), [tagged Deals](tests/tagged_close_deals.json).
- EA, diagnostic, forex self-test and recovery harness compiled with **0 errors / 0 warnings**. [Final compiler logs](compile/final/). The updated production source/`.ex5` were installed and compared by hash.

The default one-trade-per-day/single-session setup cannot naturally reach three same-day losing trades, because the consecutive-loss count resets each broker day. This guard is redundant in that default configuration; its rules were preserved. Retained terminal globals and broker history are required for normal recovery. If the daily baseline/halt cache is lost, earlier account-wide equity and transient breaches cannot be fully reconstructed. See the explicit limits in the restart review.

## Recorded P/L — not used for strategy selection

| Native field | Value |
|---|---:|
| Net P/L / final tester balance | +50.15 USD / 1,043.15 USD |
| Profit factor | 1.44 |
| Winning / losing trades | 21 / 26 |
| Win rate | 44.68% |
| Average win / average loss | 7.85 USD / -4.41 USD |
| Maximum equity drawdown | 46.58 USD (4.50%) |

No conclusion about profitability was drawn from these figures. No risk/strategy inputs were optimized.

## Still unverified and next stage

Real broker fills outside the tester, requotes, network/power interruption, true terminal-process restart, notification delivery, news-calendar behavior, nonzero freeze-level execution, netting execution, and a full USDJPY backtest were not verified. Partial exits and trailing execution were off in the production run. Natural daily-loss/streak threshold activation did not occur in that run.

Use the [2–4 week frozen demo checklist](FORWARD_TEST_CHECKLIST.md) and the manual retained-state restart procedures. No live-chart EA activation or live order was performed by this work. The [actual account check](account_after_validation.json) confirmed **994.04 USD** balance/equity, **zero open positions** and **zero pending orders**, separately from the $993 tester deposit. MT5's tester was restored to production `ORB_EA`, EURUSD, $993 and the requested percentage-risk preset with verbosity 2, without starting another test. [Restored inputs screenshot](production_preset_restored.png).
