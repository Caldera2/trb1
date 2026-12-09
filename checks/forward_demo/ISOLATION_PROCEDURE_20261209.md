# Existing Headway-Demo account isolation procedure

**Status:** Proposed procedure; no suspension or profile changes made. The experiment is currently a no-go on this shared account.

## Last recorded inventory

Read-only preflight at 9 December 2026 06:59:59 Africa/Lagos recorded a USD Headway-Demo hedging account, zero positions and pending orders, and three `ORB_EA` attachments: EURUSD, GBPUSD and USDJPY. It recorded four enabled/running scheduled tasks:

- `MT5 Autonomous Demo Forward Scanner (Research)`
- `MT5 Demo Execution Consumer (Shadow)`
- `MT5 Natural Outcome Test Waiter (Demo)`
- `MT5 Demo Bot`

That snapshot counted seven known external worker processes. A later read-only process-marker check recognized five: two Autonomous Demo Forward Scanner workers, two Demo Execution Consumer workers and one Demo Bot worker. The count difference is unresolved; the marker-based scanner does not prove that no unknown, remote, VPS, manual, or unrecognized automation can use the login. Do not use either count as a fresh activation check. No PID, command line, account login or password is published here.

## Why the bots cannot remain trading on this account

Magic numbers distinguish TRB1-owned requests, but they do not create separate account equity, margin, daily loss, currency exposure or broker position inventory. The experiment applies account-wide exposure checks and refuses to trade when unowned or unprotected exposure appears. Existing EAs could still open a competing position, change the balance/equity baseline, consume margin, or manage their own orders while the experiment is open. A same-account run therefore cannot be isolated by assigning a new magic number while existing bots continue trading.

**Safe choices:** defer the experiment, or obtain a separately isolated demo account. If using the existing account, all existing order-capable processes must stay suspended for the complete run, not only setup: the 90 trading days, market-data warm-up, any open-position reconciliation, and closeout. This needs a fresh, exact user approval for the maintenance plan. Do not suspend anything under the present approval.

## Required authorized maintenance sequence

1. **Inventory and backup:** in an attended window, identify every terminal process and account session; export the active profile, 54 chart definitions, EA inputs/settings, 3 attached chart EAs, 4 task definitions and enable states, and all 7 worker configurations/state. Record hashes and timestamps in a private backup. Enumerate VPS, remote desktop, scheduled, service, manual and secondary-terminal access with the operator. The known local process scanner alone is insufficient.
2. **Flatness:** verify exact demo login/server and account type. Read broker positions and pending orders. If any exist, stop before changing them; no close/cancel is authorized by this procedure. Wait for an operator-approved flat point.
3. **Suspend:** after explicit approval of the exact inventory and backup, disable the 4 tasks, stop the identified 7 external workers, remove the 3 chart EA attachments from the experiment terminal, and prevent scheduled/remote restarts. Do not delete binaries or modify original settings. Preserve the original profile and restore instructions.
4. **Exclusive profile:** create a separate five-chart M5 profile for the experiment with only its five run-specific EA attachments and unique magic numbers. Keep original profile/configuration backups outside the active chart set. Verify no other local terminal or known remote process can trade the account.
5. **Enrollment checks:** recheck account is demo, exact identity, flat positions/orders, equity/free margin, broker specs and current quotes. Compute the 0.10%/0.50%/1.00% limits; propose 5% maximum run drawdown for operator review. Apply broker SL/TP and minimum-volume restrictions. Run the continuous watcher for all four tasks, known workers, current terminal process, profile fingerprints and account inventory. Any unknown actor or mismatch means stop and no entry.
6. **Run-long exclusion:** keep all existing EAs/tasks/workers unable to submit for the entire approved experiment and warm-up/closeout period. Recheck the full process/task/profile/account inventory periodically and before every supervisor lease renewal. Any restart, new terminal, remote login, foreign position/order or unknown process withdraws the lease and blocks new entries. Existing positions remain protected at broker with their SL/TP; reconcile them before resuming.
7. **Close and restore:** latch STOP, wait for owned pending orders to cancel or expire, reconcile owned fills and exits, confirm zero experiment-owned exposure, then stop the experiment EAs and supervisor. Restore the saved original profile, chart attachments, tasks, workers and settings exactly. Confirm original bots resume correctly and compare their hashes/settings/state with the backup. Never restore a bot while experiment exposure remains open.

The current supervisor only recognizes the configured local task/process markers and attached profile. It cannot detect an unknown VPS, another computer, a manual terminal, or an unrecognized service. The operator must affirm exclusive account use throughout the run; otherwise use a different account or do not run the experiment.
