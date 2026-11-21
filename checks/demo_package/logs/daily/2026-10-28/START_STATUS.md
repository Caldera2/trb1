INVESTIGATE — 28 October live-demo mechanics observation is active; the host day is NOT CLEAN.

The user requested today's demo test at about 07:02 Lagos. MT5 was already running as PID 14572, connected to the expected Headway demo account with Algo Trading enabled. There were no open positions or pending orders. The PC was on mains power at 99%, not discharging. No terminal, EA, input, preset, global, PC setting or trading control was changed.

All three broker-day equity baseline lines show **1002.24**, with correct final magics. All eight installed frozen file hashes match. EURUSD, GBPUSD and USDJPY permit new entries; BTCUSD, ETHUSD and SOLUSD remain CLOSEONLY. The existing forex instances continue with natural entries only; no crypto instance was added and no order was forced.

The logger gap **06:00:47–07:01:29 Lagos (60:42)** overlaps the session boundary. The 07:01:29 row is disconnected, and the native journal records reauthorization at **07:01:49.349**. This prevents a clean-day PASS. The original 27–30 October qualification gate already failed on 27 October; no replacement official start date is selected.

The read-only recorder (PID 12992) is active through **16:05 Lagos**, if the PC remains running. It will preserve minute account/deal/position snapshots, compare native M1/M5 range data after 07:30, and write the final mechanics review after the session. It performs no protective or trading action. No scheduled task, startup entry, restart or reboot was created.

Expected Lagos schedule: range **07:00–07:30**; first possible closed-M5 entries **07:35**; cutoff **11:00**; hard exit **16:00**. The separately planned Wednesday reboot/login test remains NOT EXERCISED, after the daily review and only when flat with no pending orders. No automatic reboot is scheduled.

Today's time.is check did not produce a verified offset because navigation timed out. Windows Time reported leap 3; no resync threshold was established and no time/source/service change was made. At 07:42 Lagos the user confirmed that the phone is charging with hotspot auto-off disabled and that the PC will stay plugged in with lid open until after 16:00. This confirms the plan; future uninterrupted coverage still requires observation. [Confirmation](power_phone_confirmation.json).

[Current daily report](../2026-10-28.md), [native account and six-symbol check](live_basket_recheck.json), [exact day baseline lines](baseline_lines.txt), [recorder state](observer_state.json), [clock attempt](../../clock_checks/2026-10-28_time_is_attempt.json).
