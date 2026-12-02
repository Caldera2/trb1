# Frozen-control safety-close observations

Read-only saved log/report audit. No terminal, scanner, account or source changed. The three newly saved false-flag control runs have exact frozen orders/deals parity. Safety-close position IDs were also independently matched to the original frozen baseline EA_Journal files. This audit uses complete native core logs to avoid agent-log rotation.

| Pair | Position | Signal time | Accepted | Safety close | Lag seconds | Original order SL | Recovery / OPEN logs |
|---|---:|---|---|---|---:|---:|---|
| EURUSD | 28 | 2025.07.25 08:40:02 | 08:40:03 | 08:40:08 | 1 | 1.17373 | 0 / 0 |
| EURUSD | 94 | 2025.09.23 08:35:00 | 08:35:01 | 08:35:01 | 1 | 1.17951 | 0 / 0 |
| EURUSD | 106 | 2025.10.02 09:05:00 | 09:05:01 | 09:05:06 | 1 | 1.17292 | 0 / 0 |
| EURUSD | 138 | 2025.10.30 08:40:00 | 08:40:01 | 08:40:01 | 1 | 1.16306 | 0 / 0 |
| EURUSD | 146 | 2025.11.05 08:35:00 | 08:35:01 | 08:35:02 | 1 | 1.14941 | 0 / 0 |
| EURUSD | 150 | 2025.11.10 09:35:03 | 09:35:04 | 09:35:05 | 1 | 1.15592 | 0 / 0 |
| EURUSD | 174 | 2025.12.04 09:55:01 | 09:55:02 | 09:55:02 | 1 | 1.16529 | 0 / 0 |
| GBPUSD | 84 | 2025.09.17 09:00:00 | 09:00:01 | 09:00:01 | 1 | 1.36424 | 0 / 0 |
| GBPUSD | 128 | 2025.10.21 08:40:00 | 08:40:01 | 08:40:01 | 1 | 1.33936 | 0 / 0 |
| GBPUSD | 156 | 2025.11.18 08:55:00 | 08:55:01 | 08:55:03 | 1 | 1.31621 | 0 / 0 |
| GBPUSD | 180 | 2025.12.15 08:45:00 | 08:45:01 | 08:45:01 | 1 | 1.33569 | 0 / 0 |
| USDJPY | 6 | 2025.07.04 08:40:02 | 08:40:03 | 08:40:03 | 1 | 144.399 | 0 / 0 |
| USDJPY | 20 | 2025.07.22 08:40:00 | 08:40:01 | 08:40:02 | 1 | 147.603 | 0 / 0 |
| USDJPY | 68 | 2025.09.16 08:35:00 | 08:35:01 | 08:35:02 | 1 | 147.037 | 0 / 0 |
| USDJPY | 82 | 2025.10.01 09:10:00 | 09:10:01 | 09:10:01 | 1 | 147.638 | 0 / 0 |
| USDJPY | 86 | 2025.10.03 09:40:27 | 09:40:28 | 09:40:28 | 1 | 147.774 | 0 / 0 |
| USDJPY | 138 | 2025.11.14 08:50:00 | 08:50:01 | 08:50:02 | 1 | 154.429 | 0 / 0 |
| USDJPY | 140 | 2025.11.18 11:20:00 | 11:20:01 | 11:20:01 | 1 | 155.063 | 0 / 0 |

## Counterexample check

- EURUSD: 99 accepted entries, 7 safety closes. Lag histogram: {'lag0s_safetyFalse': 92, 'lag1s_safetyTrue': 7}. Delayed accepts without safety close: 0; non-safety entries missing recovery or OPEN log: 0.
- GBPUSD: 98 accepted entries, 4 safety closes. Lag histogram: {'lag0s_safetyFalse': 91, 'lag1s_safetyTrue': 4, 'lag1s_safetyFalse': 3}. Delayed accepts without safety close: 3; non-safety entries missing recovery or OPEN log: 0.
  - Delayed success: position 104, signal 2025.10.02 09:05:00, accepted 2025.10.02 09:05:01, recovery/OPEN 1/1.
  - Delayed success: position 124, signal 2025.10.17 08:45:00, accepted 2025.10.17 08:45:01, recovery/OPEN 1/1.
  - Delayed success: position 170, signal 2025.12.04 09:05:02, accepted 2025.12.04 09:05:03, recovery/OPEN 1/1.
- USDJPY: 90 accepted entries, 7 safety closes. Lag histogram: {'lag0s_safetyFalse': 83, 'lag1s_safetyTrue': 7}. Delayed accepts without safety close: 0; non-safety entries missing recovery or OPEN log: 0.

All exact records and original line numbers are in evidence.json. Timing correlation cannot show the actual callback TimeCurrent, selected deal list, RecordIndex or original_sl at the failed call. The hypothesis requires a separate instrumented/fault-injection reproduction.
