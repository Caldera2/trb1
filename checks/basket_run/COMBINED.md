# Combined basket reconstruction

<!-- crypto-addendum -->
**Crypto classification: research only, not tradable on this account.** Current BTCUSD, ETHUSD and SOLUSD modes are CLOSEONLY. Default ETH/SOL runs stopped at spread filtering; the separately authorized ETH spread-off diagnostic reached the tester and all 120 requests were rejected with 10044. No crypto entry was allowed in that diagnostic. See [close-only review](CRYPTO_REVIEW.md).

## Separate portfolio scopes

| Portfolio quantity | Forex-only: three pairs | All six: hypothetical |
| --- | --- | --- |
| Saved baseline trades | 137 | 137 observed in available subset; BTCUSD unknown |
| Measured peak original entry-SL risk | $14.90 / 1.500% of $993 | Not reconstructable for all six; available-subset peak is $14.90 |
| Maximum reconstructed equity drawdown | $88.01 / 8.270% | Unknown for complete six-symbol basket |
| Worst realized broker day | 2026-09-10: $-14.91 | Unknown for complete six-symbol basket |
| Shared 2% daily-equity breaches | None in saved-trade quote replay | Cannot determine with missing BTC history |
| Nominal simultaneous 0.5% positions at fixed $993 | 3 × $4.965 = $14.895 (1.5%) | 6 × $4.965 = $29.79 (3.0%) |

Nominal simultaneous-position arithmetic is a stress illustration, not a measured reconstruction or a hard ceiling: the sizing precision defect, changing equity, execution and costs can make actual risk differ. Diagnostic requests are excluded from both frozen-baseline analyses.

<!-- end-crypto-addendum -->

**STOPPED: sizing precision defect found in read-only calculations.** SOLUSD illustration: $4.965 budget, 1.65 lots selected from the minimum-volume estimate, but native full-volume SL loss $6.27. Crypto native runs placed no orders. Further native testing stopped; EA source/defaults/binary remain unchanged. See [reproduction and evidence](BUG_REPORT.md). The reconstruction below analyzes already-saved trades only.

All six exact symbols were retained with frozen inputs. Completed native runs: EURUSD, GBPUSD, USDJPY, ETHUSD, SOLUSD. History-preparation exclusions: BTCUSD. Exclusions have attempted settings and native failure logs, with no HTML or simulated results. This is **a reconstruction of available saved trades, not a simultaneous MT5 portfolio test**. Excluded symbols have unknown exposure, returns and correlation; they are not flat-return observations.

| Symbol | Trades | Skips EMA/spread/minlot/weekday/other | Lots | Mechanics |
| --- | --- | --- | --- | --- |
| EURUSD | 47 | 72 / 0 / 0 / 0 / 0 | 0.04–0.13 | PASS observed mechanics |
| GBPUSD | 49 | 66 / 2 / 0 / 0 / 0 | 0.02–0.10 | PASS observed mechanics; hard exit not exercised |
| USDJPY | 41 | 74 / 0 / 0 / 0 / 0 | 0.02–0.14 | PASS observed mechanics |
| BTCUSD | n/a | n/a | n/a | EXCLUDED: history preparation failed |
| ETHUSD | 0 | 0 / 204 / 0 / 32 / 0 | none | NOT EXERCISED: zero trades; sizing arithmetic FAIL |
| SOLUSD | 0 | 0 / 167 / 0 / 30 / 0 | none | NOT EXERCISED: zero trades; sizing arithmetic FAIL |

| Symbol | Opening SL/TP | 2R | BE | 17:00 exit | Cutoff / single entry | Execution errors | Minimum lot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| EURUSD | PASS | PASS | PASS (23 moves) | PASS (2) | PASS | PASS | 0 safe blocks |
| GBPUSD | PASS | PASS | PASS (22 moves) | NOT EXERCISED | PASS | PASS | 0 safe blocks |
| USDJPY | PASS | PASS | PASS (23 moves) | PASS (2) | PASS | PASS | 0 safe blocks |
| BTCUSD | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE | UNAVAILABLE |
| ETHUSD | NOT EXERCISED | NOT EXERCISED | NOT EXERCISED | NOT EXERCISED | NOT EXERCISED | PASS | 0 safe blocks |
| SOLUSD | NOT EXERCISED | NOT EXERCISED | NOT EXERCISED | NOT EXERCISED | NOT EXERCISED | PASS | 0 safe blocks |

## Forex-only saved-trade reconstruction

Concurrent positions occurred on 47 broker dates. Peak sum of **original entry-to-SL risk held until close**: **$14.90, 1.500% of $993**, at 2026-09-23 08:50:01.518; EURUSD,GBPUSD,USDJPY. This metric keeps original risk after BE because the request specifies SL risk at entry. It excludes fees, slippage and gaps.

| Position at peak | Side | Lots | Initial SL risk USD |
| --- | --- | --- | --- |
| USDJPY | buy | 0.11 | 4.9564 |
| GBPUSD | sell | 0.1 | 4.9000 |
| EURUSD | sell | 0.09 | 5.0400 |

All concurrent dates (full event timeline in `combined_risk_events.csv`):

| Broker date | Overlapping sets |
| --- | --- |
| 2026-07-23 | GBPUSD + USDJPY |
| 2026-07-27 | EURUSD + GBPUSD |
| 2026-07-29 | EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-07-30 | GBPUSD + USDJPY |
| 2026-07-31 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-08-03 | EURUSD + GBPUSD |
| 2026-08-04 | EURUSD + GBPUSD |
| 2026-08-05 | EURUSD + USDJPY |
| 2026-08-06 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; GBPUSD + USDJPY |
| 2026-08-07 | GBPUSD + USDJPY |
| 2026-08-10 | EURUSD + GBPUSD |
| 2026-08-11 | GBPUSD + USDJPY |
| 2026-08-12 | EURUSD + GBPUSD |
| 2026-08-13 | EURUSD + USDJPY |
| 2026-08-14 | EURUSD + GBPUSD |
| 2026-08-17 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; GBPUSD + USDJPY |
| 2026-08-19 | EURUSD + GBPUSD |
| 2026-08-20 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-08-21 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-08-25 | EURUSD + USDJPY; GBPUSD + USDJPY |
| 2026-08-26 | EURUSD + USDJPY |
| 2026-08-31 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-09-01 | EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY; GBPUSD + USDJPY |
| 2026-09-02 | EURUSD + GBPUSD |
| 2026-09-03 | GBPUSD + USDJPY |
| 2026-09-04 | EURUSD + USDJPY |
| 2026-09-09 | EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY; GBPUSD + USDJPY |
| 2026-09-10 | EURUSD + GBPUSD |
| 2026-09-11 | EURUSD + USDJPY |
| 2026-09-14 | EURUSD + GBPUSD |
| 2026-09-16 | EURUSD + GBPUSD |
| 2026-09-18 | EURUSD + GBPUSD; EURUSD + USDJPY |
| 2026-09-21 | EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-09-22 | EURUSD + GBPUSD; EURUSD + GBPUSD + USDJPY; GBPUSD + USDJPY |
| 2026-09-23 | EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY; GBPUSD + USDJPY |
| 2026-09-24 | EURUSD + GBPUSD + USDJPY; EURUSD + USDJPY |
| 2026-09-28 | EURUSD + GBPUSD |
| 2026-09-29 | EURUSD + GBPUSD |
| 2026-10-06 | EURUSD + GBPUSD |
| 2026-10-07 | EURUSD + GBPUSD |
| 2026-10-08 | EURUSD + USDJPY |
| 2026-10-09 | EURUSD + USDJPY |
| 2026-10-12 | EURUSD + USDJPY; GBPUSD + USDJPY |
| 2026-10-14 | EURUSD + USDJPY |
| 2026-10-15 | EURUSD + GBPUSD |
| 2026-10-16 | EURUSD + GBPUSD |
| 2026-10-20 | GBPUSD + USDJPY |

Full-basket forex/crypto overlap and BTC/ETH/SOL same-direction frequencies are **not assessable** because crypto history exclusions leave missing exposures. Empty sets in the replay JSON describe available saved trades only; they are not measured zero correlation or flat crypto returns. Same-calendar-day crypto positions, where observed, are retained in `crypto_same_calendar_day_positions`.

Forex USD direction while concurrently open: two or more positions aligned long USD on 22 dates and short USD on 19 dates. All three aligned long USD on 7 dates, short USD on 6 dates; mixed USD directions occurred on 7 dates. Date sets may overlap if different intervals on a day differ. EURUSD/GBPUSD buys count as short USD, USDJPY buys as long USD; sells reverse that. Full date lists and net entry-price USD-leg notionals are saved in `combined_results.json`/`combined_risk_events.csv`. These are directional/notional descriptions, not reliable hedge offsets; aggregate SL risk remains a sum without netting.

Quote replay marks saved positions with broker bid/ask ticks, converting JPY P&L with contemporaneous USDJPY bid/ask. It aggregates realized net deals and floating P&L from a single $993 starting balance. It retains each standalone run's actual lots and admission decisions. Equity events: 1,197,269; exact saved replay events in compressed `combined_equity_tick_events.npz`, readable one-minute curve in `combined_equity_minute.csv`.

![Forex-only reconstructed equity and drawdown](forex_equity.png)

Reference-only reconstructed final equity $1,077.95, net $84.95; maximum tick-replay equity drawdown $88.01 (8.270% at that dollar drawdown); maximum percentage drawdown 8.270%. Worst realized broker day: 2026-09-10, $-14.91. Worst intraday loss from day-start baseline: 2026-09-10, $14.91, 1.492%. Daily ledger: `combined_daily.csv`.

No shared 2% daily-equity threshold breach occurred in this available-trade quote replay. This is not an execution test of an account-wide guard. Exclusions prevent a conclusion for the complete six-symbol basket.

The installed daily guard reads whole-account equity but has separate instance baselines/latches and closes only owned symbol/magic exposure. Consecutive-loss counts are per instance/current broker day. Neither `InpPortfolioRiskCapPercent` nor `InpAccountWideDailyLoss` exists in this build; neither was enabled or tested. See `CODE_REVIEW.md` for exact scope.

| Hypothetical cap % of reconstructed equity | Original-timeline candidate entries over cap |
| --- | --- |
| 0.5 | 60 |
| 1.0 | 10 |
| 1.5 | 0 |
| 2.0 | 0 |

These snapshot checks sum existing entry-to-current-SL loss (zero after a recorded BE move) plus the new trade's initial risk. Existing JPY risk is held at its entry conversion, so cap amounts are estimates rather than a rerun of MT5 account-currency risk calculations. They do not remove trades and recompute later equity/admission. Candidate details are in `combined_results.json`.

For a separately implemented demo guard, use **1.0% aggregate entry-to-current-SL risk** as a conservative operational starting cap: approximately two 0.5% exposures, with the measured over-cap entries above showing its effect on this timeline. This is a proposed test constraint, not an optimal or guaranteed-safe investment allocation. Keep it disabled/absent in this frozen validation. A future guard needs an atomic shared reservation, all account positions regardless of magic if that is the chosen scope, and a clearly shared day baseline/latch. Losses can exceed SL estimates. [FCA evidence on leverage and client losses](https://www.fca.org.uk/publication/policy/ps19-18.pdf) supports caution about aggregate exposure; it does not establish a particular cap percentage.

Limitations:

- Native report entry/exit timestamps have second resolution; entry quote matched, exit first matching fill quote in reported second; documented fallbacks where no match exists.
- Other positions are marked to their last recorded quote; a quote replay is not a simultaneous MT5 multi-symbol execution test.
- Each standalone run sized from its own evolving $993 equity. A real shared account would produce different volumes, margin, daily baselines and possibly different admitted trades.
- Cap counts evaluate the original timeline using entry SL loss and zero remaining entry loss after a recorded BE; they do not resimulate after rejecting a trade. Exact cap ordering can depend on concurrent request timing.
- Actual stop losses can exceed initial SL risk through gaps, slippage and charges. Cap recommendation is a demo test constraint, not a guarantee.
- Exit-quote matching fallback count: 0; all cases listed in `combined_results.json`.
- Crypto trading permissions currently CLOSEONLY; these results do not authorize deployment of six trading instances.


<!-- crypto-addendum -->
## All six — hypothetical, incomplete

The fixed basket remains EURUSD, GBPUSD, USDJPY, BTCUSD, ETHUSD and SOLUSD. Crypto results are **research only, not tradable on this account**. ETHUSD/SOLUSD supplied no baseline positions under the frozen spread cap; BTCUSD supplied no completed run. Consequently the observed available-subset curve equals the forex curve, but full six-symbol equity, drawdown, peak risk and daily-limit breaches are unknown. BTCUSD must not be assigned a fabricated zero return.

The nominal six-position stress assumes all six simultaneously risk exactly 0.5% of one fixed $993 equity: $29.79, or 3.0%, versus the three-forex nominal $14.895, or 1.5%. It is not what these runs produced, does not establish admissible trades, and is not an enforced bound while sizing/portfolio guards are unresolved. Crypto same-direction exposure and forex/crypto correlation cannot be estimated from unfilled/rejected requests.

Do not merge the optional ETH spread-off diagnostic into the frozen portfolio. It proves close-only rejection on ETH, with zero accepted entries, and uses a different filter setting. Recheck all three crypto trade modes before a future demo starts; keep their identities and parameters fixed if permissions change. The two missing shared guard inputs remain absent. No six-chart deployment occurred.
<!-- end-crypto-addendum -->
