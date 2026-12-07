"""Run registered pre-holdout V3.1 research with Headway real ticks."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET

from run_trb1_v3 import ROOT, SYMBOLS, PERIODS, digest, native_run, processes, research_input, stop_tester_launch

CHECKS = ROOT / "checks/orb_v31"
MODELS = ("ORB", "Momentum", "Retest", "Continuation", "FVG", "OrderBlock", "OTE", "SweepMSS",
          "SilverBullet", "IFVG", "Breaker", "PowerOfThree", "SMT", "Judas", "TurtleSoup",
          "MMBM", "MMSM", "BPR", "VolumeImbalance", "RejectionBlock", "MitigationBlock")
TREATMENTS = (["combined"] + [f"only_{model}" for model in MODELS] +
              [f"omit_{model}" for model in MODELS] +
              ["legacy_management", "legacy_entries", "legacy_both", "stagnation_off",
               "stagnation_double", "stagnation_progress_050", "limit_near", "limit_far",
               "limit_confirmation", "limit_expiry_half", "limit_expiry_double", "trend_only",
               "range_only", "pullback_only", "reversal_only", "opening_only", "score_observation",
               "fixed_milestones"])


def save(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def optimization_rows(path: Path, input_key: str = "InpV31ResearchCase") -> dict[int, dict]:
    tree = ET.parse(path)
    rows = [[cell.text or "" for cell in row.findall("./{*}Cell/{*}Data")]
            for row in tree.findall(".//{*}Worksheet/{*}Table/{*}Row")]
    header = rows[0]
    return {int(item[input_key]): item for row in rows[1:]
            if len(row) == len(header) and (item := dict(zip(header, row)))}


def journal_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=";"))


def optimization_audit(folder: Path, path: Path, case: int, row: dict, treatment: str) -> dict:
    journal = folder / f"case_{case:02d}.csv"
    shutil.copy2(path, journal)
    data = journal_rows(journal)
    closed = {item["position"]: item for item in data if item["event"] == "closed"}
    signals = [item for item in data if item["event"] == "signal"]
    pending = [item for item in data if item["event"] == "pending_result"]
    milestones = [item for item in data if item["event"] == "milestones"]
    difference = round(sum(float(item["net"]) for item in closed.values()) - float(row["Profit"]), 2)
    feasible = sum(0 < float(x["first_r"]) < float(x["second_r"]) < float(x["trail_r"]) <
                   (float(x["target"]) - float(x["entry"])) / (float(x["entry"]) - float(x["stop"]))
                   for x in milestones if float(x["entry"]) != float(x["stop"]))
    return {"native": row, "case": case, "treatment": treatment,
            "positions": len(closed), "ledger_difference": difference,
            "candidates": len(signals), "signal_status": dict(Counter(item["status"] for item in signals)),
            "pending_outcomes": dict(Counter((item["status"] + ":" + item["exit_reason"]).rstrip(":")
                                             for item in pending)),
            "milestones": len(milestones), "feasible_milestones": feasible,
            "journal": journal.name}


def collect_optimization(folder: Path, terminal: Path, alias: str, treatments: list[str],
                         input_key: str) -> list[dict]:
    rows = optimization_rows(folder / "report.xml", input_key)
    journals = {}
    for journal in (terminal / "Tester").glob(f"Agent-*/MQL5/Files/*{alias}_p*.csv"):
        match = re.search(r"_p(\d+)\.csv$", journal.name)
        if match:
            case = int(match[1])
            if case in journals:
                raise RuntimeError(f"Duplicate agent journals for {alias} treatment {case}")
            journals[case] = journal
    results = []
    for case, treatment in enumerate(treatments):
        if case in rows and case in journals:
            results.append(optimization_audit(folder, journals[case], case, rows[case], treatment))
        else:
            results.append({"case": case, "treatment": treatment,
                            "native": rows.get(case), "error": "Native row or journal unavailable"})
    return results


def optimize(args: argparse.Namespace, symbol: str, folder: Path, *, treatments: list[str] = TREATMENTS,
             input_key: str = "InpV31ResearchCase", window: tuple[str, str] = PERIODS["development"],
             inputs: dict[str, str] | None = None) -> list[dict]:
    terminal = args.terminal
    executable = terminal / "terminal64.exe"
    if processes(executable):
        raise RuntimeError("The dedicated portable terminal is active")
    alias = f"{args.output.name}_{folder.name}"
    folder.mkdir(exist_ok=True)
    profile = terminal / "MQL5/Profiles/Charts/V3Empty"
    profile.mkdir(parents=True, exist_ok=True)
    experts = terminal / "MQL5/Experts"
    presets = terminal / "MQL5/Profiles/Tester"
    experts.mkdir(parents=True, exist_ok=True)
    presets.mkdir(parents=True, exist_ok=True)
    expert = experts / f"{alias}.ex5"
    preset = presets / f"{alias}.set"
    report = folder / "report.xml"
    if expert.exists() or preset.exists():
        raise RuntimeError(f"Existing tester alias for {symbol}")
    shutil.copy2(args.candidate, expert)
    inputs = dict(inputs) if inputs is not None else research_input(symbol)
    inputs.update(InpPanel="false", InpVerbosity="0", InpV3JournalRun=alias, InpV31Excursions="true")
    inputs[input_key] = f"0||0||1||{len(treatments)-1}||Y"
    preset.write_text("\n".join(f"{key}={value}" for key, value in inputs.items())+"\n", encoding="utf-16")
    shutil.copy2(preset, folder / "inputs.set")
    config = folder / "tester.ini"
    start, end = window
    login = f"Login={args.login}\n" if args.login else ""
    relative_report = os.path.relpath(report, terminal)
    config.write_text(f"""[Common]
{login}Server={args.server}
KeepPrivate=1
NewsEnable=0
[Charts]
ProfileLast=V3Empty
[Experts]
Enabled=1
AllowLiveTrading=0
AllowDllImport=0
Account=1
Profile=1
[Tester]
Expert={expert.name}
ExpertParameters={preset.name}
Symbol={symbol}
Period=M5
Model=4
ExecutionMode=250
Optimization=1
OptimizationCriterion=0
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
""", encoding="ascii")
    def log_files() -> list[Path]:
        tester = terminal / "Tester"
        return list((tester / "logs").glob("*.log")) + list(tester.glob("Agent-*/logs/*.log"))

    starts = {file: file.stat().st_size for file in log_files()}
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    print(f"START {symbol} matrix ({len(treatments)} treatments)", flush=True)
    with subprocess.Popen([str(executable), "/portable", "/skipupdate", f"/config:{config}"],
                          cwd=terminal,startupinfo=startup) as launch:
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            if report.is_file() and not processes(executable):
                break
            time.sleep(2)
        else:
            stop_tester_launch(executable, config, launch)
    lines = []
    for path in sorted(log_files()):
        with path.open("rb") as stream:
            stream.seek(starts.get(path, 0))
            lines.extend(stream.read().decode("utf-16-le", errors="replace").strip("\ufeff").splitlines())
    relevant = [line for line in lines if any(phrase in line.lower() for phrase in
                ("real ticks", "history ticks synchronized", "tick discrepancy", "errors",
                 "optimization", "finished"))]
    (folder/"coverage.log").write_text("\n".join(relevant)+"\n", encoding="utf-8")
    if not report.is_file():
        raise RuntimeError("The tester did not export its optimization report")
    study = collect_optimization(folder, terminal, alias, treatments, input_key)
    if not any("real ticks" in line.lower() or "history ticks synchronized" in line.lower() for line in relevant):
        for case in study:
            case["coverage_warning"]="No real-tick evidence in the terminal tester log"
    print(f"DONE {symbol} matrix {sum('error' not in case for case in study)}/{len(treatments)}", flush=True)
    return study


def verified_blackouts() -> str:
    data = journal_csv(CHECKS / "verified_news.csv")
    return ";".join(f"{row['broker_start']}/{row['broker_end']}" for row in data)


def journal_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def plan(args: argparse.Namespace):
    if "portfolio" in args.suite:
        yield "EURUSD","smoke","portfolio_fixture",args.portfolio_bin,{"InpEntryModel":"0"}
    if "quality" in args.suite:
        for symbol in args.symbols:
            yield symbol,"development","v3_direct_real_ticks",args.candidate,{}
    if "recheck" in args.suite:
        for period in ("earlier", "development", "later"):
            scores = (65,) if period=="later" else (60,65,70)
            for score in scores:
                yield "USDJPY", period, f"v3_frozen_corrected_s{score}", args.frozen, {"InpV3Score":str(score)}
            if period=="development":
                yield "USDJPY", period, "v3_frozen_original_peer", args.frozen, {"InpV3SMTSymbol":"GBPUSD"}
    if "matched" in args.suite:
        for symbol in args.symbols:
            for ema in ("false","true"):
                for news in ("false","true"):
                    common={"InpCutoffA":"16:55","InpEMAFilter":ema,"InpNewsFilter":news}
                    if news=="true":
                        common["InpManualBlackouts"]=verified_blackouts()
                    yield symbol,"development",f"v3_ema{int(ema=='true')}_news{int(news=='true')}",args.candidate,common
            yield symbol,"smoke","v3_oos_score",args.candidate,{"InpV31ResearchCase":"59"}
    if "faults" in args.suite or "full_faults" in args.suite:
        for fault in (3,4):
            yield "GBPUSD","development",f"v3_fault_{fault}",args.candidate,{"InpV31Fault":str(fault)}
    if "faults" in args.suite:
        for fault in (5,6):
            yield "EURUSD","development",f"v3_fault_{fault}",args.candidate,{"InpV31Fault":str(fault)}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("terminal","output","candidate","frozen"):
        parser.add_argument(f"--{name}",type=Path,required=True)
    parser.add_argument("--portfolio-bin",type=Path)
    parser.add_argument("--login",type=int)
    parser.add_argument("--server",default="Headway-Demo")
    parser.add_argument("--timeout",type=int,default=480)
    parser.add_argument("--symbols",nargs="+",choices=SYMBOLS,default=SYMBOLS)
    parser.add_argument("--suite",nargs="+",choices=("matrix","matched","recheck","faults","quality","portfolio","full_faults"),
                        default=("matrix","matched","recheck","faults"))
    args=parser.parse_args()
    for name in ("terminal","output","candidate","frozen"):
        setattr(args,name,getattr(args,name).resolve())
    if "portfolio" in args.suite:
        if args.portfolio_bin is None or not args.portfolio_bin.is_file():
            parser.error("The portfolio suite requires the compiled test EA through --portfolio-bin.")
        args.portfolio_bin=args.portfolio_bin.resolve()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,20}",args.output.name):
        parser.error("Output directory name must be a fresh simple label of 1-20 characters.")
    if args.terminal.name!="trb1_v3_terminal":
        parser.error("Use the isolated portable trb1_v3_terminal.")
    args.output.mkdir(parents=True)
    results={"candidate":digest(args.candidate),"frozen":digest(args.frozen),"matrix":{},"runs":[],"errors":[]}
    if "matrix" in args.suite:
        for symbol in args.symbols:
            try:
                results["matrix"][symbol]=optimize(args,symbol,args.output/f"{symbol}_matrix")
            except (RuntimeError,OSError,ValueError,ET.ParseError) as error:
                results["errors"].append({"experiment":f"{symbol}_matrix","error":str(error)})
            save(args.output/"study.json",results)
    for symbol,period,arm,binary,overrides in plan(args):
        try:
            config=argparse.Namespace(**vars(args))
            config.frozen,config.baseline=args.frozen,args.frozen
            config.candidate=binary
            config.input_overrides=overrides
            item=native_run(config,args.output,symbol,arm,period)
            folder=Path(item["folders"])
            if arm=="portfolio_fixture":
                agent=(folder/"agent.log").read_text(encoding="utf-8")
                result=re.search(r"TRB1_V31_PORTFOLIO checks=(\d+) failures=(\d+)",agent)
                if not result or int(result[2])!=0:
                    raise RuntimeError("The portfolio fixture failed. Inspect its saved agent log.")
                item["portfolio_checks"]=int(result[1])
            if arm.startswith("v3_fault_"):
                agent=(folder/"agent.log").read_text(encoding="utf-8")
                event="V31_FAULT "+arm.split("_")[-1]+" "
                item["injection_observed"]=event in agent
                if not item["injection_observed"]:
                    raise RuntimeError("Configured fault was not reached")
            results["runs"].append({k:v for k,v in item.items() if k not in ("orders","deals")})
        except (RuntimeError,OSError,ValueError) as error:
            results["errors"].append({"experiment":arm,"symbol":symbol,"period":period,"error":str(error)})
        save(args.output/"study.json",results)
    print(f"Finished with {len(results['errors'])} recorded runner errors",flush=True)


if __name__=="__main__":
    main()
