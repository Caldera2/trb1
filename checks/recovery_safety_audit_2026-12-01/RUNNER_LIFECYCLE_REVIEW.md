# Atomic test runner and client restoration review

Date: 2026-12-01. Read-only review of `run_atomic_validation.py`, SHA-256 `c25ffbe4cee53c52887085eccc1608f9c87f27e16666d0ab24d83ff8a62b2e0e`, and `resume_clients_watchdog.py`. No runner, process, terminal or account action was performed by this reviewer.

## Controls present

The runner requires an explicit authorization flag, refuses existing result/alias files, checks free space and existing tester processes, targets four exact Python script paths, records process creation times, checks the original demo is flat, launches a separate portable test terminal, and resumes its recorded suspended clients in `finally`. The user subsequently authorized pausing all four clients; the peer owns their actual operation.

## Lifecycle findings sent to the peer

1. Flatness is checked before sequential client suspension. The execution consumer can submit between that snapshot and suspension. A post-suspension original-account check and known idle/no-in-flight consumer state are needed before the native batch.
2. Watchdog startup has no readiness handshake. Successful `Popen` does not prove the child loaded its identities and is ready before suspension. It watches only the runner PID, without its creation time, and resumes all initial client identities rather than a durable record of suspension ownership.
3. The raw summary can retain `status=passed` after terminal-identity mismatch, restoration exceptions or unsuccessful resumption. Returning from `resume()` is not a verification that each client's task and connection recovered. Overall success must include cleanup verification; strategy/harness status must remain distinct from restoration.
4. If the runner dies abruptly, the watchdog resumes clients without first reconciling its own test-terminal/worker identities or the original connection. It also cannot distinguish the original runner from a reused PID. Cleanup must target exact child identities, never all terminals by path or name. A subsequently externally spawned terminal is not owned by the runner merely because it uses the test folder.
5. The original-terminal existence check and `initialize` call are separate operations. A terminal can disappear between them, and the Python API may launch a terminal when needed. Check exact PID/creation identity again and refuse an unexpected account/server. An explicit connection in the runner is not proof that independently reconnecting clients will select that terminal afterward.

These findings arrived at the peer after its approved two-case batch had completed normally. No abrupt interruption was requested or performed.

## Actual saved test evidence

`atomic_results/snapshot_harness/evidence.txt` contains 16 passing assertions and `failures=0`. It executes extracted ledger/queue functions with mocked history, position recovery, globals, notifications and clock. It covers the failed winning-profit read, correct snapshot retry, deferred guard latch, delayed order-SL availability, replay/idempotence, persisted names, event ownership and retry boundary. It is not a full callback, position-management or restart test.

The full candidate EURUSD July 25 run uses the reviewed binary `b728b31143ffffe490106252b440576088c0a95b9e86112272d59e228a8d3aeb`. Independently parsed native report: 288 bars, 140,575 ticks, 100% reported real ticks, $993 USD, M5, leverage 1:1000. Its entry order equals the baseline exactly. Recovery and the replayed OPEN occur at 08:40:08; SL improves to entry at 09:05:48; broker SL exits at 09:10:32, fill 1.17445, net -$0.06. No `SAFETYCLOSE` appears in orders or either individual EA log capture. Each agent/core capture contains one OPEN and one CLOSE; the combined evidence text repeats events because it includes both capture surfaces.

## Restoration assessment

The raw runner summary records all four `resume()` calls, matching original terminal PID/creation/path/account/server and zero original positions/orders before and after. Its `status=passed` is preserved as raw program output, not accepted as proof of full restoration.

The peer subsequently reports the resumed natural-outcome monitor opened a new child from `atomic_terminal`, failed its safety check and exited. The scanner then selected that research terminal and reported `SAFETY_HALTED:TERMINAL_TRADE_ALLOWED`. Thus original-terminal preservation and client process resumption did not restore their automatic connection choices. Three remaining clients were reported running; continuous monitoring and natural-monitor restoration are not established. No further tester is justified while connection ownership is unresolved.

## Minimum recovery diagnosis

Read-only inspection of the other project's code confirms bare `mt5.initialize()` calls in `scripts/run_autonomous_demo_forward.py` (line 310) and `scripts/run_natural_outcome_test.py` (lines 490, 640). Their current CLI/config objects have no terminal-path option and are loaded at process startup. Setting `MT5_PATH` alone does not affect these calls. The execution consumer and market-data agent already use an explicit configured/default main executable path.

MetaQuotes documents automatic executable discovery when no path is supplied, explicit selection when a path is supplied, and automatic launch when necessary. It does not document a global Python setting that pins other processes' future discovery. The observed failed rebind makes another unqualified reconnect unsuitable as a reliable repair. [initialize documentation](https://www.mql5.com/en/docs/python_metatrader5/mt5initialize_py).

The peer prepared a one-line scanner connection binding to `MT5_PATH` or the existing main executable. Source review found no issue in that connection expression; scanner execution remains hardcoded off. A controlled scanner-only replacement/restart must preserve intervening source edits, process ownership, environment and locks, then verify the actual returned terminal path/data path/account and a fresh scanner report. This reviewer made no such change.

The natural-outcome monitor explicitly exits on failed safety checks and has an `order_send` path. Restarting it can rearm a synthetic demo trade; it must not be treated as an ordinary scanner-restoration step. Enabling trading on the research terminal, terminating externally spawned children by path, and changing account or risk settings are not recovery remedies endorsed by this review.

## Subsequent scanner recovery evidence

The peer applied the prepared scanner-only binding after comparing the exact original source, preserving a byte-exact backup/diff, and checking the original demo was flat. `SCANNER_CONNECTION_RESTORATION.json` records scanner PID 10944 replaced by 26468, old source SHA-256 `b3fbe018d50343ca01773fddc3bd00dc60c9ab4cd8b028747aa457d62e631f46`, new source `c04de096e40b7449bde7873cca2a139e1edd4fd6273743f88957269435537f73`. The two other service processes were left running; the natural-outcome monitor was not rearmed and its externally spawned atomic terminal was left untouched.

This reviewer read the subsequent scanner report stamped `2026-12-01T06:22:25.685890+00:00`: `RUNNING`, `WAITING_FOR_MARKET_OPEN`, `DISABLED_RESEARCH_MODE`, all listed safety checks true, zero positions/pending orders. This supports recovery from the wrong-terminal safety halt. It does not establish continuous coverage, completion of market-data warmup, or restoration of the exited natural-outcome test. The restoration JSON at that observation still had the interim `RESTARTED_AWAITING_REPORT` status; raw artifacts are preserved. The runner lifecycle findings above remain relevant to any reuse of that runner.

## Subsequent launcher-handoff observation

The peer started a separately registered six-case July operational batch without pausing the now explicitly bound scanner/agent/consumer. Its first three reports completed. For the fourth case, GBPUSD candidate, the launch process returned before the terminal's own child finished; `july_regression/summary.json` correctly preserved `Native report missing` and stopped further launches. The peer later observed the exact already-started child/config still downloading history, with build 6230. Process exit of the initial launcher is therefore not a reliable completion signal in this environment. Any late report needs separate provenance and a completed-test check; the original failed runner result must remain visible. This reviewer did not inspect or control the native window/process.
