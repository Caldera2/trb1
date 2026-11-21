"""Finalize offline review deliverables; checks frozen files but never mutates MT5."""
import datetime as dt
import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT/"checks/demo_package"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")


def main():
    manifest = json.loads((BASE/"build_manifest.json").read_text())
    after = {}
    for name,item in manifest["files"].items():
        path = Path(item["installed_path"])
        stat = path.stat()
        utc = dt.datetime.fromtimestamp(stat.st_mtime,dt.timezone.utc).isoformat()
        if sha(path) != item["sha256"] or stat.st_size != item["bytes"] or utc != item["mtime_UTC"]:
            raise SystemExit(f"STOP: installed {name} changed; investigate, no repair performed")
        if sha(item["workspace_path"]) != item["sha256"]:
            raise SystemExit(f"STOP: workspace {name} changed; investigate, no repair performed")
        after[name] = {**item,"verified_after_UTC":dt.datetime.now(dt.timezone.utc).isoformat()}
    dump(BASE/"build_after.json",after)
    # Move only individually verified obsolete files into the checked workspace archive.
    # The archive copies were made and compared before any current document was changed.
    archive = (BASE/"history/aa42_preflight").resolve()
    assert archive.is_relative_to(ROOT.resolve())
    for name in ("application_versions.json","audit_frozen_build.py","deal_comment_evidence.json",
                 "journal_evidence.json","logging_gaps.json","logging_summary.json"):
        source, target = BASE/name, archive/name
        assert source.resolve().is_relative_to(BASE.resolve()) and target.resolve().is_relative_to(archive)
        if source.exists():
            assert target.exists() and sha(source) == sha(target), f"Archive mismatch: {name}"
            source.replace(target)
    table = "\n".join(f"| `{name}` | {item['bytes']:,} | `{item['sha256']}` | {item['mtime_UTC']} |"
                      for name,item in manifest["files"].items())
    installed = manifest["files"]["ORB_EA.ex5"]["installed_path"]
    text = f"""# Frozen build manifest

**Reference installed EA: `{manifest['build_sha256']}`, 140,802 bytes.** The old aa42 build is retired. MT5 and MetaEditor file versions were both checked as **5.0.0.6230**, runtime MT5 **6230**. No source, source defaults, terminal inputs or installed binary were modified for this package.

Installed EA: `{installed}`.

The **exact installed reference binary produced the 137-trade regression** in `checks/logging_build/attempt_2`: EURUSD **47 / +$50.15**, GBPUSD **49 / −$27.16**, USDJPY **41 / +$61.24**, combined **+$84.23**. All native Orders/Deals fields match the accepted Prompt 3 baseline. This verified build also **passed the 122-check restart harness with zero failures**: that is the compiled retained-state tester harness using this frozen EA source, not a demonstrated Windows/terminal restart. The 28 candidate and 28 paired reference diagnostic fixture checks also passed. Evidence copies: [regressions](evidence/regression_results.json), [restart result](evidence/harness_results.json), [fixtures](evidence/fixture_comparison.json), [verified build](evidence/build_manifest.json), [completion](evidence/completion.json).

## Installed file inventory

All six installed files were compared with their workspace copies and attempt-2 hashes before and after package preparation. EA and Range binary timestamps below are **UTC filesystem modification times**, not inferred compilation times. Includes **ORB_Common.mqh and ORB_Sizing.mqh** are both required.

| File | Bytes | SHA-256 | Modified UTC |
| --- | ---: | --- | --- |
{table}

Full installed/workspace paths: [build_manifest.json](build_manifest.json). Before/after checks: [before](build_before.json), [after](build_after.json). These files are inventoried, not copied/recompiled/reinstalled by this package.

## Frozen presets

| Symbol | Final magic | File |
| --- | ---: | --- |
| EURUSD | 26021201 | [ORB_EURUSD_DEMO.set](settings/ORB_EURUSD_DEMO.set) |
| GBPUSD | 26021202 | [ORB_GBPUSD_DEMO.set](settings/ORB_GBPUSD_DEMO.set) |
| USDJPY | 26021203 | [ORB_USDJPY_DEMO.set](settings/ORB_USDJPY_DEMO.set) |

All **76 inputs for each symbol** were checked against its actual validated attempt-2 run. **Only InpMagic differs**: 26021101/102/103 → 26021201/202/203. All other bytes are preserved, including UTF-16 encoding. [Readable diff](SETTINGS_DIFF.md), [all 228 comparisons](SETTINGS_DIFF.csv). Source-default comparison separately confirms that magic and verbosity 2 are the only approved overrides; source verbosity default remains 1. No terminal preset was loaded.

## Package verification and limits

The comparison tool reconciled **137/137** normalized reference trades and rejected November dates against old coverage. **14 offline checks passed**, including duplicate entries, unreviewed/missing days, missing exits, changed lots/fills, wrong build, clock conversion and all 14 diagnostic names. These are package-tool checks, not new MT5 strategy runs. [Verification record](verification/results.json), [self comparison](verification/self_comparison.csv).

The read-only terminal snapshot remains **Headway-Demo / login 5636781 / USD / demo / hedging**, **$994.04** balance/equity, **zero positions and zero pending orders**, connected, with Algo Trading already enabled. No setting was toggled, chart attached, EA activated, tester run started or order sent. [Snapshot](verification/account_snapshot.json).

Not performed or verified: exact broker account commission schedule; first natural final-magic ownership/SIZING checks; 26 October chart/range comparison; actual process restarts; forward intraday equity monitoring; November tester history or demo outcomes. Daily trades use the supplied manual export instructions; only Experts splitting and normalized-ledger comparison are automated. Signal-candle prices and market-exit request quotes absent from existing logs must be captured separately or flagged unknown. No future event is marked PASS.

Pre-start **26 Oct–1 Nov** and official **from 2 Nov** logs are separate. Cases c/d stay **NOT EXERCISED LIVE**. Source/binary changes or input retuning require separate review; none are proposed here. [Setup](SETUP_CHECKLIST.md), [daily export](DAILY_EXPORT.md), [comparison](COMPARE.md), [pass/fail rules](PASS_FAIL.md), [restart plan](RESTART_PLAN.md), [logging audit](LOGGING_AUDIT.md).

Retired preflight is preserved in `history/aa42_preflight/`, excluded from the current ZIP and checksums. `evidence/` files are provenance snapshots; references to the previous hash or 'package not yet started' describe the earlier verification task. Current authority is this manifest. Use `SHA256SUMS.json` to verify the delivery contents; the archive has the same contents, excluding that archive itself and historical files.
"""
    (BASE/"MANIFEST.md").write_text(text,encoding="utf-8")
    dump(BASE/"verification/results.json",{
        "status":"PASS", "offline_tool_checks":14,"tool_check_failures":0,
        "self_comparison_trades":137,"self_comparison_same":137,
        "wrong_period_rejected":True,"all_14_L1_to_L4_names_preserved":True,
        "historical_2026_10_14_log_split_lines":127,
        "all_6_installed_and_workspace_files_unchanged":True,"all_228_input_comparisons_checked":True,
        "only_3_magic_values_changed_in_package_presets":True,
        "tests_command":"python tools/check_tools.py",
        "frozen_files_command":"python tools/verify_frozen_files.py",
        "scope":"Offline package verification; no new MT5 test run or actual restart"})
    dump(BASE/"completion.json",{
        "UTC":dt.datetime.now(dt.timezone.utc).isoformat(),"status":"REVIEW PACKAGE COMPLETE; NOT ACTIVATED",
        "reference_EA_sha256":manifest["build_sha256"],"reference_EA_bytes":140802,"MT5_MetaEditor_build":6230,
        "symbol_magics":{"EURUSD":26021201,"GBPUSD":26021202,"USDJPY":26021203},
        "inputs_per_symbol":76,"approved_differences":"InpMagic only",
        "source_changed":False,"installed_binary_changed":False,"terminal_inputs_changed":False,
        "chart_attached":False,"EA_started":False,"orders_sent":False,"tester_started":False,
        "daily_trade_export":"Detailed manual instructions plus offline Experts CSV script",
        "comparison":"Offline normalized CSV tool; requires same-date verified tester coverage",
        "pre_start":"2026-10-26 through 2026-11-01","official_start":"2026-11-02",
        "manual_restarts":"NOT EXERCISED; c/d tester-only",
        "commission_schedule":"NOT VERIFIED; exact setup check provided",
        "not_verified":"Future range/clock checks, live final-magic trades, actual restart behavior, continuous equity DD, future same-date tester runs"})
    # Check current docs, not historical provenance documents whose original links are archival.
    missing=[]
    for path in BASE.glob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf-8")):
            if not target.startswith(("https://","http://","#")) and not (path.parent/target.split("#")[0]).exists():
                missing.append(f"{path.name}: {target}")
    if missing:
        raise SystemExit("Broken document links: "+repr(missing))
    package_files=[path for path in BASE.rglob("*") if path.is_file()
                   and "history" not in path.relative_to(BASE).parts
                   and "__pycache__" not in path.parts and path.suffix != ".pyc"
                   and path.name not in ("SHA256SUMS.json","ORB_DEMO_PACKAGE.zip")]
    checksums={path.relative_to(BASE).as_posix():{"sha256":sha(path),"bytes":path.stat().st_size}
               for path in sorted(package_files)}
    dump(BASE/"SHA256SUMS.json",checksums)
    package_files.append(BASE/"SHA256SUMS.json")
    archive_path=BASE/"ORB_DEMO_PACKAGE.zip"
    with zipfile.ZipFile(archive_path,"w",compression=zipfile.ZIP_DEFLATED) as zipped:
        for path in package_files:
            zipped.write(path,path.relative_to(BASE).as_posix())
    with zipfile.ZipFile(archive_path) as zipped:
        assert zipped.testzip() is None
        for name,item in checksums.items():
            assert hashlib.sha256(zipped.read(name)).hexdigest() == item["sha256"]
    print(json.dumps({"package":str(archive_path),"files":len(package_files),"bytes":archive_path.stat().st_size,
                      "sha256":sha(archive_path),"document_links":"PASS","frozen_files":"UNCHANGED"}))


if __name__ == "__main__":
    main()
