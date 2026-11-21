# Sizing precision change — 22 October 2026

* Replaced minimum-lot extrapolation in percentage-equity mode with a large native reference-volume estimate.
* Added a strict native full-volume SL-loss check and downward volume-step reductions until within budget. Unaffordable minimum volume uses the existing rejection message.
* Added verbosity-2 sizing evidence: exact budget, final volume, native SL loss, intended entry/SL and currency.
* Added ORB_Sizing.mqh as a required include and calculation-only native verification harnesses.
* Preserved all 76 input definitions, fixed-lot behavior, entry/exit/BE rules, spread and other filters, clock code, daily guards, retry behavior and recovery semantics.
* Recompiled and installed the EA with 0 errors/0 warnings. Completed the three forex regressions, gold fixed-lot regression, 35 primary native sizing cases, one final-check boundary case, and eight autumn range comparisons.
* Added the 137-trade impact/slippage table and manual retained-state restart procedures. No forward EA activation was performed.

Replacement Prompt 1 evidence review: no production code or binary change. Added a six-volume SOL diagnostic, multiple crypto stop distances (51 total distinct native cases), explicit signal-close/exit-reference decomposition for all 137 saved trades, and a fresh installed-hash/account check. Completed regressions of the identical installed build were reused. Prompts 2–4 remain separate.
