# Final Headway-Demo validation

The final validation continued from `7aba369` on the existing Headway-Demo account and MT5 installation. The first window completed the pending-order test. The native script closed its authentication wait about 2.5 seconds before Headway authorized the outage terminal, so that window stopped before opening an outage position or applying a filter. The separately authorized network-only retry used a 40-second identity wait and verified the same demo guards before submitting. Strategy baseline `5852791`, all 21 detectors, the five instruments, existing risk limits and evidence thresholds were preserved. [Machine-readable evidence](final_demo_validation_20261208.json) · [Earlier validation](REMAINING_DEMO_VALIDATION_20261208.md)

## Pending-order reconciliation

Headway accepted a 0.01-lot EURUSD day limit at 1.08474 and filled it **0.876 seconds** after setup. The position-ID lookup attributed the opening deal to the exact original order. The live position had SL 1.08438 and TP 1.08546, matching the original protected request. The replacement MT5 process recovered the same live position and protections from the persisted request, order and deal evidence. Replaying that intent left the original opening deal unchanged and returned `duplicate_blocked` before submitting another order. The controller closed the position and the account history reconciled exactly one 0.01-lot entry and one 0.01-lot exit. [Pending evidence](final_demo_validation_20261208.json)

## Connectivity and durable recovery

The native fixture opened a different 0.01-lot EURUSD position with SL 1.08433 and TP 1.08556. The isolated terminal reported three consecutive disconnected samples while its MT5-only filter was active. The native MT5 journal confirmed the connection loss, reauthorization **4.929 seconds later**, and synchronization with one open position before the terminal process exited. The attached IPC client stayed available and verified the same terminal process, exact fixture position and identical broker-side SL and TP after reconnection.

The subsequent native recovery read the saved execution plan and returned `RECOVERED`. The stale entry replay returned `DUPLICATE_ENTRY_BLOCKED` and the repeated close returned `DUPLICATE_EXIT_BLOCKED`. Broker history and the fixture journal each reported one opening deal and one closing deal for the same position. [Connectivity and native recovery evidence](final_demo_validation_20261208.json)

After closing its dynamic Windows Filtering Platform session, the helper opened a fresh read-only engine handle and queried the eight exact filter IDs. All eight were absent, and the helper process exited. The original session’s termination and watchdog also release its temporary filters if the run fails. [Windows dynamic session behavior](https://learn.microsoft.com/en-us/windows/win32/fwp/object-management) · [Filter ID lookup](https://learn.microsoft.com/en-us/windows/win32/api/fwpmu/nf-fwpmu-fwpmfiltergetbyid0)

## Metals eligibility

A bounded London-session audit at about 12:21 Lagos time collected 36 fresh quotes each for XAUUSD and XAGUSD. USD equity and free margin were both 1,119.38. The unchanged 0.10% fixture cap was USD 1.11938. Margin and the broker `OrderCheck` passed, but minimum-volume stop risk and deviation stress exceeded the cap for every snapshot and tested side. Both symbols had a 0.01-lot minimum and 0.01-lot volume step. [Quote and sizing evidence](final_demo_validation_20261208.json)

| Symbol | Spread points | Required margin | Minimum protected risk | Risk at permitted deviation |
|---|---:|---:|---:|---:|
| XAUUSD | 36 | USD 3.79 | USD 1.81 | USD 1.86 |
| XAGUSD | 16 | USD 2.28 | USD 4.05 | USD 4.30 |

Metals execution remained blocked. The audit submitted no orders.

## Restoration and verification

The independent postflight found the connected demo account flat, with zero positions and pending orders. The original 54-chart profile and all three EA fingerprints matched the backup. All four scheduled tasks were running and all seven original workers were resumed. Eight temporary WFP filters were confirmed absent. The native fixture compiled with zero errors and warnings, the x64 WFP helper compiled, and all 25 regression tests passed. [Postflight evidence](final_demo_validation_20261208.json)

## Research status

Four additional verified tapes bring the total to 26,209,071 Bid/Ask records across eleven pre-holdout tapes. No provider pair met the registered session, terms or sample requirements, so enrollment remains deferred. The reserved holdout stayed sealed. All 21 detectors remain in Shadow with the Restricted allowlist empty, and research order submission remains disabled. [Final cross-broker acquisition](CROSS_BROKER_FINAL_20261208.md) · [Registered experiment](CROSS_BROKER_PREREGISTRATION.md)
