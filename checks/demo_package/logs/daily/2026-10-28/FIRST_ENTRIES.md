Initial live-entry checks — 28 October, observed about 07:42–07:43 Lagos.

The first two natural positions are protected and their logged planned native SL losses fit their budgets. This checks entry protection, quote-based TP, planned sizing and magic ownership only. BE and exit behavior remain pending. The earlier host interruption remains NOT CLEAN.

| Symbol | Position ID | Side / lots | Magic | Filled entry | Original SL | TP | Logged native SL loss | Logged budget |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GBPUSD | 1386131429 | SELL / 0.06 | 26021202 | 1.32840 | 1.32920 | 1.32695 | 4.50000000 | 5.01120000 |
| EURUSD | 1386152028 | SELL / 0.09 | 26021201 | 1.11150 | 1.11204 | 1.11042 | 4.86000000 | 5.01390000 |

Exact sizing messages:

```text
GBPUSD SIZING budget=5.01120000 final_volume=0.06000000 native_SL_loss=4.50000000 entry=1.32845 SL=1.32920 currency=USD
EURUSD SIZING budget=5.01390000 final_volume=0.09000000 native_SL_loss=4.86000000 entry=1.11150 SL=1.11204 currency=USD
```

GBPUSD TP is 1.32845 - 2 × (1.32920 - 1.32845) = 1.32695. Its fill is 0.00005 below the pre-send quote, so the actual fill-to-TP ratio differs from 2R; the frozen P2 rule uses the pre-send quote. EURUSD TP is 1.11150 - 2 × (1.11204 - 1.11150) = 1.11042. Both opening orders and current position snapshots carry correct-side SL and TP. Both lot sizes match their SIZING records and both magics match the final symbol assignments.

All three logged opening ranges agree with complete native M1 and M5 bars by **0 points**:

- EURUSD high 1.11204 / low 1.11162.
- GBPUSD high 1.32920 / low 1.32887.
- USDJPY high 157.930 / low 157.825.

The original SL of each short is its range high. No forced order, stop modification, manual close, session reset, source/input change or restart was performed. A `Recovered position` line after a new order is ordinary EA bookkeeping and is not a completed live restart test.

[Trade reconciliation](trade_mechanics.json), [range comparison](range_bar_comparison.json), [native Experts log](raw/experts_20261028.log), [current review](review_latest.json). The recorder continues to collect later trade events.
