"""Produce isolated strategy-level readiness reports from an order-disabled journal."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
from itertools import product
import json
from pathlib import Path

from trb1_v41_history import SYMBOLS, digest
from trb1_v42_followup import OUTCOME_RELEASE

ROOT = Path(__file__).resolve().parents[1]
BASE = "5852791155e9cce8bacf000d6c4400b8589b5fe5"
ARMS = ("original", "independent")
DETECTORS = tuple(json.loads((ROOT/"checks/orb_v4/protocol.json").read_text(encoding="utf-8"))["experiments"][:21])
TRUE = {"true","1"}


def key(row):
    answer = (row["symbol"], row["arm"], row["strategy"])
    if any(value not in allowed for value, allowed in zip(answer, (SYMBOLS, ARMS, DETECTORS))):
        raise ValueError(f"Unknown monitored symbol, arm or strategy {answer!r}.")
    return answer


def enabled(value):
    return str(value).lower() in TRUE


def identity(row):
    return (*key(row), int(row["direction"]), int(row["setup"]), int(row["origin"]), int(row["decision_msc"]),
            int(row["session"]), float(row["reference"]), float(row["structural_stop"]))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, strict=True))


def write_csv(path, columns, values):
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,columns,lineterminator="\n")
        writer.writeheader()
        writer.writerows(values)


def stage_reports(signals, exposures, formations, outcomes=()):
    counts=defaultdict(Counter)
    reasons=Counter()
    setup_ids=defaultdict(set)
    obs=defaultdict(set)
    available_obs=defaultdict(set)
    known_signals={}
    for row in exposures:
        group=key(row)
        if enabled(row["scheduled"]):
            item=(int(row["bar"]),int(row["direction"]))
            obs[group].add(item)
            if enabled(row["available"]):
                available_obs[group].add(item)
            else:
                reasons[*group,"scheduled_exposure",row["reason"] or "unclassified"]+=1
    for row in formations:
        group=key(row)
        counts[group]["formation_attempts"]+=1
        reasons[*group,"formation_stage",row["stage"]]+=1
    for row in signals:
        group=key(row)
        event=identity(row)
        if event in known_signals:
            raise ValueError("Duplicate report identity in imported signals.")
        if row["qualification"]!="Shadow":
            raise ValueError("Unexpected signal qualification.")
        known_signals[event]=row
        counter=counts[group]
        counter["proposals"]+=1
        setup_ids[group].add((row["setup"],row["origin"],row["direction"],row["formation_closed"],
                              row["reference"],row["structural_stop"]))
        native=row["native_reason"]
        stage="shadow_eligible" if native=="shadow_eligible" else "native_rejections"
        counter[stage]+=1
        reasons[*group,"native_gate",native]+=1
        if row["geometry_reason"]:
            reasons[*group,"geometry",row["geometry_reason"]]+=1
        counter["structural_boundary_crossings"]+=enabled(row["structural_crossed"])
        counter["clipped_targets"]+=enabled(row["target_clipped"])
        if float(row["projected_target"])>0 and float(row["target"])>0:
            counter["target_observations"]+=1
            counter["target_displacement_points_sum"]+=abs(float(row["projected_target"])-float(row["target"]))/float(row["point"])
        counter["spread_points_sum"]+=float(row["spread"])/float(row["point"])

    observed_outcomes=set()
    for row in outcomes:
        event=identity(row)
        if event not in known_signals or event in observed_outcomes:
            raise ValueError("Outcome must match exactly one imported proposal.")
        source=known_signals[event]
        if any(row[name]!=source[name] for name in ("bid","ask","stop","target","native_reason")):
            raise ValueError("Outcome differs from the original signal's execution inputs.")
        observed_outcomes.add(event)
        group=key(row)
        counter=counts[group]
        counter["replay_records"]+=1
        result=row["replay_status"]
        reasons[*group,"hypothetical_replay",result]+=1
        if result=="filled":
            if source["native_reason"]!="shadow_eligible":
                raise ValueError("A gated proposal cannot be used for a hypothetical fill.")
            counter["hypothetical_fills"]+=1
            counter["base_fee_r_sum"]+=float(row["fee_r"])
            counter["stress_cost_r_sum"]+=float(row["modeled_extra_cost_r"])
            counter["fill_spread_to_risk_sum"]+=float(row["spread_to_risk"])

    results=[]
    for group in product(SYMBOLS,ARMS,DETECTORS):
        symbol,arm,strategy=group
        c=counts[group]
        fills=c["hypothetical_fills"]
        def mean(value, samples):
            return round(c[value]/samples,8) if samples else ""
        results.append(dict(
            symbol=symbol,arm=arm,strategy=strategy,
            scheduled_directional_bars=len(obs[group]),available_directional_bars=len(available_obs[group]),
            formation_attempts=c["formation_attempts"],distinct_reported_setups=len(setup_ids[group]),
            proposals=c["proposals"],native_rejections=c["native_rejections"],shadow_eligible=c["shadow_eligible"],
            structural_boundary_crossings=c["structural_boundary_crossings"],clipped_targets=c["clipped_targets"],
            mean_signal_spread_points=mean("spread_points_sum",c["proposals"]),
            mean_projected_to_final_points=mean("target_displacement_points_sum",c["target_observations"]),
            hypothetical_replays=c["replay_records"],hypothetical_fills=fills if c["replay_records"] else "",
            mean_hypothetical_base_fee_r=mean("base_fee_r_sum",fills),
            mean_hypothetical_stress_cost_r=mean("stress_cost_r_sum",fills),
            mean_fill_spread_to_risk=mean("fill_spread_to_risk_sum",fills),
            evidence="observed" if (obs[group] or c["proposals"] or c["formation_attempts"]) else "unobserved"))
    details=[dict(symbol=symbol,arm=arm,strategy=strategy,stage=stage,reason=reason,count=value)
             for (symbol,arm,strategy,stage,reason),value in sorted(reasons.items())]
    return results,details


def get_outcomes(files, rows):
    expected=set()
    for row in rows:
        checksum=row.get("signals_sha256")
        if checksum:
            expected.add(checksum)
    outcomes=[]
    for path in files:
        if datetime.now(timezone.utc)<OUTCOME_RELEASE:
            raise ValueError("Prospective outcomes remain sealed until both registered blocks close.")
        manifest=json.loads(path.with_suffix(".manifest.json").read_text(encoding="utf-8"))
        if (manifest["result_type"]!="prospective hypothetical fixed exits" or
                manifest["source_sha256"]["signals"] not in expected or
                manifest["frozen_protocol_sha256"]!=digest(ROOT/"checks/orb_v4/protocol.json") or
                manifest["output_sha256"]!=digest(path)):
            raise ValueError("Follow-up manifest does not match the immutable signal segment and replay protocol.")
        outcomes.extend(read_csv(path))
    return outcomes


def merged_rows(databases, kind, read):
    events={}
    for db in databases:
        for row in read(db,kind):
            identity=row["event_id"]
            if identity in events:
                fields=set(row)-{"segment_id","signals_sha256"}
                if any(events[identity].get(field)!=row[field] for field in fields):
                    raise ValueError("One event has conflicting payloads across journal databases.")
            else:
                events[identity]=row
    return list(events.values())


def main():
    from trb1_research_journal import iter_rows
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",type=Path,action="append",required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--followup",type=Path,action="append",default=[])
    args=parser.parse_args()
    signals,exposure,formations,auxiliary=(merged_rows(args.db,kind,iter_rows) for kind in
                                         ("signals","exposure","formations","scan_coverage"))
    source=signals+exposure+formations+auxiliary
    if any(row["activity_class"]=="prospective" for row in source) and datetime.now(timezone.utc)<OUTCOME_RELEASE:
        parser.error("Prospective strategy results remain sealed. Use the journal health command during collection.")
    if len({(row["provider"],row["activity_class"]) for row in source})>1:
        parser.error("Report a single provider and activity class at a time.")
    totals,reasons=stage_reports(signals,exposure+auxiliary,formations,get_outcomes(args.followup,signals))
    args.output.mkdir(parents=True,exist_ok=False)
    write_csv(args.output/"strategy_report.csv",totals[0].keys(),totals)
    write_csv(args.output/"stage_reasons.csv",("symbol","arm","strategy","stage","reason","count"),reasons)
    publication=dict(frozen_baseline=BASE,provider=source[0]["provider"] if source else None,
                     activity_class=source[0]["activity_class"] if source else None,orders=0,
                     instruments=len(SYMBOLS),strategies=len(DETECTORS),rows=len(totals),
                     followup_status="imported" if args.followup else "unmeasured",
                     outputs={file.name:digest(file) for file in sorted(args.output.glob("*.csv"))})
    (args.output/"report_manifest.json").write_text(json.dumps(publication,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
