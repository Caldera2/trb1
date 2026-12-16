# Operational correction review, 16 December 2026

**GO for separate artifact review. Demo execution remains off.** No new activation record exists.
The corrected binary has never been installed, attached or run. The operating terminal
finished on a separate blank five-chart M5 profile with global Algo Trading off.

[Sanitized observed evidence](OPERATIONAL_EVIDENCE_20261216.json) ·
[Exact replacement checksums](REPLACEMENT_HASHES_20261216.md) ·
[Calendar v2](CALENDAR_POLICY.md) · [Runbook](INSTALL_RUNBOOK.md)

## Scope and provenance

Branched from forward-demo efee1b6bf434763e5910927e9228034aae8ad4a1.
The archived attended planner SHA-256 was
ef2b47ac5566ea299ad4848f310c52c5c890788aff06c14a1cc82f740df99e66.
Its only difference from the tracked planner was the 04:00 UTC one-run
exception in validate_calendar_plan. This branch generalizes the exact
minute-bound ID and UTC deadline checks. It refuses the failed ID entirely.
The partial first broker weekday counts from the precise start. The deadline
is exclusive and the count stops at 90. Previously published schedules are historical.

The private failed-run archive retains the account snapshot, logs, native
journals, profile, package, approvals and controls. All 142 file hashes
matched again after rehearsal. The original STOP is still latched. The
original installed binary retained its reviewed hash. No prior approval,
lease, STOP reset, old worker, scheduled startup, or production trade was
used. The ten native pins match 5852791 and 036fc6c. No changes to the
frozen EA, Shadow engine, 21 predicates, settings, capital limits, routing,
holdout or historical research. Architecture PR #2 remains separate.

## Before and after

1. The native margin row carried the generation hash. The former supervisor
   compared the final approval instead, refusing the original isolated 1.07
   sample and accepting the wrong identity. The final record now rechecks
   the generation approval text, manifest, executable, runtime files and five
   presets. The immutable final digest binds the journal and run/risk state.
   Only its validated generation digest identifies the compiled EA, both
   leases and the native reservation. Internal fields cannot be injected by
   approval JSON. The builder refuses recompilation from final approval.
   Both readers use the same capital snapshot. A temporary file and no-replace
   rename prevent clobbering an outstanding request. A SHA-256 checksum detects
   corruption, not malicious local access. Symbol, setup, magic, amount,
   timestamp and identity must agree. Exact broker visibility removes the
   duplicate charge without deleting the native record. Native intent recovery
   or definitive rejection owns release. Ambiguous records require review.
   The native sample survived supervisor interruption. The collector and risk
   record both saw 1.07, then 0 after native release. Pending orders expose
   price_open too, so their volume now comes from volume_current.
2. The two original HTML responses differed in script rendering and a logo
   preload. Parsed company-news main content matched. Three subsequent full
   captures each included all 13 linked articles. The two distinct raw index
   hashes produced one content digest. Independent supervisor polls also
   agreed while returning different raw hashes. The v2 policy binds the
   content reader and keeps the raw response hashes. Titles, dates, links,
   text, tables, instrument names and trading times remain in scope. A changed
   digest latches a review requirement. Missing evidence withdraws leases.
   The reader covers the current company feed, not an unbounded archive or
   unpublished schedules. The November metals notice is historical only.
3. The collector referenced an unbound terminal, lacked orders_get and
   refused unflushed journals. The reporter compared observed dates with
   an empty static plan list. The bridge now pins process, executable, data
   and common paths and hedging demo identity around reads. It exposes no
   send, login, modification or cancellation APIs. No-send mode omits history
   access. The native journal flushes its header. Missing, stale and unmapped
   evidence is flagged. The collector validates the authorization head. The
   reporter checks the embedded chain against the private journal, binding,
   offset evidence, closure exclusions, count, deadline and review flags.
   Independent invocations of the daily wrapper produced a real flat-account
   dataset, CSV exports and a local dashboard showing STOP. Missing trade
   metrics are unmeasured. The reservation test value is synthetic.

## Evidence and reproduction

Run python -m unittest discover -s tests and python -m pytest tests -q.
Both ran the same 121 cases, including all 107 prior cases, updated identity
fixtures and 14 additional tests. Python compilation and diff whitespace checks passed.
The new fixtures exercise distinct proofs, corruption and foreign identity,
locking and over-capacity, pending and recovered exposure, exact deal pairs
and duplicate rejection, HTML and schedule changes, removal, stale HTTP,
redirects, outage, lease withdrawal, journal and broker date changes, daily
reporting, review milestones, missed deadline and intraday binding.

The diagnostics namespace is permanently excluded from approval. For a
repeat, use a private prepared_not_approved plan, a new nosend- prefix plus
12 lowercase hexadecimal characters, false order, outcome and isolation
flags and current policy hashes. Use --disarmed-plan with the builder.
Verify the detached manifest and no_send_diagnostics. In the dedicated
portable tester only, use tools/run_trb1_forward_capital_fixture.py with
--binary pointing at the disarmed ORB_Forward_Capital_Margin.ex5 and a
fresh --output inside .validation. The initial 120-second historical
download timed out. The retry completed. The final matching tester run
passed 7/7 checks on 881,591 real ticks and 1,986 bars from 20 November
through the exclusive 1 December boundary. There were zero orders, deals
or simulated trades. MetaEditor reported zero errors and warnings for the
disarmed EA and fixture, and again for the separate replacement compilation.

For connected monitoring, pre-create Common/Files/TRB1Rehearsal/<diagnostic-id>
before opening the temporary profile. Use an isolated copy of the five blank
M5 charts with the verified diagnostic binary under Experts/<diagnostic-id>,
per-chart trading permission off and both execution inputs false. The
diagnostic entry points call FDInit, the native exact settings guard,
warm-up, timer, journal and reservation transport. The trading, history and
management handlers are inert. No Strategy Tester fixture runs on the
operating terminal. An earlier attempt caught CRLF byte-count mismatch.
A later simultaneous startup lacked an XAGUSD session file and failed closed.
The final run used a pre-created directory, as the normal calendar setup
also does. Check all five session and clock files before proceeding.

Use calendar-notice and manual content review, then calendar-record with
the diagnostic plan, fresh five-symbol session hashes and broker clocks.
Use tools/trb1_forward_control.py rehearse --plan <diagnostic-plan>. The
non-authorizing receipt is domain-separated from the disarmed build hash.
Run tools/trb1_forward_daily.ps1 with that plan and the exact existing
terminal paths. Interrupt only the diagnostic supervisor, observe expiry,
then restart it. The isolated release_sample marker releases only the
EURUSD diagnostic setup 314159. Stop using the runbook STOP command with
the diagnostic ID, verify no leases, rerun the daily wrapper and verify
restart refusal. Never write any marker into an active or failed run.

On the final run, five charts each passed 152 effective input checks.
The verified calendar reported UTC+2, one diagnostic weekday, zero blockers
and no future dates. Run heartbeats at 12:47:48 and 12:47:57 UTC preceded
interruption. All charts rejected the expired pair by 12:48:14. Restart
issued a fresh pair at 12:48:40. All five reported STOP at 12:48:50.
High-water equity persisted. The final dataset contained seven observed
account snapshots and no trading outcomes. The daily wrapper was invoked
directly. No scheduled task was created. Live retrieval occasionally failed
or timed out and was retried with fresh evidence. A future failure must
still block entries. A failed or delayed poll can leave a lease gap.

## Handover

The fresh 12:51 UTC preflight verified the existing hedging demo, flatness,
synchronized time, four disabled tasks, zero conflicting workers, fresh
quotes and DAY support. Ten minimum-geometry OrderCheck calls returned
success without submission. This is a lower-bound test. A real structural
stop, spread, reserves, aggregate margin or portfolio risk can still make
any instrument ineligible. No broker execution, open-position outage,
profitability or first trade is claimed for this correction.

The replacement run is trb1fd-20261216T1500. Its exact private bytes are
bound by the linked receipt. At startup recheck identity, isolation, clock,
current official evidence, native session availability, chart settings,
all hashes and STOP before allowing any entries. A missed start or missing
approval means no enrollment. Preserve the 90-day objective and 180-day
deadline and do not count diagnostic days. The 2028 replacement holdout
remains sealed. No live trading is authorized.
