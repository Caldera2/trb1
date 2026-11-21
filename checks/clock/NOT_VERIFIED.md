# Not verified / limits

* Actual broker ticks and ORB ranges after the 2026-10-25 EU change and 2026-11-01 US change: those dates are in the future as of 2026-10-22 Africa/Lagos. Proposed first eligible forex check dates are 26 October and 2 November; no schedule or automatic test was created.
* A broker announcement changing its 2026 time policy, or a future departure from the observed EU rule. The current configured projection and observed 2025 policy/bar pattern agree; recheck after the actual changes.
* Independent exchange-by-exchange tick timestamp certification: historical UTC offset is inferred at minute resolution from AAPL CFD session edges, supported by company notices and a fresh live summer tick comparison. Broker-specific quote delay is kept separate from the hour offset.
* Manual crosshair measurement: numeric broker M1/M5 chart-series comparison was used. The eight March M1 windows were available in the historical tester, rather than the current live terminal's capped M1 series; the adapter executes the original diagnostic source. Eight autumn Navigator checks were retained from the unchanged build.
* Every possible ambiguous/nonexistent broker wall-clock time or custom overnight schedule. The default 08:00–17:00 schedule and the documented city alternatives were tested; they do not occupy the repeated transition hour.
* Real restart/recovery, live fills/time exits while offline, or forward trading. Prompt 3 has not been started, and Prompt 4 has not been prepared by this work.
* Profitability of a London/New York/UTC replacement anchor. No alternative trading backtest or parameter search was run, and no anchor was selected or changed.
