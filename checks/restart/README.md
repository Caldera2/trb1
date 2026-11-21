# Prompt 3: restart and recovery — 22 October 2026

**Retained-state recovery passed; no production fix was needed.** The expanded native tester simulation passed **122 checks, zero failures** for cases a–g. The newly compiled EA then produced **137 exactly unchanged trades** in the three required forex regressions. The validated **08:00 server anchor** and all strategy inputs remain frozen.

| Symbol | Previous → new trades | Exact Orders/Deals | Net unchanged $ | BE / time exits | EMA / spread skips |
| --- | --- | --- | --- | --- | --- |
| EURUSD | 47 → 47 | IDENTICAL | 50.15 | 23 / 2 | 72 / 0 |
| GBPUSD | 49 → 49 | IDENTICAL | -27.16 | 22 / 0 | 66 / 2 |
| USDJPY | 41 → 41 | IDENTICAL | 61.24 | 23 / 2 | 74 / 0 |

The checks cover open positions, closed-session entry limits, persisted daily/streak halts, mid-range reconstruction, post-cutoff management through 17:00, and once-only BE. They include history-only recovery after deleting selected **test** cache fields. [Case table](CASE_TABLE.md), [122-check result](harness_results.json), [independent harness trade audit](harness_trade_audit.json).

The harness uses actual EA initialization/deinitialization and manager functions with retained tester globals. The daily prior halt is synthetic; the streak fixture creates three actual losing tester round trips before the range. Those are explicitly labelled, and never submitted to the actual demo. The harness has **50 total positions: 47 natural strategy entries plus three fixture entries**, with no duplicate natural session entries and at most one successful BE modification per position. The 1 September position was re-initialized at 13:00 and closed at 17:00:00 with `ORB|TIMEEXIT`.

Real operating-system restarts remain unverified. Normal retained identity/data is different from deleting globals or changing magic/account/symbol. Those limits are explicit in the [manual demo script for a–g](MANUAL_DEMO_TEST.md), [line-by-line code trace](CODE_TRACE.md), and [unverified list](NOT_VERIFIED.md). The default one-entry setup cannot naturally reach three same-day losses; the fixture proves the history restoration path rather than that strategy event.

## Current compiled build

* MetaEditor / MT5 build: **6230**. Compiler: **0 errors, 0 warnings**.
* Installed path: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`
* Size: **131,730 bytes**
* Modification time UTC: **2026-10-22T10:42:58.275393+00:00**
* SHA-256: `aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17`

Installed and workspace binaries are identical. [Current manifest](build_manifest.json), [compiler log](ORB_EA.compile.log), [before snapshot](before.json), [changelog](CHANGELOG.md). This is a fresh compiler output, not a claim of byte identity with the prior binary; own-source hashes are unchanged and the fresh native trade tables are identical. [Complete source/binary package](ORB_restart_package.zip).

[Production regression evidence](REGRESSION.md) includes exact Orders/Deals and all per-trade comparisons. The actual demo account remains **$994.04 with no positions or pending orders**; [final state](account_after.json). The tester is restored to the validated EURUSD percentage-risk configuration without another run. Prompt 4 has not been started.
