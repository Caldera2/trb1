# Pre-start restart record

**Schedule update — 26 October:** the deliberate no-position Windows reboot/login test is **Wednesday 28 October after 16:00 Lagos**. Sunday's shutdown and Monday's restart were confirmed intentional, but were not the controlled test and earn no planned-case PASS. Preserve those interrupted-session observations. Do not reboot during a session or force a position closed for this test. See [host qualification](HOST_QUALIFICATION.md).

Use final magics **EURUSD 26021201; GBPUSD 26021202; USDJPY 26021203** for every live case. The accepted source instructions are copied in [MANUAL_DEMO_TEST_REFERENCE.md](MANUAL_DEMO_TEST_REFERENCE.md); its older example magic is illustrative only. This plan overrides its optional verbosity/timeframe experiments: **keep all frozen inputs and M5 charts unchanged**. Do not clear globals/history, manufacture losses, add throwaway EA instances or alter guard thresholds.

Record in `logs/PRE_START_2026-10-26_to_2026-11-01.csv`; a/b/e/f/g start NOT EXERCISED, c/d stay **NOT EXERCISED LIVE — tester verified**. For each real restart enter before/after broker time, symbol/final magic, stable position ID and ticket, action, PASS/FAIL/NOT EXERCISED, exact Experts initialization/baseline/management lines and native history evidence. A scheduled test is not a performed test.

| Case | Natural condition and action | Required observation |
| --- | --- | --- |
| e | Weekday around **08:10 server** (07:10 Lagos after 25 Oct), restart before range completes | Remains building to 08:30; no premature entry; reconstructed range equals chart/diagnostic |
| a, reattach | First natural protected trade before BE: remove and reattach same instance/preset | Same position, lots, original SL/TP and ownership; no new opening deal; management resumes |
| a, terminal | On a separate suitable natural trade, exit/reopen the same terminal/data folder briefly, away from exit boundary | Same account/magic and position, no duplicates/orphans; broker close while offline must reconcile |
| b | Natural close before 12:00, then reattach/restart | Session count stays one/done and no second entry through cutoff |
| f | A natural position still open after 12:00; restart around 13:00 | Management continues; if it survives, first managed tick at/after 17:00 has TIMEEXIT close/deal |
| g | Natural BE already completed, then restart | SL does not loosen; TP/volume/ownership intact; no second successful identical BE move |
| c/d | Daily guard / streak halt | **NOT EXERCISED LIVE**; 122-check harness covers retained-state restore. Do not force |

Read-only F3 namespace, for example from the package directory:

```powershell
python tools/namespace.py --server Headway-Demo --symbol EURUSD --account 5636781 --magic 26021201 --date 20261026
```

Read values only. Save E/H/HC and session C key when relevant, position R/E/B using stable identifier. Persisted halt lacks a special restored-halt line; panel/F3 and native Deals supplement initialization/baseline logs. Any duplicate, missing protection, lost halt/session state or unexplained close → halt/review.

On **26 October** record the post-EU-change EURUSD range/chart check before treating pre-start time handling as passed. US change **1 November** leaves SERVER session A unchanged. If a natural case does not occur by 1 November, leave NOT EXERCISED and carry the observation task forward; do not delay or falsify its result.

Official observations go in `logs/OFFICIAL_from_2026-11-02.csv`. Keep raw files in separate PRE_START and OFFICIAL folders. Record official starting equity and any pre-start carryover on 2 November. Attribute a trade to the phase of its **entry broker date**, even if its exit occurs in the next phase. Include carryover risk in whole-account monitoring, but exclude pre-start entries/P&L from the official trade cohort. Never reset EA risk latches or session counts just to create a fresh reporting log.
