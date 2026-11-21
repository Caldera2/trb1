INVESTIGATE — logger gap >120 seconds in session; session disconnect or unavailable terminal; mechanics evidence needs review

2026-10-28, INTERIM, PRE_START. Captured 15:09:42 Lagos.

Host clean-day result: **NOT CLEAN**. Window 07:00–16:00 Lagos / 08:00–17:00 server (UTC+2). A future or incomplete session cannot PASS.

The 26 October baseline question is closed: the six 08:48/09:00 lines all show **994.04**, none zero. User confirmed the Sunday shutdown and Monday morning restart were intentional. See [exact lines](2026-10-27/yesterday_baseline_lines.txt).

Morning clock: time.is NOT MEASURED for this date. Windows Time service status is retained separately in system_preflight.json/system_final.json. Phone charging/auto-off settings require user confirmation.

Logger latest sample age: 18.9 s. Session gaps >120 s: 2; disconnected samples: 54; native journal connection-loss lines: 7.
Overnight since yesterday 16:00 Lagos: gaps >120 s=2; disconnected samples=296. Exact intervals are retained in equity_review.json, separately from the later qualification window.

Native open positions: 0; pending orders: 0. No position was opened, closed or modified by this recorder.

- EURUSD: range [1.11204, 1.11162]; matches=True; skip counts {'L2:own_magic_position': 4}.
  Position 1386152028: magic 26021201, 0.09 lots; sizing {'budget': 5.0139, 'volume': 0.09, 'native_loss': 4.86, 'quote': 1.1115, 'SL': 1.11204}; exit SL; native commission 0.0, swap 0.0, fee 0.0.
- GBPUSD: range [1.3292, 1.32887]; matches=True; skip counts {'L2:own_magic_position': 5}.
  Position 1386131429: magic 26021202, 0.06 lots; sizing {'budget': 5.0112, 'volume': 0.06, 'native_loss': 4.5, 'quote': 1.32845, 'SL': 1.3292}; exit SL; native commission 0.0, swap 0.0, fee 0.0.
- USDJPY: range [157.93, 157.825]; matches=True; skip counts {}.

Valid day samples=310; sampled high/low=1008.21/992.28; phase peak=1008.21000000; maximum sampled phase DD=1.580027970363317166066593269%. Disconnected/uninitialized rows excluded from equity metrics and retained raw.

[Evidence and all mechanics rows](2026-10-28/review_latest.json). Unknown/unexercised cases are retained. Minute samples cannot exclude brief excursions between samples.

Wednesday 28 October's deliberate reboot test remains NOT EXERCISED: after 16:00 Lagos, with no position or pending order, verify the four frozen programs and final magics after login. No reboot has been scheduled or performed here.

The earliest official count is 2 November, conditional on all four 27–30 October days meeting the recorded clean-host gate. No source, binary, preset, input, global variable or Algo Trading change was made.
