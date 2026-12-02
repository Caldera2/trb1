# Initial SL / TP and break-even screen

**Preregistered:** 30 November 2026, Africa/Lagos. All rules and decision criteria below are fixed before these tester runs.

## Question and scope

Screen two built-in, configurable order-management alternatives against the frozen ORB configuration, alongside the already-tested BE levels. This is exploratory development research on previously inspected dates; it is not an untouched final evaluation. No source code or connected account setting is changed for these runs.

## Exact variants

Control uses the opposite opening-range edge plus the existing 10-point buffer (`InpStopMode=0`), a 2R target (`InpTargetMode=0`, `InpTargetR=2.0`), and BE at 0.5R, 1R, or 1.5R. The matching control reports for those BE levels already exist in the 30 November break-even study and will be reused after verifying settings, dates, bars/ticks, build hash, and execution delay.

Only these two SL/TP alternatives will be screened:

1. **Midpoint range stop + 2R target:** `InpStopMode=1`, `InpTargetR=2.0`.
2. **Opposite-range stop + 2.5R target:** `InpStopMode=0`, `InpTargetR=2.5`.

Each is paired with `InpBreakEvenR=0.5`, `1.0`, and `1.5`, keeping all other frozen inputs unchanged. These are 18 new runs (two alternatives × three BE levels × three symbols). The previously tested 1.5R target is excluded from this new screen because it failed its preregistered gate in both existing windows.

## Data and execution

- Build: frozen `ORB_EA.ex5`, SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`.
- Source reference: frozen tester source SHA-256 `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837`.
- Symbols: EURUSD, GBPUSD, USDJPY; M5; 1 July–31 December 2025 (tester end-exclusive 1 January 2026); `Every tick based on real ticks`; 250 ms execution delay; $993 independent deposit per pair; 0.5% equity risk; frozen EMA, session, one-entry cap, 2% daily guard, and remaining inputs.
- Native broker costs are reported. The tester recorded no commission; additionally report a fixed hypothetical $7 per standard-lot round trip as cost stress. It does not model actual commission or guarantee slippage/gap costs.
- Use the portable research terminal only. Require 100% real ticks and matching bars/ticks for each pair's comparable arms; the existing frozen baseline comparison is the control.

## Decision gate (screen only)

A candidate *combination* can advance to a later, untouched test only if it has all of:

1. Complete, matching real-tick history and no order/close/SL-modification/protection errors.
2. At least 75% of the matching control's closed trades and at least 150 pooled trades across the three pairs.
3. Positive pooled net after the $7/lot stress and at least $25 better than the same-BE control.
4. No pair's native relative equity drawdown more than 1 percentage point above its same-BE control.

Win rate is descriptive, not a pass condition. Report minimum-lot risk rejections and invalid-stop/broker-distance skips per symbol and state their change from the control. A candidate failing any gate is rejected for now. Passing this screen does not authorize deployment; all dates here were previously examined, so only a later untouched period can evaluate a locked candidate.

## Required reporting

For every arm and pair, report count; positive/negative/zero outcomes; strict-positive win rate; average win/loss; expectancy; native net and net after stress; profit factor; relative drawdown; total round-trip lots; minimum-volume sizing rejections; invalid SL/TP restriction skips; and tester order/protection errors. Explain quote-based SL/TP construction, outward tick rounding, spread side, and how fill slippage changes achieved R. Include the previously observed 1.5R failure, not just new results. Do not deploy or install any result.
