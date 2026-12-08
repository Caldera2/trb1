"""Validate the readiness observer and its disk guard on one already scored tester day."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

from run_trb1_v3 import PERIODS, ROOT, digest, native_run
from run_trb1_v32 import instrument_input
from run_trb1_v41_native import TESTER, verify_no_orders
from run_trb1_v42_smoke import FILES, rows, verify_capture

SIDECARS = ("formations.csv","scan_coverage.csv","health.csv")
LIMIT_BYTES = 1048576


def bounds():
    return [str(int(datetime(y,m,d,tzinfo=timezone.utc).timestamp()))
            for y,m,d in [(2026,11,24),(2026,11,25)]]


def run(binary, output, quota):
    symbol, date_key, mode = "EURUSD", "readiness_io", "monitor"
    PERIODS[date_key] = ("2026.11.24","2026.11.25")
    first,last=bounds()
    inputs=instrument_input(symbol)
    inputs.update(InpV42TesterSmoke="true",InpV42From=first,InpV42Until=last,
                  InpV42IndependentRouting="true",InpV3AllowDemo="false",InpV32RestrictedMask="0",
                  InpV32ShadowMask="2097151",InpV32ValidatedCells="", InpV31ResearchCase="0",
                  InpV32ResearchCase="0",InpV33ExitCase="0",InpResearchMinimumFreeMiB="256")
    if quota:
        inputs["InpResearchSegmentMiB"]="1"
    config=SimpleNamespace(terminal=TESTER,candidate=binary,baseline=binary,login=None,
                           server="Headway-Demo",timeout=100,full_input=inputs)
    result=native_run(config,output,symbol,mode,date_key)
    verify_no_orders(result)
    if not result["real_ticks"]:
        raise ValueError("Research observer smoke requires 100% native real ticks.")
    case=Path(result["folders"])
    prefix=f"TRB1_V42_{case.name}_{symbol}_"
    paths={}
    for name in FILES+SIDECARS:
        sources=list((TESTER/"Tester").glob(f"Agent-*/MQL5/Files/{prefix}{name}"))
        if len(sources)!=1:
            raise ValueError(f"Expected a unique {name} artifact.")
        paths[name]=case/name
        shutil.copy2(sources[0],paths[name])
    health=rows(paths["health.csv"])
    marker,=rows(paths["complete.csv"])
    logical_bytes=sum(path.stat().st_size for path in paths.values())
    if not health or any(int(row["sequence"])!=i for i,row in enumerate(health,1)):
        raise ValueError("Monitor heartbeat sequence did not reconcile.")
    if quota:
        if (health[-1]["state"]!="closed_after_segment_limit" or marker["status"]!="closed" or
                not 0<logical_bytes<=LIMIT_BYTES or
                int(marker["quote_count"])*24!=paths["quotes.bin"].stat().st_size):
            raise ValueError("Observer did not stop cleanly below its hard segment limit.")
        proof=dict(quote_rows=int(marker["quote_count"]),signal_rows=int(marker["signal_count"]),
                   report_sha256=digest(case/"report.htm"))
    else:
        proof=verify_capture(case,paths,symbol,"independent")
        all_models={row["strategy"] for file in ("scan_coverage.csv","exposure.csv") for row in rows(paths[file])}
        if len(all_models)!=21 or health[-1]["state"]!="closed":
            raise ValueError("All 21 detectors should be covered by the native scan and routing journals.")
        proof.update(strategy_coverage=sorted(all_models))
    proof.update(binary_sha256=digest(binary),orders=0,executions=0,history_quality=result["properties"]["History Quality"],
                 activity_class="tester_smoke",provider="Headway-Demo", arm="independent",symbol=symbol,
                 segment_bytes=logical_bytes,heartbeat_rows=len(health),last_health=health[-1]["state"],
                 formation_rows=len(rows(paths["formations.csv"])),
                 extra_exposure_rows=len(rows(paths["scan_coverage.csv"])),
                 capture_folder=case.name, artifacts={name:digest(path) for name,path in paths.items()})
    (output/"manifest.json").write_text(json.dumps(proof,indent=2)+"\n",encoding="utf-8")
    print(f"{case.name} completed with {proof['last_health']} and zero orders.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--quota",action="store_true")
    args=parser.parse_args()
    output=args.output.resolve()
    if not output.is_relative_to(ROOT/".validation") or not output.name.startswith("ready") or output.exists():
        parser.error("Choose a fresh ready-prefixed folder directly under the validation workspace.")
    output.mkdir(parents=True)
    run(args.binary.resolve(),output,args.quota)


if __name__=="__main__":
    main()
