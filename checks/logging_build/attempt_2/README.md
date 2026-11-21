# Logging-only build — attempt 2 passed

**The warning is fixed and the requested verification passed.** The new installed binary reproduced all **137** Prompt 3 trades exactly, passed the unchanged **122-check restart harness**, and passed **28 fixture checks plus 28 reference controls**. No production change followed compilation; UI/report-collection repairs affected only the verification tools.

| Symbol | Trades | Net USD | Every Orders/Deals field | New log lines, full period | Maximum new lines/day |
| --- | --- | --- | --- | --- | --- |
| EURUSD | 47 | +50.15 | IDENTICAL | 945 | 89 |
| GBPUSD | 49 | −27.16 | IDENTICAL | 770 | 56 |
| USDJPY | 41 | +61.24 | IDENTICAL | 1063 | 83 |

All three runs used M5, every tick based on real ticks, 22 July–20 October 2026 inclusive (tester end 21 October exclusive), $993 USD, 0.5% equity sizing, verbosity 2, unchanged defaults and magics 26021101/102/103. Each native report has 100% real ticks. All 76 actual inputs matched. Sizing, accepted entries, closes, BE and filter messages also match the previous build. Each symbol's maximum is under 100 new lines/day; each L1/L2 cause appears at most once per M5 clock bucket. [Detailed regressions](regression_results.json), [log-volume CSV](log_volume.csv).

Native reports: [EURUSD](EURUSD/EURUSD.htm), [GBPUSD](GBPUSD/GBPUSD.htm), [USDJPY](USDJPY/USDJPY.htm). Each folder includes agent/tester logs, actual preset, Orders/Deals, full field comparison and verification JSON. USDJPY's completed result needed recovery after a report-menu timeout/delayed write; its tester run was not repeated and its trade tables match.

## Current build

* SHA-256: **`4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`**.
* Size: **140,802 bytes**.
* Modification time UTC: **2026-10-22T12:17:01.251136+00:00**.
* Installed: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`.
* MetaEditor / MT5 build **6230**; **0 errors, 0 warnings**. Installed and workspace binaries are byte-identical.

[Build manifest and source hashes](build_manifest.json), [compiler log](ORB_EA.compile.log), [preserved verified EA source](verified_build/ORB_EA.mq5), [preserved verified binary](verified_build/ORB_EA.ex5). Both unchanged includes, ORB_Common.mqh and ORB_Sizing.mqh, remain required. This build replaces aa42da3f… for the completed logging verification; it is not a demo deployment package.

## Scope and selection safety

Only diagnostic calls, a rate-limit/context helper and checked restore handling were added in ORB_EA.mq5. Both selection restores now check their return. A failed restore logs once and exits the helper without any other action. Diagnostic-array allocation is also checked. The original L3 condition text is unchanged, as requested.

[Complete source diff](source.diff), [every changed line](changed_lines.csv), [reproducible static proof](verify_source.py), [proof result](static_diff_review.json), [selection-state and native-return audit](SELECTION_SAFETY.md), [changelog](CHANGELOG.md).

After excluding only the diagnostic additions and redundant single-return braces, the complete original token stream matches. All original conditions, returns, existing call order and 76 input definitions are unchanged. No include, strategy rule, guard, sizing, retry, stop/TP/BE rule, execution request or global-variable key changed. Every new production diagnostic call immediately precedes an existing return. The selection safety argument uses that immediate-return path; it does not assume an absent native selection can always be restored.

## Runtime recovery and log fixtures

[Restart result](harness_results.json): **122 checks, zero failures**, all 14 scenario flags set. The copied harness differs only in its relative source-include path. Its native Orders and Deals also match the previous 122-check run exactly. This remains retained-state tester simulation, not a real Windows restart.

[Fixture comparison](fixture_comparison.json): **28 candidate checks and 28 matching reference checks**, zero failures; all 14 diagnostic causes exercised. Both sides use the same 76 actual inputs. Fault injection is confined to isolated test programs; the production binary contains none of those wrappers. [Fixture source](tests/LogFixture_Common.mqh), [exact emitted lines](fixture_log_lines.txt).

The other-magic position and pending-order probes both show **native request count 1 → 1**: the first request created the explicit fixture; the blocked evaluator sent none. Native OrderSend counters have positive controls and count failed requests as well as successful ones. Reference/candidate Orders, Deals, blocking snapshots and total request counts are identical. The only requests are explicit protected tester-fixture creation/cleanup. Restore-failure probes also send no additional request. No fixture order reached the actual demo account.

L1 bar/time failures and L4 native property/filling/handle failures are injected. L3 uses both a deliberately invalid proposed stop and an injected unavailable quote; each emits the requested combined cause once per position despite repeated calls. A real tester clock triggers the deadline case. Restoration failures are explicitly forced, and one stale closed-position selection also fails naturally after fixture cleanup. [Limits and NOT EXERCISED paths](NOT_VERIFIED.md).

The initial pending control runs had mismatched magic/verbosity because of an expert-switch/preset-loading race. Those runs are retained in the two `fixtures/*_unmatched_input_control/` folders and excluded from acceptance. The pending pair was repeated after saving/verifying all 76 native inputs **before Start**. The accepted paired logs confirm matching actual inputs. No EA source/binary changed during that collection repair.

## Final terminal state

The actual demo remains **$994.04**, no positions/orders: [read-only snapshot](account_after.json). The tester is idle on ORB_EA/EURUSD with the validated risk preset, all 76 native restored values checked: [state](tester_restored.json).

No demo package, final demo magic presets, chart attachment or forward test was started. Work stops after this logging-build report.
