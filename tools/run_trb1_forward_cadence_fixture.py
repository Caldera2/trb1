"""Run the order-isolated native Strategy Tester cadence fixture."""

import json
from pathlib import Path
import re
from types import SimpleNamespace

from run_trb1_v3 import PERIODS, native_run


ROOT=Path(__file__).resolve().parents[1]


def run(terminal,binary,output,timeout=180):
    terminal=Path(terminal).resolve()
    binary=Path(binary).resolve()
    output=Path(output).resolve()
    if terminal.name!="trb1_v3_terminal" or not terminal.joinpath("terminal64.exe").is_file():
        raise ValueError("Only the dedicated portable Strategy Tester is allowed.")
    if not binary.is_file() or not output.is_relative_to(ROOT/".validation") or output.exists():
        raise ValueError("Use a compiled fixture and a fresh .validation output directory.")
    PERIODS["forward_cadence"]=("2026.11.20","2026.12.01")
    output.mkdir(parents=True)
    args=SimpleNamespace(terminal=terminal,baseline=binary,candidate=binary,output=output,login=None,
        server="Headway-Demo",timeout=timeout,full_input={
            "InpEntryModel":"4","InpSignalTF":"5","InpMaxTrades":"0","InpSizing":"0",
            "InpRiskPercent":"0.10","InpV3PortfolioRisk":"0.50","InpV3CurrencyRisk":"0.50",
            "InpV32MetalRisk":"0.50","InpV3PortfolioPositions":"3","InpMaxDailyLoss":"1.0",
            "InpV3PortfolioDailyLoss":"1.0","InpMaxConsecutiveLosses":"3","InpV3AllowDemo":"false",
            "InpV32DemoServer":"Headway-Demo","InpV32DemoLogin":"0","InpICTMinAgreement":"1",
            "InpTouchEntry":"false","InpV3AdvancedMask":"511","InpV32ShadowMask":"0",
            "InpV32RestrictedMask":"0","InpV32ValidatedCells":"","InpV3JournalTrace":"true",
            "InpV32JournalTrace":"true","InpV31ResearchCase":"0","InpV32ResearchCase":"0",
            "InpV33ExitCase":"0","InpV31Fault":"0","InpV32DemoLogin":"0",
            "InpV3SMTSymbol":"GBPUSD","InpMultiBaseline":"true","InpMultiFVG":"true",
        },input_overrides={})
    result=native_run(args,output,"EURUSD","v3limits","forward_cadence")
    case=Path(result["folders"])
    log=case/"agent.log"
    text=log.read_text(encoding="utf-8") if log.is_file() else ""
    match=re.search(r"TRB1_FORWARD_CADENCE checks=(\d+) failures=(\d+) first=(\w+) second=(\w+)",text)
    if not match:
        raise RuntimeError("Native fixture completion marker is missing from the Strategy Tester log.")
    checks,failures,first,second=match.groups()
    audit=result.get("audit",{})
    if (int(checks)!=17 or int(failures)!=0 or first!="filled" or second!="filled" or
            audit.get("closed_positions")!=2 or audit.get("pending_states")!={"canceled":3}):
        raise RuntimeError(f"Native cadence fixture failed: {match.group(0)}")
    manifest={"fixture":"ORB_Forward_Cadence","scope":"Strategy Tester only; not broker demo evidence",
        "tester_window_utc_dates":["2026-11-20","2026-11-30"],"history_quality":result["properties"].get("History Quality"),
        "checks":int(checks),"failures":int(failures),"sequential_results":[first,second],
        "simulator_report_trades":result["trades"],"binary_sha256":result["binary_sha256"],
        "tester_log_sha256":__import__("hashlib").sha256(log.read_bytes()).hexdigest() if log.is_file() else None,
        "cleanup":"fixture closes its test positions and cancels any fixture-magic orders"}
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(manifest,indent=2))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terminal",type=Path,required=True)
    parser.add_argument("--binary",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--timeout",type=int,default=180)
    options=parser.parse_args()
    run(options.terminal,options.binary,options.output,options.timeout)
