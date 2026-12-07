# TRB1 V4.1 historical Bid/Ask coverage

## Headway-Demo

The isolated quote probe verified 1,680,215 Bid/Ask ticks across EURUSD, GBPUSD and USDJPY on 9–13 February 2026, adding five broker weekdays per pair outside the frozen V4 study windows. It also independently recaptured 1,272,714 ticks from 16–18 November, which overlaps the frozen FX coverage. All six verified tester cases reported 100% real ticks and zero orders and executions. The manifest records broker dates, endpoints, tick counts, contract sizes, minimum trade size and hashes for the tester report and quote file. A quote on a given date establishes coverage at that timestamp. Path-specific coverage still depends on session exposure and quote continuity. [V4.1 capture manifest](manifest.json) · [Frozen V4 coverage](../orb_v4/DATA_COVERAGE.md)

| Symbol | 9–13 February 2026 quotes | 16–18 November 2026 recapture | Headway point size | Minimum lots | Contract units per lot |
|---|---:|---:|---:|---:|---:|
| EURUSD | 389,489 | 321,464 | 0.00001 | 0.01 | 100,000 |
| GBPUSD | 545,146 | 352,962 | 0.00001 | 0.01 | 100,000 |
| USDJPY | 745,580 | 598,288 | 0.001 | 0.01 | 100,000 |

The February 9 and November 16–18 Headway gold and silver probes produced no tester reports. The gold-only November 20 probe also produced no report. The detector-only trace could be verified in FX on November 24–25, while attempts for the two metals on November 23–25 and November 24–25 produced no eligible reports. These results establish a limit of the tested access path. The frozen V4 records still verify gold and silver on November 23–27 and 30, with 4,062,584 XAUUSD and 1,758,499 XAGUSD quotes. Current verified Headway data still lack two adequate chronological metals blocks for the preregistered architecture comparison. [V4.1 capture manifest](manifest.json) · [Frozen real-tick coverage](../orb_v4/quote_coverage.json) · [Architecture preregistration](ARCHITECTURE_PREREGISTRATION.md)

## Alternate feeds

HistData's Generic ASCII archives supplied 4,955,466 validated ticks for the three FX pairs in February 2026 and 3,436,176 XAGUSD ticks in September 2025. Each archive includes Bid and Ask per row. The loader converts the source's fixed UTC−05:00 timestamps to UTC milliseconds and checks quote order, positive and noncrossed prices, row counts and the holdout boundary. The silver month spans parts of 23 weekday UTC dates because the last local trading date extends into 1 October UTC. These are dates with quotes. Packages and normalized files are independently hashed. [HistData February FX manifest](histdata_2026-02_fx.json) · [HistData September silver manifest](histdata_2025-09_silver.json) · [HistData field and clock specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

The February FX cross-provider diagnostic converts the frozen Headway winter clock from UTC+02:00 to UTC and evaluates both providers over common time bounds. Headway's London and New York trading windows are evaluated using the native broker presets. The HistData month is a calendar archive with its own quote timestamps and trading breaks. The statistics are tick-weighted within each provider. They compare marginal spreads over the aligned interval, without assuming the two streams update at the same millisecond. [Aligned spread diagnostic](provider_spreads.csv) · [Frozen protocol](../orb_v4/protocol.json)

| Symbol | Headway median / 90th-percentile spread | HistData median / 90th-percentile spread |
|---|---:|---:|
| EURUSD | 9 / 12 | 3 / 5 |
| GBPUSD | 11 / 17 | 6 / 9 |
| USDJPY | 13 / 21 | 4 / 8 |

Spread measurements above are in Headway point units for each instrument. The Exness Raw Spread February 2026 full-month gold and silver archive transfers timed out. A bounded recovery fetched exactly the first 128 KiB of each provider ZIP and validated 13,622 XAUUSD and 15,518 XAGUSD quotes on 1 February UTC. The prefix record hashes the downloaded bytes and normalized complete CSV rows. Full ZIP CRC and complete trading-day coverage are unavailable for the prefix samples. [Exness prefix manifest](exness_prefix_2026-02.json) · [Full transfer records](exness_2026-02.json) · [Exness archive documentation](https://get.exness.help/hc/en-us/articles/360021547851-Tick-history)

| Provider and symbol | Covered archive or UTC interval | Ticks | Median / 90th-percentile spread in USD per ounce |
|---|---|---:|---:|
| HistData XAGUSD | September 2025, fixed UTC−05:00 source month | 3,436,176 | 0.030 / 0.031 |
| Exness Raw Spread XAUUSD | 1 February 2026, 23:01:38–23:20:05 UTC | 13,622 | 0.037 / 0.117 |
| Exness Raw Spread XAGUSD | 1 February 2026, 23:08:20–23:53:42 UTC | 15,518 | 0.033 / 0.048 |

The metal spread samples above cover different periods. Headway's recorded minimum volume is 0.01 lots, with 100 gold units and 5,000 silver units per lot and respective point sizes of 0.01 and 0.001. Exness's published specifications list the same lot units and minimum volume for these symbols, a USD 3.50 Raw Spread commission per lot per side and platform-specific stop levels. Its server follows UTC year-round and publishes instrument-specific breaks and quote-only periods. HistData supplies price observations and timestamp conventions. Only verified Headway paths with matched controls can address the registered Headway evidence gaps. [Headway contract evidence](../orb_v32/native_metals.csv) · [Exness contract specifications](https://get.exness.help/hc/en-us/articles/17854173039388-Commodities) · [Exness instrument schedules](https://get.exness.help/hc/en-us/articles/4405235684498-Instrument-trading-hours)

## Reproduction

Compile the quote-only MetaTrader 5 probe and set `$quote` to its EX5 path. Launch it using the dedicated validation installation managed by the runner. The CLI validates the exclusive date bound before running the tester. All raw packages and normalized tapes are kept under the local validation directory.

```powershell
python tools/run_trb1_v41_native.py history --start 2026-02-09 --end 2026-02-14 --binary $quote --output .validation/v41headwayfeb --symbols EURUSD GBPUSD USDJPY --timeout 40
python tools/run_trb1_v41_native.py history --start 2026-11-16 --end 2026-11-19 --binary $quote --output .validation/v41headway --symbols EURUSD GBPUSD USDJPY XAUUSD XAGUSD --timeout 55
python tools/run_trb1_v41_native.py history --start 2026-02-09 --end 2026-02-10 --binary $quote --output .validation/v41oldermetals --symbols XAUUSD XAGUSD --timeout 40
python tools/run_trb1_v41_native.py history --start 2026-11-20 --end 2026-11-23 --binary $quote --output .validation/v41gold20 --symbols XAUUSD --timeout 55
python tools/trb1_v41_history.py --month 2026-02 --archive .validation/v41_histdata --manifest checks/orb_v41/histdata_2026-02_fx.json --symbols EURUSD GBPUSD USDJPY
python tools/trb1_v41_history.py --month 2025-09 --archive .validation/v41_histdata --manifest checks/orb_v41/histdata_2025-09_silver.json --symbols XAGUSD
python tools/trb1_v41_exness_prefix.py --archive .validation/v41_histdata --manifest checks/orb_v41/exness_prefix_2026-02.json
python tools/trb1_v41_publish.py --output checks/orb_v41 --native .validation/v41headwayfeb .validation/v41headway .validation/v41oldermetals .validation/v41gold20 --frozen .validation/v41frozen3 --candidate .validation/v41cand3 --funnel .validation/v41funnel .validation/v41metalfnl --archive .validation/v41_histdata
```

[Quote probe source](../../tests/ORB_V41_Quote_Probe.mq5) · [Capture runner](../../tools/run_trb1_v41_native.py) · [Artifact verification](../../tools/trb1_v41_publish.py)
