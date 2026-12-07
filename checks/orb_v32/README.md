# TRB1 V3.2 research

V3.2 starts from V3.1 commit `8445dab4b155dca25839ab59797b5dd555684355`. Select `InpEntryModel=4` in Strategy Tester and load the preset for EURUSD, GBPUSD, USDJPY, XAUUSD or XAGUSD from [presets](presets/). Keep the chart on M5 and check the broker's symbol and session specifications. The research presets use 0.5% equity risk per entry, 2% across the portfolio, 1% per shared currency, and 1% across precious metals. Minimum executable volume must fit the available risk budget.

## Strategy qualification

All 21 detectors scan each usable V3 context. An Active setup can qualify and trade on its own. Any eligible simultaneous candidates still compete for the chart's single exposure slot, and a position or pending order can also occupy that slot. The journal records blocked candidates and the scores of occupied-position comparisons when the incumbent is identifiable.

- **Active** can qualify for execution.
- **Shadow** records the same checks and qualifying opportunities with order placement disabled.
- **Restricted** can execute only for a matching, explicitly configured research cell. V3.2 ships with an empty allowlist.

Use `InpV32ShadowMask` and `InpV32RestrictedMask` with these zero-based bits. Existing per-model switches map disabled models to Shadow. When both bits are set for an enabled model, Restricted takes precedence. The default `16384` puts Turtle Soup in Shadow.

| Bit | Strategy key | Bit | Strategy key | Bit | Strategy key |
|---:|---|---:|---|---:|---|
| 0 | ORB | 7 | SweepMSS | 14 | TurtleSoup |
| 1 | Momentum | 8 | SilverBullet | 15 | MMBM |
| 2 | Retest | 9 | IFVG | 16 | MMSM |
| 3 | Continuation | 10 | Breaker | 17 | BPR |
| 4 | FVG | 11 | PowerOfThree | 18 | VolumeImbalance |
| 5 | OrderBlock | 12 | SMT | 19 | RejectionBlock |
| 6 | OTE | 13 | Judas | 20 | MitigationBlock |

`InpV32ValidatedCells` takes comma-separated entries in the form `Model/Symbol/L-or-S/Regime/A-or-B`. For example, `ORB/EURUSD/L/Open/A` describes long EURUSD ORB in the Open regime during session A. The regime strings are `Trend`, `Range`, `Pullback`, `Reversal`, `Open`, `LowVolatility` and `News`.

`InpV32ExitProfiles` takes comma-separated `Model=Policy` entries. The available policies are `Adaptive`, `Fixed2R`, `Liquidity`, `DelayedBreakEven`, `StructuralTrail`, `NoPartial`, `FailedSetup` and `VolatilityTrail`. A model without an override uses Adaptive. Controls comparable to Liquidity use its same starting trade plan, with the documented differences in management or broker target. Setup-specific exits and partials use the persistent V3.1 exit-intent reconciliation. Broker stop adjustments only tighten.

## Evidence and reproduction

- [Validation report](VALIDATION.md) and [operational checks](OPERATIONS.md)
- [Completed and failed experiment manifest](results/manifest.json) and [native controls](results/native_controls.csv)
- [Strategy eligibility matrix](results/strategy_eligibility.csv), [comparative backtests](results/experiment_results.csv) and [matched exit comparisons](results/paired_exit_results.csv)
- [Execution dispositions](results/execution_journal_analysis.csv), [fill and quote detail](results/execution_quotes.csv), [closed-position evidence](results/position_evidence.csv) and [all 14 frozen cancellations](frozen_v31_cancel_audit.csv)
- [Performance dashboard](results/performance.html), [metrics by strategy and market context](results/performance_metrics.csv) and [heuristic score observations](results/heuristic_score_observations.csv)
- [Headway metals catalogue](native_metals.csv), [native lot-risk probe](metal_profit_probe.csv) and [per-instrument presets](presets/)

Open the downloaded dashboard in a browser. The tables, filters and data are packaged in one HTML file.

With the candidate and frozen V3.1 EX5 files already compiled, use the dedicated, inactive validation terminal. The runner sets `AllowLiveTrading=0` in its terminal config and uses local Strategy Tester agents. Supply paths for your workspace.

```powershell
python tools/run_trb1_v32.py --terminal $tester --candidate $candidate --frozen $v31 --output .validation/v32_study --wide --single-tests
python tools/run_trb1_v32.py --terminal $tester --candidate $candidate --frozen $v31 --output .validation/v32_ops --fixtures-only --portfolio-bin $portfolioFixture
python tools/trb1_v32_results.py .validation/v32_study checks/orb_v32/results --supplement .validation/v32_ops
```

The run directories retain terminal configuration, optimization exports, test reports and raw journals. The reports identify unavailable native runs separately from runs with zero positions. V3.2 research mode outside Strategy Tester additionally requires an explicitly configured demo login and broker server. The published presets have execution outside Strategy Tester disabled.
