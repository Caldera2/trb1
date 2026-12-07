# V4.2 historical coverage and architecture sample gate

**Historical comparison deferred.** The registered 20-cell Headway study requires two disjoint chronological, previously unscored blocks. Each needs at least ten distinct broker dates with valid routing exposure. The current Headway tapes provide at most five previously unscored quote dates per FX pair and zero per metal. The available dates cannot form the registered blocks. [V4.1 architecture preregistration](../orb_v41/ARCHITECTURE_PREREGISTRATION.md) · [V4.2 gate by detector and instrument](architecture_sample_gate.csv)

| Headway instrument | Native weekdays with quotes across all retained tapes | Previously unscored quote weekdays available | Minimum further quote days before the two-block gate is possible |
|---|---:|---:|---:|
| EURUSD | 110 | 5 | 15 |
| GBPUSD | 110 | 5 | 15 |
| USDJPY | 110 | 5 | 15 |
| XAUUSD | 6 | 0 | 20 |
| XAGUSD | 6 | 0 | 20 |

The date totals deduplicate recaptures. Previously unscored dates exclude all V4 development, exploratory and evaluation windows. The five FX dates are February 9–13, 2026, from the V4.1 quote-only capture. A weekday with quotes contributes an upper bound until both arms demonstrate usable scheduled exposure. The lower bound on additional dates assumes those five dates become usable and the two blocks can be formed chronologically. The audit reverified all 20 Headway tape hashes, tick counts, positive noncrossed prices, sorted broker milliseconds and listed weekday coverage. The V4.1 older Headway metals probes account for no verified new dates. [Native hash manifest](native_quote_hashes.json) · [Frozen V4 coverage](../orb_v4/DATA_COVERAGE.md) · [V4.1 quote acquisition](../orb_v41/DATA_COVERAGE.md)

Paired nonoverlapping observations are unmeasured because the architecture comparison did not run. A later entry-edge test requires at least 20 paired nonoverlapping observations in each block and 60 in total, in addition to the original V4 promotion criteria. Synthetic fixtures and alternate-provider ticks contribute zero matched Headway observations. Set exact Headway block dates in a dated manifest before any comparison begins. [Sample gate](architecture_sample_gate.csv) · [Frozen V4 criteria](../orb_v4/PREREGISTRATION.md)

## Bounded alternate archive acquisition

| Provider and symbol | Validated quotes | UTC time span | Coverage |
|---|---:|---|---|
| HistData XAUUSD | 4,789,468 | February 1, 2026 23:06:26.655 to February 13, 2026 16:14:44.328 | 10 UTC weekdays with quotes |
| Exness Raw Spread XAUUSD | 52,909 | February 1, 2026 23:01:38.465 to February 2, 2026 00:11:53.406 | Bounded prefix with zero complete market days claimed |
| Exness Raw Spread XAGUSD | 65,818 | February 1, 2026 23:08:20.598 to February 2, 2026 01:11:57.479 | Bounded prefix with zero complete market days claimed |

The HistData gold sample recovers complete rows from the cached 38,797,312-byte portion of a 60,366,511-byte February ZIP. A fresh provider request matched the first 131,072 bytes of that cache. The manifest hashes the entire cached prefix, recovered row archive and normalized quote tape. The loader checks source symbol and dates, decodes HistData's fixed UTC−05:00 clock, and validates positive, noncrossed prices and monotonic UTC timestamps. The original ZIP CRC and the remainder of February are unavailable. [Quote acquisition manifest](quote_acquisition.json) · [HistData field and clock specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

The Exness requests each obtained exactly bytes 0–524,287 of the broker's UTC ZIP and verified the supplied byte interval, archive revision and requested symbol. Each sample preserves complete decompressed rows, prices and UTC timestamp order and records source and normalized SHA-256. These ranges extend the verified 128 KiB prefixes in V4.1. They provide diagnostic quotes across a narrow window with no underlying execution data. The three feeds retain separate timestamps, contractual assumptions and spreads. February provider differences and Headway minimum volume and contract assumptions are recorded in the frozen V4.1 report. [Quote acquisition manifest](quote_acquisition.json) · [Exness archive documentation](https://get.exness.help/hc/en-us/articles/360021547851-Tick-history) · [Frozen provider comparison](../orb_v41/DATA_COVERAGE.md)

## Reproduce

Run from the project root with the archive files retained under the local validation directory. The HistData recovery expects the cached prefix named in its manifest. The bounded Exness requests use only the fixed February 2026 archives. The native inventory reads only explicitly enumerated archives and enforces the December 1 upper bound. The December 2026–May 2027 holdout stayed sealed.

~~~powershell
python tools/trb1_v42_sample_plan.py
python tools/trb1_v42_history.py --archive .validation/v42_external --histdata-prefix .validation/v41_histdata/2026-02_XAUUSD.partial --manifest checks/orb_v42/quote_acquisition.json
~~~

[Native sample gate generator](../../tools/trb1_v42_sample_plan.py) · [Alternate acquisition verifier](../../tools/trb1_v42_history.py)
