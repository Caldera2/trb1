# V4.2 stop, target and spread diagnostics

The eight matching, hash-verified frozen May and November journals contain 4,173 native signals, including 3,008 liquidity-or-stop rejects and 822 native spread rejects. Initial risk and final reward below are signed price distances from the native rounded entry. The raw structural boundary is checked against Bid for a long and Ask for a short. A crossing flag describes the quote geometry. It does not replace the first gate that actually fired. [Frozen reconciliation](frozen_rejection_manifest.json) · [Per-detector breakdown](frozen_rejection_summary.csv)

| First gate | Count | What the frozen record establishes |
|---|---:|---|
| Liquidity or stop, with positive final reward | 2,998 | All had positive initial risk. Nineteen also had a quote at or through the raw structural boundary. |
| Liquidity or stop, with nonpositive final reward | 10 | All had positive initial risk. |
| Spread relative to initial stop | 817 | Twelve also had a quote at or through the raw structural boundary. |
| Absolute spread cap | 5 | One also had a quote at or through the raw structural boundary. |
| Spread relative to reward | 0 | This reason comes after absolute spread and spread to stop. |

The archive records the final native eligibility target. It cannot reliably identify which of those 3,008 rows failed because a nearer level clipped a valid projected target. It also cannot enumerate subsequent gates for a row that already failed. The per-opportunity diagnostic preserves these unknowns. [Per-opportunity evidence](frozen_rejection_detail.csv)

The new journal records the projected target before clipping, rounded final target, required reward after configured costs, raw and padded stops, decision Bid/Ask and stop/freeze clearance. It retains the exact first native status and adds a diagnostic reason for nonpositive risk, insufficient projection, a clip that caused rejection, insufficient reward before any clip, broker stop versus target clearance, limit clearance, stale quote or a crossed structural boundary. Crossing and clipping are also independent fields. The native absolute spread, spread-to-stop and spread-to-reward states retain their original order. The collector never submits an order. Prospective follow-up uses the fixed V4 target, time exit, price handling, spread stress, slippage, commission and minimum-lot budget. [Diagnostic implementation](../../tests/ORB_V42_Diagnostics.mqh) · [Frozen price replay](../../tools/trb1_v4_replay.py)

Regenerate the frozen breakdown from the local archived V4 files.

~~~powershell
python tools/trb1_v42_rejections.py --capture .validation/v4qfx .validation/v4qrem .validation/v4metretry
~~~
