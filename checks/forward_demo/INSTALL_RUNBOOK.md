# Forward Demo Installation and Operator Runbook

**The current package is for offline review only.** Do not attach the review EA or start the supervisor on the current shared account. The preflight found existing chart EAs and workers, and the holdout is still reserved.

## 1. Read-only preparation

Keep the private approval plan and all output outside the repository and terminal data directory. Identify the existing MetaEditor executable and MQL5 include folder without changing the active terminal. First run the read-only inventory:

```powershell
python tools/trb1_forward_control.py preflight --output 'C:\private\TRB1\preflight.json'
```

Recalculate equity-based cash caps, current symbol mode, minimum lot/step, tick value, stop/freeze levels, margin, spread and required margin immediately before a possible run. Stop here if any live order or position, existing chart EA, enabled/running task, worker, service, terminal or account cannot be isolated. The current Headway-Demo account is in this blocked state. Do not suspend, replace, or edit its bots as part of this runbook; obtain a separate fresh maintenance authorization if isolation would affect them.

## 2. Approve and compile the exact run

1. Keep the original Shadow build intact. Use a new unique run ID and complete a private copy of [the approval template](APPROVAL_TEMPLATE.json), including exactly 90 confirmed Headway broker trading dates and their per-date UTC offsets.
2. Record the exact server, login, terminal data path, 0.10% per-trade / 0.50% aggregate / 1.00% daily ceilings, five symbols, 21 independently Active demo detectors, empty Restricted allowlist, start/end, holdout disposition, approval reference, and separate affirmative order/outcome permissions.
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

The supervisor rechecks demo identity, terminal data path, connection, flat enrollment, profile charts, bots/tasks/workers and owned protected exposure every three seconds. It issues a short-lived lease only while every condition passes. A stale lease or `STOP` latch blocks entries. Do not schedule or background this supervisor.

## 4. Stop, reconcile and report

- To stop new entries, use Ctrl+C in the attended supervisor window or create the run's `STOP` latch with `tools/trb1_forward_control.py stop --common-data <exact-MT5-common-data-path> --run-id <run-id>`. The stop does not close positions. Broker-side SL/TP and existing position management remain responsible for any open experiment position.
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

The report script refuses to read actual outcomes before 1 June 2027 UTC and refuses a report without the exact plan binding. It keeps actual broker outcomes separate from Shadow/counterfactual data. Store the raw dataset, approval and manifests privately, and do not commit them to Git.

## 5. Observation schedule

Freeze the strategy source, signal definitions, exits, sizing, cost rules and 90 trading-date calendar at the run start. Review descriptive day-30 and day-60 screens; close the planned observation at day 90. Do not extend the dates in reaction to performance. Preserve a separate result for any early safety stop. A demo result is not promotion evidence or a live-trading authorization.
