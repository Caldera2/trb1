# Sizing fix and revalidation — 22 October 2026

**Replacement Prompt 1 review:** the installed production build remains unchanged. The latest [Prompt 1 findings](prompt1_review/README.md) extend sizing verification to [51 distinct native cases](prompt1_review/UNIT_TABLE.md), add the same-stop SOL multi-volume diagnostic, and provide [all 137 trades with explicit signal-close/exit-reference components](prompt1_review/STEP2_all_137_explicit_signal_reference.csv). Earlier 36-case counts below describe the original validation scope. Prompts 2–4 have not been started by this review.

**The precision defect is fixed.** All 137 saved forex trades were within their own native initial-risk budgets; the saved forex overshoots were exit-fill effects. New regressions preserve all signals and trade counts. One USDJPY trade increases 0.06 → 0.07 within budget, reducing net by $0.72. All 47 gold mechanics match. All 36 distinct native sizing cases and eight autumn range comparisons pass.

* [Step 2 impact table and explanation](STEP2_IMPACT.md) / [all 137 trades CSV](STEP2_all_137_trades.csv).
* [Full native unit table](UNIT_TABLE.md) / [35 primary rows CSV](UNIT_table.csv) / [one boundary row](UNIT_boundary.csv).
* [Regression comparisons](REGRESSION.md) / [all 137 old/new rows](REGRESSION_all_137_trades.csv).
* [Root cause, original lines and correction](ROOT_CAUSE.md), [exact diff](source.diff), [changelog](CHANGELOG.md).
* [Clock interpretation and all autumn comparisons](CLOCKS_AND_RANGES.md).
* [Manual demo restart procedures](MANUAL_RESTART_TEST.md), including restart **after the daily guard fired**.
* [Plain list of unverified items](NOT_VERIFIED.md).
* [Complete source/install package](ORB_sizing_fix_package.zip), [installation notes](package/INSTALL.md), [build identity](build_manifest.json).

The new installed EA compiled in MetaEditor with **0 errors, 0 warnings**:

* Path: `C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\ORB_EA.ex5`
* Size: **132,550 bytes**
* Modification time UTC: **2026-10-21T23:07:59.200201+00:00**
* SHA-256: `38880671ec039ecaa1827e93dd77fba39b62fe287b1e0c2d2020f25d6fa9d6b2`

Installed and workspace binaries are byte-identical. The old frozen binary/hash and source are in [before_manifest.json](before_manifest.json) and `before/`. The new helper **ORB_Sizing.mqh must also be copied into MQL5/Include** when moving this build to another terminal; the original three-file installation is now a four-source-file installation.

The clock finding is explicit: zone 0 is SERVER; configured 08:00 is 05 UTC in summer and 06 UTC in winter, **06:00 London local time in both seasons**. No anchor or default was changed.

The tester is restored to the EURUSD percentage-risk preset without another run. The actual demo account remains $994.04 with no positions or pending orders; no forward instance was activated. [Read-only final account/symbol snapshot](account_after.json). The user requested tables before defining forward pass/fail criteria, so this delivery stops at revalidation and manual procedures.
