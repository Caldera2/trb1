# Prompt 3 changelog — 22 October 2026

**No production recovery gap was reproduced for the retained-state cases, so there is no production source change.** All 76 input definitions, the SERVER 08:00 anchor, ownership, guards, sizing, filters, entries, BE and exits remain unchanged. No new inputs or features were enabled.

Added an expanded tester-only recovery harness and independent native-deal audit: 122 assertions, zero failures, cases a–g including post-cutoff restart/time exit, original-risk cache loss after BE, closed-session history-only recovery, a labelled daily prior-latch fixture and loss-streak reconstruction from three real tester fixture deals. Added exact manual demo steps and documented unsupported identity/global-loss cases.

Recompiled ORB_EA in MetaEditor with zero errors/warnings, installed that output, and completed three fresh production regressions. Every one of 137 Orders/Deals/audit records matches the prior sizing-validated build. The recompile has a new binary hash/size while the project MQL source bytes are unchanged; before/current identities are both recorded. No claim is made that compiler output is byte-identical. The current tested .ex5 is in this task's package; older task packages retain their historical binaries.
