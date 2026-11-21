INVESTIGATE — interrupted session and incomplete coverage; no mechanics halt identified.

# Midday evidence — not the after-session review — 2026-10-26

Captured 14:55:55 Lagos. PRE_START; official counting starts 2 November. No strategy or PC setting was changed.

## Range comparison

EURUSD ORB_Range_Check: **high 1.12200 / low 1.12137**, SERVER 08:00–08:30, offset 120, EU DST. It agrees with the 30 M1 bars, six M5 bars (08:00–08:25), and EA range lines: **0 points difference**.
The first diagnostic ran its default 20 October date; one subsequent diagnostic input file was rejected. These are retained in raw evidence and excluded. The final native 26 October result is valid. Existing EA charts/inputs were preserved; one separate diagnostic chart was added.

GBPUSD logged/native range 1.33756 / 1.33677; USDJPY 157.137 / 156.986. Both M1/M5 comparisons also differ by zero points.

## Operational findings

- Logger gap: **25 Oct 19:22:58 UTC → 26 Oct 07:48:51 UTC (12:25:53)**, spanning today's opening range. Another gap **07:55:51 → 08:00:01 UTC (4:10)**.
- Windows records an Explorer power-off request at 20:23:54 Lagos on Sunday, an application-API sleep transition, morning resume, and an Explorer restart request at 08:56:42 Monday. The user confirmed both power actions were intentional. The session remains interrupted and does not count as Wednesday's planned reboot test.
- All four programs initialized at about 08:48 and again 09:00 Lagos. Current native chart inspection confirms the four expected programs, final magics and individual Algo Trading permission; properties were cancelled, not applied.
- Windows Time at first check: **leap 3, stratum 0, Local CMOS Clock**. No resync or source change was attempted under today's observation-only instruction.
- PC power was detected on mains at first check, battery 100% (not actively charging because full). Phone charging/auto-off settings are not observable from this PC.
- Logger sample age at review: 57.5 seconds; today disconnected samples: 4. Startup samples with a broker-column offset other than UTC+2: 1.

## Trade evidence

Review-time host state (2026-10-26T14:55:55.0501645+01:00): mains=True; Windows Time leap=3, source=time.windows.com,0x9 . No correction was attempted.

- EURUSD: position **1374381188**, magic **26021201**, **0.04 lots**; entry **1.12105**, original SL **1.12200**, TP **1.11900**.
  First SIZING: `SIZING budget=4.97020000 final_volume=0.04000000 native_SL_loss=4.00000000 entry=1.12100 SL=1.12200 currency=USD`.
  TP matches 2R from the pre-send quote. Native original-stop risk at the fill is $3.80; the 0.00005 favorable entry difference reduces the quote-based $4.00 risk by $0.20. This is execution reconciliation, not a profit assessment.
  BE lines: **1**. Native Ask first reached 1R at **12:22:45 broker**, with the successful SL-to-entry line at **12:22:49**. No loosening was observed.
  Exit status: **TP**. Entry/exit-linked commission total **0.00**, swap **0.00**, fee **0.00**. Round trip native costs available; separate account postings still checked in raw deals.
- GBPUSD: no native owned entry. Quiet-day PASS unavailable because coverage is incomplete. Logged skips: {}.
- USDJPY: no native owned entry. Quiet-day PASS unavailable because coverage is incomplete. Logged skips: {'closed higher-timeframe EMA': 2}.

## Sampled equity

First/last usable observed equity today: 994.04000000 / 1002.24000000; usable sampled high/low: 1002.24 / 992.88; phase sampled peak 1002.24000000; maximum usable sampled DD 0.1478639651520601047036726212%.
Excluded 4 disconnected/uninitialized or wrongly timestamped startup rows from equity calculations, retaining every raw row and its exclusion reason. The zero-equity startup row is not an observed account loss. True start-of-day equity is unobserved. These incomplete samples do not establish whole-day intraday drawdown across the missing period.

## Evidence and limits

[36 mechanics rows](2026-10-26/mechanics_rules.csv), [trade reconciliation](2026-10-26/trade_mechanics.json), [skip counts](2026-10-26/skip_reason_counts.json), [equity review](2026-10-26/equity_review.json), [native diagnostic lines](2026-10-26/range_diagnostic_lines.txt). Native Orders/Deals and account snapshots are under raw/.
Unknowns remain INVESTIGATE or NOT EXERCISED. No Algo Trading toggle, manual close, source/input edit or test trade occurred. No natural restart case is marked PASS. The read-only recorder does not execute protective or trading actions.

## Baseline and comparison decision

The six `Broker day 20261026 equity baseline` lines at 08:48 and 09:00 Lagos all show **994.04**, with no zero baseline. This checks the recorded baseline, not a forced daily-loss-guard test. No global variable was changed.

| Symbol | First positive 26 Oct baseline, Lagos | Post-restart baseline, Lagos | Value at both |
| --- | --- | --- | --- |
| EURUSD | 08:48:57.404 | 09:00:01.107 | 994.04 / 994.04 |
| GBPUSD | 08:48:58.478 | 09:00:01.107 | 994.04 / 994.04 |
| USDJPY | 08:48:57.400 | 09:00:01.182 | 994.04 / 994.04 |

[Exact baseline lines](2026-10-26/baseline_lines.txt). **26 October is an interrupted PRE_START session and is excluded from every later demo/tester comparison for all three pairs.** All native trade evidence remains retained; this operational classification is not a mechanics halt.
The earliest official count remains 2 November, conditional on the [27–30 October host qualification](../../HOST_QUALIFICATION.md). Wednesday 28 October's deliberate no-position reboot test remains pending, after 16:00 Lagos.


Power clarification: the user confirmed that this afternoon’s battery operation was caused by intentional unplugging. No charger fault is inferred. At 14:59 Lagos, Windows again detected mains power and charging. No setting was changed.
