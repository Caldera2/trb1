# STOP RULE TRIGGERED — configuration drift from the frozen experiment

Read-only review of demo account 5636781 / Headway-Demo, 24 October through **2026-11-11 10:00:28.872 Lagos on 11 November 2026**. The verdict concerns departure from the frozen experiment, not a demonstrated tenfold sizing bug. Risk was intentionally changed in this conversation following the explicit instruction **use 5% risk**. Arithmetic against the larger budget does not establish acceptable risk, profitability or compliance with the old validation configuration.

MT5 trading controls, EAs, inputs, existing presets, source and profiles were left unchanged. Live input dialogs were viewed, exported as new evidence copies and cancelled; no setting was loaded or applied. The original chart view was restored. Algo Trading remains enabled under the read-only instruction; this report does not enact the STOP verdict.

## 1. Current loaded inputs: all 76 frozen fields checked

| Input | Frozen on each pair | Loaded on each pair |
| --- | --- | --- |
| InpRiskPercent | 0.5 | 5.0 |
| InpMaxDailyLoss | 2.0 | 0.0 — disabled |
| InpMaxTrades | 1 | 0 — unlimited |

The same differences occur on EURUSD, GBPUSD and USDJPY: **9 differences among 228 legacy-field comparisons; the other 219 match**. Current source has an additional 77th input, **InpHoldLosingToSL=true**, absent from the frozen schema on all three charts. It permits protected losers to survive risk/time exits. That schema/build departure is also outside the original test.

Magic numbers remain EURUSD 26021201, GBPUSD 26021202 and USDJPY 26021203. Sizing remains equity mode; M5, filters, 08:00 opening anchor, 12:00 server cutoff, 2R target and BE settings match their frozen values. Full readback: [all_228_input_comparisons.csv](snapshot_20261111_094050/all_228_input_comparisons.csv), [input_differences.csv](snapshot_20261111_094050/input_differences.csv), [extra_inputs.csv](snapshot_20261111_094050/extra_inputs.csv). The original preset files were not overwritten.

The frozen binary is 4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27. The installed binary is **v1.03 / 9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256**. Hashes alone would not have caught the earlier 5% change while the old binary was still installed.

## 2. When and how the configuration changed

| Date / Lagos time | Evidence and resulting configuration |
| --- | --- |
| 24–25 Oct | Frozen presets use 0.5%, daily equity guard 2%, count cap 1; final three magics. |
| 26 and 28 Oct | Three real entries have SIZING budgets around $5, consistent with 0.5%. |
| 5 Nov 10:12:24.413 EURUSD; 10:15:57.809 GBPUSD; 10:16:04.837 USDJPY | Native reinitializations correlate with the approved GUI Inputs edits to 5%. Verification images are timestamped 10:14:48 EURUSD, 10:16:00 GBPUSD and 10:16:07 USDJPY. |
| 10 Nov 07:35 | First recorded entry after the risk change: USDJPY 0.60, budget $49.6140, 5%. |
| 10 Nov evening | v1.01 adds hold-losing-to-SL; the runtime 5% value is retained. |
| 11 Nov 07:54:31–39 | Approved v1.02 sets daily equity rule to zero and clears its saved halts; 5% remains. |
| 11 Nov 08:43:59–08:44:06 | Approved v1.03 sets count cap to zero; fresh signals and one position per symbol remain. 5% remains. |
| 11 Nov fresh readback | All three charts confirm 5% / daily guard off / unlimited entries / hold-losing option on. |

The 5 November initialization messages do not themselves print risk percent. They correlate with the existing runtime-change audit and the saved native verification images, so those verification times bound the accepted value rather than claiming an otherwise unlogged keystroke instant. The audit JSON explicitly records InpRiskPercent 0.5 -> 5.0; its old pending-visual status is not used as sole proof. The later native exports and this fresh readback independently confirm 5%.

The session also explicitly requested removal of the daily limits and unlimited trade count. This is documented user-directed configuration drift; no evidence suggests that the frozen .set files silently changed themselves.

| Saved profile | Files | Risk / guard / count | Interpretation |
| --- | --- | --- | --- |
| Default | chart28/29/30.chr | 0.5 / 2.0 / 1 | Old saved copy; not the live readback. |
| ORB_Forward_Frozen_20261025 | chart28/29/30.chr | 5.0 / 2.0 / 1 | Saved 10 Nov 15:39:22 Lagos. The name Frozen does not mean its inputs still match the frozen presets. |
| Live readback | three newly exported evidence files | 5.0 / 0.0 / 0 | Later live changes are not fully represented by the saved profile files. |

Saved-file state does not by itself prove which profile was active at every earlier instant. What is confirmed is the approved Inputs change, correlated reinitializations/verification, saved 5% profile and live 5% state. Profile evidence: [saved_profile_inputs.json](snapshot_20261111_094050/saved_profile_inputs.json).

## 3. Every recorded ORB entry since 24 October

All times below are Lagos. **Equity at sizing is reconstructed from the logged budget and independently evidenced risk epoch. It is not an independently captured exact fill-time equity.** The full ledger also records the nearest equity sample and its time difference; market P&L can change between sizing, filling and that sample. Dividing a budget by an assumed risk to reconstruct equity must not be treated as an independent PASS of the proposed new precondition.

| Position | Entry Lagos | Symbol / magic | Budget USD | Day baseline | Equity at sizing* | Risk | Lots |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1374381188 | 2026-10-26 10:35:06.788 | EURUSD / 26021201 | 4.9702 | 994.04 | 994.04 | 0.5% | 0.04 |
| 1386131429 | 2026-10-28 07:35:09.321 | GBPUSD / 26021202 | 5.0112 | 1002.24 | 1002.24 | 0.5% | 0.06 |
| 1386152028 | 2026-10-28 07:40:16.085 | EURUSD / 26021201 | 5.0139 | 1002.24 | 1002.78 | 0.5% | 0.09 |
| 1447401992 | 2026-11-10 07:35:02.003 | USDJPY / 26021203 | 49.6140 | 992.28 | 992.28 | 5% | 0.60 |
| 1452631569 | 2026-11-11 07:35:01.495 | EURUSD / 26021201 | 48.6455 | 972.91 | 972.91 | 5% | 0.81 |
| 1452631568 | 2026-11-11 07:35:01.605 | GBPUSD / 26021202 | 48.6455 | 972.91 | 972.91 | 5% | 0.51 |
| 1452647900 | 2026-11-11 07:40:11.623 | USDJPY / 26021203 | 48.7925 | 972.91 | 975.85 | 5% | 0.84 |
| 1452937759 | 2026-11-11 09:05:00.912 | EURUSD / 26021201 | 46.2755 | 972.91 | 925.51 | 5% | 0.87 |
| 1452969472 | 2026-11-11 09:15:01.263 | USDJPY / 26021203 | 48.7985 | 972.91 | 975.97 | 5% | 0.62 |

| Position / side | Entry | Original SL | TP | Actual exit | Broker reason / comment | Closed net USD |
| --- | --- | --- | --- | --- | --- | --- |
| 1374381188 SELL | 1.12105 | 1.12200 | 1.11900 | 1.11900 | TP [tp 1.11900] | 8.20 |
| 1386131429 SELL | 1.32840 | 1.32920 | 1.32695 | 1.32925 | SL [sl 1.32920] | -5.10 |
| 1386152028 SELL | 1.11150 | 1.11204 | 1.11042 | 1.11204 | SL [sl 1.11204] | -4.86 |
| 1447401992 SELL | 157.957 | 158.090 | 157.703 | 158.008 | DAILY_GUARD ORB\|DAILYLOSS | -19.37 |
| 1452631569 SELL | 1.11523 | 1.11583 | 1.11403 | 1.11524 | DAILY_GUARD ORB\|DAILYLOSS | -0.81 |
| 1452631568 SELL | 1.33337 | 1.33431 | 1.33149 | 1.33335 | DAILY_GUARD ORB\|DAILYLOSS | 1.02 |
| 1452647900 BUY | 158.893 | 158.803 | 159.079 | 158.803 | SL [sl 158.803] | -47.61 |
| 1452937759 SELL | 1.11530 | 1.11583 | 1.11424 | 1.11424 | TP [tp 1.11424] | 92.22 |
| 1452969472 BUY | 158.928 | 158.803 | 159.175 | — | OPEN  | OPEN |

Reasons use the native deal reason/comment and actual exit price. Configured TP text in generic CLOSE messages was not used as proof of a TP. Net includes all entry/exit commission, swap and fee cash flows. Open floating P&L is separate from closed net. Full ledger: [all_ORB_entries_since_20261024.csv](snapshot_20261111_094050/all_ORB_entries_since_20261024.csv) and [trade_ledger.json](snapshot_20261111_094050/trade_ledger.json). All nine entries have matching real SIZING lines; no virtual fixture logs are included.

There are **3 entries at 0.5%**, all before 2 November, with total closed net **-$1.76**. There are **6 entries at 5%**, five closed with total realized net **+$25.45** and one still open at this snapshot. The +$92.22 EURUSD TP belongs to the 5% experiment and is kept there along with its losses. There are no recorded 0.5% entries from the proposed 2 November start through this review.

## 4. Every daily-equity guard event and closure

| Instance trigger Lagos | Instance / magic | Equity | Baseline | Printed threshold | Limit |
| --- | --- | --- | --- | --- | --- |
| 2026-11-10 07:46:52.113 | USDJPY / 26021203 | 971.40 | 992.28 | 972.43 | 2% |
| 2026-11-10 07:46:52.113 | GBPUSD / 26021202 | 971.40 | 992.28 | 972.43 | 2% |
| 2026-11-10 07:46:52.114 | EURUSD / 26021201 | 971.40 | 992.28 | 972.43 | 2% |
| 2026-11-11 07:46:14.735 | GBPUSD / 26021202 | 953.17 | 972.91 | 953.45 | 2% |
| 2026-11-11 07:46:14.736 | EURUSD / 26021201 | 953.17 | 972.91 | 953.45 | 2% |
| 2026-11-11 07:46:14.757 | USDJPY / 26021203 | 952.89 | 972.91 | 953.45 | 2% |

| Position / symbol | Native close Lagos | Comment | Exit | Net USD | Equity in close context |
| --- | --- | --- | --- | --- | --- |
| 1447401992 USDJPY | 2026-11-10 07:46:52.998 | ORB\|DAILYLOSS | 158.008 | -19.37 | 971.40 |
| 1452631569 EURUSD | 2026-11-11 07:46:15.220 | ORB\|DAILYLOSS | 1.11524 | -0.81 | 953.17 |
| 1452631568 GBPUSD | 2026-11-11 07:49:50.425 | ORB\|DAILYLOSS | 1.33335 | 1.02 | 960.45 |

There are **six per-instance latch events across two broker days, and three actual guard closures**. On 10 November only USDJPY had owned exposure to close; the other instances still latched the whole-account event. On 11 November all three latched near 07:46; EURUSD closed then, GBPUSD closed later under the persisted halt after recovering, and the losing USDJPY stayed protected until its later SL. The final USDJPY -$47.61 loss did not cause the earlier guard event; that event used floating equity. On 11 November the exact threshold was 972.91 x 0.98 = 953.4518, printed as 953.45. Full records: [guard_reconciliation.json](snapshot_20261111_094050/guard_reconciliation.json).

## 5. Equity and gaps since 2 November

Period starts 2 November 00:00 Lagos; as-of **2026-11-11 10:00:28.872 Lagos**. The observed running peak is reset analytically for this period, rather than copying the logger's older all-time peak. Zero startup equity is excluded from market drawdown, and all such rows are retained as invalid evidence. Because 2 November and other windows have no coverage, the exact full-period peak and maximum drawdown are **UNKNOWN**. The table gives observed sample statistics; current drawdown and headroom are conditional on that observed peak, not a certification of the complete 12% rule.

| Measure | Value |
| --- | --- |
| Running period peak, including current API point | $1022.41 |
| Recorded peak time | 2026-11-11 09:22:10.000 Lagos |
| Current API equity | $999.00 |
| Current drawdown | 2.2897% |
| Maximum sampled rolling drawdown | 9.5346% |
| Worst sample / equity | 2026-11-11 09:06:10.000 / $897.67 |
| Peak in force at that worst sample | $992.28 |
| 12% stop equity at current peak | $899.72 |
| Current distance above that equity threshold | $99.28 |
| Distance to 12% in drawdown percentage points | 9.7103 |

The later peak is not applied retrospectively to an earlier trough. The positive connected-only subset gives the same sampled peak and maximum drawdown in this dataset. There are 2082 period samples, 2050 positive-equity samples and 1434 positive connected samples; 32 zero/nonpositive startup rows are excluded. Minute sampling, disconnected rows and the gaps below mean the true unobserved maximum cannot be certified. The sampled values do not themselves show a 12% breach; configuration drift independently triggers the review verdict.

Every gap longer than two minutes overlapping 07:00–16:00 is listed below, clipped to that day's review window. Today is clipped at the snapshot, not treated as missing through 16:00. Weekend rows are shown for completeness and are not trading-day failures.

| Date / day | Unrecorded part of 07:00–16:00 Lagos | Overlap minutes | Trading day |
| --- | --- | --- | --- |
| 2026-11-02 Mon | 07:00:00–16:00:00 | 540.00 | yes |
| 2026-11-03 Tue | 07:00:00–15:54:02 | 534.03 | yes |
| 2026-11-03 Tue | 15:57:02–16:00:00 | 2.97 | yes |
| 2026-11-04 Wed | 07:00:00–16:00:00 | 540.00 | yes |
| 2026-11-05 Thu | 07:00:00–08:21:18 | 81.30 | yes |
| 2026-11-05 Thu | 13:06:19–16:00:00 | 173.68 | yes |
| 2026-11-06 Fri | 07:00:00–16:00:00 | 540.00 | yes |
| 2026-11-07 Sat | 07:00:00–16:00:00 | 540.00 | weekend |
| 2026-11-08 Sun | 07:00:00–14:14:08 | 434.13 | weekend |
| 2026-11-08 Sun | 15:48:09–16:00:00 | 11.85 | weekend |
| 2026-11-09 Mon | 07:00:00–16:00:00 | 540.00 | yes |
| 2026-11-10 Tue | 07:00:00–07:34:08 | 34.13 | yes |
| 2026-11-10 Tue | 08:58:10–13:31:04 | 272.90 | yes |
| 2026-11-10 Tue | 15:39:05–16:00:00 | 20.92 | yes |

There are 14 day-window overlaps, 11 on trading weekdays. Full original last/next timestamps and full gap durations: [logger_gaps_over_2_minutes_0700_1600_Lagos.csv](snapshot_20261111_094050/logger_gaps_over_2_minutes_0700_1600_Lagos.csv). Disconnected-but-still-recording samples are counted separately in [daily_logger_coverage.csv](snapshot_20261111_094050/daily_logger_coverage.csv). No row gap is not proof of an unbroken broker connection.

## 6. Open positions and pending orders at the final snapshot

| Position / symbol | Side / lots | Entry | Original SL | Current SL | TP | Native USD loss at original SL | Native USD loss at current SL |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1452969472 USDJPY | BUY 0.62 | 158.928 | 158.803 | 158.803 | 159.175 | 48.80 | 48.80 |

Balance **$1017.73**, equity **$999.00**; 1 open position(s), 0 pending order(s), connected. Native OrderCalcProfit estimates are recorded before future execution costs/gaps. The previously reported EURUSD 0.87 short has now closed at TP for +$92.22; the remaining USDJPY is a later separate 0.62-lot trade, not an extra fill of the earlier 0.84-lot loser. Details: [account_final.json](snapshot_20261111_094050/account_final.json) and [open_position_risks_final.json](snapshot_20261111_094050/open_position_risks_final.json). Algo Trading remains enabled; no halt, restoration or setting change was performed.

## 7. Evidence separation recommendation only

Preserve all raw files and classify by **entry-time configuration**, keeping whole positions, entry/exit costs and all wins and losses together:

1. Frozen-risk 0.5% pre-start evidence: the 26/28 October positions, with their operational coverage limitations retained. Do not silently promote these into an official continuous forward-test period.
2. Non-frozen 5% experiment: every position opened after the documented risk change, including the +$92.22 TP. Split this evidence further by v1.00 original guard/count, v1.01 hold-losing policy, v1.02 daily guard disabled, and v1.03 unlimited count. A position surviving a build transition keeps both entry and later-management context.
3. Official frozen-validation evidence: keep separate and require a dated record of the actually loaded frozen configuration and host coverage. No such later restoration is claimed by this review, and no 0.5% entry after 2 November was found. The 5% results cannot be substituted into the original 0.5% tester comparison or 137-trade reference.

These are log/evidence labels, not a proposal or execution of an input/source change. The requested Prompt B precondition is preserved verbatim in [PROMPT_B_PRECONDITION_ADDENDUM.md](PROMPT_B_PRECONDITION_ADDENDUM.md); the operational monitor and frozen rules were not edited. A 76-field check should also record any new extra input and the binary mismatch. The generic CLOSE TP-label gap remains a logging recommendation only, with no build change.

Read-only review complete. Raw provenance, API snapshots and native input exports are retained under snapshot_20261111_094050. No claim of profitability, formal original-test PASS or complete outage-free coverage is made.
