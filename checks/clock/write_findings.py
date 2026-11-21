"""Write Prompt 2 findings from verified native evidence. No terminal mutations."""
from pathlib import Path
from datetime import datetime,timezone
import csv,json,hashlib,re
ROOT=Path(__file__).resolve().parent
def rows(name):return list(csv.DictReader((ROOT/name).open(encoding='utf-8-sig')))
def table(headers,items):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join('---' for _ in headers)+' |']+['| '+' | '.join(map(str,item))+' |' for item in items])+'\n'
def write(name,content):(ROOT/name).write_text(content,encoding='utf-8')

def main():
    transitions=rows('transition_checks.csv');events=json.loads((ROOT/'server_offset_events.json').read_text(encoding='utf-8'))
    assert len(transitions)==16 and all(r['status']=='MATCH' for r in transitions)
    event_table=table(['Date','09:30 NY in UTC','First AAPL M1, server','Last M1 ends, server','16:00 NY in UTC','Inferred offset'],[[r['date'],r['exchange_open_UTC'][11:16],r['first_server_bar'][11:],r['last_M1_bar_end_server'][11:],r['exchange_regular_close_UTC'][11:16],f"UTC+{int(r['UTC_offset_from_session_close_minutes'])//60}"] for r in events])
    write('SERVER_OFFSET.md','''# Headway-Demo server offset from real bars

**The sampled server follows EU DST: UTC+2 in winter and UTC+3 in summer.** This agrees with InpBrokerUTCMinutes=120 and InpBrokerDST=ORB_DST_EU (1).

The independent event is the regular US equity session: [Nasdaq's rulebook](https://listingcenter.nasdaq.com/assets/RuleBook/Nasdaq/rules/Nasdaq%20Equity%201.html) defines 09:30–16:00 Eastern. Actual AAPL CFD M1 bars from this same Headway-Demo server begin one minute after that open and end with the minute preceding the exchange close. UTC event times use Python IANA America/New_York, independently of ORB_Common.mqh. The offset is inferred from **last M1 bar end − exchange close UTC**, so the broker's one-minute opening delay is not mistaken for an extra minute of UTC offset.

'''+event_table+'''
Examples:

* **Summer, 22 July 2025:** last M1 is 22:59 server, ending 23:00. US equity close is 20:00 UTC. Offset **+180 minutes**. First bar is 16:31 server versus 13:30 UTC exchange open, reflecting the broker's one-minute delay.
* **Winter, 3 December 2025:** last M1 ends 23:00 server; equity close is 21:00 UTC. Offset **+120 minutes**. First bar is 16:31 server versus 14:30 UTC open.
* **Spring rule discrimination:** offset stays +120 on 10/28 March after the US change, then becomes +180 on 31 March after the EU change.
* **Autumn rule discrimination:** offset drops to +120 on 27 October while the US is still on DST, and stays +120 after 2 November. Thus this is the EU rule, not the US rule.

[Headway's March 2025 company notice](https://hw.online/company-news/trading-hours-change-from-march-9/) says the server changes to GMT+3 after 30 March, while US-linked instrument hours move earlier during the intervening weeks. [Its October 2025 company notice](https://hw.online/company-news/metatrader-server-time-changes-due-to-the-wintertime-shift/) says the server changes GMT+3 → GMT+2 on 26 October and lists US-stock hours 15:31–22:00, then 16:31–23:00 after the US change. Those notices corroborate the observed bars.

[Raw daily AAPL M1 exports](broker_event_bars/), [event calculations](server_offset_events.json), and [current live tick/UTC probe](current_time_probe.json) are retained. The live FX/metals probe also shows server labels approximately three hours ahead of actual UTC, allowing for a few seconds of tick age. All numeric broker labels are kept as wall-clock labels; a timezone suffix used by Python to hold those numbers is not treated as proof that a server label is UTC.

This is a minute-resolution inference from a broker CFD's exchange-linked session edges, supported by the published policy and live summer probe. It is not an independent exchange-by-exchange tick-feed audit or observation of future 2026 clock changes.
''')
    transition_table=table(['Symbol','2025 date','Server window','UTC start','M1/M5 bars','High','Low','Window mismatch, min'],[[r['symbol'],r['date'],r['server_start']+'–'+r['server_end'],r['UTC_start'],'30/6',r['printed_high'],r['printed_low'],'0'] for r in transitions])
    write('TRANSITIONS.md','''# Historical transition checks

**16/16 range comparisons pass.** For EURUSD and USDJPY, all eight requested dates have the correct server [08:00,08:30) window, 30 contiguous M1 bars, six M5 bars, and exactly matching high/low. Both start and end mismatch are **0 minutes**. The 2025 dates bracket US 9 March / 2 November and EU 30 March / 26 October changes.

'''+transition_table+'''
## Execution and history-limit handling

The terminal's existing **500,000-bar** chart limit excludes the March 2025 M1 windows: the initial Python request returned a clipped older-available boundary bar from June, outside the requested interval. That bar was not used as a March observation. [CopyRates documents the maximum-bar restriction](https://www.mql5.com/en/docs/series/copyrates). No production code, chart-limit preference or terminal restart was used to bypass it.

For the eight spring cases, [ORB_Clock_Range_Check.mq5](ORB_Clock_Range_Check.mq5) includes the **unchanged ORB_Range_Check.mq5 source**, renaming only its OnStart handler for invocation by a tester-only adapter. At 09:00 on each historical date it executes the actual diagnostic function and exports the underlying M1/M5 bars. Native tester maxbars is 10,000,000, and those windows are available at their historical date. The adapter uses **1-minute OHLC solely to load real historical bars**; it contains no trade calls and does not initialize ORB_EA. Each run retained the $993 deposit unchanged, all eight inputs and full native journals. [Spring diagnostic output](spring_diagnostic_experts.log), `tester_spring/` per-case logs and presets, and the adapter's 0-error/0-warning compiler log are retained.

The spring exported M1 extrema and timestamps were additionally compared with independently fetched M5 **chart-series** bars from the terminal. Both have the exact expected timestamps. For the eight autumn cases, the prior actual Navigator script executions, their M1/M5 chart exports and printed values were reused, after confirming the installed script and common-include hashes are unchanged. [Autumn actual output](autumn_diagnostic_experts.log). This distinguishes reused checks from freshly executed spring cases; none is claimed to be a manual crosshair measurement.

[Detailed CSV](transition_checks.csv), [JSON](transition_checks.json). Each symbol's `ranges/` directory holds the comparison bars.

## Future dates

As of **22 October 2026, Africa/Lagos**, dates after 25 October and 1 November have not occurred. Actual EURUSD/USDJPY range checks for **26 October** and **2 November** are **NOT YET AVAILABLE**, not passes or missing-history failures. [Future-case status](future_checks_not_available.csv). The shared-function projections for those dates were calculated separately; they are not future market observations.
''')
    write('CODE_TRACE.md','''# Code trace — exact unchanged production files

References below refer to the current [EA](../../ORB_EA.mq5) and [shared clock include](../../ORB_Common.mqh). The matching installed hashes are in [before.json](before.json) and [after.json](after.json).

| Location | Behavior |
| --- | --- |
| ORB_Common.mqh:6–7 | ORB_SERVER=0, ORB_UTC=1, ORB_LONDON=2, ORB_NEW_YORK=3; ORB_DST_EU=1, US=2. |
| ORB_EA.mq5:28–36 | Broker standard offset 120 minutes, EU DST; Session A zone SERVER and 08:00 start / 17:00 end / 12:00 cutoff. |
| ORB_Common.mqh:34–46 | EU daylight interval starts/ends on the last Sundays in March/October at 01:00 UTC; US uses second Sunday March 07:00 UTC / first Sunday November 06:00 UTC. |
| ORB_Common.mqh:49–58 | Effective broker offset = standard + 60 if its rule is active. Server = UTC + effective offset; FromServer iterates UTC = server − effective offset. Thus configured summer is +180, winter +120. |
| ORB_Common.mqh:62–74 | London uses EU DST (+60/0); New York uses US DST (−240/−300). SERVER returns the server wall time directly. |
| ORB_Common.mqh:77–95 | LocalToServer returns SERVER labels unchanged. For city zones it first finds UTC and then applies the broker offset. Nonexistent/repeated city wall times are rejected; the direct SERVER branch has no city conversion. |
| ORB_EA.mq5:190, 1001–1003 | Exit sentinel initially −1. Nonempty exit parses HH:MM; empty input retains −1. Start/end/cutoff strings parse into minutes. |
| ORB_EA.mq5:327–343 | UpdateSessions obtains date in each session zone and calls ORB_MakeWindow with that zone, parsed schedule, range length and exit sentinel. It also retains the previous session date for overnight handling. |
| ORB_Common.mqh:112–130 | Builds local start/end/cutoff/exit, translates each to server time, rejects a window crossing a clock discontinuity, and sets range_end = start + range minutes. At line 121, empty exit (−1) uses the session end. |
| ORB_EA.mq5:303–304, 644–651, 705 | EntryDeadline is the earlier of cutoff and hard exit when enabled; new entries are gated against it. |
| ORB_EA.mq5:349–360 | After range end, builds the closed M1 range from the scheduled interval. |
| ORB_EA.mq5:798–817, 903–905 | Saves/recovers the position's scheduled exit and attempts its hard close on the first available managed tick at/after that time. |
| ORB_EA.mq5:466–486 | Applies the session-local weekday filter; default Saturday/Sunday are off. |

The default SERVER anchor stays 08:00 even if the UTC/DST inputs are changed; those inputs are not a way to move an ORB_SERVER session to London. They supply UTC/city conversion and discontinuity checks. That is why matching a SERVER range with a SERVER chart alone cannot establish the absolute UTC offset: the independent exchange-linked bar check is required.

The default completed range is [08:00,08:30), entry cutoff 12:00, exit 17:00 **server**. The interval excludes the M1 candle starting at 08:30. Empty InpExitTime correctly falls back to 17:00. As usual, an EA time exit requires a tick and an operational terminal/connection; it is not an offline broker timer.

[ORB_Clock_Probe.mq5](ORB_Clock_Probe.mq5) runs the actual ORB_MakeWindow and conversion functions without loading the EA. It produced 39 windows (SERVER/London/New York across 13 dates), all independently matched against IANA Europe/Helsinki, Europe/London and America/New_York with **zero-minute** conversion differences. Helsinki is used only as an independent +2/EU timezone reference, not an assumption about the broker's physical location. [Native rows](clock_windows_native.csv), [verified rows](clock_windows_verified.csv). The probe and tester adapter compiled 0 errors / 0 warnings. Production source was not recompiled or changed because no miscalculation was proven.
''')
    write('CHANGELOG.md','''# Prompt 2 changelog

**No production source, include, binary, strategy rule or default-input change. No clock bug was proven.** The sizing-validated installed EA remains the same build. The conditional EURUSD strategy backtest in Step 5 was not required and was not rerun.

Added analysis-only artifacts under checks/clock/: exchange-linked historical bar exports, eight spring executions of the unchanged diagnostic through a tester-only adapter, retained autumn comparisons, a shared-clock schedule probe, independent timezone verification, written findings and future/unverified-case status. The two verification harnesses compiled with zero errors and warnings; neither trades. The production tester configuration was restored to EURUSD/M5/real ticks, $993, frozen percentage-risk preset, without starting a new run.

The live terminal's 500,000 chart-history limit was inspected and preserved. It was not restarted. No live-chart EA was activated, no forward test was started, and the actual demo account remains unchanged.
''')
    write('NOT_VERIFIED.md','''# Not verified / limits

* Actual broker ticks and ORB ranges after the 2026-10-25 EU change and 2026-11-01 US change: those dates are in the future as of 2026-10-22 Africa/Lagos. Proposed first eligible forex check dates are 26 October and 2 November; no schedule or automatic test was created.
* A broker announcement changing its 2026 time policy, or a future departure from the observed EU rule. The current configured projection and observed 2025 policy/bar pattern agree; recheck after the actual changes.
* Independent exchange-by-exchange tick timestamp certification: historical UTC offset is inferred at minute resolution from AAPL CFD session edges, supported by company notices and a fresh live summer tick comparison. Broker-specific quote delay is kept separate from the hour offset.
* Manual crosshair measurement: numeric broker M1/M5 chart-series comparison was used. The eight March M1 windows were available in the historical tester, rather than the current live terminal's capped M1 series; the adapter executes the original diagnostic source. Eight autumn Navigator checks were retained from the unchanged build.
* Every possible ambiguous/nonexistent broker wall-clock time or custom overnight schedule. The default 08:00–17:00 schedule and the documented city alternatives were tested; they do not occupy the repeated transition hour.
* Real restart/recovery, live fills/time exits while offline, or forward trading. Prompt 3 has not been started, and Prompt 4 has not been prepared by this work.
* Profitability of a London/New York/UTC replacement anchor. No alternative trading backtest or parameter search was run, and no anchor was selected or changed.
''')
    write('README.md','''# Prompt 2: clock and DST findings — 22 October 2026

**No clock miscalculation was found. The default is an early server-time anchor, not an 08:00 London anchor.** All 16 historical range comparisons match (0-minute start/end mismatch), 39 shared-clock schedules match independent timezone rules, and exchange-linked Headway bars confirm **EU DST, UTC+3 summer / UTC+2 winter**. All production files/defaults and the installed EA remain unchanged.

## What the current setup means

InpZoneA=0 is **ORB_SERVER**. The default range is **08:00–08:30 server**, cutoff **12:00**, exit **17:00**. Empty InpExitTime correctly uses the session end. InpBrokerUTCMinutes=120 is the standard offset, and InpBrokerDST=1 adds the summer hour using the **EU** rule. [Code trace and exact line references](CODE_TRACE.md).

| Period under the observed/configured EU rule | Server offset | Default range, UTC | Default range, London local | Cutoff / exit, UTC |
| --- | --- | --- | --- | --- |
| Summer / before 25 October | +03:00 | 05:00–05:30 | 06:00–06:30 BST | 09:00 / 14:00 |
| Winter / from 25 October | +02:00 | 06:00–06:30 | 06:00–06:30 GMT | 10:00 / 15:00 |

The anchor shifts **one hour later against UTC** when Europe changes clocks. It remains **06:00 London local time** in both seasons because the broker and London change on the same EU dates. In Africa/Lagos that is 06:00 in summer and 07:00 in winter. [Real-bar offset evidence](SERVER_OFFSET.md).

## The upcoming changes

* **25 October 2026:** EU standard time starts. SERVER08 changes from 05 UTC to **06 UTC**. Default broker range/cutoff/exit labels remain 08:00/12:00/17:00. That Sunday is excluded by the default weekday filter; 26 October is the first ordinary forex trading day after it.
* **1 November 2026:** the US changes clocks. SERVER08 stays **06 UTC**, with no further default Session A anchor shift. New York conversions change: 09:30 NY maps 15:30 server during 25–31 October and 16:30 from 1 November. Session B remains disabled.
* **No manual offset edit is needed** while Headway retains this policy: keep standard offset **120** and **EU DST (1)**. The broker changes its own clock; the rule handles city conversions automatically. A SERVER session follows the reported server labels directly. Changing the standard input to 180 for summer while also enabling EU DST would double-count the summer hour for conversions.

The dates are supported by [GOV.UK](https://www.gov.uk/when-do-the-clocks-change) and [NIST](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst); Headway's [March](https://hw.online/company-news/trading-hours-change-from-march-9/) and [October 2025 notices](https://hw.online/company-news/metatrader-server-time-changes-due-to-the-wintertime-shift/) agree with the historical bar pattern. The 2026 post-change bars are **not yet available** at this client date. Their shared-code projections are not claimed as observations.

## Checks and evidence

* [Transition table](TRANSITIONS.md), [all 16 results CSV](transition_checks.csv): EURUSD/USDJPY, 7/10/28/31 March and 24/27/31 October / 3 November 2025, complete M1/M5 windows and matching extrema. Eight new spring tester-adapter executions plus eight retained actual autumn Navigator runs of the unchanged diagnostic.
* [Server clock from actual AAPL bars](SERVER_OFFSET.md): both ordinary summer/winter and EU/US mismatch weeks; confirms the EU rule independently of SERVER range arithmetic.
* [39 actual shared-function schedules](clock_windows_verified.csv), all matched independently at zero-minute tolerance.
* [Code trace](CODE_TRACE.md), [changelog](CHANGELOG.md), [unverified items](NOT_VERIFIED.md), [before](before.json) / [after](after.json) build and account identity.

## Decision before Prompt 3

1. **Keep the validated SERVER 08:00 setup.** This preserves the existing trade lists and frozen strategy. Treat it explicitly as a 06:00 London-local anchor.
2. **Use an 08:00 London-local setup.** This is a strategy-input decision requiring revalidation. Changing Session A's zone to ORB_LONDON with the same HH:MM strings moves its range to **10:00–10:30 server**, cutoff to **14:00**, and exit to **19:00**, in both seasons. The zone applies to the whole schedule, not only the opening range; confirm the intended cutoff/exit as part of that choice.
3. **Choose a fixed UTC or New York schedule.** Specify the complete zone/start/cutoff/exit and revalidate it separately. Nothing was enabled or substituted here.

The user's sequence explicitly requires bringing an unexpected early-morning anchor back before Prompt 3. This delivery stops for that strategy choice. It does not select an alternative from profits, alter the validated inputs or start a forward test. The production tester has been restored; the actual demo remains **$994.04**, with no positions or pending orders.
''')
    print('Wrote Prompt 2 findings, code trace, transitions, offset evidence, changelog and unverified list',flush=True)

if __name__=='__main__':main()
