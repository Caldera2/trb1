# TRB1 V4.2 prospective Shadow protocol

## Collection windows

Use Headway-Demo broker wall time. The observer's earliest prospective start is **1 September 2027**. Use closed bars dated 1 June–31 August 2027 solely for rolling indicator context. Preserve the reserved 1 December 2026–31 May 2027 holdout sealed. V4.2 starts with fixture and historical quote-acquisition evidence. Prospective attachment requires a future run manifest and a separate demo observer installation. [Observer source](../../tests/ORB_V42_Shadow_Monitor.mq5)

| Block | Inclusive broker start | Exclusive broker end |
|---|---|---|
| 1 | 2027-09-01 00:00 | 2027-12-01 00:00 |
| 2 | 2027-12-01 00:00 | 2028-03-01 00:00 |

Before the first prospective tick, freeze the exact build and configuration hashes, terminal and broker identifiers, symbol contract and fee metadata, account mode, broker clock and DST mapping, chart roles and file locations. Record only these five instruments under the frozen symbol presets. Run one single-symbol chart per routing arm and instrument with distinct run identifiers and matching bounds. A restart uses a new run identifier and records the interrupted interval. Both arms operate with the full 21-model Shadow mask, an empty Restricted allowlist and disabled broker order submission. Keep the trading installation and its active bots separate.

## Collection and integrity

Retain raw signal, exposure, Bid/Ask and completion files and hash the closed files before downstream processing. Keep original and independent arm timestamps calibrated to the broker clock. Use the union of scheduled directional scans for the 20 primary FVG, OTE, BPR and Silver Bullet instrument cells. Count an observed opening-range routing rejection as zero Shadow-eligible formations in the original arm on its scheduled scan. Record feed outages, missing M5 or M15 bars, late starts, restarts, contract drift and unavailable context as missing exposure. Report affected dates and counts for both arms. Exclude an unobservable paired interval from inference, regardless of which arm was affected. Preserve observed no-signal periods as exposure. Allow no filling-forward, cross-provider backfill or compensating dates outside the fixed blocks. An arm with an unreadable or incomplete file contributes only independently verified nonoverlapping intervals unaffected by the failure. [Registered routing design](../orb_v41/ARCHITECTURE_PREREGISTRATION.md)

The primary endpoint is the per-broker-date paired difference in distinct Shadow-eligible formations per scheduled directional scan. Deduplicate by model, symbol, side and formation identity. Report detected formations, passed signals, rejection reasons, overlap screening and replay outcomes separately. Use broker-date clusters and Holm across the 20 primary cells. The remaining detector journals support descriptive monitoring. The separately named MMBM/MMSM candidate stays outside the primary routing comparison.

The original signals preserve their frozen origin open and decision timestamp. The routed four models additionally record the exact formation close. Associate Silver Bullet baseline signals with the New York window by their decision timestamp. Their native A/B labels identify the original strategy route.

## Replay and reporting

Reconcile observed spread, hypothetical entry and stop geometry against the native tape. Use the frozen V4 replay and cost parameters for both arms, including 250 ms decision delay, 2R target, four-hour horizon capped at session end and unchanged longest permitted quote gaps. Apply the original minimum-trade-size, spread and broker stop rules. Preserve the V4 stressed costs of an additional spread point, half a point of slippage per side and USD 7 commission per lot. Follow-up price behaviour is hypothetical and limited to observed prices within its recorded tape and block. Mark paths that cross a missing interval or block boundary without a recorded exit as censored. [Frozen parameters](../orb_v4/protocol.json) · [Offline follow-up](../../tools/trb1_v42_followup.py)

Live terminal tick events can coalesce while the observer is busy. Before interpreting paths, reconcile the observer tape with a bounded read-only broker tick export for the same intervals. Use the verified broker tape for replay or mark the affected paths unverified if the intervals cannot be reconciled.

Monitor file integrity, availability and protection flags during collection. Release the comparative outcomes after both blocks close. An enrolled cell needs at least ten valid exposed broker dates in each block. A later entry-edge analysis also needs at least 20 paired nonoverlapping observations in each block and at least 60 pooled, then must meet every original V4 promotion criterion against all three matched controls. Report shortfalls by cell and keep the candidate frozen if either block falls short. The protocol permits no retuning, allocation increase, date substitution or profitability optimization.

The prospective evaluator accepts the exact two block intervals in the future run manifest and reads the two arms' paired signals and scheduled exposures only after both blocks close. It produces per-date eligibility and a 20-cell summary. Its output leaves replay overlap and matched entry-edge counts unmeasured. [Paired eligibility evaluator](../../tools/trb1_v42_pair.py)
