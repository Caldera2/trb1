# TRB1 Forward Demo — Installation and Runbook

**Current package:** dynamic-capital and rolling-calendar candidate, hard-disabled, uninstalled and unattached. The holdout amendment is approved; final activation is not. The last verified local isolation report is historical evidence; preparation did not suspend bots, restart MT5, query the account, install files, attach the EA, or submit orders. See [current activation readiness](FINAL_ACTIVATION_READINESS_20261209.md).

## 1. Refresh preflight and isolation

The previously authorized preparation reported the existing Headway-Demo terminal flat, connected, globally disarmed, using the EA-free maintenance startup profile; four scheduled tasks were disabled, four inventoried workers suspended, and no chart EA attached. These are prior snapshots, not a fresh check from this preparation turn. Do not repeat the maintenance suspension. Before any later activation, recheck the preserved state and refresh a private hashed backup and flatness snapshot. Never close or cancel an existing foreign order or position.

The operator confirmed that no VPS, second terminal, or external trading service uses this account. The local isolation checks independently confirmed the terminal, task, worker, and chart state. Keep the old automation isolated for the approved experiment and recheck it during each supervisor cycle. If any foreign exposure, new worker/task, chart change, account mismatch, or unexpected account actor appears, withdraw the lease and halt new entries. Restore the original bots only after the experiment has ended and every experiment position/order is reconciled.

Read-only preparation command:

```powershell
python tools/trb1_forward_control.py preflight --output 'C:\private\TRB1\preflight.json'
```

## 2. Pin exact run dates and account

The approved holdout amendment retires affected original Dec 2026–May 2027 evidence and seals 1 Mar–31 Aug 2028. No complete Headway 2027 dated holiday/early-close calendar or account-specific DST schedule was found in official sources reviewed 9 Dec 2026. The current candidate window (10 Dec 2026 00:00 UTC to 8 Jun 2027 00:00 UTC) is a disarmed planning example only. It targets 90 weekdays and ends after 180 calendar days; it is not a verified start, approval, or live schedule. Before final approval, confirm the exact run start and absolute deadline, the current server offset against synchronized UTC and broker timestamps, all five quote/trade sessions, eligible strategy-window symbols, and the live Headway notice index. Start at 00:00 UTC. Count weekdays deterministically, excluding only a dated official all-symbol closure that eliminates every registered strategy window. If approval moves beyond the proposed start, regenerate and rehash a fresh non-authorizing candidate with a new run ID.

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
