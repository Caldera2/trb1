# Coordinated research handoff — 1 December 2026

## What each chat did

Actual two-way messages were exchanged with chat `01a21c56-125b-7250-a2a4-66e9176de234` (Enable the bot to open trades). This chat owns the runtime diagnosis and the London study. The peer owns signal-retry and logger-startup drafts, independently reviewed the registered comparison and audited the raw M1 gap lines. Shared production EA, README, includes and frozen presets were not edited by this work; pre-existing changes remain in place.

This chat completed the earlier two registered entry candidates (candle shape and closed-H1 EMA slope), then the separately registered one-candidate London-anchor follow-up. It completed six new native tester runs, exact three-pair frozen parity, full native-log/data audits, settings export and process/CSV diagnosis. The peer independently confirmed the failed London decision and all six affected M1 pair/session records.

The peer's signal draft compiles 0/0 and passed 12/12 extracted-function mock checks; the original baseline fails the expected transient-data recovery assertions. After the user explicitly approved temporarily pausing the competing scanner, the peer ran additional checks in a dedicated tester and resumed the scanner afterward. The logger lifecycle mock passed 13/13. A native EURUSD July 2025 comparison of the current worktree baseline versus the retry draft matched all orders/deals, 6,620 bars and 3,211,198 ticks, with 16 completed trades each, net -$14.44 and 100% reported real ticks. This chat independently parsed both reports and verified those equalities in OPERATIONAL_FOLLOWUP.json.

That one-pair/month parity check is not a full frozen-build regression or fault-injected whole-EA test. Both arms contain a July25 SAFETYCLOSE exit; equality is not certification of every protection path. Break-even/restart/full regression and real account/file logger behavior remain undone. These prototypes are not installed, are not profitability improvements, and do not establish complete production/restart behavior. Authoritative raw evidence: checks/signal_retry_draft_2026-11-30/dedicated_results/summary.json and its case logs/reports.

## Entry findings, including rejected results

All rows below use Jul–Dec 2025, independent $993 pair accounts, frozen 0.5% risk/2R TP/1R BE, 250ms real-tick tests. Pooled P/L is arithmetic across accounts, not a shared-account portfolio. WR is native signed cash-profit frequency; stress subtracts a hypothetical extra $7/round-trip lot after testing without re-compounding.

| Arm | Trades | Native WR | Native net | Stressed net | Decision |
|---|---:|---:|---:|---:|---|
| Frozen control | 287 | 23.00% | -$128.87 | -$221.34 | Reference |
| Candle quality | 247 | 23.08% | -$134.75 | -$212.17 | Rejected |
| Closed H1 EMA slope | 278 | 23.38% | -$119.50 | -$210.01 | Rejected |
| London opening anchor | 226 | 30.97% | -$68.43 | -$112.32 | Rejected |

London improved overall cash win frequency but reduced average winning trade from $8.09 to $5.68, left negative expectancy, and increased EURUSD DD from 7.26% to 7.39%. USDJPY alone was positive but is not a preregistered successful three-pair result or permission for post-hoc pair selection. All results and failures are retained; no threshold was relaxed. Details: RESULTS.md, summary.json and the earlier checks/coordinated_entry_research_2026-11-30/RESULTS.md.

Native reports' 100% real-tick label does not prove M1 completeness. GBP control skipped Oct22–24 2025 (29/30,28/30,29/30 M1 coverage); each London candidate skipped Aug26 (29/30). No later same-day complete range appeared in the reviewed logs. Missing coverage remains a failed gate. Three candidate autumn clock comparisons match; GBP control's Oct24 comparison cannot be verified. No source patch, fabricated bar or replacement date was used.

## Runtime findings

All 228 currently loaded inputs match the frozen presets. Exactly three ORB EAs are attached to M5 charts; global/account/per-EA permissions allow algorithmic trading. Account 5636781 is USD demo, flat at snapshot with equity $1,125.78. Installed binary remains 4df0ad17…f93f6d27. RUNTIME.md and runtime/snapshot.json contain full evidence.

The equity logger is absent, not merely quiet. It failed on Nov23 during a switch to account 6533241 when account currency was empty, returned INIT_FAILED, and was removed. No samples since Nov23 10:26 UTC; recent intraday equity coverage cannot be certified. It was not restored by this task.

A separate background Python process from the sibling `trading bot` project calls MT5 initialize without a path and reopens the research terminal. Its parent relationship is verified; selection of the last-used terminal is a probable explanation. It was initially left undisturbed. After explicit user approval, the peer temporarily suspended it for the dedicated checks and resumed the same PID17364 afterward. The peer reports the scanner running/open in research mode with entries disabled. On resumption it spawned a child terminal from the new dedicated tester path (PID14624); the original terminal selection was NOT restored or independently confirmed. No such child was terminated afterward. Do not equate process resumption with a complete restoration of terminal selection or assume future exclusive access. Saved reports have exact checked inputs/data/parity; no report interference was observed. See RUNTIME.md for the boundary and the earlier idle-child cleanup record.

## Out-of-sample status and next action

**No new evidence is genuinely out of sample.** These historical windows have been examined repeatedly. Dec2026–May2027 remains a prospective reservation, not completed validation. SL/TP and BE variants were not repeated.

No strategy candidate passes the locked criteria, so none is adopted or installed. Next finish the operational drafts' native/restart/file verification, review the separate background terminal ownership, and obtain explicit permission before any logger restoration or deployment. A prospective baseline observation can only be interpreted with continuous equity and connection evidence; it cannot reconstruct the missing week. Any new strategy redesign needs a fresh hypothesis and unobserved evaluation, not more tuning of this window.

The scanner pause/resume decision was answered and the approved check phase is complete; it is no longer a pending permission request. Next address explicit terminal selection in the separate project's own scope and finish full regression/restart/logger-file validation. Logger restoration would be a later explicit deployment approval after the required checks; no live chart change is authorized by this handoff. The strategy rejection and lack of new out-of-sample evidence remain unchanged.

## New recovery finding after the parity checks

Independent read-only analysis found18 recovery-failure SAFETYCLOSE events in the frozen287-trade controls: EURUSD7,GBPUSD4,USDJPY7. All original journal position IDs match the complete exact-parity core logs. All18 entries had an original order SL and a previously logged range but no normal recovery/OPEN message. All were accepted one second after signal logging; three other GBPUSD trades also crossed that boundary and recovered normally. Callback history/clock state was not recorded, so stale TimeCurrent is a PROBABLE explanation, not proven root cause.

The peer owns a separate reconciliation prototype and compiled fault-injection harnesses, currently unrun at this update. This chat reviewed the proposed one-branch re-dirty change and identified remaining paths: visible deal with unavailable original-order SL, and still-incomplete history on the next tick can still trigger safety-close. Do not treat the draft as ready or the saved entry comparisons as clean evidence about a corrected execution engine. Historical candidate rejections remain as-tested; a corrected implementation needs fresh native comparisons and operational regression before any adoption. Details: checks/recovery_safety_audit_2026-12-01/REPORT.md, OBSERVATIONS.md, evidence.json and DRAFT_REVIEW.md. No source or running terminal was changed by this audit.

## Disk guard stopped the next test stage

At 2026-12-01 00:05:47 UTC (01:05 Lagos), a read-only drive check showed2,135,080,960 free bytes (1.988 GiB), below the existing2 GiB research floor. The peer stopped preparation before another tester copy or native run. Its new history/recovery instrumented sources and no-send harnesses are prepared/compiled only; there is NO additional runtime reproduction evidence. Root cause therefore remains PROBABLE, not confirmed by a new run. Previously completed13/13 logger mocks,12/12 signal mocks and16-trade native parity remain separate completed evidence.

Both chats will preserve terminals, raw reports, logs and scanner processes. No cleanup or further tester launch was performed by this update. Sufficient disk headroom and an explicitly controlled terminal are prerequisites for the pending reproduction/regression work.

### Subsequent capacity update

The user later reported clearing disk space and requested continuation. This chat's read-only drive check then showed approximately3.070 GiB free, above the research floor. The peer owns a distinct isolated tester and the previously authorized scanner pause/resume while resuming the prepared checks. This chat remains read-only and will not launch or close a terminal or manipulate the scanner/account. The previous disk blocker is historical; new runtime results must be recorded separately once actually complete. Harness/diagnostic coverage review is appended to checks/recovery_safety_audit_2026-12-01/DRAFT_REVIEW.md.

### Three recovery cases subsequently completed

The peer's baseline history mock produced2 expected failures out of5; the narrow draft passed5/5. These exercise synthetic ledger/dirty behavior with actual position recovery stubbed. A logging-only native worktree-baseline EURUSD July25–26 test reproduced an entry missing from the recovery ledger while dirty=false/history_ok=true persisted across subsequent ticks, followed by the same safety-close. The post-refresh callback clock printed08:40:02 versus execution08:40:03. This strongly supports initial history-window exclusion, but exact HistorySelect end/getter success, controlled observer parity and attribution of all18 remain unverified. No corrected-draft native test ran in this phase. Read-only independent findings: checks/recovery_safety_audit_2026-12-01/NATIVE_FOLLOWUP.md.

The peer reports the scanner resumed as PID17364; it reopened a child at the recovery-audit tester path. Original terminal selection remains unconfirmed. A transient SAFETY_HALTED/UNKNOWN report was followed by RUNNING/OPEN with safety checks true and entries disabled in research mode. Do not claim uninterrupted scanning or complete environment restoration. No installation or production/account/chart/risk change followed.
