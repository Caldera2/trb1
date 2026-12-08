# Research operations runbook

## Acquire and verify pre-holdout quotes

Run in one terminal instance at a time, with completed chunks stored outside the operating MT5 installation. Build the existing quote-only expert in MetaEditor. Set $quoteProbe to that EX5 path and use the dedicated portable Strategy Tester. The chunk runner captures at most the specified day count per launch, resumes by verifying the stored hashes and attempts missing chunks up to the configured limit. It records unavailable symbols and never treats missing quotes as a zero-trade result. [Quote-only expert](../../tests/ORB_V41_Quote_Probe.mq5) · [Headway acquisition](../../tools/trb1_research_headway.py)

~~~powershell
python tools/trb1_research_headway.py acquire --binary $quoteProbe --output .validation/readyquote --start 2026-07-06 --end 2026-07-11 --symbols EURUSD GBPUSD USDJPY XAUUSD XAGUSD --chunk-days 5
python tools/trb1_research_headway.py inventory --capture .validation/readyjul .validation/readyoct
~~~

Normalize a **verified case directory** separately. Supply documented UTC offset evidence for that chunk. Split broker-wall captures at clock changes. The five-minute gap report identifies interruptions including expected market closures. Match them against that provider's sessions before treating the surrounding interval as continuous. Store native terms and any account-specific fee change with the case. [Clock and data sources](DATA_SOURCES.md)

~~~powershell
python tools/trb1_research_headway.py normalize --capture .validation/readyjul --symbol EURUSD --offset-minutes 180 --clock-note "Frozen Headway EU summer clock" --output .validation/readyquotes/eurusd_july.q24
~~~

The alternate-provider example uses Exness Raw Spread. An intentional partial acquisition reports a paused state and exit code 3. Rerun with the same month, archive folder and chunk size. Valid cached ranges are reused, corrupted ranges are reacquired, and a changed provider revision requires its own archive. Enroll a full sample only after ZIP CRC, timestamps, prices and gaps are reconciled. Keep a separate cost-schedule record with the archive. [Resumable archive source](../../tools/trb1_research_archive.py) · [Provider boundaries](DATA_SOURCES.md)

~~~powershell
python tools/trb1_research_archive.py --root .validation/readyarchives --symbol XAGUSD --month 2026-02 --chunk-kib 128 --max-chunks 2
~~~

## Build, monitor and import

Compile into a fresh temporary directory. Use $editor for MetaEditor and $mql5 for its standard MQL5 include folder. The detached build checks the frozen monitor and stages the order-rejecting observer. The readiness smoke is an isolated tester run on an already scored date. [Build](../../tools/build_trb1_research_observer.py) · [Native smoke runner](../../tools/run_trb1_research_observer.py)

~~~powershell
python tools/build_trb1_research_observer.py --output $build --editor $editor --mql5 $mql5
python tools/run_trb1_research_observer.py --binary "$build/tests/ORB_Research_Observer.ex5" --output .validation/readyobserver
python tools/run_trb1_research_observer.py --binary "$build/tests/ORB_Research_Observer.ex5" --output .validation/readyquota --quota
~~~

For a future prospective run, use a separate Headway-Demo observer installation and the frozen instrument presets. Pin the build, symbol, arm and exact epoch bounds for each segment. Give every restart a fresh run identifier. A completed segment includes signals, scheduled exposure, native formation attempts, additional detector scan coverage, quote tape, health and a completion marker. A forced stop may leave an unclosed segment. Preserve its source files, record the affected interval as unavailable and begin a new segment. Only cleanly closed segments enter the journal. [Registered protocol](../orb_v42/PROSPECTIVE_PROTOCOL.md)

Monitor the documented free-space, segment and spool caps. The observer stops cleanly when its budget is reached and emits the reason. Poll the health command from the observer workspace and verify closed file hashes. Interpret stale warnings against the broker calendar and investigate interrupted sessions. Archive only completed files after their provenance is verified. Keep journal and source files in known locations so future hash checks can reconcile them. [Journal and health tool](../../tools/trb1_research_journal.py)

~~~powershell
python tools/trb1_research_journal.py ingest --db .validation/readydb/research.sqlite --segment $closedSegment --symbol EURUSD --arm independent --activity-class historical_smoke --manifest $smokeManifest
python tools/trb1_research_journal.py health --db .validation/readydb/research.sqlite --spool $isolatedFiles --verify-hashes
python tools/trb1_research_report.py --db .validation/readydb/research.sqlite --output .validation/readyreports
~~~

For prefixed files in the native spool, supply the exact prefix ending in the underscore before the artifact name. In prospective collection use the prospective activity class. The journal permits health review during collection and gates strategy results until the release of both registered blocks. Use separate databases by symbol, arm or period if needed for disk budget, and repeat the database argument in a report to merge stable event identities. After release, optional hypothetical follow-up must carry the frozen replay manifest and verified source hash. Coordinate native tape reconciliation before follow-up. [Fixed replay](../orb_v42/PROSPECTIVE_PROTOCOL.md) · [Strategy reporting](../../tools/trb1_research_report.py)

## Validate demo execution when isolation is established

Run the read-only preflight against the already running terminal to confirm its identity and current order counts. Allow actual submission, restart and connectivity tests only in an explicitly isolated Headway-Demo execution environment whose account, bots and positions can safely accommodate them. When isolation is established, use the existing minimum-lot protected execution fixture with its dedicated magic, record open/protection/recovery/close results and reconcile the exact test order or position. Resume after a clean handoff and confirm test state was removed. Keep execution evidence outside the strategy research journal. [Preflight source](../../tools/trb1_research_demo_preflight.py) · [Frozen recovery fixture](../../tests/ORB_V32_Demo_Recovery.mq5)

The prospective comparison can open only after its fixed date, data and coverage gates. The historical comparison also needs documented otherwise unscored native blocks. Keep all 21 models in Shadow, the Restricted allowlist empty and order submission disabled during research. [Historical enrollment rules](../orb_v41/ARCHITECTURE_PREREGISTRATION.md) · [Prospective protocol](../orb_v42/PROSPECTIVE_PROTOCOL.md)
