# July recovery regression: independent review

Date: 2026-12-01. This reviewer read saved reports, logs, manifests and source only. The peer owned all native test and process actions. No strategy optimization or out-of-sample validation is claimed.

## Registered comparison

Three pairs were planned, July 1 through August 1 2025 end-exclusive, M5, requested real-tick model, 250ms execution delay, $993 USD, unchanged per-pair presets. Control binary is the saved worktree baseline, SHA-256 `03c444ad041a64f74fcf3f054c5b82db30bad88c13e669a557133632af3bd8c2`; candidate is `b728b31143ffffe490106252b440576088c0a95b9e86112272d59e228a8d3aeb`. This is not the installed frozen-build comparison. Registered plan SHA-256 `0fc925295f9364e02791549ba8040c8dd70a9eaedf71473c2622d6f776dd9c47`.

## EURUSD: limited operational pass

Both reports have 6,620 bars, 3,211,198 ticks, 100% reported real ticks, 16 trades and all 78 reported inputs equal. Those inputs include risk 0.5%, daily loss limit 2%, entry cap 1, `InpHoldLosingToSL=true` and BE cost buffer zero. The native order/deal rows were independently compared.

All 16 entry rows match. There is exactly one economic exit difference: the July 25 position closes in the baseline at 08:40:16, fill 1.17447, profit +$0.06, `ORB|SAFETYCLOSE`; the candidate closes at 09:10:32, fill 1.17445, profit -$0.06, `sl 1.17446`. Other order/deal fields match after excluding the carried balance difference. Consequently net changes from -$14.44 to -$14.56. The repair does not improve profit in this observed month.

The complete forwarded Tester log contains 16 accepted entries in each arm. Baseline: 15 OPEN, 16 CLOSE and one recovery-failure safety close. Candidate: 16 OPEN, 16 CLOSE and no recovery-failure safety close. Range/accepted events span July 1–31. Agent byte-offset fragments were truncated by log rotation; they are preserved but are not the count source. Counts and matching native rows support the limited screen, not exhaustive proof of every protection or execution path.

## GBPUSD: data gate failed, inconclusive

The completed baseline has 6,608 bars, 2,459,582 ticks and **0% real ticks**. The late candidate has 6,608 bars, 2,542,491 ticks and **3% real ticks**. Both have 15 trades and equal reported inputs, but the requested model did not deliver a matched real-tick dataset. The 82,909-tick mismatch and low actual real-tick share invalidate a comparison of trading outcomes. Do not infer an improvement from the -$6.40 versus -$6.25 net figures or attribute their entry/fill differences to the code correction.

The candidate was recovered from the same already-started test after an updater/launcher handoff; it was not rerun. The raw runner failure and later log/report provenance remain separately recorded. No replacement data or warmed-cache rerun was used to manufacture a pass.

## USDJPY: resource abort, no result

The baseline was still downloading older history while free disk space approached the predeclared 2GiB reserve. The peer stopped only its verified own runner and exact-config terminal at about 2.12GiB free. `RESOURCE_ABORT.json` records process identities, no baseline report and no candidate launch. This is a data/resource limitation, not a failed strategy or a passed mechanics test.

## Runtime and final disposition

Saved restoration evidence reports the original main MT5 PID 15712, demo 5636781/Headway-Demo, flat account and installed frozen `4df0ad17…f93f6d27` build. The scanner's one-line explicit terminal binding and scanner-only restart recovered monitoring after the initially resumed clients selected the test terminal. The final scanner observation is RUNNING/OPEN, 7/7 symbols scanned, research entries disabled; consumer and data agent remain running. The exited synthetic natural-outcome monitor was not rearmed. This reviewer independently checked the scanner diff and project EA/README preservation hashes.

The source correction is partly supported: 16/16 extracted-function harness checks, the single-day native reproduction and a matched EURUSD month. It is not a complete three-pair regression, a whole-EA restart/fault suite, or evidence of a profitable strategy. The pending GBPUSD/USDJPY validation needs sufficient disk headroom and matched real-tick history. No more runs, variant selection or deployment is justified by the missing data. Preserve the existing evidence and the retired pause runner's lifecycle findings before resuming research.

Peer evidence: `checks/recovery_reconciliation_draft_2026-12-01/HANDOFF.md`, `ATOMIC_BUILD_MANIFEST.json`, `RESTORED_RUNTIME_OBSERVATION.json`, `july_regression/ANALYSIS.json`, the original and continuation summaries, late-report recovery provenance, and complete forwarded native logs.
