# Forward Demo Installation and Operator Runbook

**The current package is for offline review only.** Do not attach the review EA or start the supervisor on the current shared account. The preflight found existing chart EAs and workers. The immediate-start amendment is only a draft and all current date/outcome gates remain in force.

## 1. Read-only preparation

Keep the private approval plan and all output outside the repository and terminal data directory. Identify the existing MetaEditor executable and MQL5 include folder without changing the active terminal. First run the read-only inventory:

```powershell
python tools/trb1_forward_control.py preflight --output 'C:\private\TRB1\preflight.json'
```

Recalculate equity-based cash caps, current symbol mode, minimum lot/step, tick value, stop/freeze levels, margin, spread and required margin immediately before a possible run. Stop here if any live order or position, existing chart EA, enabled/running task, worker, service, terminal or account cannot be isolated. The current Headway-Demo account is in this blocked state. Do not suspend, replace, or edit its bots as part of this runbook; obtain a separate fresh maintenance authorization if isolation would affect them.

## 2. Approve and compile the exact run

1. Keep the original Shadow build intact. First obtain explicit approval of the dated [immediate-start holdout amendment](IMMEDIATE_START_AMENDMENT_DRAFT_20261209.md). Until then, do not alter date gates, read broker history/outcomes, or generate an enabled immediate-start build.
2. Following amendment approval, use a new unique run ID and complete a private copy of [the approval template](APPROVAL_TEMPLATE.json), including exactly 90 confirmed Headway broker trading dates and their per-date UTC offsets. Keep start/end, server, exact login, terminal data path, amendment reference, artifact hashes, outcome scope and separate order/outcome permissions bound to the approval.
3. Obtain separate explicit authorization for the [run-long account isolation procedure](ISOLATION_PROCEDURE_20261209.md). It suspends existing order-capable bots for the whole run; it is not performed under the current instruction.
3. After the run-specific configuration is explicitly approved, compile to a fresh `.validation/forward-<run-id>` directory. Compilation does not start the supervisor or place an order:

```powershell
python tools/build_trb1_forward_demo.py `
  --output .validation/forward-<run-id> `
  --editor 'C:\path\to\metaeditor64.exe' `
  --mql5 'C:\path\to\terminal\MQL5' `
  --approved-plan 'C:\private\TRB1\plan.json'
```

4. Require `0 errors, 0 warnings`. Read the output `manifest.json`, verify every frozen source pin, and record the adapter, builder, compiled EA and five preset SHA-256 values in the final activation review. Confirm its `detector_mode=independent_demo_active` and `armed=false`. Present that exact manifest and build to the operator. Obtain explicit activation approval after this review; if any hash or setting differs, do not deploy it.

## 3. Attach only after isolation is independently proven

1. Use a five-chart experiment profile on the authorized existing MT5 installation only after the user has authorized any necessary maintenance and the original bots have been backed up and safely isolated. Do not alter their saved profile or settings.
2. Copy the run's `ORB_TRB1_Forward_Demo.ex5` into that terminal's `MQL5/Experts` folder. Do not copy the review-only presets from `forward_demo/presets/`.
3. Open exactly one M5 chart for each of EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD. Attach the matching run-generated preset, check its unique magic number and account login, and verify that only the experiment EA is attached to those charts. No other account chart may have an EA attached.
4. Keep the terminal's broker connection and trading API available, but note that setting the forward input alone cannot trade. With no supervisor lease, the EA blocks new submissions.
5. From an attended PowerShell window, start the supervisor using the exact private plan:

```powershell
python tools/trb1_forward_control.py supervise --approved-plan 'C:\private\TRB1\plan.json'
```

The supervisor rechecks demo identity, terminal data path, connection, flat enrollment, profile charts, bots/tasks/workers and protected exposure every three seconds. It issues a short-lived lease only while every condition passes. A stale lease or `STOP` latch blocks entries. A same-run restart may continue only when the durable `run_state.json` exactly matches the approved plan and all remaining positions/orders are protected and owned by that run. Fresh enrollment with no run state requires a flat account. A corrupt/missing/changed run state or foreign exposure blocks restart. An operating system lock is released when the supervisor process exits; the lock file itself is retained and is not evidence of a running supervisor. A transient crash clears/expires the lease without latching STOP, so protected positions remain under broker SL/TP while the supervisor is reviewed. Do not schedule or background this supervisor.

## 4. Stop, reconcile and report

- To temporarily withdraw new entries, use Ctrl+C or let the lease expire; a reviewed same-run restart is possible under the durable ownership checks above. For an emergency stop, create the run's persistent `STOP` latch with `tools/trb1_forward_control.py stop --common-data <exact-MT5-common-data-path> --run-id <run-id>`. Emergency STOP does not close positions and is not removed automatically. Broker-side SL/TP and existing position management remain responsible for any open experiment position.
- Confirm fixture/run-owned pending orders are canceled or expired and reconcile every open position, fill and exit before starting another run. Any unresolved or unprotected exposure is a no-go.
- After holdout release and the approved run start, generate the private dataset and dashboard in one read-only invocation:

```powershell
powershell -NoProfile -File tools/trb1_forward_daily.ps1 `
  -Python 'C:\path\to\python.exe' `
  -ApprovedPlan 'C:\private\TRB1\plan.json' `
  -TerminalExe 'C:\Program Files\MetaTrader 5\terminal64.exe' `
  -TerminalData 'C:\private\identified-terminal-data' `
  -OutputDirectory 'C:\private\TRB1\reports'
```

The report script currently refuses to read actual outcomes before 1 June 2027 UTC and refuses a report without the exact plan binding. These protections remain unchanged pending amendment approval. If the amendment is approved and a revised exact plan is implemented, keep actual broker outcomes separate from Shadow/counterfactual data. Store the raw dataset, approval and manifests privately, and do not commit them to Git.

## 5. Observation schedule

Freeze the strategy source, signal definitions, exits, sizing, cost rules and 90 trading-date calendar at the run start. Review descriptive day-30 and day-60 screens; close the planned observation at day 90. Do not extend the dates in reaction to performance. Preserve a separate result for any early safety stop. A demo result is not promotion evidence or a live-trading authorization.
