"""Publish V3.3 native results, matched exits and separate friction stresses."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import mean, median

from run_trb1_v3 import ROOT
from run_trb1_v31 import journal_rows
from trb1_v31_results import parsed_report
from trb1_v32_results import csv_output, day_interval, dashboard, money, stats

EXTRA_COSTS = (("native", 0, 0, 0), ("moderate", 1, 0.5, 7), ("severe", 3, 1.5, 10))
V32_BASELINE = {
    0: "adaptive", 7: "liquidity", 12: "volatility_trail",
}


def chronology(month):
    if "2025.01" <= month <= "2025.06":
        return "2025 H1 historical development"
    if "2025.07" <= month <= "2025.12":
        return "2025 H2 retrospective evaluation"
    if month in {"2026.01", "2026.05", "2026.06"}:
        return "2026 previously uninspected months"
    return "2026 exploratory"


def closed(path):
    positions={}
    for row in journal_rows(path):
        if row["event"]!="closed":
            continue
        if "session_id" not in row:
            row["session_id"]={"0":"A","1":"A","2":"B","3":"B"}.get(row.get("session"),"Unavailable")
        if "cost" not in row:
            row["cost"]=money(row,"gross")-money(row,"net")
        positions[row["position"]]=row
    return list(positions.values())


def pairing_key(row):
    return (row["symbol"],row["setup"],row["direction"],row["session_id"],row.get("opened_msc",""),
            row["entry"],row["stop"],round(money(row,"initial_risk"),6),round(money(row,"volume"),8))


def entry_day(row):
    stamp=int(row.get("opened_msc") or 0)
    return datetime.fromtimestamp(stamp/1000,timezone.utc).strftime("%Y.%m.%d") if stamp else row["time"][:10]


def unique_positions(rows):
    result = {}
    for row in rows:
        key=pairing_key(row)
        if key in result:
            raise ValueError(f"Ambiguous matching key {key}")
        result[key]=row
    return result


def comparisons(cohorts, window, symbol):
    result=[]
    for arm,control in (("liquidity","adaptive"),("volatility_trail","adaptive"),("volatility_trail","liquidity")):
        if arm not in cohorts or control not in cohorts:
            continue
        before,after=unique_positions(cohorts[control]),unique_positions(cohorts[arm])
        left_groups,right_groups=defaultdict(list),defaultdict(list)
        groups=defaultdict(list)
        for key, position in before.items():
            for model in ("All",position["strategy"]):
                left_groups[model].append(key)
        for key, position in after.items():
            for model in ("All",position["strategy"]):
                right_groups[model].append(key)
        for key in before.keys() & after.keys():
            a,b=before[key],after[key]
            day=entry_day(a)
            for label in ("All",a["strategy"]):
                groups[label].append((day,money(b,"net_r")-money(a,"net_r")))
        for model in sorted(left_groups.keys() | right_groups.keys() | {"All"}):
            matched=sorted(groups[model])
            values=[delta for _,delta in matched]
            low,high=day_interval(matched)
            gains=sorted((value for value in values if value>0),reverse=True)
            without_top=sorted(values,reverse=True)[min(3,len(gains)):]
            result.append(dict(window=window,symbol=symbol,strategy=model,treatment=arm,control=control,
                               matched=len(values),control_unmatched=len(left_groups[model])-len(values),
                               treatment_unmatched=len(right_groups[model])-len(values),mean_delta_r=round(mean(values),6) if values else "",
                               delta_ci_low=low,delta_ci_high=high,days=len({day for day,_ in matched}),
                               median_delta_r=round(median(values),6) if values else "",
                               three_largest_share_of_gross_gain=round(sum(gains[:3])/sum(gains),6) if gains else "",
                               mean_r_without_three_largest_improvements=round(mean(without_top),6) if without_top else ""))
    return result


def risk_groups(positions):
    groups=defaultdict(list)
    for trade in positions:
        side="Long" if trade["direction"]=="1" else "Short"
        groups["All","All","All","All"].append(trade)
        groups[trade["strategy"],side,trade["regime"],trade["session_id"]].append(trade)
    return groups


def group_stats(rows, label, symbol, arm):
    return [dict(window=label,symbol=symbol,treatment=arm,strategy=model,direction=side,regime=regime,
                 session=session,**stats(positions))
            for (model,side,regime,session),positions in sorted(risk_groups(rows).items())]


def old_positions(folder, symbol, arm):
    fields,orders,deals=parsed_report(folder/"report.htm")
    by_order={row["Order"]:row for row in orders}
    tracker=None
    trades=[]
    legacy=arm=="legacy"
    for deal in deals:
        direction=deal["Direction"]
        if direction=="in":
            if tracker:
                raise ValueError("Overlapping legacy positions cannot be attributed from this report")
            order=by_order[deal["Order"]]
            side=1 if deal["Type"]=="buy" else -1
            entry=float(deal["Price"])
            stop=float(order["S / L"])
            volume=float(deal["Volume"])
            risk=side*(entry-stop)*volume*100000/(stop if symbol=="USDJPY" else 1)
            comment=order["Comment"].split("|")
            family=comment[3] if len(comment)>3 and comment[0]=="ORB" else ""
            session={"0":"A","1":"B"}.get(comment[1],"Unavailable") if len(comment)>1 and comment[0]=="ORB" else "Unavailable"
            tracker=dict(direction=str(side),strategy="ORB" if legacy else "V1.05 "+family if family else "V1.05",
                         regime="Unavailable",session_id=session,
                         position=deal["Deal"],entry=entry,stop=stop,volume=volume,remaining=volume,
                         initial_risk=max(0,risk),gross=0,net=0,cost=0,observations=0)
        elif direction!="out":
            continue
        if tracker is None:
            raise ValueError("Legacy report closed an untracked fill")
        fees=sum(float(deal.get(field) or 0) for field in ("Commission","Swap","Fee"))
        gross=float(deal["Profit"])
        tracker["gross"]+=gross
        tracker["net"]+=gross+fees
        tracker["cost"]-=fees
        if direction=="out":
            tracker["remaining"]-=float(deal["Volume"])
            if tracker["remaining"]<1e-7:
                tracker["time"]=deal["Time"]
                tracker["net_r"]=tracker["net"]/tracker["initial_risk"] if tracker["initial_risk"]>0 else 0
                trades.append(tracker)
                tracker=None
    if tracker or abs(sum(row["net"] for row in trades)-float(fields["Total Net Profit"].replace(" ","")))>0.011:
        raise ValueError("Legacy position ledger did not reconcile")
    return trades


def stress_results(rows, label, symbol, arm):
    output=[]
    point=.001 if symbol=="USDJPY" else .00001
    for scenario,spread,slippage,commission in EXTRA_COSTS:
        stressed=[]
        for row in rows:
            cash_risk=money(row,"initial_risk")
            stop_distance=abs(money(row,"entry")-money(row,"stop"))
            if cash_risk<=0 or stop_distance<=0:
                continue
            friction=cash_risk*(spread+2*slippage)*point/stop_distance+commission*money(row,"volume")
            net=money(row,"net")-friction
            stressed.append(row | {"net":net,"net_r":net/cash_risk,"cost":money(row,"cost")+friction})
        if stressed:
            output.append(dict(window=label,symbol=symbol,treatment=arm,scenario=scenario,spread_points=spread,
                               slippage_points_per_side=slippage,commission_usd_per_lot_round_trip=commission,
                               **stats(stressed)))
    return output


def merge(args):
    cohorts={}
    direct,errors,matrix,chronological,by_month,consistency,stress,matched,realized=[],[],[],[],[],[],[],[],[]
    quality_controls={}

    if args.exploratory:
        path=args.exploratory
        frozen=json.loads((path/"study.json").read_text(encoding="utf-8"))
        for label,entry in frozen["matrix"].items():
            for case in entry["cases"]:
                if case["case"] in V32_BASELINE and "error" not in case:
                    key=("V3.2 "+label.split("_")[0]+(" extended" if entry.get("wide") else ""),
                         entry["symbol"],V32_BASELINE[case["case"]])
                    cohorts[key]=closed(path/label/case["journal"])

    for source in args.studies:
        if not (source/"study.json").is_file():
            raise ValueError(f"Study is unavailable: {source.name}")
        research=json.loads((source/"study.json").read_text(encoding="utf-8"))
        errors.extend({"study":source.name,**error} for error in research["errors"])
        for key,item in research["matrix"].items():
            label=key.split("_")[0]
            for case in item["cases"]:
                native=case.get("native") or {}
                matrix.append(dict(study=source.name,window=label,symbol=item["symbol"],treatment=case["treatment"],
                                   start=item["dates"][0],end=item["dates"][1],delay_ms=item["delay_ms"],tester_model=4,
                                   positions=case.get("positions",""),net=native.get("Profit",""),
                                   pf_native=native.get("Profit Factor",""),equity_drawdown_pct=native.get("Equity DD %",""),
                                   ledger_difference=case.get("ledger_difference",""),warning=case.get("coverage_warning",""),
                                   adaptive_quality_control="",error=case.get("error","")))
                if "error" not in case and abs(case["ledger_difference"])<=0.01:
                    cohorts[label,item["symbol"],case["treatment"]]=closed(source/key/case["journal"])
        for run in research["direct"]:
            label=run["period"]
            symbol=run["symbol"]
            arm=run["arm"]
            direct.append(dict(study=source.name,window=label,symbol=symbol,treatment=arm,positions=run.get("audit",{}).get("closed_positions",""),
                               exits=run["trades"],net=run["net"],quality=run["properties"]["History Quality"],
                               equity_drawdown=run["properties"]["Equity Drawdown Maximal"],sha256=run["binary_sha256"],
                               fixture=run.get("fixture",""),exact_orders_and_deals=run.get("exact_orders_and_deals","")))
            if research["suite"]=="verify-coverage":
                key="retrospective" if label=="retro" else label
                quality_controls[key,symbol]=run
            if research["suite"]=="benchmark":
                folder=Path(run["folders"])
                try:
                    cohorts[label,symbol,arm]=old_positions(folder,symbol,arm) if arm in {"legacy","v105multi"} else (
                        closed(folder/"journal.csv")
                    )
                except ValueError as error:
                    errors.append(dict(study=source.name,symbol=symbol,arm=arm,window=label,error=str(error)))

    for (label,symbol),control in quality_controls.items():
        arm=next((row for row in matrix if (row["window"],row["symbol"],row["treatment"])==(label,symbol,"adaptive")
                  and row["net"]!=""),None)
        if not arm:
            continue
        identical=(abs(float(arm["net"])-control["net"])<=0.01 and
                   arm["positions"]==control.get("audit",{}).get("closed_positions"))
        if not identical:
            errors.append(dict(study="quality control",symbol=symbol,window=label,arm="adaptive",
                               error="Standalone control differed from the matrix"))
        for row in matrix:
            if (row["window"],row["symbol"])==(label,symbol):
                row["adaptive_quality_control"]="100% real ticks and reconciled" if identical else "100% real ticks, diverged"

    for (label,symbol,arm),trades in sorted(cohorts.items()):
        months=defaultdict(list)
        stages=defaultdict(list)
        for row in trades:
            month=row["time"][:7]
            months[month].append(row)
            stages[chronology(month)].append(row)
            realized.append(dict(window=label,symbol=symbol,treatment=arm,month=month,time=row["time"],
                                 setup=row.get("setup",""),strategy=row["strategy"],regime=row["regime"],
                                 direction=row["direction"],session=row["session_id"],position=row["position"],
                                 net=row["net"],initial_risk=row["initial_risk"],net_r=row["net_r"],
                                 mfe_r=row.get("mfe_r",""),mae_r=row.get("mae_r",""),
                                 gross_r=money(row,"gross")/money(row,"initial_risk") if money(row,"initial_risk")>0 else "",
                                 peak_minus_realized_gross_r=round(max(0,money(row,"mfe_r")-money(row,"gross")/money(row,"initial_risk")),6)
                                 if int(row.get("observations",0))>0 and money(row,"initial_risk")>0 else ""))
        chronological.extend(group_stats(trades,label,symbol,arm))
        if label in {"long","cached"}:
            for block,rows in sorted(stages.items()):
                period=f"{label} | {block}"
                chronological.extend(group_stats(rows,period,symbol,arm))
                if arm in V32_BASELINE.values():
                    stress.extend(stress_results(rows,period,symbol,arm))
        for month,rows in sorted(months.items()):
            by_month.extend(dict(run=label,**row) for row in group_stats(rows,month,symbol,arm))
        month_net={month:round(sum(money(row,"net") for row in rows),2) for month,rows in months.items()}
        if month_net:
            consistency.append(dict(window=label,symbol=symbol,treatment=arm,months_with_trades=len(month_net),
                                    profitable_months=sum(net>0 for net in month_net.values()),
                                    losing_months=sum(net<0 for net in month_net.values()),
                                    flat_months=sum(net==0 for net in month_net.values()),
                                    best_month=max(month_net,key=month_net.get),best_month_net=max(month_net.values()),
                                    worst_month=min(month_net,key=month_net.get),worst_month_net=min(month_net.values())))
        if arm in V32_BASELINE.values():
            stress.extend(stress_results(trades,label,symbol,arm))

    for label,symbol in sorted({(label,symbol) for label,symbol,_ in cohorts}):
        runs={arm:rows for (period,pair,arm),rows in cohorts.items() if period==label and pair==symbol}
        matched.extend(comparisons(runs,label,symbol))
        if label in {"long","cached"}:
            for stage in sorted({chronology(entry_day(row)[:7]) for trades in runs.values() for row in trades}):
                matched.extend(comparisons({arm:[row for row in trades if chronology(entry_day(row)[:7])==stage]
                                            for arm,trades in runs.items()},f"{label} | {stage}",symbol))
    for label in sorted({label for label,_,_ in cohorts}):
        pooled=defaultdict(list)
        instruments=set()
        for (period,symbol,arm),rows in cohorts.items():
            if period==label and arm in V32_BASELINE.values():
                pooled[arm].extend(rows)
                instruments.add(symbol)
        if len(instruments)>1:
            matched.extend(comparisons(pooled,label,"Forex pooled"))

    args.output.mkdir(parents=True,exist_ok=True)
    for name,rows in (("native_matrix",matrix),("native_controls",direct),("performance",chronological),
                      ("monthly_performance",by_month),("monthly_consistency",consistency),
                      ("exit_comparisons",matched),("cost_sensitivity",stress),
                      ("realized_positions",realized)):
        csv_output(args.output/f"{name}.csv",rows)
    for error in errors:
        error["error"]=error["error"].replace(str(ROOT)+chr(92),"")
    manifest=dict(matrix_cases=len(matrix),reconciled_matrix_cases=sum(
        not item["error"] and item["ledger_difference"]!="" and abs(item["ledger_difference"])<=0.01
        for item in matrix),direct_runs=len(direct),errors=errors,holdout="2026-12 through 2027-05, excluded")
    (args.output/"run_manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    dashboard(args.output/"performance.html",chronological,title="TRB1 V3.3 performance",
              description="Completed MT5 positions across historical, exploratory and delay-stress runs. "
                          "Monthly and opportunity evidence are available alongside this dashboard.")
    print(json.dumps(manifest,indent=2),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("studies",type=Path,nargs="+")
    parser.add_argument("--exploratory",type=Path)
    merge(parser.parse_args())


if __name__=="__main__":
    main()
