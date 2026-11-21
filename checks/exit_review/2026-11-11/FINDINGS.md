# Review of losing closes and TP labels — 11 November 2026

The native broker history contains **no TP closure with a negative net result** among the seven closed positions belonging to magics 26021201/26021202/26021203 in the export from 24 October through this review. Closing-deal reasons: **one TP, three SL, three EA exits**. Net results include all exported entry/exit commission, swap and fees.

The confirmed TP is EURUSD position **1374381188**, closed on **26 October**, broker reason `DEAL_REASON_TP`, comment `[tp 1.11900]`, net **+$8.20**.

## Today's real trades

| Position | Direction | Entry | Actual close | Original TP | Broker closing reason | Net USD |
| --- | --- | --- | --- | --- | --- | --- |
| EURUSD 1452631569 | SELL | 1.11523 | 1.11524 | 1.11403 | EXPERT, `ORB\|DAILYLOSS` | -0.81 |
| GBPUSD 1452631568 | SELL | 1.33337 | 1.33335 | 1.33149 | EXPERT, `ORB\|DAILYLOSS` | +1.02 |
| USDJPY 1452647900 | BUY | 158.893 | 158.803 | 159.079 | SL, `[sl 158.803]` | -47.61 |

EURUSD closed at **07:46:15 Lagos** and GBPUSD at **07:49:50 Lagos**, before the daily equity rule was disabled on the live charts at 07:54. USDJPY closed at **08:03:46 Lagos**, exactly at its SL, after the daily guard was disabled. It did not close at its TP. All three deals have zero commission, swap and fees in the broker export.

## Why the log can be confusing

`OnTradeTransaction` currently prints the original order's `SL=` and `TP=` on every OPEN and CLOSE message. It does not put the broker's closing reason or realized profit into that generic CLOSE message. The presence of `TP=159.079` in the USDJPY close line reports the configured target; its separate `fill=158.803` field reports the actual exit. The broker's closing reason confirms SL.

The Experts tab also contains explicitly named virtual test-program logs with fake fills. They are not account deals. This review uses real native deal history and the three live magics, excluding those fixtures.

[Native broker-deal export](native_deals.tsv), [full machine-readable findings](findings.json), [reproducible analysis](analyze.py), [read-only exporter source](ORB_Exit_Review.mq5).

No EA source, binary, risk input or position protection was changed for this review. A specific chart touch has not been reconstructed from ticks; the conclusion concerns recorded closing deals. The current chart state or a displayed TP value alone does not establish the historical exit reason.
