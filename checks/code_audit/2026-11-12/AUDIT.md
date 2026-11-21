# ORB code audit — 12 November 2026

**Verdict: corrections and native regression tests are needed. This audit does not certify the EA as fully correct.** Four defects were reproduced offline: three in EA state handling and one in the equity-review utility. They are conditional defects, not evidence that today's account suffered these failures.

No production source, include, binary, preset, chart, profile, terminal global or Algo Trading setting was changed. The new files are audit evidence only. This follows the standing instruction to report deviations before changing anything not specifically named.

## Scope and evidence

The review covered the complete current `ORB_EA.mq5`, `ORB_Common.mqh`, `ORB_Sizing.mqh`, `ORB_Range_Check.mq5`, the equity logger, the compile helper, the principal MQL test harnesses, and the maintained demo export/comparison/equity tools. Historical backtest, analysis and packaging scripts were also inspected; all 96 pre-existing Python scripts, totaling 10,006 lines, were inventoried and parsed without syntax errors. Syntax parsing is not a behavioral test or a claim that every archived helper received the same depth of review as the running EA.

Broker execution, the terminal implementation, and MetaQuotes' third-party Trade library were not independently audited. No native MQL compilation, Strategy Tester run or terminal restart was performed during this audit.

Verification completed:

| Check | Result | What it proves |
| --- | --- | --- |
| Existing `tools/check_tools.py` suite | 14 passed | Its existing offline utility cases pass. |
| Existing `equity_logger/check_audit.py` suite | 8 passed | Its existing CSV audit cases pass. |
| Existing Python source parsing | 96 files; 0 syntax errors | Python syntax only. |
| Extracted EA control-flow probes | 3 defects reproduced | Selected source functions have the stated behavior with mocked API responses. |
| Actual Python equity-audit function | 1 defect reproduced | The maintained tool returns a false drawdown breach for an unavailable sample. |
| Frozen-file verifier | Failed on EA source/binary in workspace and installation | Current v1.03 is different from the frozen v1.00. Presets/includes still matched the frozen references. |
| End-of-audit production hashes | All 16 recorded workspace/installed paths unchanged | This audit did not replace those files. |

The three EA probes compile **verbatim selected MQL function bodies as C++ with in-memory stand-ins**. They do not execute MQL bytecode, the installed EX5, native MT5 functions, or broker requests. The fourth probe calls the real Python `audit_equity.audit()` function on a synthetic CSV. This distinction matters when interpreting the findings.

Reproduction: `python -B checks/code_audit/2026-11-12/run_offline_probes.py`. This command creates only audit artifacts and temporary offline files; it does not connect to MT5.

## Findings

Priority P1 means a conditional failure of an intended protection. P2 means a conditional management or evidence error. These priorities do not establish that the triggering condition occurred in the account.

### F1 — P1: a zero-equity startup can disable the daily guard for the rest of the day

Locations: [DailyReset](../../../ORB_EA.mq5#L296), especially lines 299 and 302–304; [daily guard](../../../ORB_EA.mq5#L1007).

`DailyReset` sets `g_day` before obtaining a valid baseline. When no positive saved baseline exists, it accepts `AccountInfoDouble(ACCOUNT_EQUITY)` without validating that the account value is available and positive. If that value is zero during startup, the function stores zero. Subsequent calls on the same broker day return at line 299, even after a valid account equity becomes available. The guard at line 1007 requires `g_baseline>0`, so it remains inactive for that day.

Probe result: startup equity **0** set baseline **0**; a subsequent call with equity **1,000** left the baseline at **0**. This is a deterministic control-flow result; no native terminal startup was forced.

Impact: affects the daily-loss guard when enabled. Current saved inputs have `InpMaxDailyLoss=0`, so the guard is deliberately disabled there already. The underlying initialization defect also exists in frozen v1.00; restoring that build alone would not correct it. Existing 26 October evidence showed baselines of 994.04, so this finding does **not** reinterpret that day's baseline as zero.

Required correction: establish the broker-day baseline only from valid account data; keep baseline establishment pending and retry within the same day if data is unavailable. Specify and test entry behavior while the baseline is pending. Do not overwrite an already valid daily baseline on reconnect/restart.

Native validation needed: disconnected/uninitialized startup, reconnect in the same day, restart with a saved valid baseline, and rollover with the guard enabled.

### F2 — P1: failed persistent-state writes do not prevent actions that require that state

Locations: [Save](../../../ORB_EA.mq5#L204), [entry reservation](../../../ORB_EA.mq5#L750), [PartialClose](../../../ORB_EA.mq5#L953).

The `Save` wrapper discards the result of `GlobalVariableSet`. MetaQuotes documents a zero return on failure. Therefore, calling `GlobalVariablesFlush` afterward does not establish that a failed variable update succeeded. [MetaQuotes: GlobalVariableSet](https://www.mql5.com/en/docs/globals/globalvariableset)

`OpenTrade` proceeds after the unchecked reservation write at line 751. `PartialClose` similarly proceeds after its unchecked “already acted” flag write at line 961. If the partial flag cannot be stored, the next management pass can see zero and request another partial close. Cached recovery metadata can cause `RecoverPosition` to return before its later history-based partial flag reconstruction.

Fault-injection probe: with state writes failing, a 0.10-lot position and a 25% partial setting generated **two close requests on two management opportunities**, leaving **0.06 lots** instead of the single-action remainder of 0.08. Both requests were in-memory mock calls; no real position was reduced.

Impact: the optional partial-exit path can violate its once-only promise. Entry reservations and halt persistence also cannot claim durable protection when the underlying write has failed. This audit found no evidence that a real `GlobalVariableSet` failure occurred. Partial exit is off in the frozen presets, which limits immediate exposure to this particular reproduction, but the wrapper is shared by critical state.

Required correction: expose and check persistence success at critical callers; define conservative behavior when a required state write fails, and retain actionable diagnostics. Protect the once-only action in the running instance as well as across restart. Do not merely add a log while proceeding as if persistence succeeded.

Native validation needed: controlled write-failure injection in a non-trading harness, followed by restart/recovery tests for entry reservation, partial exit and halt latches. Do not fault-inject into the running demo.

### F3 — P2: later fills can leave original risk and volume cached from an earlier fill

Locations: [RecoverPosition](../../../ORB_EA.mq5#L901), especially lines 905–906 and 942–945; [entry-deal handler](../../../ORB_EA.mq5#L1227).

Once a position has positive cached risk `R` and exit time `E`, `RecoverPosition` returns immediately. It does not verify that the aggregate entry price or original filled volume has changed. The entry-deal handler calls recovery again, but the same early return prevents refresh after a later fill.

Conditional trigger: one entry is executed in multiple deals and the EA observes/caches the first fill before the final aggregate fill. A later fill at a different price can change weighted entry and volume while the cached values stay unchanged. MetaQuotes describes trade requests producing multiple transactions and cautions about transaction arrival/account-state changes; an entry request is not a guarantee of a single observable deal. [MetaQuotes: OnTradeTransaction](https://www.mql5.com/en/docs/event_handlers/ontradetransaction), [order execution/filling properties](https://www.mql5.com/en/docs/constants/tradingconstants/orderproperties)

Probe result: after cached risk **0.0010** and volume **0.04**, a final entry of **1.1006**, original SL **1.0990**, and final volume **0.10** still returned successful recovery with cached risk **0.0010** and volume **0.04**. Correct aggregate price risk would be **0.0016**.

Impact: break-even/trailing thresholds and optional partial volume can be based on the first observed fill. This is not evidence that Headway produced such a fill sequence. The EA selects FOK where available; a native reproduction must establish a supported transaction sequence rather than assume this happened live.

Required correction: reconcile original position metadata with entry-deal history when additional entry fills arrive, preserving the original stop and distinguishing new entry volume from legitimate subsequent exits. Updating volume to the remaining position volume indiscriminately would introduce another error.

Native validation needed: multiple entry deals with different prices/volumes, events processed before and after final fill, partial exits, and restart after each stage.

### F4 — P2: an unavailable equity sample can falsely report a 100% drawdown breach

Location: [audit_equity.py](../../demo_package/tools/audit_equity.py#L35), especially lines 45–57 and 71–72.

The equity-audit tool includes a numeric sample in peak/drawdown calculations before considering its `connected` flag. A disconnected startup row containing equity zero, a restored positive peak and internally consistent 100% recorded drawdown passes validation. It becomes a 100% period drawdown, so `HALT_AND_REVIEW` takes precedence over the disconnected-evidence issue.

Reproduction with the actual Python function: 1,439 connected samples at **$1,000**, plus one disconnected/uninitialized **$0** sample, returned **HALT_AND_REVIEW**, maximum period drawdown **100%**, alongside the disconnected-sample warning. The available connected samples had **0%** drawdown. The missing interval remains unknown; this probe does not prove what equity was during a real disconnect.

Impact: a review tool can falsely classify unavailable account data as a confirmed 12% mechanics stop. The utility does not itself disable trading. The maintained daily monitor handles unavailable samples differently, so evidence tools can disagree.

Required correction: validate account-data availability before treating a sample as drawdown evidence. Preserve the raw row and mark its coverage unknown/INVESTIGATE; retain an independently supported breach from valid samples. Do not blanket-ignore every zero or negative equity observation, because a valid connected account can genuinely be depleted.

Validation needed: unavailable zero row, stale nonzero disconnected row, genuine connected loss, a real breach plus a coverage gap, and restart with a restored peak.

## Build identity and what earlier validation covers

| File/build | SHA-256 | Bytes |
| --- | --- | --- |
| Installed/workspace `ORB_EA.ex5`, v1.03 | `9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256` | 147,228 |
| Installed/workspace `ORB_EA.mq5`, v1.03 | `3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6` | 63,159 |
| Frozen v1.00 `ORB_EA.ex5` | `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27` | 140,802 |
| Frozen v1.00 `ORB_EA.mq5` | `1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837` | See frozen copy |

The 137-trade three-pair regression, 122-check restart harness and earlier fixture evidence belong to **v1.00**, not installed v1.03. Later changes have targeted evidence: hold-loser behavior (32 checks), disabled daily limit (23), and unlimited fresh entries (22). Those counts are not profitability regressions or a full restart revalidation of v1.03.

`Save`, `RecoverPosition` and `PartialClose` have identical function text in current and frozen sources. `DailyReset` differs because current code also clears disabled daily halts, but both versions contain the zero-baseline/early-return sequence. See [frozen_function_comparison.json](frozen_function_comparison.json). These findings predate the three recent strategy modifications.

The saved profile has three ORB instances with risk 0.45%, EMA off, daily limit 0, entry cap 0, consecutive-loss limit 3 and hold-loser mode on; USDJPY's saved chart period is H1. These are **saved disk settings**, not an independent in-memory Inputs export in this audit. Original frozen 76-input presets remain intact. Their baseline was risk 0.5%, EMA on, daily limit 2%, cap 1. No chart setting was changed here.

The EA normally uses `InpSignalTF` for signal bars rather than the chart period. `PERIOD_CURRENT`, if explicitly selected, makes chart period relevant. This audit did not run a live timeframe-change test. Session decisions use broker time through `TimeCurrent`; it is server quote time, not the PC's local wall clock. [MetaQuotes: TimeCurrent](https://www.mql5.com/en/docs/dateandtime/timecurrent)

## Other limitations and consistency gaps

These are separate from the four reproduced defects:

- **Harness version drift:** historical harnesses include the relative root EA. Recompiling them now loads today's source, not necessarily the source validated in their historical report. `tests/ORB_Hold_Losing_Test.mq5` also assumes an enabled daily guard in a test case while current source defaults it to zero. Pin source identity and inputs before interpreting a fresh result.
- **November review coverage:** `tools/daily_monitor.py` deliberately allows only 27–30 October and reads the October equity CSV. It is not a supported November daily reviewer. The generic equity audit can read November but has F4. No date restriction was removed.
- **Documentation drift:** README line 3 still describes live risk as 5%, while the saved profile now has 0.45%. README line 39 describes a 2% default daily guard, while the current input default is zero. These discrepancies were left intact under the named-change rule.
- **Known close notification gap:** the CLOSE line prints the configured TP regardless of the broker's exit reason. It is not proof of a TP fill. Broker deal reason and actual exit price remain the evidence. No logging build was changed.
- **Close-only symbols:** `OpenTrade` has no explicit `SYMBOL_TRADE_MODE` preflight. Definite broker rejections are logged with retcode/description, release the reservation, and stop unless classified as retryable. This audit sent no crypto orders and did not reconfirm current broker permissions.
- **Sizing review:** the final-volume native SL-loss check is present. No new sizing defect was established in this audit. It does not guarantee realized loss under fills, gaps, commission or swap.
- **Range/time review:** the reviewed M1 range endpoints, completed signal candles, cutoff and ordinary opening-session DST calculations did not reveal another defect. Existing checks are evidence for their tested dates and settings, not all possible dates/broker clock policies.

## Terminal observation at completion

At **2026-11-12 18:33:43 Lagos / 17:33:43 UTC**, a read-only observation found:

- Headway-Demo account 5636781 connected; balance/equity **$1,108.90**.
- **Zero positions and zero pending orders**.
- **Algo Trading enabled**. This audit neither enabled nor disabled it.
- Terminal PID **7136**, started 17:48:25 Lagos, unchanged across this audit's observations.
- November equity logger's latest row was **9.4 seconds** old and connected, equity $1,108.90.

This is a point-in-time observation, not a continuous clean-session verdict. It supersedes earlier descriptions that Algo Trading was paused. Full read-only evidence is in [terminal_snapshot.json](terminal_snapshot.json).

## Work still required before calling a build revalidated

The concrete correction targets are F1–F4 above. Production changes require authorization under the standing named-change instruction. After approved corrections, run native MQL checks for these edge cases, compile with zero errors/warnings, and repeat the appropriate strategy/restart regressions with explicit build/settings identity. Compare trade differences rather than assuming a safety correction must preserve every trade. Re-freezing a manifest without that work would not close these findings.

No new backtest has been started. Saved historical strategy reports cover the periods summarized in [BACKTEST_DAYS.md](BACKTEST_DAYS.md); none extends through today's November session.

## Evidence files

- [probe_results.json](probe_results.json): all four offline reproductions and method limits.
- [run_offline_probes.py](run_offline_probes.py) and [extracted_flow_probe.cpp](extracted_flow_probe.cpp): reproducible offline probes.
- [build_identity.json](build_identity.json): source/binary/include/utility hashes for workspace and installation.
- [frozen_function_comparison.json](frozen_function_comparison.json): selected current/frozen function comparison.
- [python_inventory.json](python_inventory.json): Python source inventory and syntax results.
- [verification_summary.json](verification_summary.json): completed checks and explicit native-test exclusions.
- [backtest_inventory.json](backtest_inventory.json): saved HTML report inventory, date ranges and hashes.
- [terminal_snapshot.json](terminal_snapshot.json): completion observation and production hash readback.
