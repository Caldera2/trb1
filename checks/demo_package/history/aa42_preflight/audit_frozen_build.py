"""Read-only Prompt 4 preflight. Stops on logging gaps; never compiles or activates MT5."""
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import csv
import hashlib
import json
import win32api

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
RESTART = PROJECT / "checks/restart"
EXPECTED = "aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
                     + ["| " + " | ".join(map(str, row)) + " |" for row in rows]) + "\n"

def write(name, text):
    (HERE / name).write_text(text, encoding="utf-8")

manifest = json.loads((RESTART / "build_manifest.json").read_text())
before = {}
for name, item in manifest["files"].items():
    installed, workspace = Path(item["installed_path"]), Path(item["workspace_path"])
    assert sha(installed) == sha(workspace) == item["sha256"], name
    before[name] = {
        "installed_path": str(installed), "workspace_path": str(workspace),
        "sha256": sha(installed), "bytes": installed.stat().st_size,
        "mtime_UTC": datetime.fromtimestamp(installed.stat().st_mtime, timezone.utc).isoformat(),
    }
assert before["ORB_EA.ex5"]["sha256"] == EXPECTED
save("build_before.json", before)
versions = {}
for filename in ("terminal64.exe", "MetaEditor64.exe"):
    path = Path(r"C:\Program Files\MetaTrader 5") / filename
    version = win32api.GetFileVersionInfo(str(path), "\\")
    ms, ls = version["FileVersionMS"], version["FileVersionLS"]
    versions[filename] = {"path": str(path), "file_version": f"{ms >> 16}.{ms & 65535}.{ls >> 16}.{ls & 65535}", "sha256": sha(path)}
    assert versions[filename]["file_version"] == "5.0.0.6230"
save("application_versions.json", versions)

source = (PROJECT / "ORB_EA.mq5").read_text(encoding="utf-8-sig").splitlines()
gaps = [
    {"id": "L1", "kind": "silent entry-data gate", "lines": [698, 701],
     "finding": "Unavailable confirmation bars or current-bar time returns without an ORB skip reason, including the validated closed-bar mode.",
     "recommendation": "In a separately approved build, log a bounded per-bar data-unavailable reason with requested/returned bars and error values before returning.",
     "execution_evidence": "Proven by source; the saved successful regressions do not establish that this branch occurred."},
    {"id": "L2", "kind": "silent exposure/pre-send gate", "lines": [644, 651, 694],
     "finding": "SymbolBusy and combined halt/history/deadline preflight returns have no specific skip reason at that return. A same-symbol manual/other-magic position or order can therefore block a new entry silently.",
     "recommendation": "In a separately approved build, log the actual blocking predicate once per eligible bar/attempt; retain the existing entry rules and retry cap.",
     "execution_evidence": "Proven by source; no claim of an unexplained rejected setup in the saved runs. Existing halt/history transition logs provide some context."},
    {"id": "L3", "kind": "silent BE/stop validation gate", "lines": [859],
     "finding": "Missing quote or invalid proposed SL/TP returns before PositionModify, without the later skipped/rejected reason line.",
     "recommendation": "In a separately approved build, log the quote/stops-validation reason and candidate/current SL/TP with bounded repetition. Do not change stop placement or timing.",
     "execution_evidence": "Proven by source; saved successful BE modifications do not exercise every pre-send validation failure."},
    {"id": "L4", "kind": "initialization diagnostic gap", "lines": [1028, 1029, 1030, 1042, 1046],
     "finding": "Invalid symbol increments, filling-type setup failure and invalid indicator handles can return INIT_FAILED without an EA-specific cause/value log. MT5/library diagnostics may still appear.",
     "recommendation": "In a separately approved build, print a specific initialization-failure reason with the relevant values and error code.",
     "execution_evidence": "Proven by source; all validated baseline initializations succeeded. This is an additional diagnostic gap, not a reproduced trading failure."},
]
for gap in gaps:
    gap["source"] = [{"line": i, "text": source[i-1]} for i in gap["lines"]]
save("logging_gaps.json", gaps)

journal_evidence = []
deal_evidence = []
summaries = {}
for name, folder in [(s, RESTART / s) for s in ("EURUSD", "GBPUSD", "USDJPY")] + [("recovery_harness", RESTART / "harness/EURUSD")]:
    journal = folder / "EA_Journal.txt"
    lines = journal.read_text(encoding="utf-8-sig").splitlines()
    reasons = Counter()
    for number, line in enumerate(lines, 1):
        for pattern in ("BLOCK ", "SIZING budget=", "Close: ", "Close failed: ", "CONSECUTIVE LOSS LIMIT:", "DAILY EQUITY LOSS LIMIT:"):
            if pattern in line:
                reasons[pattern] += 1
                journal_evidence.append({"run": name, "path": str(journal), "line": number, "kind": pattern, "text": line})
    with (folder / "deals.csv").open(encoding="utf-8-sig", newline="") as file:
        deals = list(csv.DictReader(file))
    tagged = Counter()
    for number, row in enumerate(deals, 2):
        if row["Comment"].startswith("ORB|") and row["Direction"] == "out":
            tagged[row["Comment"]] += 1
            deal_evidence.append({"run": name, "path": str(folder / "deals.csv"), "line": number, "deal": row})
    summaries[name] = {"journal_sha256": sha(journal), "journal_counts": dict(reasons),
                       "tagged_close_counts": dict(tagged)}
assert sum(summaries[s]["tagged_close_counts"].get("ORB|TIMEEXIT", 0) for s in ("EURUSD", "GBPUSD", "USDJPY")) == 4
assert summaries["recovery_harness"]["tagged_close_counts"]["ORB|DAILYLOSS"] == 1
save("journal_evidence.json", journal_evidence)
save("deal_comment_evidence.json", deal_evidence)
save("logging_summary.json", summaries)

regressions = json.loads((RESTART / "regression_results.json").read_text())
assert sum(r["current_trades"] for r in regressions) == 137
assert [r["current_net_USD"] for r in regressions] == ["50.15", "-27.16", "61.24"]
write("MANIFEST.md", f'''# Frozen build preflight manifest — preparation stopped

This records the unchanged reference build. It is **not a completed demo deployment package**: the read-only logging audit found missing reasons, triggering the final Prompt 4 stop instruction.

Installed EA: `{before['ORB_EA.ex5']['installed_path']}`

SHA-256: **{EXPECTED}**. Size: **{before['ORB_EA.ex5']['bytes']:,} bytes**. UTC modification: **{before['ORB_EA.ex5']['mtime_UTC']}**.

''' + table(["File", "Bytes", "UTC modification", "SHA-256"], [[n, r["bytes"], r["mtime_UTC"], f"`{r['sha256']}`"] for n, r in before.items()]) + '''
Both ORB_Common.mqh and ORB_Sizing.mqh are required includes. ORB_Range_Check source and binary are included in the identity inventory above. Workspace and installed file hashes match. [Machine-readable before](build_before.json), [after](build_after.json).

MT5 and MetaEditor installed executable file versions are **5.0.0.6230**, checked read-only. [Version paths and hashes](application_versions.json). The recorded native MT5 runtime/compile build is also 6230 in the [Prompt 3 build manifest](../restart/build_manifest.json); its compiler log reports zero errors and warnings. No new compilation was run here.

**This exact installed aa42da3f… binary produced the 137-trade post-fix Prompt 3 regression**: EURUSD 47 / +$50.15; GBPUSD 49 / −$27.16; USDJPY 41 / +$61.24; summed net +$84.23. [Regression summary](../restart/regression_results.json), [per-trade comparisons](../restart/all_137_trade_comparison.csv), [compile identity](../restart/build_manifest.json). It is unchanged from the [final sizing check](../sizing_fix/final_check/BUILD.md). The older pre-fix USDJPY +$61.96 is not this baseline.

Any proposed logging fix remains a recommendation only; it would require a different source/binary identity and repeated regression. This audit changed no production source, inputs, defaults or installed binary and activated no trading charts.
''')

gap_rows = [[g["id"], g["kind"], ", ".join(map(str, g["lines"])), g["finding"]] for g in gaps]
write("LOGGING_AUDIT.md", '''# Read-only logging audit — gaps found; no changes made

The required statement “every skip logs a reason” **does not pass** for the frozen build. Source inspection establishes the gaps below. Their absence from otherwise successful test journals cannot establish that silent branches never occur.

''' + table(["ID", "Case", "ORB_EA.mq5 lines", "Finding"], gap_rows) + '''
[Unchanged production source](../../ORB_EA.mq5). [Exact source statements, recommendations and verification limits](logging_gaps.json).

L1–L3 affect auditable entry/stop decisions. L4 is an additional startup diagnostic gap. Existing halt/history messages can explain some grouped returns, but not every actual predicate, e.g. exposure belonging to a different magic on the same symbol. Some gaps are reachable with the frozen default modes; this is not limited to optional features.

Recommendations are **logging only**, for a separately approved build: emit the specific data/exposure/deadline/stops cause at the relevant decision, with symbol, magic, broker time and key values. Bound repeated messages by eligible bar, attempt or position so that normal waiting does not create tick-by-tick spam. Include explicit initialization failure reasons. Do not change signals, filters, guards, retry counts, stops or execution behavior. No fix has been applied.

Normal cadence, no crossing, non-improving SL and duplicate-call suppression also include silent returns. They are not treated here as proof of missing valid trades. The concrete failure is that genuine unavailable-data/exposure/invalid-stop decisions can return without a specific reason. A new production logging path must not be inferred from a generic MT5 message or from test-only RESTART_PASS output.

## Close comments

All full EA-initiated close paths route through CloseManaged at lines 752–776. CloseComment at 730–736 chooses TIMEEXIT, DAILYLOSS, STREAKHALT, RISKHALT or SAFETYCLOSE; CloseTagged places that string in the outgoing request at line 144 before OrderSend. Partial reduction has `ORB partial` at line 159; partial exits are disabled in the frozen preset. Source inspection found no missing requested close comment in those paths.

''' + table(["Reason", "Requested comment", "Saved execution evidence"], [
    ["Time exit", "ORB|TIMEEXIT", "Four production baseline exits: EURUSD two; USDJPY two"],
    ["Daily loss", "ORB|DAILYLOSS", "One actual closing deal in the tester recovery harness; prior halt is synthetic"],
    ["Consecutive-loss halt", "ORB|STREAKHALT", "Source present; saved harness proves halt reconstruction, not a streak-tagged open-position close"],
    ["Persisted halt / safety", "ORB|RISKHALT / ORB|SAFETYCLOSE", "Source present; no such closing deal in these saved runs"],
    ["Partial", "ORB partial", "Source present; disabled in validated defaults; not exercised here"],
]) + '''
Examples: EURUSD deal 43, 1 September 17:00:00, `ORB|TIMEEXIT`; recovery-harness EURUSD deal 45, 2 September 09:55:00, `ORB|DAILYLOSS`. The latter is fixture-assisted tester evidence, not an observed natural demo guard breach. Broker-triggered SL/TP closes are separate from EA-sent market-close comments. Future broker preservation of comments and real-demo execution have not been verified.

Observed ordinary filter rejections use Filter at lines 114–115, with named BLOCK text at verbosity 1/2. Range/data reasons in UpdateSessions, sizing blocks and accepted sizing values are logged. The 137 baseline accepted entries have 137 SIZING lines (budget, final volume, native loss). [Journal counts](logging_summary.json), [exact journal lines](journal_evidence.json), [actual tagged closing deals](deal_comment_evidence.json). These successes do not close the silent-return gaps.

## Stop instruction

The supplied final Prompt 4 says: **“If you find something missing or wrong, list it as a recommendation and stop; do not fix it.”** That clause applies to the skip-reason gaps found here. Source/binary remain frozen at aa42da3f…; no logging fix, deployment or forward test was performed. See [delivery status](README.md) for the uncompleted package items.
''')

write("README.md", '''# Prompt 4 preflight — stopped on logging gaps

**The frozen build identity passes; complete skip-reason coverage does not.** The supplied final Prompt 4 explicitly requires reporting and stopping when something is missing. Four diagnostic gaps are documented, including unavailable confirmation bars, same-symbol exposure gates, pre-send BE/stop validation, and specific initialization-failure causes.

* [Logging findings and recommendations](LOGGING_AUDIT.md), with exact code lines, saved journal/deal evidence and limits.
* [Unchanged build manifest](MANIFEST.md): installed SHA-256 aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17, 131,730 bytes, build 6230; the binary used for the 137-trade Prompt 3 baseline.
* [Machine-readable status](completion.json).

No production source, installed binary, defaults or tester inputs changed; no chart was attached and no trade was submitted. Source paths have been inspected and hashes checked, with recommendations only.

| Requested item | Status |
| --- | --- |
| New frozen presets with magics 26021201/202/203 | NOT CREATED — stopped at the logging preflight; current terminal settings remain intact |
| Build manifest | COMPLETE — frozen identity verified |
| Logging audit | COMPLETE — skip-reason gaps found; close-comment paths present, with execution limits stated |
| Daily export and demo/tester comparison tools | NOT CREATED — user-requested stop clause applies |
| Pre-registered mechanics sheet and drawdown stop rule | NOT CREATED — no pass/fail result or acceptance implied |
| Separate pre-start / official logs and final setup checklist | NOT CREATED — future demo tests and official counting have not begun |
| Actual three-chart deployment or restart tests | NOT PERFORMED |

The requested final magics, 26 October–1 November pre-start window and 2 November official start remain the user's plan; no future event is represented as verified. No commission claim or live-observation claim was made. The earlier raw minimum-method 1.0133% figure is before lot flooring; no saved actual forex allocation exceeded budget. This audit does not reopen sizing or alter the post-fix baseline.

The findings are recommendations only. Applying them would change the frozen build and require a new hash and regression; it has not been done in this task. Preparation stops here under the explicit instruction in the supplied final prompt.
''')

for name, info in before.items():
    installed, workspace = Path(info["installed_path"]), Path(info["workspace_path"])
    assert sha(installed) == sha(workspace) == info["sha256"], name
    assert datetime.fromtimestamp(installed.stat().st_mtime, timezone.utc).isoformat() == info["mtime_UTC"]
save("build_after.json", before)
save("completion.json", {
    "UTC": datetime.now(timezone.utc).isoformat(), "task": "Prompt 4 final version",
    "status": "Stopped at logging audit under explicit user stop-if-missing instruction",
    "package_complete": False, "reference_hash": EXPECTED,
    "build_identity_pass": True, "all_skips_logged": False,
    "logging_recommendations": len(gaps), "production_files_unchanged": True,
    "settings_changed": False, "new_presets_created": False, "source_fix_applied": False,
    "compiler_run": False, "tester_run": False, "terminal_connected_or_restarted": False,
    "demo_charts_activated": False, "orders_submitted": False,
    "daily_export_created": False, "comparison_tool_created": False,
    "prestart_log_created": False, "official_log_created": False,
})
assert sum(summaries[s]["journal_counts"]["SIZING budget="] for s in ("EURUSD", "GBPUSD", "USDJPY")) == 137
print(json.dumps({"status": "Stopped on four logging gaps; recommendations only", "installed_hash_unchanged": EXPECTED,
                  "source_unchanged": True, "close_comment_source_paths_present": True,
                  "baseline_SIZING_lines": 137, "demo_deployed": False}, indent=2))
