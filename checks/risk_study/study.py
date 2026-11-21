"""Isolated native MT5 risk study. Never targets the installed demo terminal.

The research terminal has no chart EAs and live trading is disabled in its config.
All simulated orders are issued by the native Strategy Tester, not Python.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
TERMINAL = ROOT / "research_terminal"
EXE = TERMINAL / "terminal64.exe"
LIVE = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
PLATFORM = Path(r"C:\Program Files\MetaTrader 5")
VERIFIED = PROJECT / "checks/logging_build/attempt_2/verified_build"
FROZEN_SETS = PROJECT / "checks/demo_package/settings"
EXPECTED = {
    "ORB_EA.ex5": "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27",
    "ORB_EA.mq5": "1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837",
    "ORB_Common.mqh": "e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c",
    "ORB_Sizing.mqh": "0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be",
}
EXPECTED_SETS = {
    "EURUSD": "bcbd0f02b33e484f7465d19e46185fa612a5ce06cfe0ac3280659bbe937ee7b8",
    "GBPUSD": "a524fad58fc41570548e8fd8ea76fdb9c5f0806e1a55a78d24e1432fd999f256",
    "USDJPY": "40554f1adee60a2122ef72a952a6c24cbb478aa438e6de61d8547bcf196aa32f",
}
SYMBOLS = tuple(EXPECTED_SETS)
LEVELS = ("0.5", "1", "2", "5", "100")
FLOOR_BYTES = 2 * 1024**3
LABEL = "ILLUSTRATION ONLY - NOT A TRADING PLAN"


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verify(path, expected):
    actual = digest(path)
    if actual != expected:
        raise RuntimeError(f"Hash mismatch: {path}: {actual}")
    return actual


def safe_path(path):
    path = path.resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise RuntimeError(f"Refused write outside research folder: {path}")
    return path


def copy(source, target):
    safe_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def inputs(text):
    return dict(line.split("=", 1) for line in text.splitlines()
                if line and not line.startswith(";") and "=" in line)


def processes():
    result = []
    for process in psutil.process_iter(["pid", "name", "exe", "create_time"]):
        try:
            if (process.info["name"] or "").lower() in ("terminal64.exe", "metatester64.exe"):
                result.append(process.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return result


def disk_check():
    free = shutil.disk_usage(ROOT).free
    if free < FLOOR_BYTES:
        raise RuntimeError(f"Research paused: {free / 1024**3:.2f} GiB free, below 2 GiB research floor; no cleanup performed")
    return free


def frozen_verify():
    values = {}
    for name, expected in EXPECTED.items():
        source = VERIFIED / name if name.endswith((".mq5", ".ex5")) else PROJECT / name
        values[name] = {"source": str(source), "sha256": verify(source, expected)}
    for symbol, expected in EXPECTED_SETS.items():
        source = FROZEN_SETS / f"ORB_{symbol}_DEMO.set"
        values[source.name] = {"source": str(source), "sha256": verify(source, expected)}
    return values


def run_folder(level, symbol):
    return ROOT / ("illustration_100pct" if level == "100" else "risk_scaling") / level.replace(".", "p") / symbol


def settings_config(level, symbol, preset):
    f = run_folder(level, symbol)
    # Reports use a path relative to the portable terminal, as documented by MetaQuotes.
    relative_report = Path("..").joinpath(f.relative_to(ROOT), "report.htm")
    return f"""[Common]
Login=5636781
Server=Headway-Demo
NewsEnable=0
KeepPrivate=1
[Charts]
ProfileLast=Research_Empty
[Experts]
AllowLiveTrading=0
AllowDllImport=0
Enabled=1
Account=1
Profile=1
[Tester]
Expert={'ORB_EA_research_100pct.ex5' if level == '100' else 'ORB_EA.ex5'}
ExpertParameters={preset}
Symbol={symbol}
Period=M5
Model=4
ExecutionMode=0
Optimization=0
FromDate=2026.07.22
ToDate=2026.10.21
ForwardMode=0
Deposit=1000
Currency=USD
Leverage=1:1000
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Report={relative_report}
ReplaceReport=0
ShutdownTerminal=1
"""


def prepare():
    if (ROOT / "prepared.json").exists():
        raise RuntimeError("Already prepared; refusing to overwrite registered inputs")
    identity = frozen_verify()
    disk_check()
    before = {"observed_UTC": stamp(), "processes": processes(), "free_bytes": shutil.disk_usage(ROOT).free,
              "live_files": {str(p): digest(p) for p in [LIVE / "MQL5/Experts/ORB_EA.ex5", LIVE / "MQL5/Experts/ORB_EA.mq5"]}}
    if not (ROOT / "before.json").exists():
        save(ROOT / "before.json", before)
    for name in ("terminal64.exe", "metatester64.exe", "MetaEditor64.exe"):
        copy(PLATFORM / name, TERMINAL / name)
    for name, item in identity.items():
        if name.endswith(".set"):
            copy(Path(item["source"]), ROOT / "frozen_presets" / name)
        elif name.endswith(".mqh"):
            copy(Path(item["source"]), TERMINAL / "MQL5/Include" / name)
            copy(Path(item["source"]), ROOT / "verified_inputs" / name)
        else:
            copy(Path(item["source"]), TERMINAL / "MQL5/Experts" / name)
            copy(Path(item["source"]), ROOT / "verified_inputs" / name)
    # The platform SDK is needed only to compile the explicitly authorized research copy.
    sdk = LIVE / "MQL5/Include"
    for p in sdk.rglob("*"):
        if p.is_file() and p.suffix.lower() == ".mqh" and p.name not in EXPECTED:
            copy(p, TERMINAL / "MQL5/Include" / p.relative_to(sdk))
    # Opaque existing demo authorization; do not export plaintext credentials or copy profiles.
    for name in ("accounts.dat", "servers.dat"):
        copy(LIVE / "Config" / name, TERMINAL / "Config" / name)
    bases = LIVE / "bases/Headway-Demo"
    copied_history, skipped_history = [], []
    for symbol in SYMBOLS:
        for year in (2025, 2026):
            src = bases / "history" / symbol / f"{year}.hcc"
            if src.exists():
                dst = TERMINAL / "bases/Headway-Demo/history" / symbol / src.name
                try:
                    copy(src, dst)
                except PermissionError:
                    # The running demo can exclusively lock current bar files. Do not
                    # unlock or interrupt it: the research terminal must download its own.
                    skipped_history.append({"source": str(src), "reason": "live file locked; research download required"})
                else:
                    copied_history.append({"source": str(src), "bytes": src.stat().st_size})
        for month in ("202607", "202608", "202609", "202610"):
            src = bases / "ticks" / symbol / (month + ".tkc")
            if src.exists():
                dst = TERMINAL / "bases/Headway-Demo/ticks" / symbol / src.name
                try:
                    copy(src, dst)
                except PermissionError:
                    skipped_history.append({"source": str(src), "reason": "live file locked; research download required"})
                else:
                    copied_history.append({"source": str(src), "bytes": src.stat().st_size})
    for src in (bases / "symbols").glob("*.dat"):
        copy(src, TERMINAL / "bases/Headway-Demo/symbols" / src.name)
    (TERMINAL / "MQL5/Profiles/Charts/Research_Empty").mkdir(parents=True, exist_ok=True)
    source_bytes = (VERIFIED / "ORB_EA.mq5").read_bytes()
    if source_bytes.count(b"InpRiskPercent>5") != 1:
        raise RuntimeError("Expected one and only one risk-ceiling expression")
    changed = source_bytes.replace(b"InpRiskPercent>5", b"InpRiskPercent>100")
    research = TERMINAL / "MQL5/Experts/ORB_EA_research_100pct.mq5"
    research.write_bytes(changed)
    diff = "".join(difflib.unified_diff(source_bytes.decode("utf-8-sig").splitlines(True),
                                      changed.decode("utf-8-sig").splitlines(True),
                                      fromfile="verified/ORB_EA.mq5", tofile="research/ORB_EA_research_100pct.mq5"))
    (ROOT / "ILLUSTRATION_ONLY_source.diff").write_text(LABEL + "\n\n" + diff, encoding="utf-8")
    cases = []
    for level in LEVELS:
        for symbol in SYMBOLS:
            folder = run_folder(level, symbol)
            folder.mkdir(parents=True, exist_ok=False)
            if level == "100":
                (folder / "ILLUSTRATION_ONLY.txt").write_text(LABEL + "\n", encoding="utf-8")
            old_bytes = (FROZEN_SETS / f"ORB_{symbol}_DEMO.set").read_bytes()
            old = old_bytes.decode("utf-16")
            a = inputs(old)
            if len(a) != 76 or a["InpRiskPercent"] != "0.5" or a["InpVerbosity"] != "2":
                raise RuntimeError("Frozen preset identity/input count unexpected")
            new_bytes = old_bytes.replace("InpRiskPercent=0.5".encode("utf-16-le"),
                                          ("InpRiskPercent=" + level).encode("utf-16-le"))
            new = new_bytes.decode("utf-16")
            b = inputs(new)
            differences = {k: {"before": a.get(k), "after": b.get(k)} for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
            if set(differences) != (set() if level == "0.5" else {"InpRiskPercent"}):
                raise RuntimeError("Unexpected preset change")
            preset = f"risk_{level.replace('.', 'p')}_{symbol}.set"
            (folder / preset).write_bytes(new_bytes)
            copy(folder / preset, TERMINAL / "MQL5/Profiles/Tester" / preset)
            (folder / "tester.ini").write_text(settings_config(level, symbol, preset), encoding="utf-16")
            save(folder / "input_diff.json", {"input_count": len(b), "changes": differences,
                                               "frozen_sha256": digest(FROZEN_SETS / f"ORB_{symbol}_DEMO.set"),
                                               "research_preset_sha256": digest(folder / preset)})
            cases.append({"risk_pct": level, "symbol": symbol, "folder": str(folder), "preset": preset})
    prereg = f"""# Risk study registration

Registered UTC: {stamp()}

Research only. No demo or live changes. The user expanded the single 100% illustration to one each on EURUSD, GBPUSD and USDJPY.

12 frozen-binary cases: 0.5%, 1%, 2%, 5% x EURUSD/GBPUSD/USDJPY. Three separate {LABEL} cases use the frozen source with only its input ceiling raised from 5 to 100. Deposit $1,000 per native single-symbol run; M5; real ticks; 22 July-20 October 2026 inclusive; tester ToDate 21 October exclusive; leverage 1:1000; verbosity 2; no optimization, forward mode or tuning.

All 76 frozen inputs are retained except risk percentage. In particular daily guard remains 2%, EMA on, entry cap 1, consecutive-loss halt 3. The guard may close a position before its hard SL; it is not disabled for the illustration. Three single-symbol runs are not a native shared-account portfolio test.

Report native per-pair and per-level results, guard closures, net/profit factor/drawdown/worst day/losing streak, and distinguish evidence from unavailable measurements. Do not infer an edge. Existing audit defects are code defects, including paths in the frozen source; no fixes are authorized here.

Monte Carlo: 10,000 paths, 100 closed trades, fixed seed 20261112. Resample full calendar-week blocks of chronological trade returns with replacement. Preserve within-week ordering; truncate the last block to 100 trades. Include zero-trade weeks in the draw, but require a nonempty source set. Drawdown is measured from the running realized-equity peak including the initial $1,000, at thresholds >=25%, >=50%, and >=100%. Absorb a path at zero if an observed return is <=-100%. Report per-symbol estimates; any pooled basket estimate must be labeled hypothetical and preserve same-week cross-symbol ordering. Empirical resampling omits unseen tail events, does not replay ticks/guards under alternate capital paths, and cannot prove an edge or safety. A zero estimated ruin frequency does not establish zero real ruin probability.

Resource guard: sequential tests only; pause before a launch or terminate only the research process on a storage error or free space below 2 GiB. Do not delete user files, touch the demo process or clear logs. The older 20 GiB host reserve remains unmet; the research setup copies only 2025/2026 bars and Jul-Oct 2026 ticks rather than the full broker history.
"""
    (ROOT / "PREREGISTRATION.md").write_text(prereg, encoding="utf-8")
    save(ROOT / "preregistration_hash.json", {"registered_UTC": stamp(), "sha256": digest(ROOT / "PREREGISTRATION.md")})
    save(ROOT / "prepared.json", {"prepared_UTC": stamp(), "frozen_identity": identity,
                                  "research_source_sha256": digest(research), "cases": cases,
                                  "history_copied_bytes": sum(p["bytes"] for p in copied_history),
                                  "skipped_locked_history": skipped_history,
                                  "free_bytes_after": shutil.disk_usage(ROOT).free})
    print(json.dumps({"prepared_cases": len(cases), "free_GiB": shutil.disk_usage(ROOT).free / 1024**3,
                      "research_directory": str(TERMINAL)}, indent=2), flush=True)


def compile_illustration():
    source = TERMINAL / "MQL5/Experts/ORB_EA_research_100pct.mq5"
    executable = source.with_suffix(".ex5")
    if executable.exists():
        raise RuntimeError("Research binary already exists; refusing unrecorded rebuild")
    log = ROOT / "ILLUSTRATION_ONLY_compile.log"
    args = [str(TERMINAL / "MetaEditor64.exe"), "/portable", f"/compile:{source}",
            f"/inc:{TERMINAL / 'MQL5'}", f"/log:{log}"]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    process = subprocess.Popen(args, cwd=str(TERMINAL), startupinfo=startup)
    process.wait(timeout=120)
    if not log.exists():
        raise RuntimeError("Missing research compile log")
    raw = log.read_bytes()
    text = raw.decode("utf-16" if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else "utf-8-sig", errors="replace")
    if "0 errors, 0 warnings" not in text or not executable.exists():
        raise RuntimeError("Research compilation did not produce 0 errors, 0 warnings")
    save(ROOT / "ILLUSTRATION_ONLY_build.json", {"label": LABEL, "compiled_UTC": stamp(),
                                               "args": args, "source_sha256": digest(source),
                                               "binary_sha256": digest(executable), "bytes": executable.stat().st_size})
    print(LABEL + ": compiled with 0 errors, 0 warnings", flush=True)


def read_log(path):
    raw = path.read_bytes()
    return raw.decode("utf-16" if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else "utf-16-le", errors="replace")


def native_logs():
    return [p for p in TERMINAL.rglob("*.log") if "logs" in p.parts and p.name != "metaeditor.log"]


def run_case(level, symbol):
    level, symbol = str(level), str(symbol)
    if level not in LEVELS or symbol not in SYMBOLS:
        raise RuntimeError("Case not registered")
    folder = run_folder(level, symbol)
    if (folder / "launch.json").exists():
        raise RuntimeError("Case already launched; preserve evidence and inspect instead of rerunning")
    disk_check()
    verify(ROOT / "PREREGISTRATION.md", json.loads((ROOT / "preregistration_hash.json").read_text())["sha256"])
    verify(TERMINAL / "MQL5/Experts/ORB_EA.ex5", EXPECTED["ORB_EA.ex5"])
    running = [p for p in processes() if p.get("exe") and Path(p["exe"]).resolve() == EXE.resolve()]
    if running:
        raise RuntimeError("Research terminal already running; no second launch")
    # The frozen run-window restriction also remains in force for this research.
    broker = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)
    if broker.weekday() < 5 and 8 <= broker.hour < 17:
        raise RuntimeError("Weekday server session is active; research launch deferred")
    initial_logs = {str(p): p.stat().st_size for p in native_logs()}
    save(folder / "log_offsets.json", initial_logs)
    command = [str(EXE), "/portable", "/skipupdate", f"/config:{folder / 'tester.ini'}"]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    process = subprocess.Popen(command, cwd=str(TERMINAL), startupinfo=startup)
    save(folder / "launch.json", {"started_UTC": stamp(), "pid": process.pid, "command": command,
                                 "label": LABEL if level == "100" else "FROZEN RISK-SCALING RESEARCH"})
    print(f"Launched research only: {symbol} risk={level}% pid={process.pid}", flush=True)
    start = time.monotonic()
    state = "running"
    while process.poll() is None:
        if time.monotonic() - start > 1800:
            state = "timeout"
            break
        if shutil.disk_usage(ROOT).free < FLOOR_BYTES:
            state = "storage_floor"
            break
        time.sleep(2)
    if state != "running":
        # Only the process launched above and its children; never the installed terminal.
        proc = psutil.Process(process.pid)
        for child in proc.children(recursive=True):
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                pass
        proc.terminate()
    else:
        state = "exited"
    log_dir = folder / "native_logs"
    log_dir.mkdir(exist_ok=True)
    full = []
    for path in native_logs():
        offset = initial_logs.get(str(path), 0)
        if path.stat().st_size <= offset:
            continue
        raw = path.read_bytes()[offset:]
        text = raw.decode("utf-16-le", errors="replace").lstrip("\ufeff")
        relative = path.relative_to(TERMINAL)
        name = "__".join(relative.parts)
        (log_dir / (name + ".txt")).write_text(text, encoding="utf-8")
        full.append(text)
    collected = "\n".join(full)
    (folder / "EA_Journal.txt").write_text("\n".join(line for line in collected.splitlines()
                                                       if "ORB_EA" in line) + "\n", encoding="utf-8")
    report = folder / "report.htm"
    save(folder / "completion.json", {"finished_UTC": stamp(), "state": state,
                                     "elapsed_seconds": time.monotonic() - start,
                                     "report_exists": report.exists(), "free_bytes": shutil.disk_usage(ROOT).free,
                                     "test_passed_in_research_logs": "Test passed" in collected,
                                     "returncode": process.poll()})
    print(json.dumps(json.loads((folder / "completion.json").read_text())), flush=True)
    if state != "exited" or not report.exists():
        raise RuntimeError("Research case incomplete; inspect retained evidence, do not change inputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "compile", "run", "status"])
    parser.add_argument("level", nargs="?")
    parser.add_argument("symbol", nargs="?")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "compile":
        compile_illustration()
    elif args.action == "run":
        run_case(args.level, args.symbol)
    else:
        print(json.dumps({"processes": processes(), "free_bytes": shutil.disk_usage(ROOT).free,
                          "completions": [str(p.relative_to(ROOT)) for p in ROOT.rglob("completion.json")]}, indent=2))


if __name__ == "__main__":
    main()
