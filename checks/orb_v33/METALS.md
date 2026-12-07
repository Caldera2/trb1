# V3.3 metals data recovery

Headway lists the exact symbols XAUUSD and XAGUSD. XAUUSD uses a 100-unit contract and 0.01 point. XAGUSD uses a 5,000-unit contract and 0.001 point. Both have a minimum of 0.01 lots. At that size, a hypothetical 1.00 quote-unit stop has a native loss of $1 for gold or $50 for silver in the USD account. Aggregate metals stop exposure is calculated in account currency and includes pending orders. The presets retain separate ATR, spread and session settings.

The recovery used the existing dedicated tester, bounded process cleanup and a date range supported by synchronized broker ticks. Standalone controls remove only the peer dependency. Paired controls use each metal as the other's positive SMT comparator. MT5 verified 100% real-tick quality on both registered gold and silver tests with peers. For the XAGUSD paired run the local agent synchronized both symbols from 23 to 26 November 2026. The tester end was 27 November. Earlier failed March and August requests are documented in [V3.2](../orb_v32/VALIDATION.md). Operational readiness of the data and portfolio mechanics is supported for the verified interval. Profitability evidence remains limited to a handful of positions.

| Native V3.2 run, 23–26 November 2026 | XAUUSD | XAGUSD |
|---|---:|---:|
| No SMT peer | −$13.37 | −$0.10 |
| Gold–silver SMT peer | −$8.76 | +$11.05 |

The V3.3-compiled mixed portfolio fixture submitted simulated protected forex and silver pending orders, checked their coexistence, verified that smaller gold risk fit within the metals bucket, rejected a larger proposed exposure, and removed the fixture orders. Eight checks passed. The candidate retained its 0.5% risk budget, with minimum-lot and spread rejections visible in native metal journals. [Metals run evidence](results/metals_backtests.csv) · [V3.2 instrument catalogue](../orb_v32/native_metals.csv) · [Native lot-risk probe](../orb_v32/metal_profit_probe.csv)
