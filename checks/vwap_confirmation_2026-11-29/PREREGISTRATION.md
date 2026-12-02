# Preregistered ORB VWAP confirmation test

Registered 2026-11-29 before running this candidate on its holdout period.

## Candidate and hypothesis

Test one entry filter: enable the frozen EA's existing `InpVWAPFilter` for all three validated pairs. A long signal is allowed only when its closed signal price is above the session's M1 tick-volume VWAP; a short signal is allowed only when it is below. This tests whether directional acceptance relative to the opening-session VWAP filters weak ORB breaks.

The only changed input is `InpVWAPFilter` (`false` in control, `true` in candidate). Use the same frozen `ORB_EA.ex5` in both arms. Do not edit or compile production source. Do not touch the connected demo terminal or live account.

## Fresh period

Use Headway-Demo ticks for 2025-01-06 through 2025-06-30, with the end date exclusive `2025.07.01`. Split stability checks into `2025.01.06–2025.04.01` and `2025.04.01–2025.07.01`, each end-exclusive. A scan of saved tester configurations and registered study plans found no test on these dates. The terminal has 2025 minute-bar history; actual real-tick coverage must still be proven by the native Tester Journal. If it cannot cover the locked interval, score no strategy result and do not substitute dates.

## Test setup and costs

- EURUSD, GBPUSD and USDJPY, each as a separate MT5 run.
- Frozen per-pair validated preset, 993 USD deposit per run, 0.5% risk and all other inputs unchanged.
- M5, Every tick based on real ticks, 250 ms execution delay, original spread/swap/commission model.
- Apply an additional 7 USD per standard lot round-trip cost stress to each completed trade. Count a win only when net profit remains positive after this stress.
- Require 100% History Quality, complete native tick coverage across the requested dates, identical control/candidate bar and tick counts, at least 3,000 bars per pair in the full period and at least 1,200 per pair in each half.

## Pass criteria, fixed before results

The candidate passes only if every condition is met:

1. At least 150 pooled control trades in the full period; candidate retains at least 75% of control trades in the full period and both halves.
2. The pooled cost-adjusted win rate improves by at least 3 percentage points in the full period, and is not lower in either half. In the full period, at least two of three pairs improve, and no pair declines by more than 2 percentage points.
3. Candidate pooled net after cost stress is positive and at least 25 USD higher than control in the full period; it is not lower than control in either half.
4. Candidate native relative equity drawdown does not increase for any pair in the full period or either half.
5. Candidate does not increase order-management errors, rejected orders, invalid stops, or data-coverage failures.
6. Native tester settings confirm that `InpVWAPFilter` is the only input difference and every A/B pair has matching tick/bar counts and complete tick coverage.

Any failed criterion rejects the candidate. No threshold or date may be changed after results are viewed. Even a pass would be research evidence only; demo staging would require a separate explicit decision.

## Amendment recorded before any strategy result

The first EURUSD control attempt on 2026-11-29 ended before the strategy ran. Headway disconnected during the preliminary M1 download after 90%; the native tester logged a history timeout and “no history data.” That attempt is preserved and unscored. One retry of the exact same test is allowed after reauthorization. No symbol, date, input, cost assumption, pass threshold, or strategy result is changed. If the retry also fails, mark the study inconclusive; do not substitute dates.

## User-directed additional retry

The first retry also failed before strategy testing: the tick download reached 60%, then Headway disconnected and MT5 canceled the download. On 2026-11-29 the user explicitly requested another retry. One additional attempt of the same EURUSD control case and exact date range is permitted. Both earlier attempts remain preserved and unscored. No other setting, criterion, or date changes. If this attempt fails, the study remains inconclusive; do not substitute dates.

On 2026-11-30, after the additional attempt also failed during the tick download, the user asked to complete the history download and comparison. Permit one further exact retry of the EURUSD control after the session guard permits a launch. Preserve all earlier attempts; retain the original dates, strategy inputs, cost assumptions, and pass criteria.

