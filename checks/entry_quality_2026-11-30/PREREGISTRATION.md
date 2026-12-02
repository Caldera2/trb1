# Entry quality and timing: exploratory screen

Registered before candidate runs on 30 November 2026. Prior studies examined the available dates; no new result here is an untouched validation. No threshold search or combined filter is permitted.

## Baseline and two candidates

Use the frozen 76-input per-symbol presets: EURUSD/GBPUSD/USDJPY M5, 08:00–08:30 SERVER range, 10-point breakout buffer, opposite-range-edge SL, 2R TP, BE on at 1R, 0.5% equity risk, EMA200 H1 on, max one session entry, 2% daily guard and 3-loss halt. $993 independent starting deposit per pair, 1:1000 tester leverage, historical bid/ask, real ticks, fixed 250 ms delay. The reference binary is SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` and source `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837`.

1. **Spread / stop ceiling:** retain a signal only if `(Ask-Bid)/abs(entry-initial_SL) <= 0.15` at each pre-send quote. Ask is entry for buys, Bid for sells; use the already outward-rounded range stop. Retain the absolute 40-point cap. The new research flag is false in the control and true only in this arm. It may remove noisy, costly tight-stop entries, but can reject clean breakouts, and a later crossing may replace the excluded signal.
2. **Earlier cutoff:** change only `InpCutoffA=10:00` from `12:00`; accept new entries only before 10:00 SERVER. Opening range, 17:00 exit, management and all other rules stay fixed. This tests the hypothesis that breakouts within the first 90 minutes after range completion are cleaner than later breaks. It can miss late winners and reduce sample size. The threshold is a round session duration, not selected from observed time-bin performance.

The spread/stop idea was proposed in the prior report but never tested; it is not a new discovery. Earlier cutoff is distinct from moving the opening anchor to London: it retains the validated SERVER anchor, which is not necessarily a London opening range. Do not recycle failed 20-point, GBPUSD-short, range/ATR, or VWAP filters.

## Execution, data and frozen-source parity

- Development screen: 1 July–31 December 2025 (end exclusive 1 January 2026). Entire interval already inspected in BE/SL/TP work. Preserve future 1 December 2026–31 May 2027 for a later candidate locked before that evaluation; it is not yet available in this study.
- Create a separate portable research copy. Do not close/restart the already open research terminal or the connected account terminal. The research EA adds a tester-only OnInit restriction and one spread/stop input; it cannot initialize on an account chart.
- Run the same research binary in control and candidate arms. With flag false and original cutoff, orders/deals must match the frozen reports on this exact development window for each pair before candidate conclusions are scored. Match all original inputs, bar/tick counts, deposit, delay, and complete actual tick synchronization. Stop interpreting candidates if parity fails.
- Native broker costs plus hypothetical $7 per standard lot round trip applied equally. Report both native and stressed results. The stress is not verified commission; MT5's fixed delay cannot reproduce all latency, liquidity, partial-fill or stop slippage conditions. Do not compound the extra charge inside the native backtest; it is a post-run sensitivity check.
- Reuse helper parsing only after verifying it reconciles trades to native report net and counts. No deployment.

## Preset acceptance gate

A candidate advances only if all conditions hold: full matched data and parity; at least 150 pooled baseline trades; retain at least 75% of baseline trades; pooled win rate after $7/lot stress rises at least 3 percentage points; pooled stressed net is positive and at least $25 above baseline; native relative equity drawdown is no higher for any pair; pooled average negative result after stress is no worse than baseline; and no increase in order/protection errors. A tie is not an improvement. No pair, symbol, cutoff or threshold may be discarded or tuned after results.

Report each pair and pooled independent-run arithmetic: W/L/zero, strict-positive win rate, average win/loss, expectancy, net, PF, native equity DD per pair, costs, lot totals, skip counts, and baseline losers avoided / winners missed / new replacement trades. Join comparison trades by symbol + broker session day + side. Label this signal attribution: changed compounding can change volume, and removed baseline trades are counterfactual baseline outcomes, not guaranteed money saved. Do not call summed separate accounts a shared-account portfolio or sum their drawdown percentages. Additional cost-stressed intraday equity DD is unavailable without a full equity series; report native DD and this limitation.

Describe timing, direction, range size and available spread patterns as hypotheses; EMA-blocked signals have no realized outcome. If no candidate passes, no deployment and no prospective claim of improvement. Prepare a shadow demo observation plan requiring verified loaded settings, continuous records and predeclared decisions; no automatic attachment or trading.
