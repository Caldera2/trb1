# Previous studies and dates already examined

Reviewed 30 November 2026. Existing study source files and results were preserved. This inventory supersedes stale statements that VWAP never completed.

| Idea | Dates examined | Recorded result | Interpretation |
|---|---|---|---|
| Breakout buffer 10 → 20 points | 22 Jul–20 Oct 2026, 21 Oct–25 Nov 2026; 1–20 Jul 2026 partial | Earlier stress +$19.13 → +$36.26 but WR fell and GBPUSD DD rose; recent stress −$88.60 → −$77.71 remained negative. July EURUSD/GBPUSD completed; USDJPY unverified. | Failed criteria; incomplete July is not a three-pair holdout. |
| Block GBPUSD shorts | 5 Jan–30 Jun 2026, plus Jan–Mar / Apr–Jun runs | Stress −$377.79 → −$287.60, WR +0.51pp vs required +3pp, first-half WR lower. | Failed. Direction asymmetry was discovered on older outcomes and did not generalize enough. |
| Session tick-volume VWAP | 6 Jan–30 Jun 2025, plus Jan–Mar / Apr–Jun runs | Completed on 30 Nov: 293 → 292 trades, stressed WR 25.256% → 25.000%, net −$162.98 → −$168.17, USDJPY DD 14.28% → 14.54%, additional USDJPY modify rejection. | Failed; original FINAL_RESULTS.md is stale. |
| Range / closed D1 ATR filter, bounds 0.05–0.80 | 1 Jul–31 Dec 2025 | 287 → 272 trades, stress −$221.34 → −$187.00, native WR 23.00% → 23.53%; largest pair DD 8.33% → 8.22%. | Improved some development metrics but failed positive-stressed-net gate. |
| Break-even off, 0.5R, 1R, 1.5R | 1 Jul–31 Dec 2025 | Every pooled arm negative after stress; early 0.5R reduced DD/loss but lowered WR. | No accepted BE change. |
| TP 2R → 1.5R | 22 Jul–20 Oct and 21 Oct–25 Nov 2026 | WR increased but net worsened in both; earlier stress +$19.13 → −$38.76, recent −$88.60 → −$91.01. | Failed. |
| Midpoint SL / 2R TP and range SL / 2.5R TP at three BE levels | 1 Jul–31 Dec 2025 | Every arm worse than same-BE control on pooled stressed net; midpoint maximum pair DD 14.13%. | Failed. |
| Opening anchor, cutoff and ordinary session handling | Range/DST mechanics and exit/restart checks in prior reports | Verified particular SERVER range endpoints and exits; no standalone profitable session-anchor or earlier-cutoff A/B study was found in the reviewed reports. | A mechanical range-time match does not prove the SERVER 08:00 anchor is a profitable London-open model. New 10:00 cutoff screen retains that anchor. |

References: `checks/breakout_confirmation_2026-11-29/{plan.json,RESULTS.md}`, `checks/direction_filter_2026-11-29/{plan.json,FINAL_RESULTS.md,summary.json}`, `checks/vwap_confirmation_2026-11-29/{PREREGISTRATION.md,plan.json,summary.json}`, `checks/be_review_2026-11-30/{RESEARCH_PLAN.md,screen_results.json}`, `checks/target_study_2026-11-29/summary.json`, `checks/sl_tp_study_2026-11-30/{PLAN.md,summary.json}`.

The core covered date blocks are Jan–Jun 2025, Jul–Dec 2025, Jan–Jun 2026, partial early Jul 2026, Jul–Oct 2026 and Oct–Nov 2026. They cannot now be called untouched. Other years being present in cached history does not prove no previous inspection or comparable tick coverage. The reserved final period is 1 Dec 2026–31 May 2027, future as of this review; a final evaluation must use a candidate locked before observing that period. Repeatedly screening old windows can overfit even when every failed arm is disclosed.

## VWAP completion correction

`checks/vwap_confirmation_2026-11-29/FINAL_RESULTS.md` was written before the fourth attempt completed. The newer `summary.json` and the 18 complete full/half1/half2 metrics files have the same current plan SHA-256 `82a5a94fef5fccffb79140cce8ffe3e02b8d6906a6e7f4da832f27363476ebf0`. All three pairs have matched bar/tick counts in each A/B comparison. The summary status is FAIL. Earlier interrupted attempts remain preserved and unscored.

| Window | Control trades / stressed WR / stressed net | VWAP trades / stressed WR / stressed net |
|---|---|---|
| Jan–Jun 2025 | 293 / 25.256% / −$162.98 | 292 / 25.000% / −$168.17 |
| Jan–Mar 2025 | 133 / 28.5714% / −$22.21 | 132 / 28.0303% / −$26.67 |
| Apr–Jun 2025 | 160 / 22.500% / −$136.68 | 160 / 22.500% / −$136.68 |

| Pair, full interval | Control trades / stressed net / DD | VWAP trades / stressed net / DD |
|---|---|---|
| EURUSD | 97 / −$79.26 / 10.45% | 97 / −$79.26 / 10.45% |
| GBPUSD | 104 / +$35.46 / 5.27% | 104 / +$35.46 / 5.27% |
| USDJPY | 92 / −$119.18 / 14.28% | 91 / −$124.37 / 14.54% |

Full and half runs start from independent deposits, so half-run net totals need not sum to the full-run result. Error counters record one GBPUSD event in each full/first-half control and candidate, plus one USDJPY candidate event vs zero in control. No VWAP study job or active tester worker was identified at initial inspection. The existing portable terminal was open and idle; it was not closed, restarted or reused.
