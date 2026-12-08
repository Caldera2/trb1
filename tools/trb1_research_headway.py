"""Acquire resumable, quote-only Headway chunks and verify native provenance."""

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from run_trb1_v41_native import HOLDOUT, ROOT, run
from trb1_v41_history import SYMBOLS, TAPE, digest
from trb1_v41_exness_prefix import atomic_write
from trb1_v42_sample_plan import validate_tape

BASE = "5852791155e9cce8bacf000d6c4400b8589b5fe5"
STATS = ROOT/"checks/research_readiness"
MARKET = ROOT/".validation"
POLICY = ROOT/"checks/orb_v4/protocol.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    atomic_write(path,(json.dumps(value,indent=2)+"\n").encode("utf-8"))


def msc(day):
    return int(datetime.combine(day,datetime.min.time(),timezone.utc).timestamp())*1000


def verified(folder, row):
    start, end=(date.fromisoformat(row[key].replace(".","-")) for key in ("start","end_exclusive"))
    if (row["provider"]!="Headway-Demo" or row["kind"]!="history" or row["status"]!="verified" or
            row["history_quality"]!="100% real ticks" or row["orders"]!=0 or row["executions"]!=0 or
            not start<end<=HOLDOUT or not msc(start)<=row["first_msc"]<=row["last_msc"]<msc(end)):
        raise ValueError("Expected a bounded, no-order native case with 100% real ticks.")
    path=folder/"quotes"/f'{row["symbol"]}.npz'
    validate_tape(path,row)
    return path


def acquire(args):
    out=args.output.resolve()
    if not out.is_relative_to(MARKET) or out==MARKET or not out.name.isascii():
        raise ValueError("Put the download archive in a named folder under the validation workspace.")
    if not args.start<args.end<=HOLDOUT or len(set(args.symbols))!=len(args.symbols):
        raise ValueError("Supply a pre-holdout interval and unique symbols.")
    binary=args.binary.resolve()
    provenance=dict(baseline=BASE,provider="Headway-Demo",purpose="quote acquisition only",
                    binary_sha256=digest(binary),start=args.start.isoformat(),end_exclusive=args.end.isoformat(),
                    chunk_days=args.chunk_days,symbols=args.symbols)
    plan=out/"request.json"
    if plan.is_file():
        if load(plan)!=provenance:
            raise ValueError("A different acquisition plan already owns this archive.")
    else:
        save(plan,provenance)
    slots=[]
    lower=args.start
    while lower<args.end:
        upper=min(lower+timedelta(days=args.chunk_days),args.end)
        for symbol in args.symbols:
            # Unique within the shared portable tester even across two archive roots.
            run_code=sha256(str(out).casefold().encode("utf-8")).hexdigest()[:8]
            run_code+=lower.strftime("%y%m%d")+symbol.lower()[:3]
            attempts=[]
            accepted=None
            for attempt in range(1,args.attempts+1):
                case=out/f"rq{run_code}a{attempt}"
                if not case.exists():
                    if shutil.disk_usage(out).free < 1024**3:
                        raise OSError("Less than 1 GiB free. Archive only completed segments before resuming.")
                    run(SimpleNamespace(start=lower,end=upper,output=case,binary=binary,symbols=(symbol,),
                                        kind="history",timeout=args.timeout))
                manifest=case/"manifest.json"
                if not manifest.is_file():
                    attempts.append(dict(case=case.name,status="interrupted"))
                    continue
                native,=load(manifest)
                if (native["symbol"],native["start"],native["end_exclusive"],native["binary_sha256"])!=(
                        symbol,lower.strftime("%Y.%m.%d"),upper.strftime("%Y.%m.%d"),provenance["binary_sha256"]):
                    raise ValueError(f"Native case metadata disagrees with acquisition plan: {case.name}")
                attempts.append(dict(case=case.name,status=native["status"]))
                if native["status"]=="verified":
                    verified(case,native)
                    accepted=case.name
                    break
            slots.append(dict(symbol=symbol,start=lower.isoformat(),end_exclusive=upper.isoformat(),
                              status="verified" if accepted else "unavailable",accepted=accepted,attempts=attempts))
            save(out/"manifest.json",dict(plan=provenance,cases=slots))
        lower=upper


def normalize(args):
    folder=args.capture.resolve()
    record,= [r for r in load(folder/"manifest.json") if r["symbol"]==args.symbol]
    path=verified(folder,record)
    first_day,last_day=(date.fromisoformat(record[field].replace(".","-")) for field in ("start","end_exclusive"))
    for year in range(first_day.year,last_day.year+1):
        for month in (3,10):
            month_end=date(year,month,31)
            transition=month_end-timedelta(days=(month_end.weekday()+1)%7)
            if first_day<transition<last_day:
                raise ValueError("Split the Headway broker-wall capture at its EU clock transition.")
    if args.output.exists() or args.output.with_suffix(".json").exists():
        raise FileExistsError("Use a new normalized file name.")
    pending=args.output.with_suffix(".partial")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    offset=args.offset_minutes*60_000
    with np.load(path,allow_pickle=False) as native, pending.open("xb") as stream:
        stamp=native["time_msc"]
        bid,ask=native["bid"],native["ask"]
        if int(stamp[0])-offset<0 or int(stamp[-1])-offset>=msc(HOLDOUT):
            raise ValueError("Explicit clock normalization would cross the held-out period.")
        days=np.unique(stamp//86_400_000)
        gaps=np.flatnonzero(np.diff(stamp)>300_000)
        for first in range(0,len(stamp),100_000):
            last=min(first+100_000,len(stamp))
            block=np.empty(last-first,dtype=TAPE)
            block["time_msc"]=stamp[first:last]-offset
            block["bid"]=bid[first:last]
            block["ask"]=ask[first:last]
            block.tofile(stream)
        report=dict(provider="Headway-Demo",symbol=args.symbol,provenance="native MT5 100% real-tick no-order quote probe",
                    source_tape_sha256=digest(path),source_clock="Headway broker wall milliseconds",
                    source_utc_offset_minutes=args.offset_minutes,clock_evidence=args.clock_note,
                    time_normalization="UTC epoch milliseconds",native_specs={field:record[field] for field in (
                        "point","tick_size","minimum_lot","contract","price_currency","stop_points")},
                    attained_days=len(days),rows=len(stamp),first_utc_msc=int(stamp[0])-offset,
                    last_utc_msc=int(stamp[-1])-offset,gap_threshold_ms=300_000,
                    discontinuities=[{"before_utc_msc":int(stamp[k])-offset,"after_utc_msc":int(stamp[k+1])-offset}
                                     for k in gaps], median_spread_price=float(np.median(ask-bid)),
                    commissions="record from matching account contract; quote tape does not establish fees",
                    weekend_and_scheduled_breaks_included=True)
    pending.replace(args.output)
    report["normalized_sha256"]=digest(args.output)
    save(args.output.with_suffix(".json"),report)


def inventory(args):
    all_cases=[]; ranges={}
    for folder in args.capture:
        cases=load(folder/"manifest.json")
        for row in cases:
            path=None
            if row["status"]=="verified":
                path=verified(folder,row)
            all_cases.append(dict(capture=folder.name,tape_name=path.name if path else None,**row))
            key=row["start"],row["end_exclusive"],row["symbol"]
            if key in ranges:
                raise ValueError("Repeated capture key in publication.")
            ranges[key]=row
    policy=load(POLICY)
    original=[(item["from"],item["to"]) for item in policy["periods"].values()]
    rows=[]
    for symbol in SYMBOLS:
        tapes=[r for r in all_cases if r["symbol"]==symbol and r["status"]=="verified"]
        seen={day.replace("-",".") for r in tapes for day in r["observed_weekdays"]}
        external_to_v4={d for d in seen if not any(lo<=d<hi for lo,hi in original)}
        rows.append(dict(symbol=symbol,verified_probe_weekdays=len(seen),verified_probe_ticks=sum(r["ticks"] for r in tapes),
                         quote_dates_outside_v4_windows=len(external_to_v4),
                         dates_certified_previously_unscored=0,paired_valid_exposure_days="unmeasured",
                         required_blocks=2,required_days_per_block=10,historical_comparison="deferred"))
    args.output.mkdir(parents=True,exist_ok=True)
    save(args.output/"native_probe_manifest.json",dict(frozen_baseline=BASE,cases=all_cases,
         data_role="coverage-only; earlier strategy scoring and valid exposure must be checked before enrollment"))
    with (args.output/"native_readiness_gate.csv").open("w",encoding="utf-8",newline="") as stream:
        sink=csv.DictWriter(stream,rows[0].keys(),lineterminator="\n")
        sink.writeheader()
        sink.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    capture=sub.add_parser("acquire")
    capture.add_argument("--binary",type=Path,required=True)
    capture.add_argument("--output",type=Path,required=True)
    capture.add_argument("--start",type=date.fromisoformat,required=True)
    capture.add_argument("--end",type=date.fromisoformat,required=True)
    capture.add_argument("--symbols",nargs="+",choices=SYMBOLS,default=SYMBOLS)
    capture.add_argument("--chunk-days",type=int,choices=range(1,11),default=5)
    capture.add_argument("--attempts",type=int,choices=range(1,5),default=2)
    capture.add_argument("--timeout",type=int,choices=range(45,181),default=65)
    out=sub.add_parser("normalize")
    out.add_argument("--capture",type=Path,required=True)
    out.add_argument("--symbol",choices=SYMBOLS,required=True)
    out.add_argument("--offset-minutes",type=int,choices=range(-720,841),required=True)
    out.add_argument("--clock-note",required=True,help="Cite the verified constant broker offset for this chunk.")
    out.add_argument("--output",type=Path,required=True)
    report=sub.add_parser("inventory")
    report.add_argument("--capture",type=Path,nargs="+",required=True)
    report.add_argument("--output",type=Path,default=STATS)
    args=p.parse_args()
    {"acquire":acquire,"normalize":normalize,"inventory":inventory}[args.command](args)


if __name__=="__main__":
    main()
