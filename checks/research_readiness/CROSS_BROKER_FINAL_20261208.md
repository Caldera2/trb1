# Cross-broker archive closeout

The final bounded acquisition verified four more pre-holdout tapes. The seven earlier tapes passed SHA-256 revalidation against their published manifests. The retained coverage now totals **26,209,071 Bid/Ask records across 11 provider-month tapes**. Each archive remains under its own provider and clock convention. The new archives passed ZIP CRC, source and normalized hashes, record-length checks, monotonic timestamp checks and positive Bid/Ask validation. [Final custody manifest](cross_broker_final_20261208.json) · [Earlier acquisition](CROSS_BROKER_ACQUISITION_20261208.md)

| Added tape | Source month | Verified quotes |
|---|---|---:|
| HistData GBPUSD | February 2026 | 1,631,274 |
| HistData USDJPY | February 2026 | 1,994,068 |
| HistData EURUSD | March 2026 | 2,639,808 |
| Exness Raw Spread EURUSD | March 2026 | 1,825,835 |

The July HistData EURUSD archive still matches its quarantine hash. Its 203 backward timestamp transitions were preserved. Exact source URLs, bounds and normalized hashes are in the manifest. The acquisition used the existing Exness byte-range reader and HistData archive reader with February and March 2026 inputs. [Final custody manifest](cross_broker_final_20261208.json) · [Archive tools](../../tools/trb1_research_archive.py) · [HistData reader](../../tools/trb1_v41_history.py)

## Enrollment assessment

The best pair, Exness and HistData EURUSD, shares at most 42 quote-bearing UTC weekdays across nine ISO weeks in February and March. GBPUSD and USDJPY each share at most 20 weekdays across four ISO weeks. These are bounds before session completeness, prior-scoring exclusions and strategy-specific eligibility. The registered requirement is at least sixteen usable week clusters across two disjoint chronological blocks, with applicable historical terms and fixed observation minima. Zero comparison cells were admitted. The replay and reserved holdout stayed sealed. [Registered design and floors](CROSS_BROKER_PREREGISTRATION.md)

Exness B.V.’s January 2026 agreement establishes where trading commissions and contract details are specified. It leaves the dated instrument rates, applicable account terms and session specifications to separate documents. The available archive and HistData format documentation establish quote provenance, while the numerical fee and executable contract terms needed for enrollment remain unresolved. Dukascopy’s current S3 export requires authorized Requester Pays access, and TrueFX’s historical endpoint requires sign-in. This cycle obtained no archive under those two access paths. [January 2026 Exness agreement](https://www.exness.com/cdn/media/exnessbv/exness_bv_client_agreement.pdf#page=6) · [HistData specifications](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Dukascopy data export](https://wiki.dukascopy.com/en/development/data-export) · [TrueFX archive access](https://www.truefx.com/truefx-historical-downloads-2/)

Study enrollment remains deferred at its original thresholds. The next enrollment review requires verified paired sessions and applicable historical fee and contract schedules. The alternate-provider tapes contribute zero native Headway observations. [Research readiness](README.md)
