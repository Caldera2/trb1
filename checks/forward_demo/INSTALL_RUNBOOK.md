# TRB1 Forward Demo — Installation and Runbook

**Current package:** compiled, exact-account-bound candidate with a hard-disabled execution path. It remains disarmed, uninstalled and unattached. The holdout amendment is approved; final activation is not. Local isolation is active and was verified after terminal restart. See the [final readiness report](FINAL_ENROLLMENT_READINESS_20261209.md).

## 1. Refresh preflight and isolation

The authorized preparation has already been completed on the existing Headway-Demo terminal. The current verified state is flat, connected, globally disarmed, using the EA-free maintenance startup profile; four scheduled tasks are disabled, four inventoried workers are suspended, and no chart EA is attached. Do not repeat the maintenance suspension. Before any later activation, recheck this state and refresh a private hashed backup and flatness snapshot. Never close or cancel an existing foreign order or position.

The operator confirmed that no VPS, second terminal, or external trading service uses this account. The local isolation checks independently confirmed the terminal, task, worker, and chart state. Keep the old automation isolated for the approved experiment and recheck it during each supervisor cycle. If any foreign exposure, new worker/task, chart change, account mismatch, or unexpected account actor appears, withdraw the lease and halt new entries. Restore the original bots only after the experiment has ended and every experiment position/order is reconciled.

Read-only preparation command:

```powershell
python tools/trb1_forward_control.py preflight --output 'C:\private\TRB1\preflight.json'
```

## 2. Pin exact run dates and account

The approved holdout amendment retires the affected original Dec 2026–May 2027 evidence and seals Mar–Aug 2028. The private candidate schedule is 10 Dec 2026–19 Apr 2027, with day-30/day-60 reviews on 22 Jan and 5 Mar. These 90 dates and UTC offsets remain provisional because Headway's exact 2026–27 symbol sessions and holidays need verification. Refresh the five symbols' open sessions and server UTC offsets. Count only dates when at least one supported symbol is open; early close dates count only if a strategy window remains. If the proposed start is missed, regenerate all 90 dates, offsets, start/end, run ID, approvals, and build hashes.

Complete a private copy of [APPROVAL_TEMPLATE.json](APPROVAL_TEMPLATE.json), binding exact Headway login and data path, run ID, inclusive start and exclusive end, 90 dates/offsets, risk limits, 5% drawdown, three-loss stop, per-symbol and portfolio caps, outcome access, and approval reference. This approval file requires a separate final authorization and must remain outside the repository.

## 3. Build and inspect without arming

The current exact-account-bound but non-authorizing candidate is in `.validation/forward-account-bound-disarmed-final-20261209/`. It embeds the existing demo identity and data path privately, but has `FD_EXECUTION_AUTHORIZED=false`, `InpForwardEnabled=false`, and `InpV3AllowDemo=false`. Its experimental copy has all 21 detector modes Active while execution remains hard-disabled. Do not install or attach this candidate. If isolation and calendar gates later pass, regenerate and review the final approved build and all hashes before any installation.

After the exact private plan and final activation decision are approved, create a fresh account-bound build:

```powershell
python tools/build_trb1_forward_demo.py `
  --output .validation/forward-<run-id> `
  --editor 'C:\Program Files\MetaTrader 5\MetaEditor64.exe' `
  --mql5 'C:\path\to\identified\terminal\MQL5' `
  --approved-plan 'C:\private\TRB1\plan.json'
```

Require MetaEditor `0 errors, 0 warnings`. Review `manifest.json` and all six binary/source and five preset hashes. Confirm all five presets use `InpMaxTrades=0`, `InpForwardActiveDetectors=true`, `InpV32ShadowMask=0`, `InpV32RestrictedMask=0`, exact account and magic, 0.10%/0.50%/1.00% risk, three-loss stop, three total positions/orders, and broker-side SL/TP. The run-bound supervisor and lease are required before any entry. Any settings or hash change requires a new exact review.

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
