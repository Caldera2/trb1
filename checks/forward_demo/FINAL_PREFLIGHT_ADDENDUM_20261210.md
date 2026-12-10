# TRB1 V4.2 — Final No-Send Preflight Addendum

**Observed:** 10 December 2026, 17:55 UTC (18:55 Africa/Lagos)  
**Scope:** Read-only account and market monitoring. No EA was installed or attached, MT5 settings were not changed, Algo Trading remained off, and no order or activation lease was created.

## Publication and artifact integrity

The requested artifact/tooling commit `09dd7d82a7c8fdf6d1c0bec06b68632a9477e86f` and the sanitized artifact receipt are already ancestors of remote `codex/trb1-v42-forward-demo`. At this check the remote branch was at `ead236c3ac2e8f68de3e3d56ecd41303c36bb36b`; `main` remained at `337f6c46938e04d84bd96ede1ce620917e950034`. Draft PR #2 remained open and unmerged.

The r3 candidate was verified locally against all 43 manifest entries and all 10 frozen-source pins at strategy baseline `5852791`. The manifest, source, binary, and five preset fingerprints are recorded in [the sanitized artifact receipt](FINAL_ARTIFACT_RECEIPT_20261210.md). The private generation-plan entry, account identifier, approval record, terminal path, compiled binary, and preset payloads are not published. Candidate flags remain `runtime_activation_authorized=false`, `armed=false`, `final_activation_required=true`.

## Connected account and isolation

The already-connected account matched the exact private account binding and reported Headway-Demo demo mode, USD currency, a flat account, and Algo Trading off. Balance, equity, and free margin were equal; margin usage was zero. No open positions or pending orders were present. Exact financial amounts and login are intentionally omitted from this public report.

All four inventoried conflicting scheduled tasks remained disabled. The current process check found one MT5 terminal; the latest full worker inventory found no recognized order-capable external worker. The terminal had no EA attached. The previously verified 938-file backup and refreshed 940-entry snapshot remain the recovery copies; their prior rehash results were 938/938 and 940/940.

## Market and broker session snapshot

Quotes below were collected from the connected terminal at approximately 17:55 UTC. The Headway server clock was UTC+2; quote timestamps were normalized with that measured offset. All five symbols were in full trading mode, supported 0.01 minimum volume and 0.01 volume step, reported zero broker stop-distance points, and supported DAY pending-order expiration.

| Symbol | Bid / Ask | Spread (points) | Contract size | Tick size / value |
|---|---:|---:|---:|---:|
| EURUSD | 1.07909 / 1.07916 | 7 | 100,000 | 0.00001 / $1.00 |
| GBPUSD | 1.29297 / 1.29305 | 8 | 100,000 | 0.00001 / $1.00 |
| USDJPY | 161.563 / 161.573 | 10 | 100,000 | 0.001 / about $0.619 |
| XAUUSD | 3726.89 / 3727.25 | 36 | 100 | 0.01 / $1.00 |
| XAGUSD | 44.265 / 44.277 | 12 | 5,000 | 0.001 / $5.00 |

The terminal’s Specification dialogs showed EURUSD and GBPUSD trading Monday–Thursday 00:00–24:00 and Friday 00:00–23:59 server time; USDJPY Monday–Thursday 01:00–24:00 and Friday 01:00–23:59; and XAUUSD/XAGUSD weekdays 01:05–23:58. Weekend sessions were empty. At the snapshot time, all five were within their listed sessions.

The approved rolling policy remains `headway-rolling-calendar-v1`. The live Headway Company page lists a 10 December company item; its latest listed trading-hours bulletin remains 19–27 November 2026 and is expired. No complete future 2027 calendar is represented as verified. [Headway Company notices](https://hw.online/company-news/company/).

## Clock and calendar decision

The existing isolated calendar journal still validates as a two-record SHA-256 chain. Its latest preview was generated at 17:35:30 UTC, reported no calendar blockers, and created no activation authorization, entry lease, or order. That preview predates the final clock check and must not be treated as current authorization.

Three direct NTP samples at about 17:46 UTC placed the Windows clock within approximately 0.97 seconds of `time.windows.com`. The subsequent supported Windows Time resync returned **“The computer did not resync because no time data was available.”** `w32tm /query /status` then reported **Leap Indicator 3 (not synchronized)**, stratum 0; the last successful service sync remains 17:18:56 UTC. The clock gate therefore fails despite the close direct NTP samples. A fresh successful Windows Time synchronization and a new non-authorizing calendar decision/journal record are required before any final activation review.

## Effective configuration and status

The unchanged r3 candidate retains 21 independently Active detectors; EURUSD, GBPUSD, USDJPY, XAUUSD, and XAGUSD; eligible newly closed M5 scanning with `InpMaxTrades=0`; independent qualification and the registered FVG/OTE/BPR/Silver Bullet routing; 10% dynamic capital allocation and margin ceiling; 0.10% FX and 0.40% metals per-trade stop risk; 0.50% aggregate stop risk; 1% daily loss; persistent 5% peak-equity drawdown; three-loss halt; symbol/portfolio limits; broker-side SL/TP; cost reserves; structural stops; durable STOP; and strict demo-only execution. Restricted remains empty. No forced trades or live execution are enabled.

**Decision: NO-GO.** All checks above passed except the current Windows Time synchronization gate and the required refreshed calendar decision. The run remains unstarted and disarmed. No account exposure was changed. The schedule remains `trb1fd-final-20261211`, starting `2026-12-11T00:00:00Z`, targeting 90 eligible broker days with day-30/day-60 descriptive reviews, and ending no later than `2027-06-09T00:00:00Z`. If activation is not authorized before the start, regenerate the schedule binding and affected hashes; do not backdate.

