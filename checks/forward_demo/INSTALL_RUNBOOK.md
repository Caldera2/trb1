# TRB1 Forward Demo — Installation and Runbook

**Deployment status:** The previously reviewed hard-disarmed candidate remains separate and unchanged. The generation-approved artifact reviewed with this runbook is execution-capable but runtime-disarmed, uninstalled and unattached; final activation is not approved. On 10 December, preparation ran a read-only account/process preflight and a no-send calendar decision; it did not suspend bots, install files, attach the EA, start the supervisor, or submit orders. See [final operational readiness](FINAL_OPERATIONAL_READINESS_20261210.md) and [calendar validation](CALENDAR_VALIDATION.md).

## 1. Refresh preflight and isolation

The 10 December 08:36 UTC preflight found the existing Headway-Demo terminal connected and flat, account trade permission true but terminal Algo Trading off, one chart with no EA, four inventoried scheduled tasks disabled and zero detected worker processes. The operator confirmed laptop-only account access; the previously verified 938-file bot backup and isolation evidence remain preserved. These snapshots do not authorize orders and must be refreshed before a later activation. Do not repeat the maintenance suspension. Before any later activation, recheck the preserved state and refresh a private hashed backup and flatness snapshot. Never close or cancel an existing foreign order or position.

The operator confirmed that no VPS, second terminal, or external trading service uses this account. The local isolation checks independently confirmed the terminal, task, worker, and chart state. Keep the old automation isolated for the approved experiment and recheck it during each supervisor cycle. If any foreign exposure, new worker/task, chart change, account mismatch, or unexpected account actor appears, withdraw the lease and halt new entries. Restore the original bots only after the experiment has ended and every experiment position/order is reconciled.

Read-only preparation command:

```powershell
python tools/trb1_forward_control.py preflight --output 'C:\private\TRB1\preflight.json'
```

## 2. Pin exact run dates and account

The approved holdout amendment retires affected original Dec 2026–May 2027 evidence and seals 1 Mar–31 Aug 2028. The current hard-disarmed candidate is bound to 11 Dec 2026 00:00 UTC through 9 Jun 2027 00:00 UTC, with a 90 eligible broker-day objective and an independent 180-calendar-day deadline. This is a prepared schedule, not an authorized start. The approved rolling policy does not require a complete future 2027 holiday calendar to activate by itself; each operating day still requires fresh synchronized UTC, broker timestamp/offset, five quote/trade sessions, eligible strategy windows, official notice retrieval, journal integrity and a valid short-lived lease. Start at 00:00 UTC and count dates deterministically, excluding only a dated official all-symbol closure that eliminates every registered strategy window. If approval moves beyond the proposed start, regenerate and rehash a fresh non-authorizing candidate with a new run ID.

Complete a private copy of [APPROVAL_TEMPLATE.json](APPROVAL_TEMPLATE.json), binding the exact Headway login and data path, run ID, 00:00 UTC start, exclusive end exactly 180 days later, calendar-policy hashes, capital/risk limits, 5% drawdown, three-loss stop, per-symbol and portfolio caps, outcome access, and approval reference. The candidate remains `prepared_not_approved`; approval must be a separate operator action and the private file must stay outside the repository.

## 3. Build and inspect without arming

The exact-account-bound, non-authorizing capital/calendar candidate is stored privately under `.validation/` and embeds the existing demo identity and data path. It has `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, and `InpV3AllowDemo=false`. Its experimental copy has all 21 detector modes Active while execution remains hard-disabled. Do not install or attach it. If isolation and calendar gates later pass, regenerate the approved build and review all hashes before any installation.

After the exact private plan and final activation decision are approved, create a fresh account-bound build:

```powershell
python tools/build_trb1_forward_demo.py `
  --output .validation/forward-<run-id> `
  --editor 'C:\Program Files\MetaTrader 5\MetaEditor64.exe' `
  --mql5 'C:\path\to\identified\terminal\MQL5' `
  --approved-plan 'C:\private\TRB1\plan.json'
```

Require MetaEditor `0 errors, 0 warnings`. Review `manifest.json` and its detached checksum, account-bound EA source/binary, required source modules, supervisor/collector/reporter artifacts, capital/calendar policy, and all five preset hashes. Confirm all presets use `InpMaxTrades=0`, `InpForwardActiveDetectors=true`, `InpV32ShadowMask=0`, `InpV32RestrictedMask=0`, exact account and magic, 0.10% FX/0.40% metals risk, 0.50% aggregate stop risk, 1% daily loss, 10% dynamic capital/margin budgets, 5% drawdown, three-loss stop, three total positions/orders, and broker-side SL/TP. The run-bound supervisor and fresh calendar lease are required before any entry. Any settings or hash change requires a new exact review.

## 4. Activation sequence after approval only

1. Reverify fresh account identity and flatness, quotes/specs, margin, current spreads and each symbol's stop/lot constraints using `OrderCalcProfit`, `OrderCalcMargin`, and `OrderCheck`.
2. Verify the already-held isolation, refreshed backup, flat account, and global Algo-off state. Do not resume or re-suspend the preserved bots during enrollment. If the verified state has been lost, stop and obtain a new maintenance decision before restoring isolation.
3. Create an isolated profile with exactly one M5 chart for EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD, each with the exact run preset. Leave the original profile and configs untouched.
4. Start the attended supervisor:

   ```powershell
   python tools/trb1_forward_control.py supervise --approved-plan 'C:\private\TRB1\plan.json'
   ```

   The supervisor renews a 15-second lease every three seconds only while identity, tasks/workers, charts, inventory, run state and risk history are valid. New enrollment requires a flat account. Restart may recover only the same run with durable state and protected run-owned exposure.

5. Attach the account-bound EA/presets only after final approval. Confirm `InpForwardEnabled=true`, the exact demo-only guard, the three risk stop levels, zero trade-count cap, duplicate setup state, and broker SL/TP.

## 5. Stop, daily report and restore

- Emergency STOP: `python tools/trb1_forward_control.py stop --common-data <exact-MT5-common-data-path> --run-id <run-id>`. STOP is durable and never resets automatically. It blocks new entries and asks each connected experiment EA to cancel only its own pending orders. Existing positions retain protected management and broker SL/TP.
- For daily performance output, run [trb1_forward_daily.ps1](../../tools/trb1_forward_daily.ps1) with the private approval, exact terminal/data path, and an output location outside MT5. It collects exact run-owned broker results and creates the standalone dashboard and CSV exports. Keep actual demo trades separate from Shadow outcomes. Schedule this daily reporting on the isolated run environment only after final approval.
- The dashboard includes daily/cumulative net P&L, equity/balance, strategy/instrument/session breakdown, win rate, profit factor, expectancy in R, drawdown, MFE/MAE, consecutive losses, missed/rejected signals, execution errors, and trade history. Sparse samples remain descriptive.
- To finish, latch STOP, cancel/expire only run-owned pending orders, reconcile fills/exits and zero experiment exposure, stop supervisor/EAs, then restore original charts, tasks, workers, binaries, configs and state from the verified backup. Compare hashes and verify the original bots run correctly. Never restore order-capable bots while experiment exposure is unresolved.

## 6. Research boundaries

Hold strategy definitions, exits, size, cost assumptions, and route treatment fixed for 90 open dates. Day 30 and 60 are descriptive reviews, day 90 closes the fixed period; no extension or short-term retuning. The original holdout results remain preserved with amended independence status. The 1 Mar–31 Aug 2028 replacement period stays sealed. Demo results do not promote strategies or authorize live trading.
