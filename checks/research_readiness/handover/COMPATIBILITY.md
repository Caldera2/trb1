# Strategy-to-instrument compatibility

All 105 detector–instrument cells are supported by the V4.2 Shadow research configuration, subject to each model’s prerequisites and available broker data. The entries show research routing compatibility and the nonoverlapping evaluation fills already published by frozen V4. `S` denotes a standard Shadow route. `P` denotes the Shadow route with SMT peer data required. Zero records no replayed fill in the observed coverage. Missing quote windows and unmeasured conditions remain explicit in the study manifest. Every cell remains Shadow. [Frozen research qualification](../../orb_v4/results/qualification.csv) · [Model identifiers](../../../ORB_V3_Market.mqh) · [Strategy rules](STRATEGIES.md)

| Detector | EURUSD | GBPUSD | USDJPY | XAUUSD | XAGUSD | V4.2 candidate routing |
|---|---:|---:|---:|---:|---:|---|
| ORB | S / 5 | S / 11 | S / 4 | S / 0 | S / 0 | Original A/B |
| Momentum | S / 9 | S / 10 | S / 6 | S / 0 | S / 0 | Original A/B |
| Retest | S / 0 | S / 1 | S / 1 | S / 1 | S / 0 | Original A/B |
| Continuation | S / 1 | S / 4 | S / 0 | S / 0 | S / 0 | Original A/B |
| FVG | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Independent A/B |
| OrderBlock | S / 0 | S / 1 | S / 0 | S / 0 | S / 0 | Original A/B |
| OTE | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Independent A/B |
| SweepMSS | S / 1 | S / 2 | S / 0 | S / 0 | S / 1 | Original A/B |
| SilverBullet | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Independent New York |
| IFVG | S / 0 | S / 2 | S / 0 | S / 0 | S / 0 | Original A/B |
| Breaker | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Original A/B |
| PowerOfThree | S / 2 | S / 2 | S / 1 | S / 0 | S / 0 | Original A/B |
| SMT | P / 3 | P / 9 | P / 5 | P / 1 | P / 1 | Original A/B |
| Judas | S / 3 | S / 6 | S / 3 | S / 1 | S / 0 | Original A/B |
| TurtleSoup | S / 17 | S / 19 | S / 18 | S / 10 | S / 5 | Original A/B |
| MMBM | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Original A/B |
| MMSM | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Original A/B |
| BPR | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Independent A/B |
| VolumeImbalance | S / 0 | S / 0 | S / 0 | S / 0 | S / 0 | Original A/B |
| RejectionBlock | S / 3 | S / 6 | S / 8 | S / 4 | S / 0 | Original A/B |
| MitigationBlock | S / 1 | S / 0 | S / 0 | S / 0 | S / 0 | Original A/B |

## Conditions by instrument

| Instrument | Configured SMT peer | Peer direction | Broker-mechanics status |
|---|---|---|---|
| EURUSD | GBPUSD | Same direction | Protected market and pending execution, activation, restart and network recovery verified on Headway-Demo |
| GBPUSD | EURUSD | Same direction | Protected minimum-volume market fill verified on Headway-Demo |
| USDJPY | EURUSD | Inverse | Protected minimum-volume market fill and concurrent EURUSD exposure verified on Headway-Demo |
| XAUUSD | XAGUSD | Same direction | Shadow and size-check pathways available. Actual execution blocked at the observed minimum-lot stop risk |
| XAGUSD | XAUUSD | Same direction | Shadow and size-check pathways available. Actual execution blocked at the observed minimum-lot stop risk |

Use the instrument-specific presets for session, spread, sizing and peer selection, with the order-disabled observer configuration from this handover. SMT needs an exact broker symbol, usable peer bars, timeframe alignment and the configured relationship. The remaining detectors have their own closed-bar, session, range and formation conditions. The routing column describes the V4.2 independent arm. The original arm keeps opening-range gating for all 21. [Instrument presets](../../orb_v32/presets) · [Original and independent routing](../../orb_v42/README.md) · [Final execution and metals evidence](../FINAL_DEMO_VALIDATION_20261208.md)

The four separately registered reconstructed V4 entry variants are experiments outside the 21-detector matrix. The V4.2 primary paired routing comparison covers 20 cells for FVG, OTE, BPR and Silver Bullet. The other 85 detector–instrument cells remain available for descriptive monitoring. [Registered routing study](../../orb_v41/ARCHITECTURE_PREREGISTRATION.md) · [Cell-by-cell sample gate](../../orb_v42/architecture_sample_gate.csv)
