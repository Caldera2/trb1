# Rolling Headway calendar policy

**Version:** `headway-rolling-calendar-v2`
**Scope:** forward-demo preparation only; this policy does not authorize orders.  
**Maximum duration:** 180 calendar days from the exact approved UTC start.  
**Objective:** 90 eligible broker trading dates; descriptive reviews after
counted dates 30 and 60.

## Current broker-calendar evidence

The exact Headway 2027 dated holiday/early-close calendar and account-specific
server DST schedule were not found in the public Headway materials reviewed on
9 December 2026. Public educational pages describe general market hours; they
are not the account's contract specification. The prior observed UTC+2 offset
is historical evidence only. It is not a future DST schedule or a verified
current account snapshot.

The official [Headway company-news index](https://hw.online/company-news/company/)
and dated [20–27 November 2026 hours notice](https://hw.online/company-news/trading-hours-revised-november-20-27/)
are publication channels for dated changes, not a complete future calendar.
The [Headway client agreement](https://hw.online/client-agreement/) identifies
broker-specific schedules and permits margin changes. Generic public
information cannot replace fresh MT5 symbol specifications or a dated
Headway notice.

## Daily verification and entry lease

Before each broker weekday, the calendar verifier must capture:

1. Windows time-service source and last successful synchronization time; a
   missing or stale synchronization fails closed.
2. Fresh server wall time and a fresh UTC broker quote timestamp, with a
   maximum 90-second discrepancy. A server-offset change requires explicit,
   dated Headway evidence; no historical DST pattern is inferred.
3. Quote and trade session tables from MT5 for all five configured symbols,
   with timestamps and SHA-256 fingerprints.
4. A fresh retrieval and hash of an official Headway company-news page, plus
   publication time and affected instruments for every relevant notice.
5. Per-symbol quote/trade-session availability at entry time. The EA also
   checks the live broker session API for its own instrument.

The supervisor polls the official Headway company-news index every five
minutes. Compare the versioned content fingerprint with the reviewed decision.
An unavailable response withdraws leases until a complete fresh check agrees.
Changed content latches a review requirement. Capture the index and articles
with python tools/trb1_forward_control.py calendar-notice. There is no
complete dated 2027 Headway holiday/early-close or account-specific DST
schedule in the official sources found on 9 December 2026, so no future offset
is inferred. The rolling gate verifies the current observed offset and blocks
on an unannounced change. The public Headway index and the 19 November 2026
dated metals notice are the latest official evidence reviewed; the notice
covers 20–27 November 2026 only.

The supervisor refreshes a short-lived calendar lease only while the daily
evidence matches the exact run, account, policy hash, broker date, offset and
symbol, and the live clock/terminal checks stay fresh. EA entry requires both
that lease and the existing 15-second run lease. Missing, stale, conflicting,
or untrusted evidence blocks new entries. Existing protected position
management remains available; experiment-owned pending orders follow the
existing safety cancellation behavior when operationally safe.

Calendar decisions are appended to a private JSONL journal with a SHA-256
hash chain, fsync, run/approval/policy binding, source URL and page hash,
publication/retrieval timestamps, all five symbol session fingerprints,
offset evidence, counted/excluded decision and reason codes. Broken journal
integrity fails closed for manual recovery.

## Deterministic day count

- The approved start and absolute deadline are pinned before activation.
- Monday through Friday broker dates are counted unless a dated official
  Headway source confirms all five instruments are closed and the evidence
  explicitly records that every registered strategy window is eliminated.
  Empty or unknown eligible-window evidence blocks entries and does not by
  itself remove a date from the objective.
- An early close counts if any eligible window remains.
- Unknown calendar facts block entries but do not remove a weekday from the
  objective. No setups, rejections, spread/margin limits, downtime, losses,
  safety limits or no-fill days can be excluded.
- An official full-closure exclusion is journaled with source URL, source
  hash, publication/retrieval time, exact broker date, all five affected
  symbols, and explicit proof that no registered eligible window remains.
  Without that evidence, the day remains counted.
- After 90 counted eligible dates, at day 90, at the fixed 180-calendar-day
  deadline, or after a persistent terminal safety stop, the run ends. An
  incomplete run is reported as incomplete; it is never restarted under a new
  ID to evade a stop.
- Day-30/day-60 reviews are descriptive only and cannot alter rules, risk,
  costs, dates or inclusion criteria.
- The window cannot overlap the replacement sealed holdout of
  1 March–31 August 2028.

## Fail-closed cases and recovery

Pause new entries when synchronized UTC is unavailable, broker timestamps are
stale, the offset differs without official support, the session API is
unavailable, a symbol is outside its live quote/trade session, official notice
retrieval is stale, account/server identity changes, or the journal/lease
cannot be reconciled. Do not clear persistent risk STOPs to accommodate a
calendar change. Resume only after evidence within this policy is recorded;
anything outside it requires a new reviewed approval.

## Pinning

The final approval must bind the calendar policy version, this file's SHA-256,
the calendar implementation SHA-256 and their combined binding hash. It must
also pin exact start/deadline, run ID, account, day-count rules, journal
location, replacement holdout bounds and daily authorization scope. The
deployment candidate currently has no order authorization and no live lease.

## Notice verification in v2

Review the complete current company index and every listed article using
`headway-company-content-v1` (Python 3.11 with beautifulsoup4). Keep the raw
index and article SHA-256 values for each review and independent recheck.
The comparison covers the parsed main index and each article including tables,
text, links, dates and titles. It excludes the outer page shell, script chunks
and resource preloads. An unexpected layout, incomplete response, redirection
or stale HTTP evidence withdraws permission. Content changes require a new
reviewed journal decision even if the old content returns. No article grants
a trading window automatically. The index is a current feed, not an archive.
