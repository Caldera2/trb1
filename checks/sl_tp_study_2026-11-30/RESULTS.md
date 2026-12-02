# Initial SL / TP and break-even screen results

**Run date:** 30 November 2026 (Lagos).  **Status:** exploratory only; all test dates had already been inspected and are not an untouched evaluation.
**Preregistered plan SHA-256:** `de657ffb7be62916feddc0783b0012a978707de8d010dcf6ac129344dabfdbd6`.
**Build:** frozen `ORB_EA.ex5` SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; portable tester only, 18 new runs; 100% real ticks; 250 ms execution delay; $993 independent per-symbol deposit; 0.5% equity risk; frozen remaining inputs.
**Cost assumption:** tester-native costs plus a hypothetical $7 per round-trip standard lot. Tester commission was zero; the extra charge is a sensitivity stress, not verified broker commission/slippage.

## Pooled results

W/L/F are native net outcomes. Stress win rate counts positions still positive after subtracting the extra $7/lot. Drawdown is the largest individual-symbol relative equity drawdown; symbols were tested in separate accounts, so this is not a simultaneous portfolio drawdown.

| SL / TP | BE | Trades | W/L/F | Win rate | Stress win rate | Avg win / loss | Net / expectancy | Stress net / expectancy | PF | Max pair DD | Min-lot rejects | Invalid-stop skips | Screen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Opposite-range SL / 2R TP | 0.5R | 287 | 49/181/57 | 17.07% | 17.07% | $8.25 / $-2.55 | $-56.86 / $-0.198 | $-150.52 / $-0.524 | 0.877 | 7.56% | 0 | 0 | control |
| Midpoint SL / 2R TP | 0.5R | 287 | 46/189/52 | 16.03% | 16.03% | $8.89 / $-2.84 | $-128.78 / $-0.449 | $-275.57 / $-0.960 | 0.760 | 9.77% | 0 | 0 | FAIL |
| Opposite-range SL / 2.5R TP | 0.5R | 287 | 36/186/65 | 12.54% | 12.54% | $9.96 / $-2.47 | $-100.97 / $-0.352 | $-194.21 / $-0.677 | 0.780 | 8.88% | 0 | 0 | FAIL |
| Opposite-range SL / 2R TP | 1.0R | 287 | 66/196/25 | 23.00% | 23.00% | $8.09 / $-3.38 | $-128.87 / $-0.449 | $-221.34 / $-0.771 | 0.806 | 8.33% | 0 | 0 | control |
| Midpoint SL / 2R TP | 1.0R | 287 | 57/201/29 | 19.86% | 19.86% | $8.62 / $-3.49 | $-210.19 / $-0.732 | $-354.60 / $-1.236 | 0.700 | 14.13% | 0 | 0 | FAIL |
| Opposite-range SL / 2.5R TP | 1.0R | 287 | 53/201/33 | 18.47% | 18.47% | $9.71 / $-3.31 | $-150.59 / $-0.525 | $-243.20 / $-0.847 | 0.774 | 9.08% | 0 | 0 | FAIL |
| Opposite-range SL / 2R TP | 1.5R | 287 | 80/198/9 | 27.87% | 27.87% | $8.13 / $-3.86 | $-113.84 / $-0.397 | $-206.73 / $-0.720 | 0.851 | 8.47% | 0 | 0 | control |
| Midpoint SL / 2R TP | 1.5R | 287 | 71/210/6 | 24.74% | 24.74% | $8.67 / $-3.97 | $-217.97 / $-0.759 | $-362.03 / $-1.261 | 0.739 | 12.38% | 0 | 0 | FAIL |
| Opposite-range SL / 2.5R TP | 1.5R | 287 | 65/205/17 | 22.65% | 22.65% | $9.70 / $-3.73 | $-135.07 / $-0.471 | $-227.82 / $-0.794 | 0.824 | 8.55% | 0 | 0 | FAIL |

The same-BE controls come from the previous frozen 2R/range-stop real-tick runs; bars/ticks matched across the three BE levels per symbol. The new midpoint and 2.5R runs also had matching per-symbol bar/tick totals. All recorded order/close/SL-modification errors were zero. Each candidate retained 100% of control trades. No risk-budget/minimum-lot rejections or broker stop-distance skips were logged in any arm.

## Candidate change vs matching-BE control

| Candidate | BE | Delta native net | Delta stressed net | Pair drawdown delta pp (EUR/GBP/JPY) | Gate |
|---|---:|---:|---:|---:|---|
| Midpoint SL / 2R TP | 0.5R | $-71.92 | $-125.05 | +2.89 / +2.21 / +1.15 | FAIL |
| Opposite-range SL / 2.5R TP | 0.5R | $-44.11 | $-43.69 | +0.52 / +1.32 / +1.00 | FAIL |
| Midpoint SL / 2R TP | 1.0R | $-81.32 | $-133.26 | +0.14 / +5.80 / +1.21 | FAIL |
| Opposite-range SL / 2.5R TP | 1.0R | $-21.72 | $-21.86 | +1.07 / +0.75 / +0.85 | FAIL |
| Midpoint SL / 2R TP | 1.5R | $-104.13 | $-155.30 | +5.01 / +3.91 / +2.05 | FAIL |
| Opposite-range SL / 2.5R TP | 1.5R | $-21.23 | $-21.09 | +1.65 / -0.16 / +0.90 | FAIL |

## Pair-level result details

The full per-symbol data are in [PAIR_RESULTS.md](PAIR_RESULTS.md) and the complete machine-readable output is in [summary.json](summary.json).

## Quote, fill, rounding, and broker restrictions

For a buy, the pre-send entry is Ask; the range-edge or midpoint SL is rounded down to a trade tick, and the TP is rounded up. For a sell, entry is Bid; SL rounds up and TP down. This rounds the stop outward (slightly increases planned risk) and target outward. The spread is therefore part of the executable entry side; stop validity is checked against Bid for a buy and Ask for a sell. The EA requires max(stops level, freeze level) plus one trade tick of distance. It skips the order if that check fails.
The EA computes the R distance from the pre-send quote and submits fixed absolute SL/TP prices with the market order. It does not re-anchor them after a different fill. A worse buy fill increases entry-to-SL risk and reduces entry-to-TP reward; a worse sell fill does the analogous thing. In the matched logs, the 2R midpoint orders had median quote/fill R 2.000/2.000; the 2.5R target orders had median 2.504/2.505. Fill-price deviations were too small in the matched sample to move the median, but each exact ratio and the matched count are recorded by pair in the JSON. The actual reward/risk can still differ per trade due to tick rounding, fills, gaps and exit slippage.
Across all 18 new runs, the journal showed zero invalid-stop-distance skips, zero broker invalid-stops messages, and zero order/protection errors. The initial SL and TP therefore complied with the tester's symbol restrictions for the trades that were sent; this does not guarantee every future broker quote will pass.

## Existing 1.5R target study

The earlier 1.5R TP study already failed in both windows. In 22 Jul–20 Oct 2026, win rate rose from 32.85% (45/137) to 35.77% (49/137), but native net fell from +$84.23 to +$25.64 and the extra-cost result moved from +$19.13 to −$38.76. In 21 Oct–25 Nov, win rate rose from 20.31% (13/64) to 25.00% (16/64), while net declined from −$66.48 to −$69.03 and stress from −$88.60 to −$91.01. It failed the prior rule and was not rerun as a new candidate.

## Conclusion

No tested SL/TP/BE combination passes the preregistered gate. The midpoint stop and 2.5R target both remain negative after the cost stress and are worse than their same-BE controls on pooled stressed net. Later BE thresholds sometimes raise win rate, but they do not rescue expectancy or net results. No source change is justified by these results; the current source already exposes the stop mode and target R as configurable inputs. Do not deploy these variants. Keep the reserved 1 Dec 2026–31 May 2027 window untouched for a future locked candidate; as of this test it is not yet available.

**No changes were installed on the running account.** The candidate settings were used only in the isolated tester; the frozen `.ex5` and source in the portable research terminal were verified before the run, and the connected terminal PID was unchanged before/after.
