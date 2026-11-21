# Prompt 2: clock and DST findings — 22 October 2026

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
