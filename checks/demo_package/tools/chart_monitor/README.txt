MT5 read-only chart and order monitor

Account: 6533241 / Headway-Demo / contest / USC.
Symbols: EURUSD, GBPUSD, USDJPY, BTC, ETH and SOL.
Orders and connection: every 15 seconds. H1/M15/M5 summaries: every minute.

Start: run start.ps1 with Windows PowerShell.
Stop: run stop.ps1. This stops only the monitor, never MT5 or a trade.
Status: ../../logs/chart_monitor_6533241/status.html (refreshes every 15 seconds).
Raw status and history: latest.json, state.json, events-YYYY-MM.jsonl,
notification_delivery-YYYY-MM.jsonl and minute_samples-YYYY-MM.jsonl there.

The monitor uses an allowlist of MT5 read functions. It cannot submit, cancel,
close or modify trades, log into another account, switch charts or change EA
inputs. An account mismatch pauses collection and raises an alert. It connects
only when exactly one matching terminal process is already running. It does not
start/restart MT5, install software, create a service/scheduled task, change
Windows settings, or edit an EA, include, preset or profile.

Alerts: entry fills, broker TP/SL/other exits, expired/cancelled/rejected orders,
missing SL/TP on positions, connection changes, account changes, stale quotes
during estimated market hours, monitor sampling gaps, and a target price visited
before its pending order filled. The latter is NOT reported as a TP profit.
Reasons are taken from broker deal properties, not configured TP values or the
profit sign. Deal P/L includes that deal's commission/swap/fees; position net to
date is shown separately. Partial exits are explicitly labelled.

Windows notifications and sounds depend on Windows notification/focus/sound
settings. API delivery attempts and errors are logged; on-screen visibility
cannot be proved by the monitor. Notifications are local, not messages in the
Codex chat, email or phone alerts. No new SMC entries are selected automatically.

Runs while this PC is on, the user is logged in and the monitor process is
running. Sleep/power-off/network outages stop observation; gaps are reported on
return. No autostart is installed: run start.ps1 after a Windows reboot/logon.
State persists across monitor restarts to avoid replaying already-seen deals.

An exclusive file lock prevents duplicate monitor processes. A stop-request file
asks only this monitor to exit gracefully. Log files rotate
at 5 MiB with one backup per monthly file. State and latest-status writes are
atomic. Do not delete state.json if you want notification de-duplication.

Checks: python -m unittest discover -s this_directory -p test_monitor.py -v
Read-only one-shot: python monitor.py --once
Notification test: python monitor.py --notify-test
