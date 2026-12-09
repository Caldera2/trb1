"""Compile a guarded observer overlay against the frozen TRB1 V4.2 source."""

import argparse
from pathlib import Path
import sys
import shutil
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_trb1_v42 import ROOT, replace_once, stage

BASE = "5852791155e9cce8bacf000d6c4400b8589b5fe5"
MONITOR = "tests/ORB_V42_Shadow_Monitor.mq5"
DEPENDENCIES = (MONITOR, "tests/ORB_V42_Routing.mqh", "tests/ORB_V42_Diagnostics.mqh")


def frozen_bytes(name):
    return subprocess.check_output(["git","show",f"{BASE}:{name}"], cwd=ROOT)


def prepare(directory, library):
    for name in DEPENDENCIES:
        if (ROOT/name).read_text(encoding="utf-8-sig") != frozen_bytes(name).decode("utf-8-sig").replace("\r\n","\n"):
            raise ValueError(f"Frozen research source differs from {BASE[:7]}: {name}")
    observer = stage(directory, "monitor", library)
    for path in directory.glob("ORB_*.mq*"):
        if path.name not in {"ORB_V3.mqh","ORB_V3_Execution.mqh"} and path.read_bytes()!=frozen_bytes(path.name):
            raise ValueError(f"Staged strategy source differs from {BASE[:7]}: {path.name}")
    shutil.copy2(ROOT/"tests/ORB_Research_Observer_Ops.mqh", observer.parent)
    signals = directory/"ORB_V3_Signals.mqh"
    marker = "   if(origin<=0 || entry<=0 || invalidation<=0) return;"
    replace_once(signals,marker,
                 "   RRFormation(model,session,direction,origin,now,entry,invalidation);\n"+marker)
    routing = directory/"tests/ORB_V42_Routing.mqh"
    marker="   for(int slot=0;slot<4;slot++) V42MarketSignals(slot,bars,setup,now,signals);"
    replace_once(routing,marker,"   rr_independent_pass=true;\n"+marker)
    replace_once(routing,"   V42SilverSignals(bars,now,signals);",
                 "   V42SilverSignals(bars,now,signals);\n   rr_independent_pass=false;")
    setup_prelude=("bool rr_independent_pass=false;\n"
                   "void RRFormation(const int model,const int slot,const int side,const datetime origin,"
                   "const datetime now,const double reference,const double invalidation);\n")
    replace_once(observer, '#define OnInit V42UnusedInit',setup_prelude+'#define OnInit V42UnusedInit')
    replace_once(observer,'string run_prefix="";','string run_prefix="";\n#include "ORB_Research_Observer_Ops.mqh"')
    for line, hook in (
        ("      V42RoutingExposure(now,open_bar-300,false,false);","      RRCoverage(now,open_bar-300,false);"),
        ("   V42RoutingExposure(now,market ? bars[1].time : open_bar-300,market,setup_ready);",
         "   RRCoverage(now,market ? bars[1].time : open_bar-300,market);"),
    ):
        replace_once(observer,line,line+"\n"+hook)
    replace_once(observer,'   FileWrite(journal,"symbol","arm","strategy","setup","direction"',
                 '   if(!RRInit()) { record_failed=true; return INIT_FAILED; }\n'
                 '   FileWrite(journal,"symbol","arm","strategy","setup","direction"')
    replace_once(observer,'|| !V42RecordQuote(tick)) return;', '|| !RRAllow(24) || !V42RecordQuote(tick)) return;')
    replace_once(observer,"   FileFlush(exposure);","   FileFlush(exposure);\n   RRFlushSidecars();")
    replace_once(observer,"   V42FlushTape();\n   bool opened=", "   V42FlushTape();\n   RRClose();\n   bool opened=")
    replace_once(observer,"   if(exposure!=INVALID_HANDLE && FileWrite(exposure,",
                 "   if(RRAllow(512) && exposure!=INVALID_HANDLE && FileWrite(exposure,")
    replace_once(observer,"   Session session=V42SignalSession(signal,tick.time);",
                 "   if(!RRAllow(2048)) return;\n   Session session=V42SignalSession(signal,tick.time);")
    output=observer.with_name("ORB_Research_Observer.mq5")
    observer.rename(output)
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("output","editor","mql5"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    directory=args.output.resolve()
    directory.mkdir(parents=True,exist_ok=False)
    observer=prepare(directory,args.mql5.resolve())
    log=directory/"compile.log"
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=0
    subprocess.run([str(args.editor.resolve()),f"/compile:{observer}",f"/include:{directory/'MQL5'}",f"/log:{log}"],
                   timeout=60,startupinfo=startup,check=False)
    report=log.read_text(encoding="utf-16")
    if not observer.with_suffix(".ex5").is_file() or "0 errors, 0 warnings" not in report:
        print(report)
        raise RuntimeError("Research observer did not compile cleanly.")
    print(report.splitlines()[-1])


if __name__=="__main__":
    main()
