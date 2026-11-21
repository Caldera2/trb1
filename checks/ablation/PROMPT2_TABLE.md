# Prompt 2 — staged ablation results

Tester-only; the connected demo terminal was not used for charts or manual/EA orders. Runs use the verified portable research terminal. Step 0 is reused from the exact completed v1.04-as-deployed native reports; Steps 1–6 were run once per symbol in the registered order.

All 21 pair/stage reports show 100% real ticks and the expected input counts. Each native deal list reconciles to its report net profit. No strategy source was changed or recompiled for this study.

## Build identity

- v1.04: `1853beb69c66949c82b734bf3de85beaabbb224b6f4857cbfbf32f574d2e742e`; inputs 78.
- v1.03 inventory-only: `9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256`; included in the isolated research terminal but not run because Prompt 2 has no v1.03 stage.
- frozen v1.00 control: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; inputs 76.
- Step 0 evidence: `C:\Users\HP\OneDrive\Desktop\trb1\checks\margin_entry_100\2026-11-12\backtests`.

The earlier frozen basket report used a $993 deposit; Prompt 2 specifies $1,000. Step 6 is therefore a fresh $1,000 control and is not a direct numerical replacement for that $993 baseline.

## Metrics by step

Combined rows add the three independent $1,000 single-pair tests. Combined max drawdown is the sum of the three native pair drawdown amounts divided by $3,000; it is a conservative additive summary, not a simultaneous portfolio backtest.

| Step | Pair | Trades | Net | PF | Max equity DD | Worst trade | Worst day | Longest loss streak | Past 17 / weekend / either | Daily guard activations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 — v1.04 as deployed | EURUSD | 124 | $930.54 | 1.27 | $687.01 (59.44%) | -$112.14 | 2026.09.02 (-$217.58) | 10 | 1 / 0 / 1 | 0 (0 close events) |
| 0 — v1.04 as deployed | GBPUSD | 64 | -$955.48 | 0.61 | $1,160.47 (96.31%) | -$144.30 | 2026.07.31 (-$214.60) | 7 | 0 / 0 / 0 | 0 (0 close events) |
| 0 — v1.04 as deployed | USDJPY | 109 | $545.42 | 1.12 | $1,213.69 (50.97%) | -$337.51 | 2026.09.09 (-$391.78) | 8 | 1 / 0 / 1 | 0 (0 close events) |
| 0 — v1.04 as deployed | COMBINED | 297 | $520.48 | 1.05 | $3,061.17 (102.04%) | -$337.51 | 2026.09.09 (-$467.43) | 11 | 2 / 0 / 2 | 0 (0 close events) |
| 1 — risk sizing 0.5% | EURUSD | 124 | $60.04 | 1.21 | $55.26 (5.39%) | -$5.20 | 2026.08.21 (-$14.88) | 10 | 1 / 0 / 1 | 0 (0 close events) |
| 1 — risk sizing 0.5% | GBPUSD | 135 | -$138.73 | 0.62 | $148.48 (14.71%) | -$9.70 | 2026.07.29 (-$14.40) | 8 | 0 / 0 / 0 | 0 (0 close events) |
| 1 — risk sizing 0.5% | USDJPY | 109 | $42.49 | 1.16 | $78.21 (7.07%) | -$5.74 | 2026.10.01 (-$15.49) | 8 | 1 / 0 / 1 | 0 (0 close events) |
| 1 — risk sizing 0.5% | COMBINED | 368 | -$36.20 | 0.96 | $281.95 (9.40%) | -$9.70 | 2026.09.10 (-$38.58) | 12 | 2 / 0 / 2 | 0 (0 close events) |
| 2 — one entry per session | EURUSD | 64 | $37.76 | 1.23 | $48.48 (4.62%) | -$5.20 | 2026.07.22 (-$5.20) | 7 | 0 / 0 / 0 | 0 (0 close events) |
| 2 — one entry per session | GBPUSD | 62 | -$102.61 | 0.46 | $102.70 (10.27%) | -$9.70 | 2026.08.13 (-$9.70) | 11 | 0 / 0 / 0 | 0 (0 close events) |
| 2 — one entry per session | USDJPY | 65 | $71.40 | 1.50 | $49.43 (4.48%) | -$5.74 | 2026.10.12 (-$5.74) | 6 | 0 / 0 / 0 | 0 (0 close events) |
| 2 — one entry per session | COMBINED | 191 | $6.55 | 1.01 | $200.61 (6.69%) | -$9.70 | 2026.10.15 (-$15.16) | 13 | 0 / 0 / 0 | 0 (0 close events) |
| 3 — daily equity limit 2% | EURUSD | 64 | $37.76 | 1.23 | $48.48 (4.62%) | -$5.20 | 2026.07.22 (-$5.20) | 7 | 0 / 0 / 0 | 0 (0 close events) |
| 3 — daily equity limit 2% | GBPUSD | 62 | -$102.61 | 0.46 | $102.70 (10.27%) | -$9.70 | 2026.08.13 (-$9.70) | 11 | 0 / 0 / 0 | 0 (0 close events) |
| 3 — daily equity limit 2% | USDJPY | 65 | $71.40 | 1.50 | $49.43 (4.48%) | -$5.74 | 2026.10.12 (-$5.74) | 6 | 0 / 0 / 0 | 0 (0 close events) |
| 3 — daily equity limit 2% | COMBINED | 191 | $6.55 | 1.01 | $200.61 (6.69%) | -$9.70 | 2026.10.15 (-$15.16) | 13 | 0 / 0 / 0 | 0 (0 close events) |
| 4 — hold-to-SL off | EURUSD | 64 | $37.76 | 1.23 | $48.48 (4.62%) | -$5.20 | 2026.07.22 (-$5.20) | 7 | 0 / 0 / 0 | 0 (0 close events) |
| 4 — hold-to-SL off | GBPUSD | 62 | -$102.61 | 0.46 | $102.70 (10.27%) | -$9.70 | 2026.08.13 (-$9.70) | 11 | 0 / 0 / 0 | 0 (0 close events) |
| 4 — hold-to-SL off | USDJPY | 65 | $71.40 | 1.50 | $49.43 (4.48%) | -$5.74 | 2026.10.12 (-$5.74) | 6 | 0 / 0 / 0 | 0 (0 close events) |
| 4 — hold-to-SL off | COMBINED | 191 | $6.55 | 1.01 | $200.61 (6.69%) | -$9.70 | 2026.10.15 (-$15.16) | 13 | 0 / 0 / 0 | 0 (0 close events) |
| 5 — EMA filter on (v1.04) | EURUSD | 47 | $49.56 | 1.43 | $46.58 (4.47%) | -$5.31 | 2026.09.24 (-$5.31) | 5 | 0 / 0 / 0 | 0 (0 close events) |
| 5 — EMA filter on (v1.04) | GBPUSD | 49 | -$26.73 | 0.79 | $56.99 (5.61%) | -$5.31 | 2026.07.22 (-$5.31) | 5 | 0 / 0 / 0 | 0 (0 close events) |
| 5 — EMA filter on (v1.04) | USDJPY | 41 | $60.52 | 1.69 | $42.36 (4.06%) | -$5.21 | 2026.09.10 (-$5.21) | 6 | 0 / 0 / 0 | 0 (0 close events) |
| 5 — EMA filter on (v1.04) | COMBINED | 137 | $83.35 | 1.25 | $145.93 (4.86%) | -$5.31 | 2026.09.10 (-$14.91) | 8 | 0 / 0 / 0 | 0 (0 close events) |
| 6 — frozen v1.00 control | EURUSD | 47 | $49.56 | 1.43 | $46.58 (4.47%) | -$5.31 | 2026.09.24 (-$5.31) | 5 | 0 / 0 / 0 | 0 (0 close events) |
| 6 — frozen v1.00 control | GBPUSD | 49 | -$26.73 | 0.79 | $56.99 (5.61%) | -$5.31 | 2026.07.22 (-$5.31) | 5 | 0 / 0 / 0 | 0 (0 close events) |
| 6 — frozen v1.00 control | USDJPY | 41 | $60.52 | 1.69 | $42.36 (4.06%) | -$5.21 | 2026.09.10 (-$5.21) | 6 | 0 / 0 / 0 | 0 (0 close events) |
| 6 — frozen v1.00 control | COMBINED | 137 | $83.35 | 1.25 | $145.93 (4.86%) | -$5.31 | 2026.09.10 (-$14.91) | 8 | 0 / 0 / 0 | 0 (0 close events) |

## Amount each stage reduced drawdown and worst loss

Positive numbers are reductions versus the immediately preceding stage. Negative values mean the metric worsened. Step 6 is a build-control comparison, not another strategy-input change.

| From → to | Pair | DD reduction (pp) | DD cash reduction | Worst-loss reduction | Trade delta | Net delta |
| --- | --- | --- | --- | --- | --- | --- |
| step0_v104_as_deployed → step1_sizing | EURUSD | +54.05 | $631.75 | $106.94 | +0 | -$870.50 |
| step0_v104_as_deployed → step1_sizing | GBPUSD | +81.60 | $1,011.99 | $134.60 | +71 | $816.75 |
| step0_v104_as_deployed → step1_sizing | USDJPY | +43.90 | $1,135.48 | $331.77 | +0 | -$502.93 |
| step0_v104_as_deployed → step1_sizing | COMBINED | +92.64 | $2,779.22 | $327.81 | +71 | -$556.68 |
| step1_sizing → step2_entry_cap | EURUSD | +0.77 | $6.78 | $0.00 | -60 | -$22.28 |
| step1_sizing → step2_entry_cap | GBPUSD | +4.44 | $45.78 | $0.00 | -73 | $36.12 |
| step1_sizing → step2_entry_cap | USDJPY | +2.59 | $28.78 | $0.00 | -44 | $28.91 |
| step1_sizing → step2_entry_cap | COMBINED | +2.71 | $81.34 | $0.00 | -177 | $42.75 |
| step2_entry_cap → step3_daily_limit | EURUSD | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step2_entry_cap → step3_daily_limit | GBPUSD | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step2_entry_cap → step3_daily_limit | USDJPY | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step2_entry_cap → step3_daily_limit | COMBINED | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step3_daily_limit → step4_time_exit | EURUSD | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step3_daily_limit → step4_time_exit | GBPUSD | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step3_daily_limit → step4_time_exit | USDJPY | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step3_daily_limit → step4_time_exit | COMBINED | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step4_time_exit → step5_ema | EURUSD | +0.15 | $1.90 | -$0.11 | -17 | $11.80 |
| step4_time_exit → step5_ema | GBPUSD | +4.66 | $45.71 | $4.39 | -13 | $75.88 |
| step4_time_exit → step5_ema | USDJPY | +0.42 | $7.07 | $0.53 | -24 | -$10.88 |
| step4_time_exit → step5_ema | COMBINED | +1.82 | $54.68 | $4.39 | -54 | $76.80 |
| step5_ema → step6_frozen_control | EURUSD | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step5_ema → step6_frozen_control | GBPUSD | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step5_ema → step6_frozen_control | USDJPY | +0.00 | $0.00 | $0.00 | +0 | $0.00 |
| step5_ema → step6_frozen_control | COMBINED | +0.00 | $0.00 | $0.00 | +0 | $0.00 |

## Stop-fill note

The worst Step 1 GBPUSD trade (13 August) realized -$9.70. Its SIZING line logged a $4.966 budget and $4.90 native loss to the planned SL at 0.10 lots; the exit fill was 1.35024 versus SL 1.34976, 4.8 pips beyond the stop. This separates the planned entry risk from the realized stop fill in that example.

## Step 5 vs Step 6 trade-by-trade control

| Pair | Step 5 rows | Step 6 rows | Differing rows | Identical? |
| --- | --- | --- | --- | --- |
| EURUSD | 47 | 47 | 0 | YES |
| GBPUSD | 49 | 49 | 0 | YES |
| USDJPY | 41 | 41 | 0 | YES |

Every mismatch is listed in `STEP5_VS_STEP6_TRADE_DIFFS.csv` with the exact fields and both trade records.

## Interpretation

This is descriptive evidence about this one historical sample, not evidence of an edge, a forecast, or a live-account risk guarantee. The three symbols were tested in separate $1,000 runs; the combined row does not replay shared margin, concurrent portfolio exposure, or a shared account-wide daily guard. Realized worst-day P/L is grouped by broker exit date.

## Run evidence

- Step 0 native reports and logs remain unmodified under `checks/margin_entry_100/2026-11-12/backtests/`.
- New steps each retain their tester config, exact UTF-16 preset, input diff, native HTML report, tester logs, journal, deals, orders, and reconstructed trades.
- `build_manifest.json`, `prepared.json`, `step0_reused.json`, per-case `completion.json`, and `run_progress.json` document provenance.
- Step 4 GBPUSD produced its passed-test line and report, but the wrapper stopped during research-terminal teardown. The idle research process was closed and this completed run was recovered from its report/logs without rerunning it; its OS return code is unavailable.
- No EA journal contains a failed-order, error, retcode, or ambiguous-execution line: 0 matches.
- Platform logs did contain 29 ancillary warnings: MCP listener bind errors on the shared local port, plus MQL5.community/Virtual Hosting authorization requests failing. The Strategy Tester itself reported passed tests; these warnings are retained in `ENVIRONMENT_WARNINGS.json`.
- The research terminal synchronized to the Headway demo login with zero positions and zero orders during tester startup, then disconnected after each run. The connection was made by the separate tester terminal to load broker context; no live order was submitted. All simulated orders and deals are from the native Strategy Tester; the live terminal PID is recorded unchanged in the run records.
