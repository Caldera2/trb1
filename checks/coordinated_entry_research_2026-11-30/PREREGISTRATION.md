# Coordinated entry research: candle quality and closed H1 EMA slope

Registered 30 November 2026 before candidate testing. The two hypotheses were proposed in the earlier ORB review but have not been tested in the project records reviewed. No combined filter or parameter search is allowed.

## Chat responsibilities

“Build MT5 ORB Expert Advisor” owns this folder and its new portable tester copy. “Enable the bot to open trades” acknowledged the ownership notice and will independently review existing evidence and comparison validity without tests or shared-file edits. Messages were exchanged using Codex chat coordination tools. Existing shared MT5 research and account terminals will not be closed, restarted or reused. Production source, README, includes, presets, account/chart settings and risk remain untouched.

## Frozen comparison and two candidates

All three pairs EURUSD, GBPUSD, USDJPY use their frozen 76-input presets: M5 closed-candle breakout, SERVER 08:00–08:30 range, cutoff 12:00, opposite-range-edge SL, 2R TP, 1R BE, 0.5% equity risk, H1 EMA200 price-direction filter on, spread cap 40 points, one entry per session, daily guard 2%, consecutive-loss halt 3, 17:00 exit. Per-pair deposit $993, leverage 1:1000, real ticks, 250ms delay. Reference source SHA-256 `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837`, binary `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`.

1. **Completed signal-candle quality:** allow a long only when the just-completed M5 candle has bullish body, `abs(close-open)/(high-low) >= 0.50`, and `(close-low)/(high-low) >= 0.75`. A short requires bearish body, the same body fraction, and close location <=0.25. Reject zero/invalid range. Floating ratio comparisons allow 1e-10 numerical tolerance at the two inclusive boundaries. Use only candle 1, which has already closed; candle 0 is never a feature. This may remove indecisive/wick-driven breaks but can reject winning reversals and strong follow-through after weak initial candles.
2. **Closed H1 EMA200 slope agreement:** retain the original price-versus-EMA filter, additionally require `direction * (EMA200_H1[1]-EMA200_H1[4]) > 0`. These are the last completed H1 bar and the bar three completed H1 bars earlier; equal slope fails. Missing history/indicator values cause a logged rejection in this arm, not a substitute timeframe. A rising/falling EMA may exclude flat or opposing trends, but lags reversals, can miss good countertrend entries, and may largely duplicate the current trend filter.

Each candidate is tested alone. The research source is a separate frozen-source copy with two default-false flags, a tester-only initialization guard, and diagnostic feature logs. With both flags false it must reproduce frozen normalized orders and deals for each pair before candidate results are interpreted. Production worktree BE cost-buffer changes are preserved and are not part of this experiment. Changing a filter can admit a later eligible crossing after a rejection; native tests must include that replacement behavior rather than merely delete baseline losers.

## Data and costs

Development: 1 July–31 December 2025, end-exclusive 1 January 2026. All these dates were previously examined, so every result is exploratory. Future 1 December 2026–31 May 2027 remains reserved for final evaluation of a separately locked candidate when available; no newly observed/used dates are relabelled untouched.

Historical broker Bid/Ask and native swap/commission are retained. Report a second sensitivity result subtracting a hypothetical $7 per round-trip standard lot from each native completed trade. This is not a verified commission schedule or a full adverse-execution simulation; native equity compounds before that hypothetical fee, and extra-cost intraday equity drawdown is unavailable without a full tick equity series. Report native per-pair relative equity DD and do not sum separate-account drawdowns or call separate account totals a portfolio.

Require exact original inputs (plus the declared research flags), 100% reported history quality, complete native tick synchronization, same bar/tick totals within each pair, identical delay and deposits, and strict order/deal parity of the false-flag research control against the frozen reports. No model/date substitution after a download failure. Preserve incomplete runs unscored.

## Acceptance gate, fixed before results

Each candidate must meet every condition: at least 150 pooled control trades; retain at least 75% of control trades; stressed win rate improves by at least 3 percentage points; positive pooled stressed net at least $25 above control; no pair's native relative equity DD increases; pooled average negative P/L after stress is no worse than control; no increase in order/protection or data-feature failures; and full history/parity checks pass. Missing/incomplete evidence is inconclusive. A small winning subset does not pass. No threshold, risk, symbol or period is tuned after outcomes.

Report all arms, including failures, by pair and pooled independent-run arithmetic: W/L/zero, WR, average win/loss, expectancy, native and stressed net/PF, native DD, lot totals, skips, baseline losses absent, baseline winners missed and replacement signals. Match signals by symbol + side + exact broker entry time; changed sizing/compounding is disclosed. Rejected signals without actual outcomes remain unknown. Feature diagnostics record only information available at the eligible signal. No deployment follows from a development-screen pass.
