# Rolling calendar validation

## Verified offline behavior

- Fresh broker timestamps and synchronized Windows time are compared within
  a 90-second tolerance. A recent last-sync timestamp is insufficient if
  `w32tm` reports an unsynchronized leap indicator or invalid stratum.
- Unknown or stale clock, official-notice, or any of the five instrument
  session specifications blocks entry.
- Session evidence can come from either MT5's `SymbolInfoSessionQuote` /
  `SymbolInfoSessionTrade` calls or the read-only MT5 Market Watch
  Specification dialog. Both quote and trade session rows must be fingerprinted.
- An unexpected UTC-offset change blocks entry unless a dated official Headway
  notice supports it. A blocked offset observation never becomes the next
  trusted offset baseline.
- The active supervisor polls the actual Headway company-news response hash
  every five minutes; failed retrieval or changed content removes all entry
  leases pending operator review.
- A full-closure exclusion requires an exact broker date, official source,
  all five symbols, and explicit evidence that every registered strategy
  window is eliminated. Missing eligible-window evidence blocks entries.
- A weekday with unknown calendar data remains counted; it is not removed
  based on trades, rejections, downtime, spreads, margin or P/L.
- Only a verified Headway notice covering all five instruments and all
  registered strategy windows can mark a broker-wide full closure as excluded.
- Calendar decisions form an fsync'ed SHA-256 chain; damaged or conflicting
  journal state is rejected.
- Runtime leases bind run ID, demo login, server, approval digest, policy hash,
  broker date, offset, symbol and decision-record hash.
- A temporary isolated fixture verifies lease creation, renewal and expiry.
  It does not authorize an EA or account session.
- Weekend dates are not counted. The 90-day counter and absolute deadline
  remain independent; an incomplete run stays incomplete.

## Broker-calendar policy

The absence of a complete future Headway holiday calendar is not independently
an activation blocker under `headway-rolling-calendar-v1`. The policy instead
requires fresh current-day clock, five-symbol session, quote, official-notice,
journal and lease evidence. Unknown calendar facts block entries for the
affected day while a weekday remains counted. No future UTC offset or holiday
is inferred.

## Read-only operational preflight — 10 December 2026 (08:38 UTC)

The connected Headway-Demo account was confirmed as USD demo and flat in a
fresh 08:36 UTC read-only preflight: equity/free margin $1,108.11, zero
positions and zero pending orders. Local isolation remained in place: one
chart with no attached EA, zero detected worker processes, and all four
inventoried scheduled tasks disabled. MT5 terminal Algo Trading remained off;
the broker account trade permission was true. No bots, profiles, account
state, terminal files or network settings were changed.

The installed Python MT5 package does not expose the symbol-session methods,
so the five session tables were read from each instrument's MT5 Specification
dialog at 22:02 UTC on 9 December. Fresh live quotes for all five instruments
were available at the 08:36 UTC preflight and at 08:38 UTC when the rolling
calendar decision was made. The visible Quote and Trade rows were:

| Symbols | Monday–Thursday | Friday | Saturday/Sunday |
|---|---|---|---|
| EURUSD, GBPUSD | 00:00–24:00 | 00:00–23:59 | Closed |
| USDJPY | 01:00–24:00 | 01:00–23:59 | Closed |
| XAUUSD, XAGUSD | 01:05–23:58 | 01:05–23:58 | Closed |

At 08:38 UTC on 10 December the fresh Headway tick showed broker wall time
10:38 and UTC+2, agreeing with synchronized system UTC within the approved
90-second tolerance. This is current evidence, not a forecast of a future DST
transition. All five observed quote timestamps were fresh after applying the
UTC+2 offset.

Headway's official company-news index was retrieved successfully and hashed
at 2026-12-10 08:36 UTC. A separate local fetch briefly failed on 9 December;
the later successful retrieval supersedes that transient failure. Public news
index inspection showed a company post dated 7 December and the most recent
trading-hours notice dated 19 November, which covered only 20–27 November
2026. No future holiday schedule was represented as verified. Under the
approved rolling policy, this missing future schedule is not independently an
activation blocker; current-day official notices, clock, sessions and leases
remain required.

Windows Time initially reported `Leap Indicator: 3` / stratum 0 on 9 December,
so that day's decision correctly failed closed. At 08:36 UTC on 10 December it
reported `Leap Indicator: 0`, stratum 5, source `time.windows.com`, and a
successful sync at 09:30:27 Africa/Lagos, about six minutes earlier. A prior
NTP stripchart probe had returned one sample near +0.327 seconds and then
timed out; the later synchronized status supersedes that observation. At
08:38 UTC, a fresh rolling decision using the current broker tick, official
Headway notice and five symbol-session fingerprints was written to a private
SHA-256 chained journal and validated by reading it back. The calendar-only
decision had no blockers; the run is still `not_started` because its pinned
start is 11 December 00:00 UTC. No runtime calendar lease was issued. System
time settings were not changed.

The fresh calendar decision and journal-integrity evidence are retained in
private ignored `.validation/` storage; the latest record hash is
`34a730e27cf48779e4cf926f115b9e5deba204dde0118e2e3d1be91b27120f9d`. A lease
can be generated, renewed and expired in the non-authorizing isolated fixture;
no live supervisor lease or account-connected authorization was created.
Emergency STOP, supervisor recovery with protected run-owned exposure,
persistent safety-state handling and lease expiry are covered by offline
regression tests. Dashboard rendering was checked with synthetic data only.

## Limitations

Offline tests verify decision validation, journal integrity, lease renewal and
rejection behavior. They do not prove future Headway notice completeness,
future broker sessions, or a running account-connected supervisor recovery.
The fresh no-send preflight verified current account flatness, identity,
isolation, broker offset, sessions, current official notice and clock sync. No
order, account-connected supervisor, or profitability monitor was run. Actual
trading profitability remains unproven.
