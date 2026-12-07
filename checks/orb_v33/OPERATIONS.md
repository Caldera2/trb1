# V3.3 operational validation

The configured MT5 instance was connected to the existing Headway-Demo account. The read-only IPC check found zero open positions and pending orders. Three external automated processes were active, and the operating terminal had algorithmic trading enabled. Actual broker-demo order execution, cycling the operating terminal with an open test position, and interrupting its connection are blocked by the requirement to protect those processes. All execution fixtures ran in the separate Strategy Tester.

| Check | Result |
|---|---|
| Native compilation | V3.3 EA and fixture compilation completed with zero errors and warnings. |
| Native self-test | 135 assertions passed in an existing isolated MT5 installation. |
| Frozen execution regression | EURUSD March 2026 V3.2 and V3.3 Adaptive produced identical MT5 order and deal tables and the same +$4.99 net. |
| Portfolio protection | The simultaneous EURUSD and GBPUSD pending-order fixture passed 12 assertions. The EURUSD, XAGUSD and XAUUSD mixed fixture passed eight, including native stop-risk calculation, aggregate metals-cap rejection and cleanup. |
| Ambiguous accepted requests | EURUSD accepted partial-close acknowledgement withheld, 11 tagged exits and zero duplicate stages. GBPUSD accepted full-close acknowledgement withheld, nine tagged exits and zero duplicate stages. |
| Native SL, TP and stops | Tester audits confirmed broker protection on entry and checked the direction of stop adjustments. |
| Timeout and cleanup | The runner verifies the dedicated executable path and the current launch's config or PID. It waits for exit and reaps that launch on failure before continuing. A stalled full-history run released its tester and the next case launched. The operating terminal stayed connected during read-only checks. |

[Native controls](results/native_controls.csv) · [Metals validation](METALS.md)
