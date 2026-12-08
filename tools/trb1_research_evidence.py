"""Rebuild the readiness smoke report from verified local no-order artifacts."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from build_trb1_research_observer import BASE
from run_trb1_v3 import ROOT,digest
from trb1_research_headway import verified
from trb1_research_journal import health,ingest


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path,value):
    path.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation",type=Path,default=ROOT/".validation")
    parser.add_argument("--work",type=Path,required=True)
    parser.add_argument("--output",type=Path,default=ROOT/"checks/research_readiness")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    args.work.mkdir(parents=True,exist_ok=False)
    db=args.work/"research.sqlite"
    operations={}
    runs={}
    for mode,folder,state in (("full","readyobserver","closed"),("quota","readyquota","closed_after_segment_limit")):
        store=args.validation/folder
        manifest=store/"manifest.json"
        proof=read(manifest)
        if proof["orders"]!=0 or proof["executions"]!=0 or proof["last_health"]!=state:
            raise ValueError(f"Unexpected monitor status in {mode}.")
        source=store/proof["capture_folder"]
        result=ingest(db,source,"EURUSD","independent","historical_smoke",manifest=manifest)
        repeat=ingest(db,source,"EURUSD","independent","historical_smoke",manifest=manifest)
        if result["status"]!="imported" or repeat["status"]!="already_imported" or repeat["new_events"]!=0:
            raise ValueError("Observer segment did not import idempotently.")
        operations[mode]={"first":result,"repeat":repeat}
        runs[mode]=proof
    journal=health(db,verify=True)
    if (journal["issues"]!=["collection_stopped_at_limit"] or operations["quota"]["first"]["duplicate_events"]<=0
            or len(runs["full"]["strategy_coverage"])!=21 or runs["quota"]["segment_bytes"]>1048576):
        raise ValueError("Quota, all-detector coverage or duplicate handling did not reconcile.")
    write(args.output/"monitor_validation.json",dict(frozen_baseline=BASE,native=runs,
           transaction_evidence=operations,journal_issues=journal["issues"]))
    child=args.work/"report"
    subprocess.run([sys.executable,str(ROOT/"tools/trb1_research_report.py"),"--db",str(db),"--output",str(child)],check=True)
    published=args.output/"smoke"
    published.mkdir(exist_ok=True)
    for file in child.iterdir():
        shutil.copy2(file,published/file.name)
    capture=args.validation/"readychunkqa"
    resume=capture/"manifest.json"
    plan=read(resume)
    chunk,=plan["cases"]
    folder=capture/chunk["accepted"]
    native,=read(folder/"manifest.json")
    verified(folder,native)
    write(args.output/"native_resume_evidence.json",dict(request=plan["plan"],chunk=chunk,native=native,
         repeated_invocation_result="same completed chunk and unchanged aggregate manifest",
         aggregate_manifest_sha256=digest(resume)))


if __name__=="__main__":
    main()
