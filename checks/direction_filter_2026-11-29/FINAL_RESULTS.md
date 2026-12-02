# GBPUSD Short-Entry Filter — Holdout Results

Date: 2026-11-29  
Decision: **FAIL — keep the candidate out of demo and live.**

## Test scope

- Candidate change: block new GBPUSD short entries only. All other strategy rules and the 76 frozen inputs stayed unchanged.
- Holdout dates: 2026-01-05 through 2026-06-30 (end exclusive 2026-07-01); subperiods were run as preregistered.
- Model: every tick based on real ticks, 250 ms execution delay, Headway demo commission 0, plus $7 per standard lot round-trip cost stress on both variants.
- All three symbols completed with 100% real-tick history; tester logs confirmed coverage from 2026-01-05 and synchronized history beyond the holdout end.
- The research filter build remained isolated. The connected demo/live setup was not changed.

## Portfolio comparison

| Window | Control trades / win rate | Candidate trades / win rate | After-cost net: control → candidate | Candidate minus control |
|---|---:|---:|---:|---:|
| Full Jan–Jun | 277 / 19.13% | 224 / 19.64% | −$377.79 → −$287.60 | +$90.19; win rate +0.51 pp |
| Half 1 | 137 / 18.98% | 111 / 18.02% | −$175.61 → −$156.57 | +$19.04; win rate −0.96 pp |
| Half 2 | 140 / 19.29% | 113 / 21.24% | −$207.45 → −$128.78 | +$78.67; win rate +1.95 pp |

The candidate retained 80.87% of control trades in the full window. Pair drawdown did not increase, and order-management errors did not increase. The GBPUSD-only comparison improved after-cost P&L and drawdown, but the total three-pair strategy still lost money after the cost stress.

## Why it failed the preregistered gate

- Full-window win-rate improvement was +0.51 percentage points, below the required +3 points.
- Full-window candidate after-cost net was −$287.60, below the required positive net.
- Half 1 candidate win rate fell from 18.98% to 18.02%, violating the rule that it not be lower in either subperiod.

The other checks passed: minimum sample size, trade retention, drawdown, order errors, matched history, and control/candidate parity.

## Next step

Do not apply this filter. Treat this result as a failed research candidate, not permission to tune against this holdout. Any new filter needs a new untouched period and a preregistered pass rule before looking at its results.

Authoritative scorecard: `summary.json`. Per-symbol reports and trade rows are in `study/full`, `study/half1`, and `study/half2`.
