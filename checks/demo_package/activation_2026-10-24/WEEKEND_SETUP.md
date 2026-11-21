# Weekend activation — 24 October 2026

**PASS: three ORB instances and one equity logger attached on the demo.** EURUSD, GBPUSD and USDJPY are M5, final magics **26021201 / 26021202 / 26021203**. Each native dialog's saved input file matched all 76 intended values before OK, with Allow Algo Trading checked. Logger is on **USDCAD M5**. Global Algo Trading remains on.

The native audit found no existing EA before setup and exactly these four afterwards, with no other EA on any chart. Existing historical charts were retained. Source and all frozen presets/binaries were rechecked unchanged. No manual test order was placed; account remains **$994.04**, no positions/pending orders. [Account snapshot](account_after.json), [chart audit](charts_after.csv), [exact initialization lines](initialization_lines.txt).

| Symbol | Baseline line, Lagos PC time | Successful initialization, Lagos PC time |
| --- | --- | --- |
| EURUSD / 26021201 | 18:57:30.819 — broker day 20261024, equity 994.04 | 18:57:31.173 — explicit broker offset 120 minutes, ORB_DST_EU |
| GBPUSD / 26021202 | 19:00:11.189 — broker day 20261024, equity 994.04 | 19:00:11.508 — explicit broker offset 120 minutes, ORB_DST_EU |
| USDJPY / 26021203 | 19:01:11.522 — broker day 20261024, equity 994.04 | 19:01:11.626 — explicit broker offset 120 minutes, ORB_DST_EU |

The 120 minutes is the configured **standard** offset; EU summer adjustment still applies on 24 October. No production init failure was logged. Market was closed for the forex basket; last bars/quotes were Friday. Each fresh M1 chart loaded 7,200 bars and scrolled back before returning to M5. [Prepared history](charts_prepared.csv).

**Equity logger:** installed hash `622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384`, unchanged. File is the documented monthly **`MQL5/Files/equity_log_2026-10.csv`**, not an additional unbounded equity_log.csv. 20 snapshots saved for this report; normal intervals 60 seconds. A native logger-only reload printed `restored_peak=994.04000000`, resumed appending, and produced no duplicate UTC minute or logger error. [Runtime check](logger_runtime.json), [CSV snapshot](equity_log_2026-10_snapshot.csv). The complete later CSV continues in MT5; this copy is a snapshot. Windows restart and cross-month rotation remain NOT EXERCISED. ORB restart cases a/b/e/f/g and guards c/d were not claimed by this logger test.

**Commission schedule confirmed:** the signed-in portal identifies **5636781 / Demo / MT5 / Standard** ([portal evidence](portal_account_type.png)). Headway's [official Standard schedule](https://hw.online/accounts/standard/) states no commission, i.e. zero per lot per side. First actual closed ORB trade commission/fees/swap remain pending. **Decision dated 24 October: retain the current all-in P5 <=115% rule; no split or numerical threshold change.** Reconcile both entry and exit costs after the first close; unexpected costs need review before official entries. [Record](commission_schedule.json).

**Pending Monday 26 October:** EURUSD ORB_Range_Check at about **07:30 Lagos / 08:30 server** after the EU rollback, compare [08:00,08:30) with chart, save actual SIZING/SL/TP/magic for each first natural trade, then daily export and cost check. No Monday range result, SIZING line or trade mechanics PASS is fabricated here. Official counting remains **2 November**. Weekend evidence is in [day-zero pre-start log](../logs/PRE_START_DAY_ZERO_2026-10-24.csv); the natural-restart case sheet remains separate.

Technical collection notes: an auxiliary chart-preparation guard initially stopped before changing charts due to an empty-name comparison; its helper was corrected to use the checked string getter and length test, then prepared the four empty charts. No ORB condition/input/code changed. Native UI collection required retries; accepted input exports and production initialization logs above establish final state.

The preparatory CSV records some final_period values as 1 because the M1-to-M5 chart change was still queued at that instant; the subsequent native charts_after.csv audit confirms all four actual charts are M5 (period 5) before attachment verification. The original preparatory evidence was retained unchanged.
