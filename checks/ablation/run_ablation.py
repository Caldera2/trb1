"""Run the registered MT5 ablation only in the portable research terminal."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
TERMINAL = PROJECT / "checks/risk_study/research_terminal"
EXE = TERMINAL / "terminal64.exe"
V103_ARCHIVE = PROJECT / "checks/archive/v103_v104_20261113"
V104 = PROJECT / "checks/margin_entry_100/2026-11-12"
FROZEN_PRESETS = PROJECT / "checks/demo_package/settings"
STEP0 = V104 / "backtests"
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
STEPS = (
    ("step1_sizing", "ORB_EA_Margin", {"InpSizing": "0", "InpRiskPercent": "0.5"}),
    ("step2_entry_cap", "ORB_EA_Margin", {"InpMaxTrades": "1"}),
    ("step3_daily_limit", "ORB_EA_Margin", {"InpMaxDailyLoss": "2.0"}),
    ("step4_time_exit", "ORB_EA_Margin", {"InpHoldLosingToSL": "false"}),
    ("step5_ema", "ORB_EA_Margin", {"InpEMAFilter": "true"}),
    ("step6_frozen_control", "ORB_EA", None),
)
EXPECTED = {
    "ORB_EA_Margin.ex5": "1853beb69c66949c82b734bf3de85beaabbb224b6f4857cbfbf32f574d2e742e",
    "ORB_EA_Margin.mq5": "f2c85e70e8bcfae1c113f5de5aa23d76103d3386d4baa160c0030b46d74ce1a0",
    "ORB_EA.ex5": "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27",
    "ORB_EA.mq5": "1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837",
    "v103_ex5": "9c1fa3b22639889d3933626498cba0a6bb414688b54a99a2176dc96765b76256",
    "v103_mq5": "3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6",
}
LIVE_EXE = Path(r"C:\Program Files\MetaTrader 5\terminal64.exe")
DISK_FLOOR = 2 * 1024**3


def stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read_set(path: Path) -> tuple[str, dict[str, str]]:
    raw = path.read_bytes()
    text = raw.decode("utf-16")
    values = {}
    for line in text.splitlines():
        if line and not line.startswith(";") and "=" in line:
            k, v = line.split("=", 1)
            values[k] = v.split("||", 1)[0]
    return text, values


def set_value(text: str, key: str, value: str) -> str:
    out, found = [], 0
    for line in text.splitlines():
        if line.startswith(key + "="):
            rhs = line.split("=", 1)[1]
            tail = "||" + rhs.split("||", 1)[1] if "||" in rhs else ""
            line = f"{key}={value}{tail}"
            found += 1
        out.append(line)
    if found != 1:
        raise RuntimeError(f"Expected one {key} in preset, found {found}")
    return "\r\n".join(out) + "\r\n"


def file_inputs(path: Path) -> dict[str, str]:
    return read_set(path)[1]


def current_terminal_processes():
    result = []
    for p in psutil.process_iter(["pid", "name", "exe", "create_time"]):
        try:
            if (p.info["name"] or "").lower() == "terminal64.exe":
                result.append(p.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return result


def live_terminal_snapshot() -> list[dict]:
    return [p for p in current_terminal_processes()
            if p.get("exe") and Path(p["exe"]).resolve() == LIVE_EXE.resolve()]


def verify(path: Path, expected: str) -> str:
    actual = digest(path)
    if actual.lower() != expected.lower():
        raise RuntimeError(f"Hash mismatch: {path}: {actual}")
    return actual


def step_folder(step: str, symbol: str) -> Path:
    return HERE / step / symbol


def config_text(symbol: str, expert: str, preset: str, report_path: Path) -> str:
    report_rel = os.path.relpath(report_path.resolve(), TERMINAL.resolve()).replace("/", "\\")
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
Expert={expert}.ex5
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
Report={report_rel}
ReplaceReport=0
ShutdownTerminal=1
"""


def prepare() -> None:
    if (HERE / "prepared.json").exists():
        raise RuntimeError("Ablation already prepared; refusing to overwrite registered inputs")
    for name, expected in [("ORB_EA_Margin.ex5", EXPECTED["ORB_EA_Margin.ex5"]),
                           ("ORB_EA_Margin.mq5", EXPECTED["ORB_EA_Margin.mq5"]),
                           ("ORB_EA.ex5", EXPECTED["ORB_EA.ex5"]),
                           ("ORB_EA.mq5", EXPECTED["ORB_EA.mq5"]),
                           ("ORB_Common.mqh", "e72d408f9f50b2ce989fa5e03064a542022cf1f26a7d2d2a30ccc15dc43ac81c"),
                           ("ORB_Sizing.mqh", "0d7ce3723d94f77522266148751bb6b3480f94fa3e38c76878b01480690842be")]:
        path = (TERMINAL / "MQL5/Include" / name) if name.endswith(".mqh") else (TERMINAL / "MQL5/Experts" / name)
        verify(path, expected)

    live_before = live_terminal_snapshot()
    if len(live_before) != 1:
        raise RuntimeError(f"Expected the existing live terminal PID exactly once; observed {live_before}")
    if any(Path(p.get("exe", "")).resolve() == EXE.resolve() for p in current_terminal_processes()):
        raise RuntimeError("Research terminal is already running; stop before launch")
    if shutil.disk_usage(HERE).free < DISK_FLOOR:
        raise RuntimeError("Research paused: less than 2 GiB free; no cleanup performed")
    if digest(HERE / "PREREGISTRATION.md") != json.loads((HERE / "preregistration_hash.json").read_text())["sha256"]:
        raise RuntimeError("Preregistration hash mismatch")

    # Add the labelled v1.03 artifacts to the research terminal without overwriting
    # the frozen v1.00 name used by the control run.
    alias_sources = [(V103_ARCHIVE / "ORB_EA.ex5", TERMINAL / "MQL5/Experts/ORB_EA_v103.ex5", EXPECTED["v103_ex5"]),
                     (V103_ARCHIVE / "ORB_EA.mq5", TERMINAL / "MQL5/Experts/ORB_EA_v103.mq5", EXPECTED["v103_mq5"])]
    for src, dst, expected in alias_sources:
        verify(src, expected)
        if dst.exists():
            verify(dst, expected)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            verify(dst, expected)

    build_manifest = {
        "v1.00_frozen_control": {"expert": "ORB_EA.ex5", "source_sha256": EXPECTED["ORB_EA.mq5"],
                                 "binary_sha256": EXPECTED["ORB_EA.ex5"], "bytes": (TERMINAL / "MQL5/Experts/ORB_EA.ex5").stat().st_size},
        "v1.03_inventory_only": {"expert": "ORB_EA_v103.ex5", "source_sha256": EXPECTED["v103_mq5"],
                                 "binary_sha256": EXPECTED["v103_ex5"], "bytes": (TERMINAL / "MQL5/Experts/ORB_EA_v103.ex5").stat().st_size},
        "v1.04_as_deployed": {"expert": "ORB_EA_Margin.ex5", "source_sha256": EXPECTED["ORB_EA_Margin.mq5"],
                              "binary_sha256": EXPECTED["ORB_EA_Margin.ex5"], "bytes": (TERMINAL / "MQL5/Experts/ORB_EA_Margin.ex5").stat().st_size},
    }
    save(HERE / "build_manifest.json", build_manifest)

    # Step 0 is reused only after verifying its exact native settings and report.
    reused = {"description": "Previously completed exact v1.04-as-deployed native runs; evidence remains in its original folder.",
              "source_folder": str(STEP0), "symbols": {}}
    sys.path.insert(0, str(PROJECT / "checks/risk_study"))
    import analyze as report_tools
    for symbol in SYMBOLS:
        folder = STEP0 / symbol
        report = folder / "report.htm"
        expected_json = json.loads((folder / "expected_inputs.json").read_text())
        fields, _, _ = report_tools.parsed_report(report)
        if fields.get("Expert") != "ORB_EA_Margin" or report_tools.number(fields.get("Initial Deposit", "0")) != 1000:
            raise RuntimeError(f"Step 0 report identity mismatch for {symbol}")
        if fields.get("History Quality") != "100% real ticks":
            raise RuntimeError(f"Step 0 lacks 100% real ticks for {symbol}: {fields.get('History Quality')}")
        actual = fields["_native_inputs"]
        diffs = {k: {"expected": expected_json.get(k), "actual": actual.get(k)}
                 for k in expected_json.keys() | actual.keys() if not same(expected_json.get(k), actual.get(k))}
        if diffs or len(actual) != 78:
            raise RuntimeError(f"Step 0 input mismatch for {symbol}: {diffs}")
        reused["symbols"][symbol] = {"report": str(report), "report_sha256": digest(report),
                                      "preset": str(folder / f"margin100_{symbol}.set"),
                                      "preset_sha256": digest(folder / f"margin100_{symbol}.set"),
                                      "completion": json.loads((folder / "completion.json").read_text()),
                                      "history_quality": fields["History Quality"], "native_input_count": len(actual)}
    save(HERE / "step0_reused.json", reused)

    expected_input_files = {}
    for symbol in SYMBOLS:
        source = V104 / "presets" / f"margin100_{symbol}.set"
        text, values = read_set(source)
        if len(values) != 78 or values.get("InpSizing") != "2" or values.get("InpEntryMargin") != "100.0":
            raise RuntimeError(f"Unexpected v1.04 deployed preset for {symbol}")
        if values.get("InpEMAFilter") != "false" or values.get("InpMaxDailyLoss") != "0.0" or values.get("InpMaxTrades") != "0" or values.get("InpHoldLosingToSL") != "true":
            raise RuntimeError(f"Step 0 user-state inputs mismatch for {symbol}")
        expected_input_files[symbol] = {"source": source, "base_text": text, "base_values": values}

    staged_changes = {
        "step1_sizing": {"InpSizing": "0", "InpRiskPercent": "0.5"},
        "step2_entry_cap": {"InpSizing": "0", "InpRiskPercent": "0.5", "InpMaxTrades": "1"},
        "step3_daily_limit": {"InpSizing": "0", "InpRiskPercent": "0.5", "InpMaxTrades": "1", "InpMaxDailyLoss": "2.0"},
        "step4_time_exit": {"InpSizing": "0", "InpRiskPercent": "0.5", "InpMaxTrades": "1", "InpMaxDailyLoss": "2.0", "InpHoldLosingToSL": "false"},
        "step5_ema": {"InpSizing": "0", "InpRiskPercent": "0.5", "InpMaxTrades": "1", "InpMaxDailyLoss": "2.0", "InpHoldLosingToSL": "false", "InpEMAFilter": "true"},
    }
    stage_inventory = []
    for symbol in SYMBOLS:
        prior = expected_input_files[symbol]["base_values"].copy()
        previous_name = "step0_v104_as_deployed"
        for step, expert, _ in STEPS:
            folder = step_folder(step, symbol)
            if folder.exists():
                raise RuntimeError(f"Refusing to overwrite existing case folder: {folder}")
            folder.mkdir(parents=True)
            if step == "step6_frozen_control":
                preset_source = FROZEN_PRESETS / f"ORB_{symbol}_DEMO.set"
                preset_text, values = read_set(preset_source)
                if len(values) != 76:
                    raise RuntimeError(f"Frozen control preset must contain 76 inputs: {symbol}")
                preset_name = preset_source.name
                (folder / preset_name).write_bytes(preset_source.read_bytes())
                changes = {k: {"before": None, "after": values.get(k)} for k in values}
            else:
                values = prior.copy()
                cumulative = staged_changes[step]
                for key, value in cumulative.items():
                    values[key] = value
                preset_name = f"{step}_{symbol}.set"
                preset_text = expected_input_files[symbol]["base_text"]
                for key, value in cumulative.items():
                    preset_text = set_value(preset_text, key, value)
                preset_path = folder / preset_name
                preset_path.write_bytes(preset_text.encode("utf-16"))
                changes = {k: {"before": prior.get(k), "after": values.get(k)}
                           for k in prior.keys() | values.keys() if prior.get(k) != values.get(k)}
                if step == "step1_sizing" and set(changes) != {"InpSizing", "InpRiskPercent"}:
                    raise RuntimeError("Step 1 must change sizing mode and risk percentage only")
                if step != "step1_sizing":
                    expected_new = set(cumulative) - set(staged_changes.get(previous_name, {}))
                    if set(changes) != expected_new:
                        raise RuntimeError(f"{step} changed {set(changes)}, expected only {expected_new}")
                prior = values.copy()
            case_preset = folder / preset_name
            if step == "step6_frozen_control":
                expected_input_files[symbol]["base_values"] = values
            shutil.copy2(case_preset, TERMINAL / "MQL5/Profiles/Tester" / preset_name)
            save(folder / "expected_inputs.json", values)
            save(folder / "input_diff.json", {"previous_stage": previous_name, "changes": changes,
                                               "input_count": len(values), "preset_sha256": digest(case_preset)})
            cfg = config_text(symbol, expert, preset_name, folder / "report.htm")
            (folder / "tester.ini").write_bytes(cfg.encode("utf-16"))
            stage_inventory.append({"stage": step, "symbol": symbol, "expert": expert,
                                    "folder": str(folder), "preset": str(case_preset),
                                    "preset_sha256": digest(case_preset), "inputs": len(values)})
            previous_name = step
    live_after = live_terminal_snapshot()
    if [p["pid"] for p in live_after] != [p["pid"] for p in live_before]:
        raise RuntimeError("Live terminal PID changed during research preparation")
    save(HERE / "prepared.json", {"prepared_UTC": stamp(), "live_terminal_pids": [p["pid"] for p in live_before],
                                  "builds": build_manifest, "step0_reused": reused,
                                  "new_cases": stage_inventory, "free_bytes": shutil.disk_usage(HERE).free,
                                  "terminal": str(TERMINAL)})
    print(f"Prepared 18 new cases; Step 0 verified/reused for all 3 symbols. Free GiB={shutil.disk_usage(HERE).free/1024**3:.2f}", flush=True)


def same(a, b) -> bool:
    if a == b:
        return True
    try:
        return float(a) == float(b)
    except (ValueError, TypeError):
        return False


def native_log_files() -> list[Path]:
    return [p for p in TERMINAL.rglob("*.log") if p.is_file() and "logs" in p.parts and "MetaEditor" not in str(p)]


def is_research_process_running() -> bool:
    for p in current_terminal_processes():
        if p.get("exe") and Path(p["exe"]).resolve() == EXE.resolve():
            return True
    return False


def close_idle_research_terminal() -> list[dict]:
    """Close only the detached portable research UI left by the native tester."""
    closed = []
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline"]):
        try:
            if (p.info["name"] or "").lower() != "terminal64.exe":
                continue
            if not p.info.get("exe") or Path(p.info["exe"]).resolve() != EXE.resolve():
                continue
            item = {"pid": p.info["pid"], "exe": p.info["exe"], "cmdline": p.info.get("cmdline"),
                    "action": "terminate idle isolated research terminal after native tester exit"}
            p.terminate()
            try:
                p.wait(timeout=8)
                item["closed"] = True
            except psutil.TimeoutExpired:
                p.kill()
                p.wait(timeout=5)
                item["closed"] = True
                item["forced"] = True
            closed.append(item)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if closed:
        time.sleep(1)
        if is_research_process_running():
            raise RuntimeError("A research terminal process remains after cleanup")
    return closed


def collect_case_logs(folder: Path, initial_logs: dict[str, int]) -> str:
    log_dir = folder / "native_logs"
    log_dir.mkdir(exist_ok=True)
    all_text = []
    for path in native_log_files():
        offset = initial_logs.get(str(path), 0)
        if path.stat().st_size <= offset:
            continue
        raw = path.read_bytes()[offset:]
        text = raw.decode("utf-16-le", errors="replace").lstrip("\ufeff")
        local_name = "__".join(path.relative_to(TERMINAL).parts)
        (log_dir / f"{local_name}.txt").write_text(text, encoding="utf-8")
        all_text.append(text)
    collected = "\n".join(all_text)
    (folder / "EA_Journal.txt").write_text("\n".join(line for line in collected.splitlines() if "ORB_EA" in line) + "\n", encoding="utf-8")
    return collected


def recover_completed_case(step: str, symbol: str) -> None:
    """Recover a tester-successful case if only terminal teardown was interrupted."""
    folder = step_folder(step, symbol)
    if (folder / "completion.json").exists():
        return
    if not (folder / "launch.json").exists() or not (folder / "report.htm").exists():
        raise RuntimeError(f"Cannot recover incomplete case: {folder}")
    offsets = json.loads((folder / "log_offsets.json").read_text())
    closed = close_idle_research_terminal()
    collected = collect_case_logs(folder, offsets)
    if "Test passed" not in collected or "test passed" not in collected.lower():
        raise RuntimeError(f"Native tester did not record a passed test for {step}/{symbol}")
    save(folder / "completion.json", {"finished_UTC": stamp(), "state": "exited", "recovered": True,
                                      "recovery_reason": "native test and report completed; wrapper stopped at research-terminal teardown check",
                                      "report_exists": True, "test_passed_in_research_logs": True,
                                      "returncode": None, "idle_research_terminal_closed": closed,
                                      "free_bytes": shutil.disk_usage(HERE).free})
    print(f"RECOVERED {step} {symbol}: native report and passed-test log verified", flush=True)


def guard_window() -> None:
    now_server = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)
    if now_server.weekday() < 5 and 8 <= now_server.hour < 17:
        raise RuntimeError(f"Research launch held during session window: server time {now_server:%Y-%m-%d %H:%M:%S}")


def run_case(step: str, symbol: str) -> None:
    folder = step_folder(step, symbol)
    if (folder / "completion.json").exists():
        return
    if (folder / "launch.json").exists():
        recover_completed_case(step, symbol)
        return
    if not folder.exists() or not (folder / "tester.ini").exists():
        raise RuntimeError(f"Case not prepared: {folder}")
    leftover = close_idle_research_terminal()
    if leftover:
        print(f"Closed prior detached research terminal process(es): {len(leftover)}", flush=True)
    guard_window()
    if shutil.disk_usage(HERE).free < DISK_FLOOR:
        raise RuntimeError("Research paused below 2 GiB free; no cleanup performed")
    if is_research_process_running():
        raise RuntimeError("Research terminal already running; refusing second launch")
    verify(TERMINAL / "MQL5/Experts/ORB_EA_Margin.ex5", EXPECTED["ORB_EA_Margin.ex5"])
    verify(TERMINAL / "MQL5/Experts/ORB_EA.ex5", EXPECTED["ORB_EA.ex5"])
    live_before = live_terminal_snapshot()
    expected_live = json.loads((HERE / "prepared.json").read_text())["live_terminal_pids"]
    if [p["pid"] for p in live_before] != expected_live:
        raise RuntimeError("Live terminal PID/state changed; research stopped")
    initial_logs = {str(p): p.stat().st_size for p in native_log_files()}
    save(folder / "log_offsets.json", initial_logs)
    command = [str(EXE), "/portable", "/skipupdate", f"/config:{folder / 'tester.ini'}"]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    started = stamp()
    proc = subprocess.Popen(command, cwd=str(TERMINAL), startupinfo=startup)
    save(folder / "launch.json", {"started_UTC": started, "pid": proc.pid, "command": command,
                                   "live_terminal_pids_before": expected_live, "tester_only": True})
    print(f"START {step} {symbol} pid={proc.pid}", flush=True)
    start = time.monotonic()
    while proc.poll() is None:
        if time.monotonic() - start > 1800:
            raise RuntimeError(f"Tester timeout for {step}/{symbol}; research process left for inspection")
        if shutil.disk_usage(HERE).free < DISK_FLOOR:
            raise RuntimeError(f"Disk floor reached during {step}/{symbol}; process left for inspection")
        time.sleep(2)
    elapsed = time.monotonic() - start
    closed_processes = close_idle_research_terminal()
    live_after = live_terminal_snapshot()
    if [p["pid"] for p in live_after] != expected_live:
        raise RuntimeError("Live terminal PID changed during research run")

    collected = collect_case_logs(folder, initial_logs)
    completion = {"finished_UTC": stamp(), "state": "exited", "elapsed_seconds": elapsed,
                  "report_exists": (folder / "report.htm").exists(), "free_bytes": shutil.disk_usage(HERE).free,
                  "test_passed_in_research_logs": "Test passed" in collected, "returncode": proc.returncode,
                  "live_terminal_pids_after": [p["pid"] for p in live_after],
                  "idle_research_terminal_closed": closed_processes}
    save(folder / "completion.json", completion)
    print(f"DONE {step} {symbol} elapsed={elapsed:.1f}s report={completion['report_exists']} freeGiB={completion['free_bytes']/1024**3:.2f}", flush=True)
    if proc.returncode != 0 or not completion["report_exists"] or not completion["test_passed_in_research_logs"]:
        raise RuntimeError(f"Tester output incomplete for {step}/{symbol}; retain evidence and stop")


def run_all() -> None:
    prereg = json.loads((HERE / "preregistration_hash.json").read_text())
    if digest(HERE / "PREREGISTRATION.md") != prereg["sha256"]:
        raise RuntimeError("Preregistration changed after preparation")
    status = []
    # Step 0 is an exact, hash-verified completed run and is intentionally not rerun.
    for step, _, _ in STEPS:
        for symbol in SYMBOLS:
            run_case(step, symbol)
            status.append({"stage": step, "symbol": symbol, "state": "complete"})
            save(HERE / "run_progress.json", {"updated_UTC": stamp(), "completed": status,
                                                "next": "see registered stage order", "free_bytes": shutil.disk_usage(HERE).free})
    print("All 18 new native runs completed; Step 0 reused with exact evidence.", flush=True)


def main() -> None:
    if not (HERE / "preregistration_hash.json").exists():
        save(HERE / "preregistration_hash.json", {"registered_UTC": stamp(), "sha256": digest(HERE / "PREREGISTRATION.md")})
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "prepare":
        prepare()
    elif action == "run":
        run_all()
    else:
        raise SystemExit("Usage: python run_ablation.py prepare|run")


if __name__ == "__main__":
    main()
