# Headway-Demo maintenance validation

The scope is the existing Headway-Demo hedging account and installed MT5 terminal. Infrastructure `26020c5` and strategy baseline `5852791` are the frozen references. The maintenance fixture wraps the frozen execution engine and invokes only its explicit test phases. All 21 detector routes remain in Shadow and the Restricted allowlist stays empty. The fixture journal contains operational events from tagged demo requests. The reserved strategy holdout and frozen prospective protocol remain sealed. [Frozen strategy](../orb_v42/README.md) · [Prospective protocol](../orb_v42/PROSPECTIVE_PROTOCOL.md) · [Fixture](../../tests/ORB_Demo_Maintenance_Recovery.mq5)

## Environment and backup

The account reported `Headway-Demo`, demo mode, hedging, and zero positions and pending orders at preflight. The original chart profile had 54 charts, including `ORB_EA` on EURUSD M5 (magic `26021201`), GBPUSD M5 (`26021202`), and USDJPY M5 (`26021203`). The other 51 charts had no EA attachments. The original profile and EA configuration fingerprints were recorded before suspension. [Read-only inventory](demo_maintenance_inventory.json)

| Scheduled task | Role observed before maintenance |
|---|---|
| MT5 Autonomous Demo Forward Scanner (Research) | Running PowerShell launcher and Python scanner |
| MT5 Demo Execution Consumer (Shadow) | Running PowerShell launcher and Python consumer with demo submission capability |
| MT5 Natural Outcome Test Waiter (Demo) | Running PowerShell launcher and Python waiter |
| MT5 Demo Bot | Scheduled logon task. Its state changed from Ready in the earlier inventory to Running before the latest attempt. |

Private backups retain the original chart profile, terminal settings, global variables, EA binary, scheduled task definitions, and readable external configuration and checkpoints. An indexed SHA-256 manifest accompanies each run. Exclusive process locks remain with their owning processes. Backups and run presets contain private information and stay under `%LOCALAPPDATA%\TRB1\demo-maintenance`. The repository evidence records configuration fingerprints and states.

## Maintenance procedure

1. Compile the dedicated script with MetaEditor. Run `python tools/trb1_demo_maintenance.py --mode backup --report <inventory.json>` against the existing MT5 installation. Review the fresh account type, chart attachments, external tasks and zero-exposure inventory. An existing position or order blocks the maintenance run.
2. Run `python tools/trb1_demo_maintenance.py --mode execute --fixture tests/ORB_Demo_Maintenance_Recovery.ex5 --report <result.json>` during the authorized window. The controller refreshes the backup, disables each known scheduler definition, suspends and verifies its worker threads, and verifies the flat account again. A native phase that cannot submit orders checks the running chart layout for zero attached EAs before any order-capable phase starts. MT5 can open a second EURUSD M5 chart for the startup script. The audit records the terminal’s trading switch, which this build kept enabled despite the read-only startup configuration.
3. Keep each new request within the broker minimum, 0.10% fixture equity cap, spread, stop-distance, and portfolio limits. The partial-close probe requires the smallest volume that can leave one legal minimum lot. A pending probe uses the broker-supported day expiration and a 24-second controller observation window. The controller ties cleanup to the dedicated run tag and magic before removing an order or closing a position.
4. Verify no fixture positions or pending orders remain, restore the original charts and options, and confirm the scheduler and workers returned to their original state. If the controller is interrupted, use `--mode restore --private-run <existing-private-run-directory> --report <result.json>` to reconcile the original run. Keep the same journal and reconcile any outstanding owned exposure before resuming automation. [MetaTrader startup options](https://www.metatrader5.com/en/terminal/help/start_advanced/start) · [Native chart inspection](https://www.mql5.com/en/docs/constants/chartconstants/ENUM_CHART_PROPERTY)

## Native demo run on 8 December 2026

Run `TR3f5a07` reached a flat, isolated account after four scheduler definitions were disabled and their identified workers were held. The native read-only script checked the active profile during the session and counted two EURUSD M5 charts and zero EAs. The subsequent armed phase opened one 0.01 lot EURUSD buy with broker-side SL and TP. MT5 returned `10009` and observed the position with its stop and target before the first restart. [Demo run evidence](demo_maintenance_evidence.json)

A fresh MT5 process recovered the same position identifier, durable plan, volume and SL/TP. Submitting the same fixture phase again yielded `DUPLICATE_ENTRY_BLOCKED` and the broker history for that position still contained one entry deal. The loopback proxy attempt did not prevent the terminal from reconnecting to Headway. A clean relaunch verified that the same position and protections survived, leaving interruption of an established connection unverified.

The first run stopped when a worker thread no longer met the suspension check. Cleanup returned the account to zero fixture and foreign exposure and restored the original configuration. The controller now rechecks individual thread counts for the same verified worker identities and restores those counts to their baseline. The continuation run `TRb37752` repeated the native recovery, closed the position through the frozen exit path, and then reran that exit phase. MT5 reported one entry deal and one exit deal. The second exit call returned `DUPLICATE_EXIT_BLOCKED` while the account stayed flat. [Continuation evidence](demo_maintenance_broker.json)

| Check | Headway-Demo result |
|---|---|
| Actual market requests | EURUSD, GBPUSD and USDJPY filled at 0.01 lot. MT5 returned `10009` and immediately exposed the protected positions. |
| Pending order | Headway first rejected the 90-second specified expiration (`10022`). A separate minimum-volume EURUSD day limit was accepted, appeared in the broker’s orders with matching SL/TP, and was canceled with `10009`. Price never activated the limit within the observation window. [Pending evidence](demo_maintenance_pending.json) |
| Gold and silver | Minimum-volume requests for XAUUSD and XAGUSD did not pass the fixture risk or margin check at the observed quotes. The controller sent neither request. |
| Simultaneous multi-asset exposure | The broker held protected EURUSD and USDJPY positions simultaneously. The mixed forex/metals case remains unverified because both metal instruments were ineligible. |
| Broker SL/TP | Both prices were visible on held positions and matched the submitted plan. The native EURUSD brackets survived a restart. The session verified attachment and persistence of both protections. |
| Partial and full closes | An EURUSD 0.02-lot position reduced to 0.01 lot, then closed in full. Both close requests returned `10009`. The frozen native full-close path separately produced exactly one exit deal. |
| Terminal restart and durable recovery | The replacement terminal found the same open EURUSD position identifier and recovered the saved plan, including the broker SL/TP. |
| Connectivity | Status returned connected after relaunch with the original connection settings and the same position remained protected. The loopback proxy attempt never established a disconnected interval. An in-session outage remains unverified. |
| Duplicate entry and exit | A repeated native entry left the deal count at one. A repeated native exit returned `DUPLICATE_EXIT_BLOCKED`, with one entry and one exit deal total. |
| Risk and minimum volume | The oversized test request was blocked before submission. MT5 `order_check` rejected 0.005 lot with `10014` while protected 0.01-lot orders filled. The session verified the fixture guards and the permitted two-position exposure. |

The final pending-only run left zero fixture positions and orders. MT5 reconnected with the original profile, trading settings and the same three ORB EA configuration fingerprints. All four scheduled tasks returned to Running and the same seven worker identities returned to their recorded thread suspension state. Initial maintenance attempts stopped before submitting orders while the profile, authentication wait and suspension handling were being verified. Published evidence aliases broker tickets, position identifiers and deal identifiers across each run. The raw results remain with the private backups. [Final cleanup and restore evidence](demo_maintenance_pending.json)

MetaEditor compiled the fixture with zero errors and warnings. All 16 existing research infrastructure tests passed. The source, parameters, native broker protections, evidence thresholds and research manifests at the frozen baseline were preserved. [MT5 return codes](https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes)

## Research disposition

The cross-broker study is preregistered across Dukascopy, Exness, HistData and TrueFX. Its enrollment remains blocked on common verified pre-holdout Bid/Ask coverage and documented historical execution terms. Research stays frozen with every detector in Shadow. Resume the registered study only from an eligible immutable archive manifest. Return to the outstanding broker tests when minimum-volume metal orders fit the same risk cap and a confirmed connection-interruption method can isolate MT5. [Cross-broker preregistration](CROSS_BROKER_PREREGISTRATION.md) · [Data coverage](DATA_SOURCES.md) · [Frozen validation runbook](RUNBOOK.md)
