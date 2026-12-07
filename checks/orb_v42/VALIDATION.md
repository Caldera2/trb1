# V4.2 validation and research readiness

The routing, reliability and monitor experts compiled in MetaEditor with zero errors and zero warnings. The native fixture runner reported **359 passing assertions** across four cases. All used the dedicated Headway Strategy Tester with 100% native real-tick reports and zero orders and executions. [Native build and capture hashes](validation_manifest.json)

| Case | Passing assertions | Evidence |
|---|---:|---|
| Routing and geometry | 48 | [Native routing and diagnostic assertions](fixtures_routing_and_geometry.csv) |
| Detector reliability | 75 | [Native continuity, identity, expiry and timeframe assertions](fixtures_reliability.csv) |
| Frozen reference regression | 118 | [Frozen rerun](fixtures_frozen_regression.csv) |
| Separate MMBM/MMSM sweep candidate | 118 | [Candidate rerun](fixtures_separate_sweep_candidate.csv) |

Both regression exports match their V4.1 CSV files byte for byte. The fixtures cover independent routing before an opening range, invalid or unavailable ranges, the original cutoff, both sides of the patterns, timeframe close ordering, New York daylight saving and Silver Bullet's exclusive deadline. The reliability cases reproduce boundaries of the existing causal and continuity checks. They leave the original detector definitions in the primary routing build. [Detector reliability](DETECTOR_RELIABILITY.md)

The independent monitor wrote 36 signal rows, 360 exposure rows and 120,199 Bid/Ask ticks for the 24 November 2026 EURUSD software smoke test. Every signal quote matched its own tape and every signal was in Shadow. The run recorded no orders or executions. A synthetic follow-up checked the 250 ms entry delay, fixed 2R target, stressed costs, minimum-lot budget and denial of historical files by the prospective result reader. The smoke test is I/O validation on a previously scored date. No entry outcomes or architecture effect estimates were produced from that day. [Smoke and fixture manifest](validation_manifest.json)

The prospective evaluator passed synthetic checks for repeated formation identity, Silver Bullet's original A/B identifiers, the ten-date gate in each block and Holm adjustment across 20 cells. Both prospective outcome tools reject early access. [Paired evaluator](../../tools/trb1_v42_pair.py) · [Follow-up](../../tools/trb1_v42_followup.py)

## Study gate

The five previously unscored Headway weekdays for each FX pair and zero such weekdays for either metal cannot support two blocks with ten valid paired broker dates each. Eligibility counts, nonoverlapping pairs and returns remain unmeasured for the registered historical comparison. At least 15 more unscored quote weekdays per FX pair and 20 per metal are needed to cover the dates alone. The 20-per-block and 60-total pair gates and all original V4 promotion criteria still apply. Alternate data, including the newly recovered HistData gold and sampled Exness metals, remain provider-specific diagnostics. [Sample gate](architecture_sample_gate.csv) · [Coverage](DATA_COVERAGE.md)

The observer is prepared for the future Headway-Demo windows registered in the prospective protocol. The December 2026–May 2027 holdout remains sealed. The production EA and all prior evidence are preserved at their frozen revisions. [Prospective protocol](PROSPECTIVE_PROTOCOL.md)

~~~powershell
python tools/trb1_v42_evidence.py --reliability .validation/v41v42rel2 --routing-and-geometry .validation/v41v42route3 --frozen-regression .validation/v41v42legacy --separate-sweep-candidate .validation/v41v42sweep --smoke .validation/v42smoke3
~~~
