"""Publish V4.2 native fixture and order-disabled I/O validation evidence."""

import argparse
import json
from pathlib import Path
import shutil

from build_trb1_v42 import BASE
from run_trb1_v3 import ROOT,digest
from run_trb1_v42_smoke import FILES, rows, verify_capture

FIXTURES = {
    "reliability": 75,
    "routing_and_geometry": 48,
    "frozen_regression": 118,
    "separate_sweep_candidate": 118,
}


def publish_fixture(folder, output, label):
    case, = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    source = folder/"fixtures.csv"
    checks = rows(source)
    if (case["status"]!="complete" or case["orders"]!=0 or case["executions"]!=0 or
            case["history_quality"]!="100% real ticks" or len(checks)!=FIXTURES[label] or
            digest(source)!=case["fixtures_sha256"] or
            any(row["status"]!="pass" or row["expected"]!=row["observed"] for row in checks)):
        raise ValueError(f"Incomplete native fixture validation: {label}")
    target = output/f"fixtures_{label}.csv"
    shutil.copy2(source,target)
    return {"test":label,"rows":len(checks),"file":target.name,"run":folder.name} | case


def publish_smoke(folder):
    published = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    case, = folder.glob("*/report.htm")
    directory=case.parent
    observed=verify_capture(directory,{name:directory/name for name in FILES},"EURUSD","independent")
    if (any(published[k]!=v for k,v in observed.items()) or published["orders"]!=0 or
            published["executions"]!=0 or published["history_quality"]!="100% real ticks"):
        raise ValueError("Native smoke manifest failed repeat verification.")
    return published | {"run":folder.name}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/"checks/orb_v42")
    for key in (*FIXTURES,"smoke"):
        parser.add_argument("--"+key.replace("_","-"),type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    fixture=[publish_fixture(getattr(args,key),args.output,key) for key in FIXTURES]
    for label,name in (("frozen_regression","frozen"),("separate_sweep_candidate","sweep_candidate")):
        reference=ROOT/"checks/orb_v41"/f"fixtures_{name}.csv"
        if digest(reference)!=digest(args.output/f"fixtures_{label}.csv"):
            raise ValueError(f"Native regression deviated from frozen {name} evidence.")
    smoke=publish_smoke(args.smoke)
    result=dict(source=BASE,native_fixtures=fixture,monitor_smoke=smoke,
                historical_comparison="deferred",profitability_optimization="not_run",reserved_holdout="sealed")
    (args.output/"validation_manifest.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(sum(record["rows"] for record in fixture),"native fixture assertions verified against the four runs.")
    print(smoke["quote_rows"],"same-run quotes verified. Zero orders and zero executions.")


if __name__=="__main__":
    main()
