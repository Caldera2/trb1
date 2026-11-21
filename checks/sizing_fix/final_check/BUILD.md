# Unchanged reference build for the two checks

Installed binary: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`

Size: **131,730 bytes**. UTC modification: **2026-10-22T10:42:58.275393+00:00**.

SHA-256: **aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17**.

| File | SHA-256 |
| --- | --- |
| ORB_EA.mq5 | `342dc6dafa414959d69ac0a3bb38e9de14d204254771cda738307ce2afe1a90b` |
| ORB_EA.ex5 | `aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17` |
| ORB_Common.mqh | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` |
| ORB_Sizing.mqh | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` |
| ORB_Range_Check.mq5 | `d70db75dfe2f8c456974ce7f0937e5203c451f86aae886814c5381465571d193` |
| ORB_Range_Check.ex5 | `da06774dd912c9db2a8e82106876fb613b1b041c3cb861da14145e2d7e0e21ab` |

The workspace and installed copies match. All hashes, sizes and modification times are unchanged between [before](build_before.json) and [after](build_after.json) this check. No source, inputs or binary was changed; no compiler or tester was launched.

Chronology:

| Stage | EA binary hash | Source / result |
| --- | --- | --- |
| Original, pre-sizing fix | 41c2bdc38624f0114dd3f05704bbed2a4291068001df9ca02225dc1bd16a33bf | Source 5e06fe4c…; minimum-volume scaling; USDJPY +61.96 |
| Completed original sizing fix | 38880671ec039ecaa1827e93dd77fba39b62fe287b1e0c2d2020f25d6fa9d6b2 | Source 342dc6da… plus ORB_Sizing; USDJPY +61.24 |
| Replacement Prompt 1 review | same 38880671… | No additional production change; 51-case shared-helper evidence |
| Prompt 3 recompile, current installed | aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17 | Same corrected project MQL source; fresh 137-trade regression; USDJPY +61.24 |

Provenance: [pre-fix manifest](../before_manifest.json), [original sizing-fixed manifest](../build_manifest.json), [review snapshot](../prompt1_review/verification_before.json), [Prompt 3 manifest](../../restart/build_manifest.json), [Prompt 3 compiler log](../../restart/ORB_EA.compile.log).

**The installed aa42da3f… binary is the recorded compiler output used for Prompt 3's fresh EURUSD/GBPUSD/USDJPY regressions: 47 + 49 + 41 = 137 trades.** [Regression summary](../../restart/regression_results.json), [all 137 trade comparisons](../../restart/all_137_trade_comparison.csv). Its project MQL source hashes match the sizing-fixed source; its binary differs from the prior compile and is not represented as byte-identical. The reason for that compiler-output size/hash difference was not established by this audit.

This is a read-only reference report, not the Prompt 4 forward-test package. No final magic presets, chart deployment, pre-start record or official forward-test record has been created. Work stops here under the user's explicit two-check instruction.
