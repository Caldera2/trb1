# Accepted logging-only build — attempt 2

Closed L1–L4 with diagnostic calls and a rate-limit/context helper in ORB_EA.mq5. Checked both native selection restores and diagnostic-array allocation. Restore failure logs once per M5 cause bucket and returns without further action. The original L3 condition is unchanged, with the combined cause “missing quote or invalid stop” and the requested tick/stop fields.

All original non-diagnostic tokens, conditions, returns, call order and 76 input definitions remain unchanged. Other MQL source/include files are unchanged. There are no new strategy inputs, state keys, features or execution rules. [Complete diff](source.diff), [every changed line](changed_lines.csv), [source verification](static_diff_review.json).

Compiled with 0 errors and 0 warnings; installed output equals workspace. All 137 production Orders/Deals match the Prompt 3 baseline. The unchanged recovery harness passed 122 checks. Native tester fixtures passed 28 candidate checks and 28 matching reference controls, including no-send and failed-selection-restore paths. [Manifest](build_manifest.json), [results](README.md).

No demo package, chart attachment or forward activation was performed. The first stopped warning candidate remains preserved in the parent folder; the new attempt is separate.
