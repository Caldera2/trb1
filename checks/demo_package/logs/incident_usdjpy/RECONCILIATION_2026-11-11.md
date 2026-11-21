# Read-only reconciliation — USDJPY and the three morning closes

**CONFIRMED: the factor of ten comes from the approved runtime risk setting of 5%, rather than the original 0.5% reference.** The USDJPY entry was budgeted at **$48.79250000**, sized at **0.84 lots**, and filled at **0.84 lots**. Its all-in SL loss was **$47.61**, or **97.5765% of its actual logged budget**, below the P5 ceiling of **$56.111375**. These records do not show an unexplained volume increase or a P5 overrun for this position.

The original approximately $4.97 budget belongs to the earlier 0.5% configuration. The conversation authorized `use 5% risk`; the documented 5 November runtime change is `InpRiskPercent 0.5 -> 5.0`. Independent native input exports on 10 November and before/after the 11 November changes show 5.0 for all three instances. The original validated 0.5% experiment and its frozen manifest must not be confused with this changed configuration. This reconciliation is not a fresh validation of the entire strategy.

## Evidence and scope

Account **5636781**, Headway-Demo, USD, hedging; magics EURUSD **26021201**, GBPUSD **26021202**, USDJPY **26021203**. Raw evidence is in [snapshot_20261111_090721](snapshot_20261111_090721/evidence_manifest.json). It includes native orders/deals, full copied Experts and terminal journals, equity samples, native presets, build manifests, entry ticks, M5 bars and native profit calculations. The old October Experts file was absent from the live log directory; its preserved complete copy under the 27 October review was used and is labelled ARCHIVED.

No order/close/modification API, chart action, EA/input/preset/Algo Trading change, source edit or terminal restart was performed. The Python API connected to the existing terminal and used read/calculation calls only. PID remained **24016**. Source/binary hashes remain those of installed v1.03. The EA itself continued trading and managing stops while Algo Trading remained enabled; that autonomous activity is recorded separately below.

## 1. USDJPY position 1452647900: every order and deal

Times in this table are **broker time (UTC+2)** as recorded by native history. Lagos is one hour earlier. Native PC journal times are preserved separately; small PC/server clock differences must not be treated as execution events.

| Record | ID | Broker setup / execution time | Action and volume | Executed price | SL / TP | Reason, comment and status |
| --- | --- | --- | --- | --- | --- | --- |
| Opening order | 1452647900 | setup 08:40:11.303; filled 08:40:11.623 | BUY 0.84 | 158.893 via deal | 158.803 / 159.079 | EXPERT; `ORB\|0\|20261111`; FILLED |
| Opening deal | 1249141560 | 08:40:11.623 | IN, BUY 0.84 | 158.893 | 158.803 / 159.079 | EXPERT; `ORB\|0\|20261111` |
| Closing order | 1452726815 | setup 09:03:46.418; filled 09:03:46.754 | SELL to close 0.84 | 158.803 | closing order fields 0 / 0 | SL; `[sl 158.803]`; FILLED |
| Closing deal | 1249208013 | 09:03:46.754 | OUT, SELL 0.84 | 158.803 | position levels 158.803 / 159.079 in native deal export | SL; `[sl 158.803]`; profit -47.61 |

Closing orders do not require new opening protection fields; the native closing deal preserves the effective position SL/TP. Entry/exit commission, swap and fee are all **0.00**. There is **one opening deal** for this position, no partial fill or scale-in, and no recorded later SL/TP modification. Opening protection and the closing deal's SL/TP agree. No BE modification for this position appears in the copied journals.

**Retcodes:** successful numeric request retcodes were not printed by this build, and history orders/deals do not expose that request field. Native order state is **4 = FILLED**, and the journal records successful acceptance/execution. No numeric retcode has been invented from the filled state. No rejected/retried request is recorded for this entry. The journal reports the opening request completed in **9262.376 ms**; this is observed latency, not proof of a particular network cause.

**Other USDJPY entries today:** at the first API snapshot (09:07 Lagos) this was the only entry. At the final check (09:15:12 Lagos), there were **two** USDJPY opening positions in today's history: the original closed 0.84-lot position above and a new **0.62-lot BUY, position 1452969472**, filled at **09:15:01.263 Lagos**, after the unlimited-entry build was enabled at 08:44. The original position had closed at 08:03:46.754 Lagos, so these are later sequential trades, not two fills or overlapping duplicate entries of position 1452647900. Both raw records are retained.

## 2. SIZING, equity, quote and actual fill

Full live SIZING line, PC log time **07:40:02.508 Lagos**:

```text
ORB [USDJPY / 26021203] SIZING budget=48.79250000 final_volume=0.84000000 native_SL_loss=48.66000000 entry=158.895 SL=158.803 currency=USD
```

The persisted **broker-day baseline was $972.91**. Its original baseline lines occur in the preceding PC-date log because the broker day begins before midnight Lagos; these lines are preserved separately. The account balance at entry was $972.91, but sizing uses **equity**, including the EURUSD/GBPUSD floating P&L.

**Equity at sizing = $975.85:** `48.7925 / 0.05 = 975.85`. This inference is independently consistent with the logger's **08:40:10 broker / 07:40:10 Lagos** sample: balance 972.91, equity 975.85, two positions. That sample was just before the USDJPY fill. An exact subsecond equity snapshot at the fill itself was not recorded and is not claimed.

| Item | Recorded value |
| --- | --- |
| Confirming closed M5 bar | 08:35 broker bar; Bid close 158.887 |
| Previous M5 bar close | 158.869 |
| Opening range high / low | 158.868 / 158.803 |
| Breakout threshold | high + 10 points = 158.878 |
| Logged pre-send BUY quote | Ask 158.895 |
| Logged spread check | 10.00 points, maximum 40.00; 0.010 price = 1.0 pip |
| Matching nearby archived ticks | Bid 158.885 / Ask 158.895; exact EA-read tick identifier was not logged |
| Actual fill | BUY 0.84 at 158.893 |
| SL / TP | 158.803 / 159.079 |
| Planned stop distance | 0.092 = 92 points = 9.2 pips |
| Actual fill-to-SL distance | 0.090 = 90 points = 9.0 pips |
| Entry slippage | fill 0.002 below planned BUY quote: **0.2 pip favorable** |
| Exit slippage | actual exit equals SL: **0.0 pip** |

USDJPY has three digits, point/tick size 0.001, pip size 0.01, contract size 100,000 and volume minimum/step 0.01. TP is exactly `158.895 + 2 * (158.895 - 158.803) = 159.079`. The actual fill was below that quote and well below TP; adverse entry slippage cannot explain an excess loss here.

## 3. Native loss calculations and P4/P5

The following were obtained with read-only `MetaTrader5.order_calc_profit`, using BUY, USDJPY and SL **158.803**. These are fresh native calculations, with the captured symbol/quote context retained; the historical logged native loss remains separate evidence.

| Calculation | Volume | Entry price | Native USD loss | Ratio to actual budget 48.7925 |
| --- | --- | --- | --- | --- |
| Planned quote / logged volume | 0.84 | 158.895 | 48.66 | 99.7284% |
| Actual fill / logged final volume | 0.84 | 158.893 | 47.61 | 97.5765% |
| Actual fill / actual deal volume | 0.84 | 158.893 | 47.61 | 97.5765% |

Both requested final-volume calculations are identical because the logged and actual volumes match exactly. The native loss reproduces the actual **-47.61** closing P&L; no entry/exit costs alter it.

- **P4 arithmetic:** 48.66 <= 48.7925 and actual volume 0.84 equals sized volume 0.84.
- **P5 arithmetic:** 47.61 <= `1.15 * 48.7925 = 56.111375`.
- At **0.5% of the same sizing equity**, the counterfactual budget would be **4.87925**, and this loss would be 9.75765 times that different budget. That is not the budget this entry used. A separate native example at 0.08 lot and the actual fill/SL returns a $4.53 loss; it is a comparison, not a proposed setting change.

**Conclusion: CONFIRMED — configured 5% runtime risk and a stale 0.5% reference explain the tenfold discrepancy.** No logged-volume versus deal-volume mismatch is present. This position does not breach P5 when evaluated against its actual original logged budget. This finding does not grant a new PASS to the frozen experiment or all later trades.

## 4. EURUSD/GBPUSD guard exits and sequence

All following times are **PC journal Lagos time**, except when a broker deal time is explicitly shown. All three instances monitor whole-account equity, while their baselines and latches are per magic.

| Lagos time | Instance/event | Equity / baseline / threshold |
| --- | --- | --- |
| 07:46:14.735 | GBPUSD daily-equity halt latches; losing position retained | equity 953.17; baseline 972.91; printed threshold 953.45 |
| 07:46:14.736 | EURUSD daily-equity halt latches and starts close request | equity 953.17; baseline 972.91; threshold 953.45 |
| 07:46:14.757 | USDJPY daily-equity halt latches; losing position retained | equity 952.89; baseline 972.91; threshold 953.45 |
| 07:46:15.305 | EURUSD close logged | position 1452631569; deal 1249154784; `ORB\|DAILYLOSS`; net **-0.81** |
| 07:49:50.476 | GBPUSD close logged under its persisted halt | position 1452631568; deal 1249163318; `ORB\|DAILYLOSS`; net **+1.02**; close-context equity 960.45 |
| 07:54:31–39 | Previously approved v1.02 applied on the three charts | daily-equity rule disabled and its saved halts cleared |
| 08:03:46.729 | Original USDJPY SL close logged | broker deal 1249208013; `[sl 158.803]`; net **-47.61** |

The exact 2% threshold is **953.4518**; the log rounds it to 953.45. At the initial 953.17 trigger, the equity drop from baseline was **19.74**. The guard responded to **floating account equity before the final USDJPY loss was realized**. The later $47.61 realized loss did not cause the earlier 07:46 halt.

EURUSD closing deal time is **08:46:15.220 broker**, price **1.11524**, volume 0.81; GBPUSD closing deal time is **08:49:50.425 broker**, price **1.33335**, volume 0.51. Both have reason EXPERT and comment `ORB|DAILYLOSS`. GBPUSD's later close occurred after equity recovered above the threshold because its halt was latched and the then-installed v1.01 held protected losers until a non-losing close quote. EURUSD's final one-point adverse fill produced the small -0.81 loss. The exact pre-close EURUSD quote was not logged.

These three realized results sum to **-47.40**, reconciling balance **972.91 -> 925.51** before the later new entries. That is about 4.87% of the day baseline. The minute recorder's retained peak was 1008.21, making the 925.51 reference point about 8.20% below that peak. Neither reference point exceeds 12%; this is not a certification of every intraday sample or coverage gap.

## 5. 26 October EURUSD TP

Position **1374381188**, magic 26021201: original budget **4.97020000**, final volume **0.04**, planned native loss **4.00**, pre-send SELL quote **1.12100**, original SL **1.12200**, TP **1.11900**. The original 0.5% risk and $994.04 equity are consistent with that budget.

Opening deal **1183965303** filled SELL 0.04 at **1.12105**. The subsequent recorded BE modification changed SL from 1.12200 to **1.12105**, preserving TP 1.11900. Closing order **1375218783** and deal **1184658752** closed at **1.11900**, reason **DEAL_REASON_TP**, comment `[tp 1.11900]`, profit/net **+8.20**. Entry/exit costs are zero. The favorable entry explains why actual profit is $8.20 rather than $8.00 from the planned quote.

**Logging recommendation only:** generic CLOSE currently prints configured original SL/TP without the broker closing reason or realized net. In particular, an SL exit can still print `TP=...`, and a TP following BE can print the old original SL. Record this gap; no logging or build change was made.

## Build/date references and final account state

The requested `4df0ad17...f93f6d27` reference is the historical frozen build. The actual build at this morning's original entry was **v1.01**, hash `cd642bc3702fd62c1a7585736c19a7896aab8fed511c10b6bdc723509068f506`, installed the preceding evening. The position later survived the approved switch to **v1.02**, hash `6c12cf12a181f588deab9cd45ce39850cb7877f7591dd23329ebc29a2b381bb0`. Current **v1.03** has hash `9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256`, enabling unlimited fresh entries since 08:44. These manifests and native presets are copied with the evidence. None was changed during this review.

The incident date is **11 November 2026**, after the originally proposed 2 November start date; the quoted pre-start-before-2-November wording is stale. This report does not assume that official host qualification or the official count actually started on schedule.

**Read-only restriction versus trading halt:** Algo Trading was left enabled because the explicit reconciliation task prohibited changing it. Therefore the separate request to prevent new entries was not implemented by this review. At **09:15:12 Lagos**, balance was 925.51 and equity 971.59, with two protected positions: EURUSD short 0.87 (1452937759, entry/BE SL 1.11530, TP 1.11424) and the later USDJPY long 0.62 (1452969472, entry 158.928, SL 158.803, TP 159.175). No pending orders. Their entries and the EURUSD automatic BE change were performed by the already-running EA, not the read-only API calls. No action is taken on them in this task.

Review complete. No code or input change is proposed.
