# Installation, configuration and validation

Engineering evidence is pinned to `036fc6c` and strategy source to `5852791`. Use a disposable checkout and a separate MT5 research installation for future builds, tests and observation. Keep the active Headway terminal, its profiles and its file spool outside the build and test workspace. This handover preserves the procedure and the completed evidence. The conditions for a future run are the registered study gates or a reproducible defect. [Research runbook](../RUNBOOK.md) · [Final demo evidence](../FINAL_DEMO_VALIDATION_20261208.md)

## Environment and build

Use Windows x64, Git with the named commits available, MetaTrader 5 and its matching `MetaEditor64.exe`. Use a Python 3 environment with `numpy` for quote, replay and journal tools and `psutil` for the native tester runner. The Headway demo controller, read-only broker preflight and metals eligibility probe additionally use the Windows `MetaTrader5` Python package. Python provides SQLite, `unittest` and the standard archive libraries. The handover workstation reports Python `3.11.4` and the package versions below. Record the versions actually used alongside the build and case hashes. [Tester runner](../../../tools/run_trb1_v3.py) · [Journal implementation](../../../tools/trb1_research_journal.py) · [Demo controller](../../../tools/trb1_demo_maintenance.py)

```powershell
python -m venv .validation/handover-venv
$researchPython = Join-Path $PWD '.validation\handover-venv\Scripts\python.exe'
& $researchPython -m pip install numpy==1.26.4 psutil==7.2.2
# Include the broker integration only for the read-only account tools or a separately authorized fixture.
& $researchPython -m pip install MetaTrader5==5.0.6090
```

Run the remaining Python examples from that environment, or invoke them with `& $researchPython` in place of `python`.

Set `$editor` to the isolated installation's actual MetaEditor executable and `$mql5` to its **data** `MQL5` directory. The builder expects `Include/Trade/Trade.mqh`, `Include/Object.mqh` and `Include/StdLibErr.mqh` beneath that directory. It creates a fresh staging tree and copies the standard headers and the project's `ORB_Common.mqh` and `ORB_Sizing.mqh` into the stage. Local project headers stay beside the staged EA. Use the Git history because the builders extract frozen files with `git show`. [Observer build](../../../tools/build_trb1_research_observer.py) · [V4.2 build](../../../tools/build_trb1_v42.py)

```powershell
$editor = 'C:\Path\To\Isolated\MetaEditor64.exe'
$mql5 = 'C:\Path\To\Isolated\Data\MQL5'
$observerBuild = Join-Path $PWD '.validation\handover-observer-build'
$fixtureBuild = Join-Path $PWD '.validation\handover-v42-build'
python tools/build_trb1_research_observer.py --output $observerBuild --editor $editor --mql5 $mql5
python tools/build_trb1_v42.py --output $fixtureBuild --editor $editor --mql5 $mql5
Get-FileHash -Algorithm SHA256 (Join-Path $observerBuild 'tests\ORB_Research_Observer.ex5')
```

Both output directories must be new. The observer build retains `compile.log` and `tests/ORB_Research_Observer.ex5`. The stock V4.2 build places the monitor and fixture binaries in each target's `tests/` directory. Successful builds require zero errors and warnings. The builder checks frozen inputs and writes the order-rejecting `V3Submit` stub to the staged research execution module. The monitor has its own event handlers. Its build does not install or attach an EA. [Staging and broker send guard](../../../tools/build_trb1_v42.py) · [Monitor event handlers](../../../tests/ORB_V42_Shadow_Monitor.mq5)

For a future source-level defect in the execution engine, use a detached checkout of `036fc6c` and the isolated MQL5 library. Make `ORB_Common.mqh` and `ORB_Sizing.mqh` available in that library's `Include/` directory. Keep the `ORB_V3*` headers alongside `ORB_EA.mq5` in the checkout. Run `./compile.ps1 -MetaEditor $editor -MQL5Root $mql5` there for the EA, range script and listed regression programs. The maintenance recovery script is a separate MetaEditor target at `tests/ORB_Demo_Maintenance_Recovery.mq5`. Compile it with the same isolated include root and retain its compile log and EX5 hash. Keep trading-capable build artifacts separate from the order-rejecting observer. [Compile script](../../../compile.ps1) · [Maintenance fixture](../../../tests/ORB_Demo_Maintenance_Recovery.mq5)

## Prepare a future observer segment

The prospective protocol reserves 1 December 2026 through 31 May 2027. Its observer blocks are 1 September through 30 November 2027 and 1 December 2027 through 29 February 2028, with exclusive ends at 1 December 2027 and 1 March 2028. Their timestamps are Headway broker wall time. The 1 June through 31 August 2027 closed bars serve only as rolling context. Attach the staged EX5 in a dedicated Headway-Demo observer installation when a future approved manifest fixes the exact bounds, clock mapping, terminal and broker identifiers, chart roles, build and configuration hashes, and dated symbol contracts and fees. Keep the sealed holdout and operating bots separate from this installation. [Prospective protocol](../../orb_v42/PROSPECTIVE_PROTOCOL.md)

Place the guarded `ORB_Research_Observer.ex5` in the dedicated observer's `MQL5/Experts/` and use one M5 chart for each arm and symbol on EURUSD, GBPUSD, USDJPY, XAUUSD and XAGUSD. Compose the per-instrument settings through the existing `instrument_input(symbol)` resolver so the V3 base preset and V3.2 symbol overlay both apply. Save and hash each final `.set`, including arm, run identifier and broker-wall epoch bounds. The canonical observer accepts the exact five names without broker suffixes. `InpV42IndependentRouting=false` is the original arm and `true` is the independent-routing arm. [Preset resolver](../../../tools/run_trb1_v32.py) · [V3.2 overlays](../../orb_v32/presets) · [Runtime parameter guard](../../../tests/ORB_V42_Shadow_Monitor.mq5)

| Observer input | Required setting |
|---|---|
| `InpEntryModel` | `4` (`ENTRY_V3`) |
| `InpV3AllowDemo` | `false` |
| `InpV32ShadowMask` | `2097151` for all 21 detectors |
| `InpV32RestrictedMask`, `InpV32ValidatedCells` | `0`, empty string |
| `InpV31Fault`, `InpV31ResearchCase`, `InpV32ResearchCase`, `InpV33ExitCase` | `0` for each |
| `InpV32ATRPeriod`, `InpRiskPercent` | `14`, `0.5` for the frozen observer geometry |
| `InpV42TesterSmoke` | `false` for prospective observation |
| `InpV42From`, `InpV42Until` | Manifested inclusive start and exclusive end as broker-wall epoch seconds |
| `InpV3JournalRun` | Fresh 1–48 character identifier. Use letters, digits, underscore or hyphen. |

The observer's 0.5% input belongs to the frozen research geometry. The separate broker execution fixture has its own unchanged 0.10% cap. The same read-only ingress, risk controls and frozen settings apply after an observer restart. Assign a new run identifier and record the interruption. [Observer validation](../../orb_v42/VALIDATION.md) · [Fixture risk evidence](../FINAL_DEMO_VALIDATION_20261208.md)

## Quote acquisition and journal custody

Use the repo-managed portable Strategy Tester at `.validation/trb1_v3_terminal` for native capture or smoke. The runners address `terminal64.exe` in that directory and refuse an already running instance at the targeted executable. Provision a separately owned portable Headway-Demo research terminal and verified history before invoking the runner. Keep the resulting archive in a named `.validation/` folder. `tools/trb1_research_headway.py acquire` accepts the EX5 of `tests/ORB_V41_Quote_Probe.mq5`, an inclusive `--start`, exclusive `--end`, explicit `--symbols` and bounded `--chunk-days`. It verifies completed quotes with 100% real-tick no-order manifests and resumes only the same acquisition plan. For `normalize`, supply the verified case folder, symbol, a documented constant `--offset-minutes`, a `--clock-note`, and a fresh output. Split the archive at clock changes. Use the verified calendar to distinguish provider session breaks from missing observations. [Headway acquisition source](../../../tools/trb1_research_headway.py) · [Native data and clock evidence](../DATA_SOURCES.md)

Retain each provider's quote archive and normalized tape with SHA-256, source timestamps, exact request window, coverage, gaps and applicable contract and fee schedule. Exness range resume uses the same provider revision, archive root, symbol, month and chunk length. HistData's July EURUSD archive remains quarantined with its original hash and timestamp sequence. The final custody manifest is the inventory of verified alternate tapes. Provider-specific quotes are kept separate from native Headway execution evidence. [Final custody manifest](../cross_broker_final_20261208.json) · [Archive closeout](../CROSS_BROKER_FINAL_20261208.md) · [Resume instructions](../RUNBOOK.md)

Keep completed native observation files in the retained source directory and import into a local SQLite journal. Require the completion marker, intact signal, exposure and Bid/Ask files, matching signals and tape, and consistent hashes. The readiness overlay also retains formation, detector-coverage and health sidecars. Record unclosed or interrupted intervals and preserve their raw files. Resume in a separate segment. Reconcile live observer quotes against bounded broker exports because tick delivery can coalesce. The manifest and journal retain matching data and arm identities, while the raw files remain the source of record. [Journal contract](../JOURNAL.md) · [Prospective tape integrity requirements](../../orb_v42/PROSPECTIVE_PROTOCOL.md)

```powershell
$db = '.validation\handover-journal\research.sqlite'
$closedSegment = 'C:\Path\To\Retained\HistoricalSmoke\Case'
$smokeManifest = 'C:\Path\To\Retained\HistoricalSmoke\manifest.json'
python tools/trb1_research_journal.py ingest --db $db --segment $closedSegment --symbol EURUSD --arm independent --activity-class historical_smoke --manifest $smokeManifest
python tools/trb1_research_journal.py health --db $db --verify-hashes
python tools/trb1_research_report.py --db $db --output .validation/handover-historical-report
```

The example uses a cleanly closed historical smoke and its no-order manifest. For prefixed MT5 spool files, supply the full run and symbol prefix, including the final underscore, as `--prefix`. Use `--activity-class prospective` and a separate database for the registered live observation. Use health and artifact verification during collection. The paired and follow-up readers enforce the fixed release date and registered inputs. [Import and health CLI](../../../tools/trb1_research_journal.py) · [Paired eligibility CLI](../../../tools/trb1_v42_pair.py) · [Hypothetical follow-up CLI](../../../tools/trb1_v42_followup.py)

After the registered release and coverage checks, supply the validated future manifest as `--approved-plan` to `trb1_v42_pair.py`, both arms' exposure and signal files through `--original-exposure`, `--original-signals`, `--independent-exposure` and `--independent-signals`, and a fresh `--output` directory. The hypothetical follow-up takes the matching segment's `--signals`, `--quotes` and `--complete` files and a fresh `--output` file. The frozen replay policy and original journal provenance remain part of any released result. [Registered release rules](../../orb_v42/PROSPECTIVE_PROTOCOL.md) · [Frozen replay policy](../../orb_v4/protocol.json)

## Reproduce a defect or verify recorded evidence

For a newly identified implementation defect, limit the replay to relevant tests. The offline suite uses `python -m unittest discover -s tests -p 'test*.py'`. The approved software smoke is `python tools/run_trb1_research_observer.py --binary "$observerBuild/tests/ORB_Research_Observer.ex5" --output .validation/ready-handover-smoke`. It requires the dedicated portable tester, a fresh `ready`-prefixed output directory, and real ticks for 24 November 2026 EURUSD. It validates I/O and zero execution on a previously scored date. The quota variant adds `--quota` and uses a different new output path. The native reliability and routing fixtures use isolated builds with the same frozen broker bounds. [Frozen fixture commands and evidence](../../orb_v42/README.md) · [Published observer verification](../monitor_validation.json)

Use the completed operational artifacts to check the tagged Forex fixtures, broker attribution and protection, restart and same-process reconnect, durable recovery, duplicate prevention, and environment restoration. Read `final_demo_validation_20261208.json` for the pending activation, network-only retry, original EA and worker fingerprints, exact filter removal count and flat postflight. The committed evidence contains aliased broker identifiers. The maintenance probe's originals, backups and settings stay in the private run directory. [Final maintenance report](../FINAL_DEMO_VALIDATION_20261208.md) · [Machine-readable validation](../final_demo_validation_20261208.json)

Should a new defect require another live demo fixture run, obtain fresh authorization before touching the existing Headway-Demo bots or terminal. The controller requires a flat demo, verified backup and exclusive isolated profile before any fixture submission. The actual scoped outage additionally uses approved UAC, a watchdog and positive filter removal attestation. The published procedure distinguishes `--pending-only` and `--network-only` from `--mode restore`, which reconciles a named private run, removes only its owned fixture exposure and restores the prior process state. Completed maintenance remains represented by the archived evidence at this milestone. [Maintenance controller](../../../tools/trb1_demo_maintenance.py) · [Backup and restoration reference](../DEMO_MAINTENANCE.md) · [Scoped firewall helper](../../../tools/trb1_mt5_network_fault.ps1)
