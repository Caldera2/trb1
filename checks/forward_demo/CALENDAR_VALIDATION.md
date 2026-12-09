# Rolling calendar validation

## Verified offline behavior

- Fresh broker UTC timestamps and synchronized system time are compared within
  a 90-second tolerance.
- Unknown or stale clock, official-notice, or any of the five instrument
  session specifications blocks entry.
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
- Weekend dates are not counted. The 90-day counter and absolute deadline
  remain independent; an incomplete run stays incomplete.

## Broker-specific status

Public research did not establish Headway's complete dated 2027 holiday/early
close calendar, exact account/server DST policy, or current MT5 sessions for
all five instruments. The known previous UTC+2 observation is not carried
forward as a verified assumption. The live daily verifier and entry lease
therefore remain required before activation.

## Limitations

The test suite uses synthetic evidence. It verifies validation and rejection
logic, not the availability, completeness or correctness of future Headway
notices, Windows time synchronization, broker sessions, actual lease refresh,
or account-connected supervisor recovery. Those capabilities remain
conditional until a no-send terminal fixture or approved operational test
provides evidence. No order or account-connected monitor was run for this
validation.
