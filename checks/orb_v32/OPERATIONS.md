# V3.2 operational validation

## Configured MT5 terminal

A read-only check identified `C:\Program Files\MetaTrader 5\terminal64.exe` with a connected Headway-Demo hedging account and both account and terminal algorithmic trading enabled. The account snapshot contained zero positions and pending orders. The workspace included active ORB EAs on EURUSD, GBPUSD and USDJPY and external automated trading and monitoring processes. Unique magic values separate ownership at the order level and still share account equity, margin and exposure limits. To honor the requirement to avoid disrupting these processes, the configured terminal was left running and no orders, position changes, restart or network interruption were performed on it.

## Isolated terminal and Strategy Tester

| Check | Result |
|---|---|
| MetaEditor compile | V3.2 EA and validation fixtures compiled with 0 errors and 0 warnings. |
| Script assertions | 135 checks passed, including independent strategy modes, Restricted cell matching, per-strategy exit profiles, demo identity and spread handling. |
| Connectivity with trading disabled | Separate existing validation terminal observed 15 disconnected samples with its local proxy blocked. After restarting with that session's normal connection settings, it observed 5 disconnected samples followed by 10 connected samples. This was a session connectivity check with no open validation trade. |
| Native forex entry protection | EURUSD and GBPUSD tester runs at 100% real-tick quality verified pending placement, fills, expiry and cancellation, with broker SL and TP on accepted entries. The audit verified every observed stop modification moved in the protective direction. |
| Ambiguous acknowledgements | The tester withheld an accepted partial-close response on EURUSD and an accepted full-close response on GBPUSD. The journals and deal reports reconciled 11 and 9 tagged exits respectively with zero duplicate stages. |
| Portfolio protection in Strategy Tester | The current source passed 12 assertions on EURUSD and GBPUSD, including shared reservations, concurrent protected pending orders, count and cash-risk rejection, and cleanup. The forex and metals fixture could not get a native report. |
| Broker demo trades and restart recovery | Pending. The configured demo was supporting other running bots. No V3.2 broker-demo test orders or positions were created. |

The native mixed metal and forex fixture is designed to simulate pending orders for forex and silver while evaluating gold risk and cleanup. The open-position fixture requires exact demo login and server, a dedicated magic, an empty account, native minimum volume within its 0.10% risk ceiling, and an explicit phase. Phase 0 persists the planned trade and opens it with a broker SL and TP. Phase 1 validates the persisted position and protection. Phase 2 closes only the fixture position. See the fixture source for exact inputs and the [manifest](results/manifest.json) for native run outcomes.

A complete broker-demo result requires safe access to the configured account with its active chart EAs and external bots protected from interruption, followed by an actual restart and connection loss while a fixture position is open. Results from Strategy Tester and the isolated connection probe cover different portions of that workflow.
