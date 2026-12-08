# TRB1 V4.2 — Research-Ready and Forex Execution Validated

**Engineering milestone `036fc6c` · Frozen strategy baseline `5852791`**

The engineering development cycle is closed. The milestone fixes the reviewed execution and recovery infrastructure, all 21 detectors, five instruments and independent strategy qualification. All detectors remain in Shadow with an empty Restricted allowlist, and the research observer keeps broker order submission disabled. The `feature/trb1-v4-edge-research` branch stays separate from `main`. Existing source, evidence and registered protocols retain their original commits and data bounds. [Engineering commit](https://github.com/Caldera2/trb1/commit/036fc6ca9c54915ea3eb4f2812acb15688c53d0b) · [Strategy baseline](../../orb_v42/README.md)

## Research handover

| Reference | What it covers |
|---|---|
| [System architecture](ARCHITECTURE.md) | Signal creation, independent admission, risk, execution and recovery, staged observation and offline research |
| [All 21 strategy rules](STRATEGIES.md) | Native formations, entry styles, structural invalidation, shared exits, model-specific milestones and registered replay policy |
| [Strategy-to-instrument compatibility](COMPATIBILITY.md) | The 105 Shadow cells, SMT peer conditions, routing-arm differences and frozen historical fill counts |
| [Installation and reproducible validation](INSTALLATION_AND_VALIDATION.md) | Isolated environment, source pins, compilation, Shadow configuration, data ingestion and evidence-based verification |
| [Data custody and research requirements](DATA_AND_RESEARCH.md) | Retained datasets and hashes, the sealed holdout, outstanding sample and profitability requirements and eligibility gates |
| [Milestone manifest](MILESTONE.json) | Exact commit identifiers, preservation settings and SHA-256 references for the published protocols and evidence |

## Verified capabilities

| Capability | Recorded verification |
|---|---|
| Closed-bar detector and routing mechanics | 359 native assertions across the routing, reliability, frozen reference and separate sweep candidate cases. The isolated observer produced linked Bid/Ask, signal and exposure files and no orders. [V4.2 validation](../../orb_v42/VALIDATION.md) |
| Research acquisition and journaling | Verified quote archives and hashes, resumable chunks, provider clock normalization, transactional ingestion, duplicate handling, missing intervals, and a bounded observer spool. [Research operations](../RUNBOOK.md) · [Journal evidence](../JOURNAL.md) |
| Headway-Demo forex order path | Protected minimum-volume EURUSD, GBPUSD and USDJPY market fills, simultaneous EURUSD and USDJPY exposure, min-lot rejection, partial and full closes, and protected EURUSD pending activation with exact order and deal attribution. [Operational evidence](../DEMO_MAINTENANCE.md) · [Final validation](../FINAL_DEMO_VALIDATION_20261208.md) |
| Recovery and cleanup | Same-position pending recovery after restart. Confirmed MT5-only connection loss, reauthorization in the same process and recovery with identical broker SL and TP. Native durable recovery and duplicate entry and exit prevention passed. All eight test filters were absent after release. The original 54-chart profile, three EA settings fingerprints, four scheduled tasks and seven workers were restored. Demo positions and pending orders were zero at postflight. [Final operational receipt](../final_demo_validation_20261208.json) |
| Engineering regressions | Native fixture and WFP helper compilation and 25 offline regression tests passed at the engineering milestone. This handover verified evidence and links without replaying those operational tests. [Final validation](../FINAL_DEMO_VALIDATION_20261208.md) |

## Conditional capabilities

**Metals execution and mixed forex/metals exposure.** XAUUSD and XAGUSD are retained for Shadow research and passed instrument discovery and broker sizing diagnostics. The final London-session sample contained 36 fresh quotes per metal. At the broker's 0.01-lot minimum, gold required USD 3.79 margin with USD 1.81 loss to the closest permitted protected stop. Silver required USD 2.28 margin with USD 4.05 protected loss. At permitted price deviation the losses were USD 1.86 and USD 4.30. Equity and free margin were USD 1,119.38, so the 0.10% fixture cap was USD 1.11938. Both instruments cleared the margin and broker request checks, and every observed protected request exceeded the loss cap. Actual metals and mixed forex/metals execution remain blocked. [Metal sizing calculations and quotes](../FINAL_DEMO_VALIDATION_20261208.md)

A future separately authorized demo trade requires an eligible fresh executable quote, an in-budget risk calculation including permitted deviation, valid broker-side SL and TP, supported minimum lot and step, passing free-margin and broker checks, and passing total, shared-currency and metal exposure controls. These conditions preserve the existing protection and stop geometry. [Trade and risk checks](../../../tools/trb1_demo_maintenance.py) · [Eligibility audit](../../../tools/trb1_demo_metal_eligibility.py)

**Historical and prospective research.** The Headway historical routing comparison lacks two independently verified unscored blocks. Prospective collection is registered for September 2027 through February 2028, with separate guarded observers, a future immutable run manifest and a fixed release gate. Eleven complete alternate-provider tapes contain 26,209,071 verified pre-holdout quotes. The best provider pair has at most nine quote-bearing ISO weeks against the 16-week enrollment floor. Documented historical fee and contract terms and valid paired sessions are still required. The July HistData EURUSD archive remains quarantined. [Historical and prospective gates](DATA_AND_RESEARCH.md) · [Cross-broker closeout](../CROSS_BROKER_FINAL_20261208.md)

## Unproven trading performance

The verified forex fixtures establish broker and recovery behavior. No detector or instrument cell has passed the registered profitability gates. The frozen V4 study had one of 375 comparisons meet the sample floor, and that comparison did not establish superiority. The registered V4.2 routing effects and independent strategy expectancy remain unmeasured on enrolled data. Any future promotion needs adequate chronological, nonoverlapping samples, positive net expectancy under the registered cost stress, a positive lower confidence bound, comparison against all three matched controls and independent confirmation. All five instruments and all 21 strategies remain available for research. [V4 go/no-go decision](../../orb_v4/VALIDATION.md) · [Qualification ledger](../../orb_v4/results/qualification.csv) · [Promotion requirements](DATA_AND_RESEARCH.md)

## Preservation and resumption

The reserved December 2026–May 2027 holdout stays sealed. The registered V4 entry-edge study, V4.2 historical and prospective comparisons, and cross-broker design remain in force at their original thresholds. The handover reverified 163 local historical and diagnostic files against published hashes. The raw tapes, archives and chunks remain in the local validation workspace. Git preserves the versioned analysis, original manifests and custody instructions. [Custody inventory](DATA_AND_RESEARCH.md)

Resume development only when meaningful new evidence can address a registered requirement or when a reproducible implementation defect is identified. Start by recording the evidence, scope and affected commit. Retain the frozen version and its evidence as the comparison reference. The completed maintenance runs are represented by their published receipts. The project remains in its research configuration. [Reproduction procedures](INSTALLATION_AND_VALIDATION.md)
