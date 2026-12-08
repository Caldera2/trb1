# Remaining Headway-Demo validation, 8 December 2026

This maintenance window continues the operational work from `b3102d6` on the existing Headway-Demo account. Strategy baseline `5852791` and its validation evidence remain frozen. All 21 detectors and five supported instruments remain available in Shadow with the Restricted allowlist empty. [Earlier account maintenance and recovery evidence](DEMO_MAINTENANCE.md)

## Metal eligibility

The connected demo account was flat. Equity and free margin were both **USD 1,119.53**, giving a **USD 1.11953** position risk cap at the unchanged 0.10% fixture limit. The account currency was USD. The 32-second sample at about 11:53 Lagos time contained one distinct new valid Bid/Ask update per metal. The broker marked both symbols fully tradable and returned `OrderCheck` code `0` for both market request geometries. No orders were submitted during the eligibility check. [Quote, contract and request evidence](metal_eligibility_20261208.json)

| Broker field or calculation | XAUUSD | XAGUSD |
|---|---:|---:|
| Minimum lot / volume step | 0.01 / 0.01 | 0.01 / 0.01 |
| Contract size per lot | 100 | 5,000 |
| Tick size / tick value per lot | 0.01 / USD 1.00 | 0.001 / USD 5.00 |
| Bid / Ask | 3778.03 / 3778.38 | 45.599 / 45.615 |
| Spread in broker points | 35 | 16 |
| Minimum stop / freeze distance in broker points | 0 / 0 | 0 / 0 |
| Closest protected fixture stop distance from entry | 1.76 | 0.081 |
| `OrderCalcMargin` at minimum size | USD 3.78 | USD 2.28 |
| Minimum protected loss from `OrderCalcProfit` | USD 1.76 | USD 4.05 |
| Protected loss including permitted five-point entry deviation | USD 1.81 | USD 4.30 |
| `OrderCheck` projected free margin | USD 1,115.75 | USD 1,117.25 |

The binding constraint for both metals was spread limited to 20% of initial stop distance, plus the fixture’s one-tick buffer and protective price rounding. The fixed 2R target, 12% spread-to-reward check, absolute spread caps and broker stop and freeze distances were compatible with the quoted requests. The minimum lot exceeded the fixture loss cap for both the market buy and its diagnostic sell mirror. Eligible free margin and an accepted `OrderCheck` do not override that loss cap. With the same equity, tick values and deviation allowance, the binding spread formula allows at most 21 gold points or 3 silver points on the observed price grid. A new quote at or below that bound would still need a fresh broker check and the account-wide limits. The sample supports the point-in-time risk rejection and leaves future eligible quotes unresolved. [OrderCalcProfit](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercalcprofit_py) · [OrderCalcMargin](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercalcmargin_py) · [OrderCheck](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercheck_py)

Protected gold and silver orders and simultaneous forex/metals exposure were unavailable under the measured conditions. The funded margin did not justify changing stop distance, size or risk.

A read-only postflight at about 12:07 Lagos time recorded six further distinct quotes for each metal with equity and free margin of USD 1,119.38. The gold spread fell to 31 points and minimum protected loss to USD 1.56, or USD 1.61 with permitted deviation. Silver stayed at 16 points and USD 4.05, or USD 4.30 with deviation. Required margin remained USD 3.78 and USD 2.28. Every request still exceeded the USD 1.11938 fixture cap. [Postflight quote and broker checks](metal_eligibility_postflight_20261208.json)

## Pending activation and connection recovery

The pending fixture places a day-expiring limit at the nearest tested broker-clearance geometry with the same protective sizing, absolute spread, loss-to-stop and portfolio limits. The bounded observer studies the exact acknowledged broker order and reconciles its execution by order ticket, deal and position identifier. It checks broker SL/TP before any restart. The private intent consumes the run before submitting so an unknown or replayed request cannot send another entry. Any unfilled order is canceled before restoring the account. [Broker deal lookup](https://www.mql5.com/en/docs/python_metatrader5/mt5historydealsget_py) · [Fixture controller](../../tools/trb1_demo_maintenance.py)

The outage helper requires administrator elevation. It validates the filter transaction without applying it before maintenance. The active test uses Windows Filtering Platform dynamic filters for the pinned MT5 executable, across IPv4 and IPv6 TCP and UDP, with loopback available for local observation. The controller permits the fault only after verifying an isolated terminal, a fixture-owned position and broker-side SL/TP. It records a disconnected interval from the same terminal PID, releases the filters, then verifies reconnection and the position and protection fields. The helper releases on the controller’s signal, terminal or controller exit, or the watchdog deadline. [Windows flow reauthorization](https://learn.microsoft.com/en-us/windows/win32/fwp/ale-re-authorization) · [Dynamic filter lifetime](https://learn.microsoft.com/en-us/windows/win32/fwp/object-management)

### First maintenance window

Headway accepted the protected 0.01-lot EURUSD day limit at 1.08556 with SL 1.08515 and TP 1.08638. The exact broker order filled after 3.158 seconds. The installed MT5 bridge rejected the direct order-ticket deal lookup with `-2`. The controller stopped the live verification, closed only the fixture-owned position and restored the original environment. A later read-only query used the archived order’s position identifier to confirm exactly one 0.01-lot opening deal and one 0.01-lot closing deal. Both deals match the fixture symbol, position and magic, and the archived order retains the submitted SL and TP. The recorded intent blocked a read-only duplicate replay before submission. Live position protection and restart recovery were not established in this window. [First window and broker reconciliation evidence](demo_remaining_20261208.json)

Windows did not confirm elevation within the first preflight deadline. The controller left the fault disarmed. It restored the original 54-chart profile, matching three EA setting fingerprints, four original running tasks and seven original unsuspended workers. An independent account check found zero open positions and pending orders. The pending reconciler now reads deals by the broker position identifier and explicitly matches the originating order ticket. [First window and postflight evidence](demo_remaining_20261208.json)

### Second maintenance window

Windows approved elevation and the helper validated its filter configuration in an aborted transaction. The isolated terminal opened one 0.01-lot EURUSD position. MT5 confirmed broker SL 1.08522 and TP 1.08645 before the helper applied the app-specific filter. The filter was active for 2.521 seconds and reported release after closing its dynamic session. The same MT5 process logged loss of broker connection, reauthorized 4.619 seconds later and synchronized with one position and zero pending orders. This occurred before MT5 shut down to restore the original chart profile. [Second window evidence](demo_remaining_retry_20261208.json)

The Python IPC monitor timed out when it attempted to initialize during the block. The controller released the filter, closed the owned position and restored the original terminal and bots. Afterward, the broker order and deal history tied the one opening and one full closing deal to the same fixture position, and the terminal journal independently established the outage, reconnection and surviving position. The exit request did not report bracket fields. Live bracket comparison after reconnection and the application’s durable recovery and duplicate replay checks remain unverified for this outage. An independent check found the account connected and flat, three original chart EAs, four running tasks and seven unsuspended workers. [Second window and postflight evidence](demo_remaining_retry_20261208.json)

The revised monitor keeps the local MT5 session attached during the network fault. If that feed is unavailable, it checks newly appended MT5 journal events for the exact demo account while the process ID remains pinned. It still requires a live post-reconnect position and exact SL/TP match before performing the native durable recovery and duplicate checks. The corrected monitor was replayed against the recorded network events and checked offline. MetaEditor compiled the native fixture with zero errors and warnings, the Windows helper passed its x64 compile checks, and 25 offline tests passed. [Corrected controller](../../tools/trb1_demo_maintenance.py) · [Connectivity regression tests](../../tests/test_trb1_demo_connectivity.py)

Use `--network-only` after fresh maintenance and UAC authorization to repeat only the live outage verification. Use `--pending-only` to exercise the position-ID reconciliation against a new pending activation. These tests can run independently on the same existing demo account.

## Cross-broker research readiness

Seven verified provider-month tapes contain 18,118,086 pre-holdout Bid/Ask rows. The sole verified overlap is February EURUSD with 20 quote-bearing weekdays across four ISO weeks. Dated fee and contract terms, valid sessions, chronological blocks and the registered sixteen-week floor still block enrollment. The July HistData EURUSD archive remains quarantined because its timestamps move backwards, and no study outcomes were run. Provider tapes retain their own provenance and do not establish native Headway execution. [Acquisition report](CROSS_BROKER_ACQUISITION_20261208.md) · [Hashed data manifest](cross_broker_acquisition_20261208.json) · [Frozen preregistration](CROSS_BROKER_PREREGISTRATION.md)
