# Cross-broker acquisition and readiness

On 8 December 2026, the acquisition pass checked provider data under the cross-broker preregistration. All archive requests were for February or July 2026. Dukascopy hourly probes requested only 11 February 2026 at 12:00 UTC. The reserved holdout beginning 1 December 2026 remained sealed. The published manifest records the request bounds, provider-specific archives, hashes, quote counts, access results and available paired calendar dates. [Preregistration](CROSS_BROKER_PREREGISTRATION.md) · [Acquisition manifest](cross_broker_acquisition_20261208.json)

## Acquisition controls

The Exness reader preserved the Raw Spread source symbol and explicit time offset, wrote a provider-specific normalized Bid/Ask tape, and checked HTTP range sizes, strong ETags, ZIP membership and CRC. It bounded each request to 4 MiB, kept completed ranges for resume and checked archive and tape hashes. It identified elapsed quote gaps without classifying them as valid or invalid session time. The Exness documentation identifies MT4 Real 9 as its Raw Spread historical source. [Archive reader](../../tools/trb1_research_archive.py) · [Exness tick documentation](https://get.exness.help/hc/en-us/articles/360021547851-Tick-history)

The HistData reader requested complete Generic ASCII tick ZIPs, preserved the source clock at fixed UTC−05:00, and validated the expected symbol and month before normalizing to UTC. Its data specification provides the quote format. Account-specific execution terms for the feed remain unverified. [HistData reader](../../tools/trb1_v41_history.py) · [HistData time and quote format](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

The public legacy Dukascopy URL and its alternate bank hostname timed out for the recorded date and symbols. The current Dukascopy S3 route requires authenticated Requester Pays access. TrueFX requires an account for archive access. This pass obtained neither provider's archive. [Dukascopy historical interface](https://wiki.dukascopy.com/en/development/strategy-api/historical-data/history-ticks/) · [Dukascopy data export](https://wiki.dukascopy.com/en/development/data-export) · [TrueFX access](https://www.truefx.com/truefx-historical-downloads-2/)

## Quote custody

| Provider and symbol | Source month | Verified normalized Bid/Ask rows |
| --- | --- | ---: |
| Exness Raw Spread EURUSD | February 2026 | 964,357 |
| Exness Raw Spread GBPUSD | February 2026 | 1,335,651 |
| Exness Raw Spread USDJPY | February 2026 | 1,619,083 |
| Exness Raw Spread XAGUSD | February 2026 | 3,958,634 |
| Exness Raw Spread XAUUSD | February 2026 | 7,997,718 |
| Exness Raw Spread EURUSD | July 2026 | 912,519 |
| HistData EURUSD | February 2026 | 1,330,124 |
| HistData EURUSD | July 2026 | Quarantined raw archive |

The completed sets contain 18,118,086 normalized rows. The July HistData EURUSD ZIP passed CRC, and 203 rows moved backward in source timestamp order among 1,380,788 rows. The first reversal occurred at row 18,360. Its raw ZIP has a custody hash and remains quarantined. The HistData February metals reached the transfer deadline before complete archives were available. The Exness gold archive resumed from 16 pinned ranges and acquired the final three ranges before passing ZIP and quote validation. [Custody and failure evidence](cross_broker_acquisition_20261208.json)

The acquisition commands can be rerun against the ignored local directory. Reuse the 4,096 KiB Exness range size with that directory so the cached revision and byte boundaries agree. The gold command verifies the cached archive and bounds any missing ranges to four per invocation.

```powershell
python tools/trb1_research_archive.py --root .validation/cross-broker-dec08 --symbol XAUUSD --month 2026-02 --chunk-kib 4096 --max-chunks 4 --timeout 12 --attempts 2 --max-archive-mib 80
python tools/trb1_v41_history.py --month 2026-02 --archive .validation/cross-broker-dec08/histdata --manifest .validation/cross-broker-dec08/histdata_february.json --symbols EURUSD XAUUSD XAGUSD --workers 2
```

## Interpretation and enrollment

The recorded provider quote days are an upper bound on valid paired sessions. Enrollment requires verified trading calendars, complete causal warm-up and session coverage, exclusions for previously scored dates, and the dated contract and fee terms for each feed. The published Exness FX specifications postdate the February and July samples. Its 2024 key facts statement establishes that applicable commissions vary by instrument and require the contract specifications. Those sources leave the specific historical contract and execution terms unresolved. [Exness FX terms](https://get.exness.help/hc/en-us/articles/17854278192284-Forex) · [Exness Key Facts Statement](https://www.exness.com/cdn/media/docs/key_facts_statement.pdf)

The sole overlap in verified tapes was February EURUSD with 20 common UTC weekdays and four ISO weeks with quotes. July Exness EURUSD offers a second diagnostic month, while the corresponding HistData archive is quarantined. The study needs two disjoint registered four-month blocks of valid paired sessions, at least sixteen usable week clusters, and the fixed detector observation floors. Enrollment remains deferred.

Zero-spread frequencies are quote archive observations. They do not establish zero trading costs, fill rates, or historical contract terms. The February Exness FX streams contain equal Bid and Ask on over 96% of the retained rows. Both historical windows require venue and field provenance checks before an after-cost replay can use those observations.

No provider pair cleared enrollment. All 21 registered detectors and five instruments retain their definitions and existing observation thresholds. The pass ran no detector outcomes or hypothetical executions, and contributed zero native Headway observations.
