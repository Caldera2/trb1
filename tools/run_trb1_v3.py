"""Run TRB1 builds with real ticks in an existing portable MT5 research terminal."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[1]
PRESETS = ROOT / "checks/orb_v2_2026-12-07/presets"
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
PUBLISHED_PRESETS = ROOT / "checks/orb_v3/presets"


def read_preset(path: Path) -> dict[str, str]:
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return dict(line.split("=", 1) for line in raw.decode(encoding).splitlines()
                if "=" in line and not line.startswith(";"))


def research_input(symbol: str) -> dict[str, str]:
    inputs = read_preset(PRESETS / f"{symbol}_ALL_MODELS_RESEARCH.set")
    inputs.update(read_preset(PUBLISHED_PRESETS / f"{symbol}.set"))
    return inputs
PERIODS = {
    "smoke": ("2026.08.03", "2026.08.15"),
    "earlier": ("2026.02.02", "2026.03.02"),
    "development": ("2026.03.02", "2026.04.01"),
    "later": ("2026.07.22", "2026.10.21"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def processes(exe: Path) -> list[psutil.Process]:
    result = []
    for process in psutil.process_iter(["exe"]):
        if process.info["exe"] and Path(process.info["exe"]).resolve() == exe:
            result.append(process)
    return result


def tester_session(exe: Path, config: Path, report: Path, timeout: int) -> None:
    """Run and reap the owned portable launch, including any same-config relaunch."""
    if processes(exe):
        raise RuntimeError(f"The dedicated tester is already running: {exe}")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    expected = f"/config:{config}".casefold()
    launched_at = time.time()
    launch = subprocess.Popen([str(exe), "/portable", "/skipupdate", f"/config:{config}"],
                              cwd=exe.parent, startupinfo=startup)

    def owned_processes() -> list[psutil.Process]:
        owned = []
        for process in processes(exe):
            try:
                if process.pid == launch.pid and launch.poll() is None:
                    owned.append(process)
                elif process.create_time() >= launched_at - 1 and any(
                    arg.casefold() == expected for arg in process.cmdline()
                ):
                    owned.append(process)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return owned

    try:
        deadline = time.monotonic() + timeout
        inactive_since = None
        while time.monotonic() < deadline:
            if launch.poll() is None or owned_processes():
                inactive_since = None
            elif report.is_file():
                return
            else:
                inactive_since = inactive_since or time.monotonic()
                if time.monotonic() - inactive_since >= 6:
                    return
            time.sleep(1)
    finally:
        # Waiting for each shutdown avoids handing a failed run's terminal to the next case.
        for _ in range(2):
            owned = owned_processes()
            if not owned:
                break
            for process in owned:
                try:
                    process.terminate()
                except psutil.NoSuchProcess:
                    continue
            _, active = psutil.wait_procs(owned, timeout=6)
            for process in active:
                try:
                    process.kill()
                except psutil.NoSuchProcess:
                    continue
            psutil.wait_procs(active, timeout=4)
        if launch.poll() is None:
            launch.kill()
        launch.wait(timeout=5)
        if owned_processes():
            raise RuntimeError(f"Owned tester launch failed to exit for {config.parent.name}")


def agent_journals(terminal: Path, name: str) -> list[Path]:
    return list((terminal / "Tester").glob(f"Agent-*/MQL5/Files/TRB1_*{name}.csv"))


def audit_v3(case: Path, orders: list[dict], core: str, net: float) -> dict:
    with (case / "journal.csv").open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    positions = {row["position"]: row for row in rows if row["event"] == "closed"}
    signal_rows = [row for row in rows if row["event"] == "signal"]
    dispositions = Counter(row["status"] for row in signal_rows)
    tagged = {row["Order"]: row for row in orders if re.search(r"\|V\d+", row["Comment"])}
    # MT5 replaces the original setup comment with "expired [timestamp]".
    # The isolated V3 case has no other producer of entry orders.
    entries = dict(tagged)
    entries.update({row["Order"]: row for row in orders if row["Type"].endswith("limit")})
    if "" in dispositions:
        raise RuntimeError(f"An emitted candidate is missing a disposition: {case}")
    native_net = round(sum(float(row["net"]) for row in positions.values()), 2)
    if abs(native_net-net)>0.011:
        raise RuntimeError(f"Attributed position ledger differs from native P&L: {case}")
    if len({row["Comment"].split("|V", 1)[1] for row in tagged.values()}) != len(tagged):
        raise RuntimeError(f"Duplicate setup submitted in {case}")
    stops = {}
    for ticket, row in entries.items():
        side = 1 if row["Type"].startswith("buy") else -1
        stop, target = (float(row[field] or 0) for field in ("S / L", "T / P"))
        if stop<=0 or target<=0 or side*(target-stop)<=0:
            raise RuntimeError(f"Missing or invalid protection on order {ticket} in {case}")
        stops[ticket] = (side, stop)
    improvements = 0
    for ticket, new_stop in re.findall(r"position modified \[#(\d+) [^\]]+? sl: ([\d.]+)", core):
        if ticket not in stops:
            continue
        side, last_stop = stops[ticket]
        new = float(new_stop)
        if side*(new-last_stop)<-1e-8:
            raise RuntimeError(f"A broker stop was widened on order {ticket} in {case}")
        stops[ticket] = (side, new)
        improvements += 1
    return {
        "closed_positions": len(positions),
        "protected_entry_orders": len(entries),
        "checked_stop_modifications": improvements,
        "partial_closes": sum(row["Comment"] == "ORB partial" or row["Comment"].startswith(("TRB1|P1|", "TRB1|P2|")) for row in orders),
        "pending_states": dict(Counter(row["State"] for row in entries.values() if row["Type"].endswith("limit"))),
        "strategy_names": sorted({row["strategy"] for row in signal_rows}),
        "dispositions": dict(dispositions),
    }


def native_run(args: argparse.Namespace, run: Path, symbol: str, arm: str,
               period: str, score: int | None = None) -> dict:
    terminal = args.terminal
    exe = terminal / "terminal64.exe"
    if terminal.name not in {"research_terminal", "trb1_v3_terminal"} or not exe.is_file():
        raise ValueError("Use a dedicated portable research_terminal or trb1_v3_terminal.")
    if processes(exe):
        raise RuntimeError(f"The portable terminal is already running: {exe}")
    alias = f"{run.name}_{symbol}_{period}_{arm}" + (f"_s{score}" if score is not None else "")
    case = run / alias
    case.mkdir()
    experts = terminal / "MQL5/Experts"
    presets = terminal / "MQL5/Profiles/Tester"
    for folder in (experts, presets, terminal / "MQL5/Profiles/Charts/V3Empty"):
        folder.mkdir(parents=True, exist_ok=True)
    expert = experts / f"{alias}.ex5"
    preset = presets / f"{alias}.set"
    if expert.exists() or preset.exists():
        raise FileExistsError(f"{alias} already exists in the portable terminal")
    shutil.copy2(args.baseline if arm in {"v105", "v105multi"} else args.candidate, expert)
    supplied = getattr(args, "full_input", None)
    if supplied is not None:
        inputs = dict(supplied)
    else:
        inputs = (research_input(symbol) if arm not in {"v105", "legacy", "v105multi"} else
                  read_preset(PRESETS / f"{symbol}_ALL_MODELS_RESEARCH.set"))
    inputs.update(InpPanel="false", InpVerbosity="0", InpAlerts="false", InpPush="false")
    if arm == "v105multi":
        inputs.update(InpEntryModel="3", InpEMAFilter="false")
    elif arm in {"v105", "legacy"}:
        inputs["InpEntryModel"] = "0"
    else:
        inputs.update(InpV3JournalRun=alias)
        if score is not None:
            inputs["InpV3Score"] = str(score)
        if arm in {"v3orb", "v3limits"}:
            for key in inputs:
                if key.startswith("InpMulti"):
                    inputs[key] = "false"
            if arm == "v3orb":
                inputs.update(InpMultiBaseline="true", InpV3AdvancedMask="0")
            else:
                # Exercise placement, fill, cancellation and management under
                # relaxed research gates, independently of the efficacy study.
                inputs.update(InpMultiFVG="true", InpMultiOrderBlock="true", InpMultiOTE="true",
                              InpV3AdvancedMask="96", InpV3Score="55", InpMaxTrades="0",
                              InpICTMinTargetR="0.5", InpV3SpreadRisk="0.5", InpVerbosity="1")
    inputs.update(getattr(args, "input_overrides", {}))
    preset.write_text("\n".join(f"{key}={value}" for key, value in inputs.items())+"\n", encoding="utf-16")
    shutil.copy2(preset, case / "inputs.set")
    start, end = PERIODS[period]
    report = case / "report.htm"
    relative_report = os.path.relpath(report, terminal)
    login = f"Login={args.login}\n" if args.login else ""
    allow_tester_trade_api = "1" if getattr(args, "tester_trade_api", False) else "0"
    config = case / "tester.ini"
    config.write_text(
        f"""[Common]
{login}Server={args.server}
NewsEnable=0
KeepPrivate=1
[Charts]
ProfileLast=V3Empty
[Experts]
AllowLiveTrading={allow_tester_trade_api}
AllowDllImport=0
Enabled=1
Account=1
Profile=1
[Tester]
Expert={expert.name}
ExpertParameters={preset.name}
Symbol={symbol}
Period=M5
Model=4
ExecutionMode={getattr(args, "delay_ms", 250)}
Optimization=0
FromDate={start}
ToDate={end}
ForwardMode=0
Deposit=993
Currency=USD
Leverage=1:1000
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Report={relative_report}
ReplaceReport=0
ShutdownTerminal=1
""", encoding="ascii",
    )
    print(f"START {alias}", flush=True)
    tester = terminal / "Tester"

    def log_files():
        return sorted([*tester.glob("logs/*.log"), *tester.glob("Agent-*/logs/*.log")])

    logs = {path: path.stat().st_size for path in log_files()}
    tester_session(exe, config, report, args.timeout)
    for journal in agent_journals(terminal, alias):
        shutil.copy2(journal, case / "journal.csv")
    log_text = {"terminal": [], "agent": []}
    for path in log_files():
        with path.open("rb") as stream:
            stream.seek(logs.get(path, 0))
            content = stream.read()
        if content:
            kind = "terminal" if path.parent == tester / "logs" else "agent"
            log_text[kind].append(content.decode("utf-16-le", errors="replace").lstrip("\ufeff"))
    if log_text["terminal"] or log_text["agent"]:
        (case / "agent.log").write_text("\n".join(log_text["terminal"] or log_text["agent"]), encoding="utf-8")
    if not report.is_file():
        raise RuntimeError(f"MT5 did not produce a report for {alias}. Inspect the portable tester logs.")
    result = collect_native_report(case,expert,symbol,arm,period,score)
    serializable = {key: value for key, value in result.items() if key not in {"orders", "deals"}}
    print("DONE "+json.dumps(serializable), flush=True)
    return result


def collect_native_report(case: Path, expert: Path, symbol: str, arm: str, period: str,
                          score: int | None = None) -> dict:
    sys.path.insert(0, str(ROOT / "checks/risk_study"))
    from analyze import parsed_report
    fields, orders, deals = parsed_report(case / "report.htm")
    core = (case / "agent.log").read_text(encoding="utf-8") if (case / "agent.log").exists() else ""
    selected_fields = ("History Quality", "Bars", "Ticks", "Total Trades", "Total Net Profit",
                       "Profit Factor", "Expected Payoff", "Equity Drawdown Maximal")
    money = fields.get("Total Net Profit", "0")
    result = dict(symbol=symbol, arm=arm, period=period, score=score, folders=str(case),
                  binary_sha256=digest(expert), properties={key: fields.get(key) for key in selected_fields},
                  real_ticks=fields.get("History Quality")=="100% real ticks", net=float(re.sub(r"[^\d.-]", "", money)),
                  trades=int(fields.get("Total Trades", "0").replace(" ", "")), orders=orders, deals=deals)
    if not result["real_ticks"] or not int((result["properties"]["Ticks"] or "0").replace(" ","")):
        quality=result["properties"]["History Quality"] or "unreported quality"
        raise RuntimeError(f"Real-tick execution was not verified for {case.name} ({quality})")
    if arm.startswith("v3"):
        if not (case / "journal.csv").is_file():
            raise RuntimeError(f"V3 strategy journal is missing for {case.name}")
        result["audit"] = audit_v3(case, orders, core, result["net"])
    return result


def exact_regression(old: dict, legacy: dict) -> bool:
    return all(old[key] == legacy[key] for key in ("orders", "deals"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terminal", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--login", type=int)
    parser.add_argument("--server", default="Headway-Demo")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--symbols", nargs="+", choices=SYMBOLS, default=SYMBOLS)
    parser.add_argument("--period", choices=PERIODS, default="smoke")
    parser.add_argument("--arms", nargs="+", choices=("v105", "legacy", "v105multi", "v3orb", "v3limits", "v3"),
                        default=("v105", "legacy", "v3"))
    parser.add_argument("--walk-forward", action="store_true")
    args = parser.parse_args()
    for attr in ("terminal", "baseline", "candidate", "output"):
        setattr(args, attr, getattr(args, attr).resolve())
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,28}", args.output.name):
        parser.error("The output directory name must be a simple run label up to 28 characters.")
    args.output.mkdir(parents=True)
    results = {"cases": [], "regressions": [], "folds": []}
    scored = {}

    def save() -> None:
        (args.output / "results.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")

    def run(symbol: str, arm: str, period: str, score: int | None = None) -> dict:
        key = (symbol, arm, period, 65 if arm == "v3" and score is None else score)
        if key not in scored:
            case = native_run(args, args.output, *key)
            scored[key] = case
            results["cases"].append({k: v for k, v in case.items() if k not in {"orders", "deals"}})
            save()
        return scored[key]

    for symbol in args.symbols:
        batch = {arm: run(symbol, arm, args.period) for arm in args.arms}
        if "v105" in batch and "legacy" in batch:
            identical = exact_regression(batch["v105"], batch["legacy"])
            results["regressions"].append(dict(symbol=symbol, period=args.period, identical=identical))
            save()
            if not identical:
                raise RuntimeError(f"Baseline orders or deals diverged for {symbol}")
        if args.walk_forward:
            for train, test in (("earlier", "development"), ("development", "later")):
                candidates = [run(symbol, "v3", train, score) for score in (60, 65, 70)]
                eligible = [item for item in candidates if item["audit"]["closed_positions"] >= 15]
                selected = max(eligible, key=lambda item: (item["net"]/item["audit"]["closed_positions"],
                                                           item["audit"]["closed_positions"], -abs(item["score"]-65)))["score"] if eligible else 65
                check = run(symbol, "v3", test, selected)
                results["folds"].append(dict(symbol=symbol, train=train, test=test, score=selected,
                                              eligible=len(eligible), test_net=check["net"],
                                              test_positions=check["audit"]["closed_positions"], test_case=check["folders"]))
                save()


if __name__ == "__main__":
    main()
