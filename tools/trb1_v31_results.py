"""Publish compact V3.1 results from the registered native studies."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import re
import sys

from run_trb1_v31 import ROOT, journal_rows

sys.path.insert(0,str(ROOT/"checks/risk_study"))
from analyze import parsed_report


def output_csv(path: Path, rows: list[dict], headings: tuple[str, ...] = ()) -> None:
    headings = headings or tuple(rows[0])
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headings, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def group_score(groups: dict, sample: str, positions: list[dict]) -> None:
    for row in positions:
        if float(row["initial_risk"])<=0:
            continue
        score=int(row["score"])
        low=min(score//10*10,90)
        interval=f"{low}-{100 if low==90 else low+9}"
        units=(float(row["net"]),float(row["net_r"]))
        groups[(sample,row["strategy"],row["symbol"],row["direction"],row["regime"],interval)].append(units)
        groups[(sample,"All","All","All","All",interval)].append(units)


def score_rows(groups: dict) -> list[dict]:
    rows=[]
    for key,outcomes in sorted(groups.items()):
        n=len(outcomes)
        wins=sum(net>0.0000001 for net,_ in outcomes)
        p=wins/n
        z=1.96
        center=(p+z*z/(2*n))/(1+z*z/n)
        margin=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        result=dict(zip(("sample","strategy","symbol","direction","regime","score_band"),key))
        result.update(positions=n,wins=wins,win_fraction=round(p,4),
                      win_ci_low=round(max(0,center-margin),4),win_ci_high=round(min(1,center+margin),4),
                      net=round(sum(net for net,_ in outcomes),2),
                      net_per_position=round(sum(net for net,_ in outcomes)/n,4),
                      mean_r=round(sum(r for _,r in outcomes)/n,4))
        rows.append(result)
    return rows


def tagged_exits(report_path: Path) -> tuple[int, int]:
    _,_,deals=parsed_report(report_path)
    active=""
    seen=set()
    count=duplicates=0
    for deal in deals:
        if deal["Direction"]=="in":
            active=deal["Comment"] or deal["Order"]
        if deal["Direction"]!="out":
            continue
        comment=deal["Comment"]
        match=re.fullmatch(r"TRB1\|([A-Z0-9_]+)\|([123])\.(\d+)",comment)
        if not match:
            continue
        stage=int(match[2])
        if stage<3:
            key=(active,stage)
        else:
            # A partially executed full close can have a subsequent request
            # for the confirmed remainder, each with a distinct sequence.
            key=(active,stage,int(match[3]))
        count+=1
        duplicates+=key in seen
        seen.add(key)
    return count,duplicates


def summarize(source: Path, output: Path, supplements: list[Path]) -> dict:
    study=json.loads((source/"study.json").read_text(encoding="utf-8"))
    for supplement in supplements:
        controls=json.loads((supplement/"study.json").read_text(encoding="utf-8"))
        if controls["candidate"]!=study["candidate"] or controls["frozen"]!=study["frozen"]:
            raise ValueError("Supplement used a different frozen or candidate build")
        overlap=study["matrix"].keys() & controls["matrix"].keys()
        if overlap:
            raise ValueError(f"Duplicate matrix studies: {sorted(overlap)}")
        study["matrix"].update(controls["matrix"])
        study["runs"].extend(controls["runs"])
        study["errors"].extend(controls["errors"])
    output.mkdir(parents=True,exist_ok=True)
    matrix,comparison,excursions,pending,failures=[],[],[],[],list(study.get("errors",[]))
    scores=defaultdict(list)
    for symbol,items in sorted(study["matrix"].items()):
        for case in items:
            native=case.get("native") or {}
            matrix.append(dict(symbol=symbol,case=case["case"],treatment=case["treatment"],
                               net=native.get("Profit",""),closing_deals=native.get("Trades",""),
                               drawdown_pct=native.get("Equity DD %",""),
                               positions=case.get("positions",""),candidates=case.get("candidates",""),
                               checked_milestones=case.get("milestones",""),feasible=case.get("feasible_milestones",""),
                               ledger_difference=case.get("ledger_difference",""),error=case.get("error",""),
                               coverage_warning=case.get("coverage_warning","")))
            if case.get("error"):
                failures.append({"experiment":case["treatment"],"symbol":symbol,"error":case["error"]})
                continue
            if abs(case["ledger_difference"])>0.01:
                failures.append({"experiment":case["treatment"],"symbol":symbol,
                                 "error":f"Journal P&L minus native P&L differs by {case['ledger_difference']} USD"})
            data=journal_rows(source/f"{symbol}_matrix"/case["journal"])
            closed={row["position"]:row for row in data if row["event"]=="closed"}
            if abs(case["ledger_difference"])<=0.01:
                label={0:"march_combined",59:"march_score_observation"}.get(case["case"])
                if label is None and case["treatment"].startswith("only_"):
                    label="march_isolated"
                if label:
                    group_score(scores,label,list(closed.values()))
            outcomes=Counter((row["strategy"],row["status"],row["exit_reason"]) for row in data
                             if row["event"]=="pending_result" or
                             (row["event"]=="signal" and row["method"]=="V3_LIMIT"))
            for (strategy,status,reason),count in sorted(outcomes.items()):
                pending.append(dict(symbol=symbol,treatment=case["treatment"],strategy=strategy,
                                    status=status,reason=reason,evaluations=count))
            for row in data:
                if row["event"]=="excursion":
                    excursions.append(dict(symbol=symbol,treatment=case["treatment"],strategy=row["strategy"],
                                           direction=row["direction"],position=row["position"],closed=row["time"],
                                           coverage=row["status"],mfe_r=row["mfe_r"],mae_r=row["mae_r"]))
    for item in study["runs"]:
        audit=item.get("audit",{})
        tags=duplicates=""
        if item["arm"].startswith("v3_fault_"):
            tags,duplicates=tagged_exits(Path(item["folders"])/"report.htm")
            if not tags or duplicates:
                failures.append({"experiment":item["arm"],"symbol":item["symbol"],
                                 "error":f"Exit audit found {tags} tagged requests and {duplicates} duplicate stages"})
        comparison.append(dict(symbol=item["symbol"],period=item["period"],arm=item["arm"],
                               net=item["net"],closing_deals=item["trades"],positions=audit.get("closed_positions",""),
                               real_tick_quality=item["properties"]["History Quality"],
                               news_candidates=audit.get("dispositions",{}).get("news",0),
                               protection_orders=audit.get("protected_entry_orders",""),
                               fault_triggered=item.get("injection_observed",""),
                               portfolio_checks=item.get("portfolio_checks",""),
                               tagged_exits=tags,duplicate_exits=duplicates))
        if item["arm"]=="v3_oos_score":
            data=journal_rows(Path(item["folders"])/"journal.csv")
            closed={row["position"]:row for row in data if row["event"]=="closed"}
            group_score(scores,"august_score_observation",list(closed.values()))
    output_csv(output/"matrix_cases.csv",matrix)
    output_csv(output/"native_comparisons.csv",comparison)
    output_csv(output/"score_expectancy.csv",score_rows(scores))
    output_csv(output/"pending_outcomes.csv",pending)
    output_csv(output/"stagnation_excursions.csv",excursions,
               ("symbol","treatment","strategy","direction","position","closed","coverage","mfe_r","mae_r"))
    summary=dict(candidate_sha256=study["candidate"],frozen_v30_sha256=study["frozen"],
                 matrix_cases=len(matrix),native_comparisons=len(comparison),
                 filled_matrix_cases=sum(int(x["positions"] or 0)>0 for x in matrix),
                 score_groups=len(scores),failures=failures)
    (output/"run_manifest.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    return summary


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--supplement",type=Path,action="append",default=[])
    args=parser.parse_args()
    print(json.dumps(summarize(args.source,args.output,args.supplement),indent=2))


if __name__=="__main__":
    main()
