# Shadow journal and operational health

The journal stores closed monitor observations and their provenance in a local SQLite database. Each segment imports in a single transaction. A retry of the same segment makes no new observations. When different segments overlap, identical strategy events merge once and conflicting versions roll back the incoming segment. The geometry and formation timing are part of the event identity so distinct patterns that share the native setup ID remain available.

Source files stay in their original spool or retained run directory. SQLite keeps their lengths and SHA-256 hashes, plus quote endpoints, quote count and observed gaps over five minutes. Signal Bid/Ask must match an observation in the same tape. The importer accepts the frozen V4.2 signal, exposure, packed quote and completion files and the readiness formation, scan-coverage and health files when present. An unreadable or incomplete segment remains outside the database. Previously imported segments are independent of the next import's success. [Journal code](../../tools/trb1_research_journal.py)

## Import and verify

Use a new database for each activity class. A tester report uses the historical smoke class and its zero-order manifest. Keep prospective observation captures in their own database. The strategy report remains sealed until the two prospective blocks close, while the health command stays available during collection.

~~~powershell
$case = ".validation/readyobserver/readyobserver_EURUSD_readiness_io_monitor"
$db = ".validation/readiness_journal/research.sqlite"
python tools/trb1_research_journal.py ingest --db $db --segment $case --symbol EURUSD --arm independent --activity-class historical_smoke --manifest ".validation/readyobserver/manifest.json"
python tools/trb1_research_journal.py health --db $db --verify-hashes
python tools/trb1_research_report.py --db $db --output ".validation/readiness_report"
~~~

Raw monitor files in an MT5 file sandbox include the run and symbol prefix. Supply the complete prefix ending in an underscore with the ingest prefix option. Preserve an interrupted segment for review and account for the corresponding time interval as missing evidence. Resume with a new segment and a fresh run prefix.

## Health and disk limits

The observer enforces its own segment and spool ceilings. Journal ingestion separately checks the configured SQLite budget and disk reserve before importing. SQLite uses full synchronization and rollback journaling, with part of the database allowance reserved for transient rollback pages. A quota rejection leaves previously imported data intact. The health command checks database structure, raw file lengths, optional hashes and open-segment activity. Its spool option points to the dedicated observer's raw file directory. Its stale timeout distinguishes an old quote tape with a recent heartbeat from an unclosed segment where both quote and heartbeat writes stopped. When a stale open segment, low free space, or quota stop produces a warning, inspect or stop the dedicated observer. Raw inputs remain in the spool until the operator archives them. Existing bots and their terminal are outside these steps.

~~~powershell
python -m unittest discover -s tests -p test_trb1_research_journal.py
python tools/trb1_research_journal.py health --db $db --spool $observerFiles --verify-hashes
~~~

The native full smoke loaded 120,199 quote records and 4,897 journal events. Reimport added zero events. Its overlapping quota-stop smoke suppressed 1,116 identical events and retained 1,234 new heartbeat records. Health exposed the quota stop, and the report loaded both segments without counting the overlapping strategy events twice. Synthetic tests also cover a crash without a completion marker, duplicate identifiers with different geometry, rollback on conflicting rows, the holdout boundary, disk limits and modified raw archives.
