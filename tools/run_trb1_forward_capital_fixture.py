"""Run a no-send capital and margin guard fixture in the dedicated MT5 tester."""

import argparse
import json
from pathlib import Path
import re
from types import SimpleNamespace

from run_trb1_v3 import PERIODS, ROOT, native_run
from run_trb1_v41_native import TESTER


def run(binary: Path, output: Path, timeout: int = 120) -> dict:
    binary=binary.resolve()
    output=output.resolve()
    if (not binary.is_file() or not binary.name.endswith("ORB_Forward_Capital_Margin.ex5") or
            output.exists() or not output.is_relative_to(ROOT/".validation")):
        raise ValueError("Use the freshly compiled capital fixture and a new .validation output directory.")
    manifest=json.loads((binary.parent/"manifest.json").read_bytes())
    if (manifest["execution_authorized"] is not False or manifest["armed"] is not False or
            manifest["sha256"][binary.name]!=__import__("hashlib").sha256(binary.read_bytes()).hexdigest() or
            TESTER.resolve() != (ROOT/".validation/trb1_v3_terminal").resolve()):
        raise ValueError("Only a verified disarmed fixture in the dedicated tester is allowed.")
    fixture_source=binary.with_suffix(".mq5")
    source=fixture_source.read_text(encoding="utf-8")
    if any(token in source for token in ("OrderSend(", ".Buy(", ".Sell(", ".PositionOpen(",
                                         ".BuyLimit(", ".SellLimit(")):
        raise ValueError("The no-send fixture source contains a broker submission call.")
    output.mkdir(parents=True)
    PERIODS["forward_capital_margin"]=("2026.11.20","2026.12.01")
    config=SimpleNamespace(terminal=TESTER,baseline=binary,candidate=binary,login=None,
        server="Headway-Demo",timeout=timeout,tester_trade_api=False,full_input={
            "InpEntryModel":"4","InpSignalTF":"5","InpSizing":"0",
            "InpRiskPercent":"0.10","InpV3PortfolioRisk":"0.50",
            "InpV3CurrencyRisk":"0.50","InpV32MetalRisk":"0.50",
            "InpV3PortfolioPositions":"3","InpMaxDailyLoss":"1.0",
            "InpV3PortfolioDailyLoss":"1.0","InpMaxConsecutiveLosses":"3",
            "InpCapitalAllocationPercent":"10.00","InpMaxMarginUtilizationPercent":"10.00",
            "InpForwardEnabled":"false","InpV3AllowDemo":"false",
            "InpForwardActiveDetectors":"true","InpV32ShadowMask":"0",
            "InpV32RestrictedMask":"0","InpMaxTrades":"0",
        },input_overrides={})
    result=native_run(config,output,"EURUSD","fixture","forward_capital_margin")
    case=Path(result["folders"])
    log=(case/"agent.log").read_text(encoding="utf-8") if (case/"agent.log").is_file() else ""
    match=re.search(r"TRB1_FORWARD_CAPITAL_MARGIN checks=(\d+) failures=(\d+)",log)
    if not match:
        raise RuntimeError("Native capital fixture completion marker is missing.")
    checks,failures=map(int,match.groups())
    if checks!=7 or failures!=0 or result["orders"] or result["trades"]:
        raise RuntimeError(f"No-send capital fixture failed: checks={checks} failures={failures}, "
                           f"orders={len(result['orders'])} report_deals={len(result['deals'])} "
                           f"simulator_trades={result['trades']}")
    manifest={"fixture":"ORB_Forward_Capital_Margin","checks":checks,"failures":failures,
        "orders":0,"deals":0,"simulator_trades":0,"scope":"isolated MT5 Strategy Tester; no broker submission",
        "tester_history_quality":result["properties"].get("History Quality"),
        "binary_sha256":result["binary_sha256"],"source_sha256":__import__("hashlib").sha256(binary.with_suffix(".mq5").read_bytes()).hexdigest(),
        "log_sha256":__import__("hashlib").sha256((case/"agent.log").read_bytes()).hexdigest()}
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--timeout",type=int,default=120)
    args=parser.parse_args()
    print(json.dumps(run(args.binary,args.output,args.timeout),indent=2))


if __name__=="__main__":
    main()
