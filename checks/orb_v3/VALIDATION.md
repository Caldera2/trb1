# TRB1 V3 validation

Validation ran on 7 December 2026. MetaEditor compiled the EA, range diagnostic and self-test with **0 errors and 0 warnings**. The isolated native script passed **108 of 108 assertions**.

## Legacy regression

V1.05 from commit **8034262** and V3 in ENTRY_BASELINE matched every order and deal across **137 legacy trades** on EURUSD, GBPUSD and USDJPY. This comparison used Headway-Demo real ticks on M5 for 22 July through 20 October 2026 with the tester end set to 21 October. Each symbol started from a separate $993 balance and used 250 ms simulated execution delay.

## All-strategy comparison

The V1.05 parallel and V3 arms used the same data and general risk settings, with the shared EMA filter off for both arms. The V1.05 legacy ORB column uses its regular EMA filter. Net uses the MT5 report, including the broker costs modeled by the tester. The V3 position count uses complete round trips, including any partial fills.

| Pair | Legacy ORB net | V1.05 parallel net | V3 net at score 65 | V3 positions | V3 equity drawdown |
|---|---:|---:|---:|---:|---:|
| EURUSD | $53.74 | $30.92 | -$26.30 | 32 | 40.32 (4.00%) |
| GBPUSD | -$18.37 | -$67.92 | -$64.28 | 34 | 82.76 (8.18%) |
| USDJPY | $52.36 | $70.52 | -$27.02 | 40 | 34.73 (3.47%) |

The all-strategy settings lost money on each pair over this window.

## Walk-forward tests

Each training window compared score floors of 60, 65 and 70. Floors with at least 15 completed positions ranked by net expectancy. Ties favored a larger sample and then a score closer to 65. The predefined 65 was used when the sample requirement ruled out every candidate. All date ranges below refer to 2026. The reserved December 2026 through May 2027 holdout is separate.

| Pair | Train | Test | Score | Eligible floors | Test positions | Test net |
|---|---|---|---:|---:|---:|---:|
| EURUSD | Feb 2–Mar 2 | Mar 2–Apr 1 | 65 | 0 | 19 | $8.32 |
| EURUSD | Mar 2–Apr 1 | Jul 22–Oct 21 | 65 | 3 | 32 | -$26.30 |
| GBPUSD | Feb 2–Mar 2 | Mar 2–Apr 1 | 65 | 0 | 19 | -$7.69 |
| GBPUSD | Mar 2–Apr 1 | Jul 22–Oct 21 | 65 | 3 | 34 | -$64.28 |
| USDJPY | Feb 2–Mar 2 | Mar 2–Apr 1 | 65 | 2 | 16 | -$28.37 |
| USDJPY | Mar 2–Apr 1 | Jul 22–Oct 21 | 65 | 2 | 40 | -$27.02 |

## Execution and attribution

All 30 native cases reported **100% real ticks**. Across the V3 cases, the journal recorded candidates from **21 strategies** and **185 occupied-symbol evaluations**. The order and journal audit verified **455 protected entry orders**, **371 reconciled position outcomes**, **173 partial closes** and **166 stop improvements**. Pending orders included **3 fills**, **70 cancellations** and **14 broker expirations**. Counts combine research cases and include overlapping windows and repeated variants.

The GBPUSD journal reconciled a strategy exit sent on the 12:15 candle and filled at 12:15:02 broker time. The completed-position ledger reconciled to the MT5 net result in every V3 case.

## Demo forward verification

The startup smoke verified broker connectivity, EA initialization, the opening range and journal creation. The shadow terminal ran with order submission disabled. Prospective demo execution, simultaneous chart exposure and recovery after a real terminal restart still need verification on a separate demo account. The repository includes presets and the forward verification procedure.

[Setup, presets and reproducibility](README.md)
