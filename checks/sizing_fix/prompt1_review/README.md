# Prompt 1 review — sizing only

The requested fix is already the installed, validated build. This review makes **no production source, input or binary change**. It rechecks the installed/workspace hashes against the completed 0-error/0-warning build and retains the completed three-forex and gold regressions. The new work is additional read-only evidence and unit-table coverage requested by the replacement Prompt 1. It does not execute Prompts 2–4 or start forward trading.

## Root-cause diagnostic at several volumes

SOLUSD BUY 99.94 → SL 99.56, contract 10, same distance for every row. Current native OrderCalcProfit gives:

| SOL volume | Exact linear SL loss $ | Native SL loss $ | Native estimated $/lot |
| --- | --- | --- | --- |
| 0.01 | 0.03800 | 0.03 | 3.00 |
| 0.10 | 0.38000 | 0.38 | 3.80 |
| 1.00 | 3.80000 | 3.80 | 3.80 |
| 1.30 | 4.94000 | 4.94 | 3.80 |
| 1.65 | 6.27000 | 6.27 | 3.80 |
| 100.0 | 380.0000 | 380.00 | 3.80 |

The minimum-lot result implies $3/lot; larger native calculations show $3.80/lot. Scaling $4.965 / $3 floors to 1.65 lots and risks $6.27. The fixed calculation returns 1.30 lots / $4.94. This directly confirms amplification of tiny cash quantization; it does not assume a universal nearest-cent rounding rule. [Raw diagnostic](SOL_same_stop_multiple_volumes.csv), [actual symbol specification](SOL_symbol_specification.json), [original exact source lines and fix](../ROOT_CAUSE.md).

## Step 2: completed forex impact

| Saved run | Trades | Mean native risk / budget | Max | Above 1.00 | Above 1.05 |
| --- | --- | --- | --- | --- | --- |
| EURUSD | 47 | 93.9851% | 99.8635% | 0 | 0 |
| GBPUSD | 49 | 91.3373% | 99.8904% | 0 | 0 |
| USDJPY | 41 | 93.2189% | 99.1959% | 0 | 0 |
| ALL | 137 | 92.8087% | 99.8904% | 0 | 0 |

The requested sizing statistic is native original-SL loss at the actual final volume and stored entry fill / that trade's budget. It contains no realised exit loss. There are zero above-budget sizing cases, including zero above 1.05. The only forex volume effect in the new regression is one previously conservative USDJPY trade: 0.06 → 0.07, still within budget, net difference −$0.72. No material forex oversizing was found.

[All 137 rows with explicit signal-close and exit-reference components](STEP2_all_137_explicit_signal_reference.csv). `bars[1].close`, the EA's confirming M5 Bid close, is known and is now explicitly used for a separate fill-versus-signal-close calculation. That difference includes spread and next-bar movement; it is not an independently measured request-to-fill execution cost. The original first-executable-quote comparison remains in the same CSV, matching the saved fill for all 137 trades. Exact submitted request price/millisecond remains unavailable because saved market Orders record Price=0.

For **all 137 trades**, the following signed cash identity is verified:

`(native risk at signal close − budget) + (native risk at fill − native risk at signal close) + (native loss at exit − native risk at original SL) + cash residual = realised loss − budget`.

The exit-versus-original-SL component is genuine original-stop execution difference only for an original-SL exit. TP and BE exits include a planned outcome or stop improvement; the CSV separately identifies that management component and execution difference against the actual TP/BE level. A time/guard market close has no saved requested quote, so exact execution slippage is marked unknown. Labelling all non-SL outcomes as stop slippage would misstate the result. [Original impact interpretation and outlier examples](../STEP2_IMPACT.md).

## Verification retained and extended

* [51-case unit table](UNIT_TABLE.md): 37 allocations all within budget, 14 correct blocks. Multiple distances on all seven symbols; no crypto backtests.
* Completed native forex regressions: EURUSD 47, GBPUSD 49, USDJPY 41; unchanged signals, skip counts and entry/exit timings. Net +50.15 / −27.16 / +61.24. Only the documented USDJPY lot differs. [Full comparison](../REGRESSION.md), [137 old/new rows](../REGRESSION_all_137_trades.csv).
* Completed fixed-0.01 gold regression: all 47 mechanics match, including 21 BE moves, one time exit and two daily guard closes. Fixed-lot P/L remains a regression fingerprint.
* Final margin calculation remains after sizing at the final admitted volume. All 76 input definitions, filters, exits, retry/restart logic and common clock include remain frozen.
* [Build manifest](../build_manifest.json) records the actual installed .ex5 path, 132,550 bytes, UTC timestamp and SHA-256. The compiled production EA is unchanged from the build used for all completed regressions; those runs were reused, not represented as newly repeated during this review.

## Deliverables and limits

[Complete source/install package](../ORB_sizing_fix_package.zip), [changelog](../CHANGELOG.md), [root cause](../ROOT_CAUSE.md), [native compile output](../ORB_EA.compile.log), and [unverified items](../NOT_VERIFIED.md) remain available. Source, include and binary hashes were rechecked for this review. Exact request-to-fill slippage, real terminal-process restarts, future broker-clock transitions and forward trading remain unverified. This task ends after Prompt 1, preserving the user's requirement to review each prompt before the next.
