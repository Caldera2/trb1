"""Build and analyze the preregistered TRB1 V4 entry edge dataset."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path
from statistics import median

import numpy as np

from run_trb1_v3 import ROOT, digest
from run_trb1_v32 import instrument_input
from trb1_v4_replay import Market, Tape, replay, row_result
from trb1_v4_stats import analyze_experiments
from trb1_v4_variants import BAR_MSC, Session, bars_from_quotes, generate_candidates

PROTOCOL = ROOT/"checks/orb_v4/protocol.json"
CONTROL_LABELS = {"orb_control":"ORB","trend_control":"Trend"}


def date_ms(value):
    return int(datetime.fromisoformat(value.replace(".","-")).replace(tzinfo=timezone.utc).timestamp())*1000


def audit_ms(value):
    return int(datetime.strptime(value,"%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())*1000


def broker_day(stamp):
    return datetime.fromtimestamp(stamp/1000,timezone.utc).date().isoformat()


def rows(path, delimiter=";"):
    with path.open(newline="",encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream,delimiter=delimiter))


def csv_output(path, data):
    fields=list(dict.fromkeys(field for row in data for field in row)) or ["status"]
    with path.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)


def strategy_summary(path,protocol,performance):
    groups={(row["experiment"],row["symbol"]):row for row in performance if row["period"]=="evaluation_pooled"}
    symbols=protocol["symbols"]
    lines=["# Per-strategy results",
           "",
           "Each cell shows the number of nonoverlapping evaluation fills followed by mean stressed net R. "
           "A dash indicates no measurable expectancy. Consult the coverage manifest for missing windows.",
           "",
           "| Strategy | "+" | ".join(symbols)+" |",
           "|---|"+"---:|"*len(symbols)]
    for model in protocol["experiments"]:
        cells=[]
        for symbol in symbols:
            group=groups[model,symbol]
            expectancy=group["mean_stress_r"]
            cells.append(f"{group['independent_fills']} / —" if expectancy=="" else
                         f"{group['independent_fills']} / {expectancy:+.3f}R")
        lines.append("| "+model+" | "+" | ".join(cells)+" |")
    lines.extend(["","[Uncertainty and chronology](performance.csv) · [Matched comparisons](comparisons.csv) "
                  "· [Qualification](qualification.csv) · [Coverage](manifest.json)"])
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")


def load_tape(directory, spec, window, holdout):
    file=directory/f"{spec['symbol']}.npz"
    if not spec.get("sha256") or digest(file)!=spec["sha256"]:
        raise ValueError("Missing or mismatched Headway quote fingerprint")
    with np.load(file,allow_pickle=False) as arrays:
        tape=Tape(arrays["time_msc"],arrays["bid"],arrays["ask"])
    if (not len(tape.time) or tape.time.shape!=tape.bid.shape or tape.time.shape!=tape.ask.shape
            or np.any(tape.time[:-1]>tape.time[1:]) or not np.all(np.isfinite(tape.bid))
            or not np.all(np.isfinite(tape.ask)) or np.any(tape.bid<=0) or np.any(tape.ask<tape.bid)
            or tape.time[0]<date_ms(window["from"]) or tape.time[-1]>=date_ms(window["to"])
            or tape.time[-1]>=date_ms(holdout)):
        raise ValueError("Quote tape violates registered date, price or ordering bounds")
    return tape


def instrument(symbol,spec):
    p=instrument_input(symbol)
    point=float(spec["point"])
    tick_size=float(spec.get("tick_size") or point)
    return Market(point,tick_size,float(spec["minimum_lot"]),
                  float(spec["contract"]),spec["price_currency"],float(p["InpMaxSpreadPoints"]),
                  float(p.get("InpV32SpreadReward",.15)),float(p.get("InpV3SpreadRisk",.20)),
                  point*max(float(spec.get("stop_points") or 0),float(spec.get("freeze_points") or 0))+tick_size,
                  float(p.get("InpV3MaxChaseATR",1.5)),float(p.get("InpV3LimitDistanceATR",4.0)))


def bar_features(bars,policy):
    lookup={}
    tr,trail,closes,ema_history=deque(maxlen=14),deque(maxlen=policy["volatility_lookback_atrs"]),deque(maxlen=20),deque(maxlen=4)
    ema=None
    previous=None
    for bar in bars:
        if previous is not None and bar.start_msc!=previous.start_msc+BAR_MSC:
            tr.clear()
            trail.clear()
            closes.clear()
            ema_history.clear()
            ema=previous=None
        if previous is not None:
            tr.append(max(bar.high-bar.low,abs(bar.high-previous.close),abs(bar.low-previous.close)))
        closes.append(bar.close)
        if ema is not None:
            ema+=(bar.close-ema)*2/21
        elif len(closes)==20:
            ema=sum(closes)/20
        if ema is not None:
            ema_history.append(ema)
        atr=sum(tr)/14 if len(tr)==14 else 0
        volatility=""
        if atr>0:
            if len(trail)==trail.maxlen:
                normal=median(trail)
                if normal>0:
                    ratio=atr/normal
                    volatility=("low" if ratio<policy["volatility_low_ratio"] else
                                "high" if ratio>policy["volatility_high_ratio"] else "normal")
            trail.append(atr)
        signed_slope=(ema_history[-1]-ema_history[0])/atr if atr>0 and len(ema_history)==4 else ""
        lookup[bar.start_msc+BAR_MSC]=(atr,volatility,signed_slope,bar.close-bar.open,bar.close)
        previous=bar
    return lookup


def frozen_sessions(context):
    windows={}
    exact={}
    for row in context:
        session=Session(row["session"],int(row["start_msc"]),int(row["range_end_msc"]),
                        int(row["cutoff_msc"]),int(row["end_msc"]))
        windows[(session.name,session.start_msc)]=session
        exact[(row["session"],int(row["time_msc"]))]=row
    return windows,exact


def features(proposal,lookup,context=None):
    end=int(proposal["decision_msc"])//BAR_MSC*BAR_MSC
    atr,vol,slope,body,_=lookup.get(end,(0,"","",0,0))
    fact=float(proposal.get("atr") or atr)
    side=int(proposal["direction"])
    width=float(proposal.get("opening_width") or 0)
    if context:
        upper=float(context["opening_high"])
        lower=float(context["opening_low"])
        width=upper-lower
        level=float(context["liquidity_above"] if side>0 else context["liquidity_below"])
        current=float(context["ask"] if side>0 else context["bid"])
        distance=side*(level-current) if level else 0
        liquidity=distance/fact if distance>0 and fact else ""
        displacement=side*float(context["closed_body"])/fact if fact else ""
        votes=int(context["trend_votes"])
    else:
        upper=proposal.get("opening_high","")
        lower=proposal.get("opening_low","")
        liquidity=proposal.get("liquidity_distance_atr")
        displacement=proposal.get("displacement_atr")
        votes=""
    structure=float(proposal["structural_stop"])
    stop=float(proposal["stop"])
    age=(proposal["decision_msc"]-proposal["origin_msc"])/BAR_MSC if proposal["origin_msc"] else ""
    return dict(atr=fact or "",volatility=vol,opening_high=upper,opening_low=lower,
                opening_width=width or "",opening_width_atr=width/fact if width and fact else "",
                directional_trend_atr=side*slope if slope!="" else "",native_trend_votes=votes,
                liquidity_distance_atr=liquidity,displacement_atr=displacement,
                closed_body_atr=side*body/atr if atr else "",
                stop_padding_atr=side*(structure-stop)/fact if fact and structure and stop else "",
                setup_age_bars=round(age,5) if age!="" else "")


def native_proposal(item, period):
    stamp=int(item["decision_msc"])
    label=item["strategy"]
    return dict(experiment=label,symbol=item["symbol"],period=period,session=item["session_id"],
                identity=f"{period}/{item['symbol']}/{item['session_id']}/{item['setup']}/{stamp}",
                setup=item["setup"],decision_msc=stamp,origin_msc=int(item["origin"])*1000,
                session_end_msc=int(item["session_end"])*1000,expiry_msc=audit_ms(item["expiry"]),
                direction=int(item["direction"]),mode=item["qualification"],disposition=item["status"],
                regime=item["regime"],score=int(item["score"]),method=item["method"],
                trigger=float(item["trigger"]),entry_reference=float(item["planned_entry"] if item["method"]=="V3_LIMIT" else item["reference"]),
                planned_entry=float(item["planned_entry"]),
                structural_stop=float(item["structural_stop"]),stop=float(item["stop"]),atr=float(item["decision_atr"]),
                min_stop_distance=float(item["min_stop_distance"]),decision_bid=float(item["decision_bid"]),
                decision_ask=float(item["decision_ask"]),strict_quote=True,source="native_shadow")


def control_index(context,sessions,variants,lookup,minimum_distance):
    anchors=defaultdict(list)
    seen=set()
    for row in context:
        session,label=int(row["start_msc"]),row["session"]
        stamp=int(row["bar_msc"])
        atr,vol,_,_,close=lookup.get(stamp,(0,"","",0,0))
        if not vol or (session,label,stamp) in seen:
            continue
        seen.add((session,label,stamp))
        window=sessions[(label,session)]
        for side in (1,-1):
            anchors["Random",session,label,side,vol].append(dict(decision_msc=stamp,entry_reference=close,
                    atr=atr,expiry_msc=min(window.cutoff_msc,stamp+60_000),session_end_msc=window.end_msc,
                    min_stop_distance=minimum_distance.get((label,stamp),0)))
    for variant in variants:
        if variant["strategy"] not in CONTROL_LABELS:
            continue
        stamp=int(variant["decision_msc"])
        atr,vol,_,_,_=lookup.get(stamp,(0,"","",0,0))
        if vol:
            anchors[CONTROL_LABELS[variant["strategy"]],variant["session_start_msc"],variant["session"],
                    variant["direction"],vol].append(variant | {
                        "min_stop_distance":minimum_distance.get((variant["session"],stamp),0)
                    })
    return anchors


def choose_control(source,name,anchors,protocol):
    lookup=(name,source["session_start_msc"],source["session"],source["direction"],source["volatility"])
    minimum=protocol["policy"]["random_anchor_min_minutes"]*60_000
    candidates=[item for item in anchors.get(lookup,[]) if name!="Random" or
                abs(item["decision_msc"]-source["decision_msc"])>=minimum]
    if not candidates:
        return None
    seed=protocol["statistics"]["seed"]
    return min(candidates,key=lambda item:sha256(
        f"{seed}|{source['identity']}|{name}|{item['decision_msc']}".encode()).digest())


def describe_trade(proposal,context,market,lookup,tape):
    enriched=proposal | features(proposal,lookup,context)
    start=int(context["start_msc"]) if context else int(proposal.get("session_start_msc") or 0)
    enriched["session_start_msc"]=start
    enriched["date"]=broker_day(start or proposal["decision_msc"])
    if enriched["source"]=="reconstructed":
        steps=enriched["stop"]/market.tick_size
        grid=floor(steps+1e-9) if enriched["direction"]>0 else ceil(steps-1e-9)
        enriched["stop"]=grid*market.tick_size
    quote=tape.index(proposal["decision_msc"],right=True)-1
    risk=proposal["direction"]*(float(proposal.get("planned_entry") or proposal["entry_reference"])-enriched["stop"])
    enriched["price_risk_at_decision"]=round(risk,10)
    enriched["decision_spread_to_risk"]=""
    if risk>0 and context:
        enriched["decision_spread_to_risk"]=round((float(context["ask"])-float(context["bid"]))/risk,8)
    elif risk>0 and quote>=0 and proposal["decision_msc"]-tape.time[quote]<=5_000:
        enriched["decision_spread_to_risk"]=round(float(tape.ask[quote]-tape.bid[quote])/risk,8)
    return enriched


def run_case(casepath, entry, tape, spec, protocol):
    period,symbol=entry["period"],entry["symbol"]
    journal=casepath/"journal.csv"
    ctx=casepath/"context.csv"
    if digest(journal)!=entry["journal_sha256"] or digest(ctx)!=entry["context_sha256"]:
        raise ValueError("Native capture did not match the registered artifact hashes")
    context=rows(ctx)
    windows,exact=frozen_sessions(context)
    bars=bars_from_quotes(tape.time,tape.bid)
    lookup=bar_features(bars,protocol["policy"])
    market=instrument(symbol,spec)
    generated=generate_candidates(symbol,bars,list(windows.values()))
    minimum_distance={(row["session"],int(row["bar_msc"])):float(row["initial_min_stop_distance"])
                      for row in context}
    anchors=control_index(context,windows,generated,lookup,minimum_distance)
    proposals=[]
    scan=Counter()
    emissions=Counter()
    for item in rows(journal):
        if item["event"]=="signal":
            proposal=native_proposal(item,period)
            identity=proposal["identity"]
            emissions[identity]+=1
            if emissions[identity]>1:
                proposal["identity"]=f"{identity}/emission-{emissions[identity]}"
            proposals.append(proposal)
        elif item["event"]=="scan":
            scan[item["strategy"],item["qualification"],item["status"]]+=int(item["observations"])
    for item in generated:
        if item["strategy"] not in CONTROL_LABELS:
            proposals.append(item | dict(experiment=item["strategy"],period=period,
                            identity=f"{period}/{item['setup']}",mode="Shadow",disposition="registered_variant",
                            regime="",score="",strict_quote=False,source="reconstructed",
                            min_stop_distance=minimum_distance.get((item["session"],item["decision_msc"]),0)))
    paths,controls=[],[]
    for proposal in proposals:
        if proposal["source"]=="native_shadow":
            frame=exact.get((proposal["session"],proposal["decision_msc"]))
        else:
            frame=None
        source=describe_trade(proposal,frame,market,lookup,tape)
        if proposal["disposition"] not in {"shadow_eligible","registered_variant"}:
            outcome=row_result("native_gate_rejected")
        elif proposal["source"]=="native_shadow" and not frame:
            outcome=row_result("context_unavailable")
        elif not source["volatility"]:
            outcome=row_result("volatility_history_unavailable")
        else:
            outcome=replay(source,tape,market,protocol["policy"])
        source.update(outcome)
        paths.append(source)
        if outcome["replay_status"]!="filled":
            continue
        for control in protocol["controls"]:
            selected=choose_control(source,control,anchors,protocol)
            if selected is None:
                controls.append(dict(control=control,matched_to=source["identity"],period=period,
                                     symbol=symbol,replay_status="no_matched_anchor"))
                continue
            stamp=selected["decision_msc"]
            plan=dict(control=control,matched_to=source["identity"],symbol=symbol,period=period,
                      identity=f"{control}/{symbol}/{source['session']}/{source['direction']}/{stamp}",
                      session=source["session"],direction=source["direction"],date=source["date"],
                      volatility=source["volatility"],decision_msc=stamp,method="market",
                      entry_reference=selected["entry_reference"],atr=selected["atr"],trigger=0,
                      expiry_msc=selected["expiry_msc"],session_end_msc=selected["session_end_msc"],
                      min_stop_distance=selected.get("min_stop_distance",0))
            plan["trigger"]=selected.get("trigger",0)
            controls.append(plan | replay(plan,tape,market,protocol["policy"],outcome["risk_ticks"]))
    scan_rows=[dict(period=period,symbol=symbol,experiment=key[0],mode=key[1],stage=key[2],count=count)
               for key,count in sorted(scan.items())]
    return paths,controls,scan_rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture",action="append",required=True,type=Path)
    parser.add_argument("--tape",nargs=2,action="append",required=True,metavar=("PERIOD","FOLDER"))
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    protocol=json.loads(PROTOCOL.read_text(encoding="utf-8"))
    sources={}
    for period,path in args.tape:
        if period not in protocol["periods"]:
            parser.error(f"Unknown preregistered period {period}")
        directory=Path(path)
        manifest=directory/"coverage.json"
        if not manifest.is_file():
            continue
        for spec in json.loads(manifest.read_text(encoding="utf-8-sig")):
            if spec.get("sha256"):
                sources[period,spec["symbol"]]=(directory,spec)
    valid_cases,failed,tape_failures,replaced={},[],[],[]
    for root in args.capture:
        register=json.loads((root/"capture.json").read_text(encoding="utf-8"))
        if register["protocol_sha256"]!=digest(PROTOCOL):
            raise ValueError("Capture disagrees with the frozen protocol")
        for case in register["cases"]:
            key=case["period"],case["symbol"]
            if "error" in case:
                failed.append({name:case[name] for name in ("period","symbol","start","end_exclusive","error")})
            else:
                if "quote_error" in case:
                    tape_failures.append(dict(period=key[0],symbol=key[1],case=case["case"],error=case["quote_error"]))
                if key in valid_cases:
                    replaced.append(dict(period=key[0],symbol=key[1],prior=valid_cases[key][0].name,
                                         selected=case["case"]))
                valid_cases[key]=(root/case["case"],case,register["binary_sha256"])
    all_paths,all_controls,all_scans=[],[],[]
    study=[]
    for period in protocol["periods"]:
        for symbol in protocol["symbols"]:
            key=period,symbol
            if key not in valid_cases or key not in sources:
                study.append(dict(period=period,symbol=symbol,status="unavailable",
                                  cause="native capture missing" if key not in valid_cases else "verified quote tape missing"))
                continue
            casepath,case,binary=valid_cases[key]
            directory,spec=sources[key]
            if case.get("quote_sha256") and case["quote_sha256"]!=spec["sha256"]:
                raise ValueError(f"Capture and same-agent quote tape do not agree for {key}")
            tape=load_tape(directory,spec,protocol["periods"][period],protocol["holdout"]["from"])
            signals,controls,scans=run_case(casepath,case,tape,spec,protocol)
            all_paths.extend(signals)
            all_controls.extend(controls)
            all_scans.extend(scans)
            study.append(dict(period=period,symbol=symbol,status="analyzed",native_signal_count=case["count"],
                              estimated_paths=len(signals),paths_filled=sum(row["replay_status"]=="filled" for row in signals),
                              captured_zero_orders=case["orders"]==0 and case["executions"]==0,
                              native_history_quality=case["quality"],native_start=case["start"],
                              native_end=case["end_exclusive"],journal_sha256=case["journal_sha256"],
                              context_sha256=case["context_sha256"],quote_sha256=spec["sha256"],
                              binary_sha256=binary,first_quote_msc=int(tape.time[0]),last_quote_msc=int(tape.time[-1])))
            print(f"{period} {symbol} {len(signals)} proposals and {len(controls)} control outcomes",flush=True)
    setup=[row for row in all_paths if row["replay_status"]=="filled"]
    baselines=[row for row in all_controls if row["replay_status"]=="filled"]
    findings=analyze_experiments(protocol,setup,baselines)
    from trb1_v4_features import analyze_features
    feature_results=analyze_features(protocol,[row | {"spread_to_risk":row["decision_spread_to_risk"]} for row in setup])

    args.output.mkdir(parents=True,exist_ok=True)
    csv_output(args.output/"opportunity_dataset.csv",all_paths)
    csv_output(args.output/"control_dataset.csv",all_controls)
    csv_output(args.output/"native_scan_coverage.csv",all_scans)
    counts=Counter((row["period"],row["symbol"],row["experiment"],row["replay_status"]) for row in all_paths)
    csv_output(args.output/"opportunity_funnel.csv",[dict(period=key[0],symbol=key[1],experiment=key[2],
                                                         status=key[3],count=count) for key,count in sorted(counts.items())])
    for name,data in findings.items():
        if isinstance(data,list):
            csv_output(args.output/f"{name}.csv",data)
    for name,data in feature_results.items():
        if isinstance(data,list):
            csv_output(args.output/f"{name}.csv",data)
    strategy_summary(args.output/"strategy_summary.md",protocol,findings["performance"])
    status=("complete_with_coverage_limits" if any(case["status"]=="unavailable" for case in study) else "complete")
    manifest=dict(protocol_sha256=digest(PROTOCOL),base=protocol["base"],status=status if all_paths else "no_data",
                  cases=study,capture_errors=failed,tape_errors=tape_failures,replaced_captures=replaced,
                  data_kind="offline hypothetical with frozen native Shadow signals",
                  native_order_submission=0,broker_submissions=0,registered_tests=375,counts=dict(proposals=len(all_paths),
                     source_fills=len(setup),control_fills=len(baselines)),statistics=findings["audit"],
                  features=feature_results["feature_summary"])
    (args.output/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
