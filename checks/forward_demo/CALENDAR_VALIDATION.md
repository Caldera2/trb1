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

## Read-only operational preflight — 9 December 2026

The connected Headway-Demo account was confirmed as USD demo and flat, with
equity/free margin of $1,108.11 and no positions or pending orders. Local
isolation remained in place: no attached chart EA, zero detected worker
processes, and all four inventoried scheduled tasks disabled. Global Algo
Trading remained off. No bots, profiles, account state, terminal files or
network settings were changed.

Fresh terminal ticks were available earlier in the inspection. A read-only
MT5 API query showed that the installed Python package does not expose the
symbol-session methods, so the five session tables were read from each
instrument's MT5 Specification dialog. The visible Quote and Trade rows were:

| Symbols | Monday–Thursday | Friday | Saturday/Sunday |
|---|---|---|---|
| EURUSD, GBPUSD | 00:00–24:00 | 00:00–23:59 | Closed |
| USDJPY | 01:00–24:00 | 01:00–23:59 | Closed |
| XAUUSD, XAGUSD | 01:05–23:58 | 01:05–23:58 | Closed |

The broker wall clock was UTC+2 at observation time; fresh quote timestamps
were used to confirm the currently observed offset. This is current evidence,
not a forecast of a future DST transition.

Headway's official company-news index was retrieved successfully and hashed
at 2026-12-09 21:27 UTC. A separate local fetch briefly failed at 20:54 UTC;
the later successful retrieval supersedes that transient failure. Public news
index inspection showed the latest company notice dated 7 December and the
most recent trading-hours notice dated 19 November, which covered only
20–27 November 2026. No future holiday schedule was represented as verified.

Windows Time service was running and configured Automatic, but `w32tm`
reported `Leap Indicator: 3 (not synchronized)` and `Stratum: 0 (unspecified)`.
Its last successful sync timestamp was recent; the NTP probe returned one
sample near +0.327 seconds and then timed out. The hardened parser correctly
rejects this state despite the recent timestamp. Consequently, the actual
calendar decision is fail-closed and no account-bound calendar lease was
issued. This operational clock failure is the current activation blocker.
System time settings were not changed.

The fresh calendar decision and journal-integrity evidence are retained in
private ignored `.validation/` storage. A lease can be generated, renewed and
expired in the non-authorizing isolated fixture; no live supervisor lease or
account-connected authorization was created. Emergency STOP, supervisor
recovery, persistent safety-state handling and lease expiry are covered by
offline regression tests. Dashboard rendering was checked with synthetic
data only.

## Limitations

Offline tests verify decision validation, journal integrity, lease renewal and
rejection behavior. They do not prove future Headway notice completeness,
Windows time synchronization availability, future broker sessions, or a
running account-connected supervisor recovery. No order or account-authorized
monitor was run for this validation. Actual trading profitability remains
unproven.
