# Frozen build preflight manifest — preparation stopped

This records the unchanged reference build. It is **not a completed demo deployment package**: the read-only logging audit found missing reasons, triggering the final Prompt 4 stop instruction.

Installed EA: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`

SHA-256: **aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17**. Size: **131,730 bytes**. UTC modification: **2026-10-22T10:42:58.275393+00:00**.

| File | Bytes | UTC modification | SHA-256 |
| --- | --- | --- | --- |
| ORB_EA.mq5 | 54666 | 2026-10-21T23:07:12.407043+00:00 | `342dc6dafa414959d69ac0a3bb38e9de14d204254771cda738307ce2afe1a90b` |
| ORB_EA.ex5 | 131730 | 2026-10-22T10:42:58.275393+00:00 | `aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17` |
| ORB_Common.mqh | 6212 | 2026-10-21T11:52:24.644959+00:00 | `e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c` |
| ORB_Sizing.mqh | 2233 | 2026-10-21T23:07:12.404877+00:00 | `0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be` |
| ORB_Range_Check.mq5 | 2802 | 2026-10-21T12:22:05.400958+00:00 | `d70db75dfe2f8c456974ce7f0937e5203c451f86aae886814c5381465571d193` |
| ORB_Range_Check.ex5 | 17756 | 2026-10-21T18:02:55.430501+00:00 | `da06774dd912c9db2a8e82106876fb613b1b041c3cb861da14145e2d7e0e21ab` |

Both ORB_Common.mqh and ORB_Sizing.mqh are required includes. ORB_Range_Check source and binary are included in the identity inventory above. Workspace and installed file hashes match. [Machine-readable before](build_before.json), [after](build_after.json).

MT5 and MetaEditor installed executable file versions are **5.0.0.6230**, checked read-only. [Version paths and hashes](application_versions.json). The recorded native MT5 runtime/compile build is also 6230 in the [Prompt 3 build manifest](../restart/build_manifest.json); its compiler log reports zero errors and warnings. No new compilation was run here.

**This exact installed aa42da3f… binary produced the 137-trade post-fix Prompt 3 regression**: EURUSD 47 / +$50.15; GBPUSD 49 / −$27.16; USDJPY 41 / +$61.24; summed net +$84.23. [Regression summary](../restart/regression_results.json), [per-trade comparisons](../restart/all_137_trade_comparison.csv), [compile identity](../restart/build_manifest.json). It is unchanged from the [final sizing check](../sizing_fix/final_check/BUILD.md). The older pre-fix USDJPY +$61.96 is not this baseline.

Any proposed logging fix remains a recommendation only; it would require a different source/binary identity and repeated regression. This audit changed no production source, inputs, defaults or installed binary and activated no trading charts.
