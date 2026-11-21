# Basket validation summary

<!-- crypto-addendum -->
**Crypto classification: research only, not tradable on this account.** Current BTCUSD, ETHUSD and SOLUSD modes are CLOSEONLY. Default ETH/SOL runs stopped at spread filtering; the separately authorized ETH spread-off diagnostic reached the tester and all 120 requests were rejected with 10044. No crypto entry was allowed in that diagnostic. See [close-only review](CRYPTO_REVIEW.md).

<!-- end-crypto-addendum -->

**STOPPED: sizing precision defect found in read-only calculations.** SOLUSD illustration: $4.965 budget, 1.65 lots selected from the minimum-volume estimate, but native full-volume SL loss $6.27. Crypto native runs placed no orders. Further native testing stopped; EA source/defaults/binary remain unchanged. See [reproduction and evidence](BUG_REPORT.md). The reconstruction below analyzes already-saved trades only.

All six exact symbols were retained with frozen inputs. Completed native runs: EURUSD, GBPUSD, USDJPY, ETHUSD, SOLUSD. History-preparation exclusions: BTCUSD. Exclusions have attempted settings and native failure logs, with no HTML or simulated results. Requested window: 22 July–20 October 2026 inclusive, M5, $993, 1:1000, 0.5% equity sizing, defaults with verbosity 2 and distinct magics. Production source/defaults/binary unchanged. Results judge mechanics, not profit.

| Symbol | Trades | Skips EMA/spread/minlot/weekday/other | Lots | Mechanics |
| --- | --- | --- | --- | --- |
| EURUSD | 47 | 72 / 0 / 0 / 0 / 0 | 0.04–0.13 | PASS observed mechanics |
| GBPUSD | 49 | 66 / 2 / 0 / 0 / 0 | 0.02–0.10 | PASS observed mechanics; hard exit not exercised |
| USDJPY | 41 | 74 / 0 / 0 / 0 / 0 | 0.02–0.14 | PASS observed mechanics |
| BTCUSD | n/a | n/a | n/a | EXCLUDED: history preparation failed |
| ETHUSD | 0 | 0 / 204 / 0 / 32 / 0 | none | NOT EXERCISED: zero trades; sizing arithmetic FAIL |
| SOLUSD | 0 | 0 / 167 / 0 / 30 / 0 | none | NOT EXERCISED: zero trades; sizing arithmetic FAIL |

Available-trade reconstructed peak original SL risk: **$14.90 (1.500% of $993)** across EURUSD,GBPUSD,USDJPY; concurrent exposure on 47 dates. Excluded crypto exposure/correlation is unknown; current crypto opening permissions are CLOSEONLY.

The proposed portfolio-cap/account-wide-mode inputs are absent. The existing 2% guard observes whole-account equity but only closes/halts its own instance; it is not an atomic account-wide safeguard. Proposed demo portfolio cap: 1.0%, not implemented or enabled. See [combined reconstruction](COMBINED.md) and [code/risk scope](CODE_REVIEW.md).

[Per-symbol results](EURUSD/RESULTS.md) and the other five symbol folders retain native evidence: completed runs include HTML/PNGs, full logs, orders/deals and samples; excluded attempts include failure logs and header-only CSVs. Presets/configs, broker specifications, sizing illustrations and range diagnostics are retained where available. March 6/9 diagnostic checks bracket US DST outside the run window.

Anomalies and native history warnings are timestamped in `anomalies.json` and per-symbol results. The first EURUSD CLI run lacked an automatic HTML export; its logs were preserved and an unchanged repeat was exported. Later crypto attempts used native tester controls after an IPC startup timeout; see [collection provenance](COLLECTION.md).

Unverified: live broker execution/requotes; outages and real multi-chart concurrency/restart; disabled news/partial/trailing behavior; naturally triggered daily/streak guards unless observed per-symbol; crypto SL/TP/BE/time exit/swap where no trades occurred. A fixed-trade quote replay cannot reproduce shared-account sizing, free margin or altered admission decisions.

Demo prerequisites and later 2–4 week checklist:

- Resolve the sizing precision defect in a separate code task and revalidate full-volume SL risk first; no fix was made here.
- Keep the six symbols, unique magics and strategy parameters frozen. Resolve BTC history and crypto opening permissions; finish the missing crypto range/mechanics checks without forcing entries by tuning.
- Address the absent shared risk guard before treating six charts as a protected basket. No live or demo EA was activated.
- After verification, run demo only for 2–4 weeks; retain daily logs, initial risk, SL/TP/BE/exit evidence and disconnection/restart records. Review mechanics without tuning to P&L.
