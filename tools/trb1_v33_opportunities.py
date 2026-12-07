"""Replay emitted TRB1 opportunities against chronological broker Bid/Ask quotes."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import mean

import numpy as np

from run_trb1_v31 import MODELS, journal_rows
from run_trb1_v32 import instrument_input
from trb1_v32_results import csv_output, wilson

LEVELS = (0.5, 1, 2, 3)
HORIZON_MS = 4 * 60 * 60 * 1000
QUOTE_GAP_MS = 5 * 60 * 1000


def epoch(value):
    if not value or value.startswith("1970"):
        return 0
    return int(datetime.strptime(value, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())*1000


def first(mask, fallback):
    indices = np.flatnonzero(mask)
    return int(indices[0]) if len(indices) else fallback


def model_outcome(row, tape, spec, preset, delay, commission):
    timestamps, bid, ask = tape
    decided = int(row.get("decision_msc") or 0)
    decision = decided or epoch(row["time"])
    result = dict(decision_msc=decision, clock="native_ms" if decided else "after_journal_second",
                  replay_status="", simulated_entry="", initial_sl=row["stop"], initial_tp=row["eligibility_target"],
                  fill_msc="", exit_msc="", initial_risk_usd="", entry_delay_seconds="", signal_age_seconds="",
                  entry_extension_r="", structural_padding_r="", spread_to_risk="",
                  mfe_r="", mae_r="", false_breakout="", execution_cost_r="", giveback_r="",
                  hypothetical_net_r="", exit_reason="", milestone_complete=False)
    for label in ("0p5", "1", "2", "3"):
        result[f"hit_{label}r"] = ""
        result[f"seconds_to_{label}r"] = ""

    def rejected(reason):
        result["replay_status"] = reason
        return result

    if decision < timestamps[0] or decision >= timestamps[-1]:
        return rejected("outside_quote_coverage")
    left = int(np.searchsorted(timestamps, decision, side="left"))
    if decided:
        right = int(np.searchsorted(timestamps, decision, side="right"))
        if not np.any(np.isclose(bid[left:right], float(row["decision_bid"]), rtol=0, atol=spec["point"]/10)
                      & np.isclose(ask[left:right], float(row["decision_ask"]), rtol=0, atol=spec["point"]/10)):
            return rejected("decision_quote_mismatch")
    earliest = decision + delay if decided else decision + 1000 + delay
    placement = int(np.searchsorted(timestamps, earliest))
    if placement >= len(timestamps) or timestamps[placement] - earliest > 5000:
        return rejected("no_executable_quote")
    expiry = epoch(row["expiry"])
    if expiry <= timestamps[placement]:
        return rejected("proposal_expired")

    side = int(row["direction"])
    buy = side > 0
    entry_side, exit_side = (ask, bid) if buy else (bid, ask)
    limit = row["method"] == "V3_LIMIT"
    entry = float(row["planned_entry"] or row["entry"]) if limit else float(entry_side[placement])
    stop = float(row["stop"])
    target = float(row["eligibility_target"])
    risk, reward = side*(entry-stop), side*(target-entry)
    min_distance = float(row.get("min_stop_distance") or 0) or spec["stop_points"]*spec["point"]
    if min(entry, stop, target, risk, reward) <= 0 or min(risk, reward) < min_distance:
        return rejected("invalid_protection")
    if risk * spec["contract"] * spec["minimum_lot"] / (entry if spec["price_currency"] == "JPY" else 1) > (
        993 * float(preset["InpRiskPercent"]) / 100
    ):
        return rejected("minimum_lot_over_budget")
    max_spread = min(float(preset["InpMaxSpreadPoints"])*spec["point"],
                     float(preset.get("InpV3SpreadRisk", .20))*risk,
                     float(preset.get("InpV32SpreadReward", .15))*reward)
    if ask[placement]-bid[placement] > max_spread+1e-10:
        return rejected("spread_protection")
    trigger = float(row.get("trigger") or 0)
    atr = float(row.get("decision_atr") or 0)
    reference = float(row.get("reference") or row.get("planned_entry") or 0)
    if atr > 0:
        chase = float(preset.get("InpV3MaxChaseATR", "1.5")) * atr
        if limit and side*(entry_side[placement]-entry) > float(preset.get("InpV3LimitDistanceATR","4.0"))*atr:
            return rejected("limit_too_far")
        if not limit and (side*(entry-reference)>chase or row["method"]=="V3_BREAKOUT" and side*(entry-trigger)>chase):
            return rejected("entry_extension")
    if not limit:
        if trigger > 0 and side*(float(bid[placement])-trigger)<=0:
            return rejected("trigger_invalidated")
        if side*(float(exit_side[placement])-stop) < min_distance:
            return rejected("broker_stop_distance")
        fill = placement
    else:
        limit_gap = side*(float(entry_side[placement])-entry)
        if limit_gap <= 0 or limit_gap < min_distance:
            return rejected("limit_marketable_or_too_close")
        last = int(np.searchsorted(timestamps, expiry))
        gaps = np.diff(timestamps[placement:last]) > QUOTE_GAP_MS
        first_gap = first(gaps,len(gaps))
        if first_gap < len(gaps):
            last = placement + first_gap + 1
        fills = side*(entry_side[placement:last]-entry) <= 0
        spreads = ask[placement:last]-bid[placement:last]
        fill_offset = first(fills, len(fills))
        cancel = first(spreads>max_spread+1e-10, len(fills))
        if cancel < len(fills) and cancel <= fill_offset:
            return rejected("pending_canceled_spread")
        if fill_offset == len(fills):
            return rejected("pending_unobserved_gap" if first_gap < len(gaps) else "limit_expired_or_unobserved")
        fill = placement + fill_offset

    quotes_end = int(timestamps[-1])
    session_end = int(row.get("session_end") or 0)*1000
    horizon = min(session_end, int(timestamps[fill])+HORIZON_MS) if session_end else int(timestamps[fill])+HORIZON_MS
    if horizon <= timestamps[fill]:
        return rejected("session_closed")
    end = min(int(np.searchsorted(timestamps, horizon, side="right")), len(timestamps))
    gaps = np.diff(timestamps[fill:end]) > QUOTE_GAP_MS
    first_gap = first(gaps,len(gaps))
    if first_gap < len(gaps):
        end = fill + first_gap + 1
    close_quotes = exit_side[fill:end]
    moves = side * (close_quotes-entry) / risk
    stop_at = first(moves<=-1, len(moves))
    path = moves[:min(stop_at + 1, len(moves))]
    complete = stop_at < len(moves) or (first_gap == len(gaps) and quotes_end >= horizon and
                                         horizon-timestamps[end-1] <= QUOTE_GAP_MS)
    reached = []
    for level, label in zip(LEVELS, ("0p5", "1", "2", "3")):
        index = first(path>=level, len(path))
        hit = index < len(path)
        reached.append(index)
        result[f"hit_{label}r"] = int(hit) if hit or complete else ""
        if hit:
            result[f"seconds_to_{label}r"] = round((timestamps[fill+index]-timestamps[fill])/1000,3)

    target_at = first(moves>=reward/risk, len(moves))
    reached_exit = min(target_at, stop_at, len(moves)-1)
    reason = "stop" if stop_at < target_at and stop_at < len(moves) else (
        "target" if target_at < len(moves) else "time_cut" if complete else "censored")
    realized = None if reason == "censored" else float(moves[reached_exit])
    lot_risk = risk*spec["contract"]/(entry if spec["price_currency"] == "JPY" else 1)
    commission_r = commission/lot_risk
    spread_r = float(ask[fill]-bid[fill])/risk
    structure = float(row.get("structural_stop") or 0)
    origin = int(row.get("origin") or 0) * 1000
    false_breakout = ""
    if row["method"]=="V3_BREAKOUT" and trigger > 0 and (complete or reached[1] < len(path)):
        through = min(len(path), reached[1])
        false_breakout = int(np.any(side*(bid[fill:fill+through]-trigger)<=0))
    result.update(replay_status="filled", simulated_entry=entry, fill_msc=int(timestamps[fill]),
                  exit_msc=int(timestamps[fill+reached_exit]) if realized is not None else "",
                  initial_risk_usd=round(lot_risk*spec["minimum_lot"],5),
                  entry_delay_seconds=round((timestamps[fill]-decision)/1000,3),
                  signal_age_seconds=round((timestamps[fill]-origin)/1000,3) if origin else "",
                  entry_extension_r=round(side*(entry-reference)/risk,6) if reference else "",
                  structural_padding_r=round(side*(structure-stop)/risk,6) if structure else "",
                  spread_to_risk=round(spread_r,6), mfe_r=round(max(0,float(path.max())),6),
                  mae_r=round(min(0,float(path.min())),6), false_breakout=false_breakout,
                  execution_cost_r=round(commission_r+spread_r,6), exit_reason=reason,
                  giveback_r=round(max(0.0,float(moves[:reached_exit+1].max())-realized),6) if realized is not None else "",
                  hypothetical_net_r=round(realized-commission_r,6) if realized is not None else "", milestone_complete=complete)
    return result


def summarize(rows, label, symbol, model, mode, disposition):
    filled = [row for row in rows if row["replay_status"]=="filled"]
    result = dict(sample=label, symbol=symbol, strategy=model, qualification=mode, disposition=disposition,
                  emitted=len(rows), hypothetical_fills=len(filled))
    for level in ("0p5", "1", "2", "3"):
        field=f"hit_{level}r"
        eligible=[item for item in filled if item["milestone_complete"]]
        hits=sum(item[field] for item in eligible)
        lower,upper=wilson(hits,len(eligible)) if eligible else ("","")
        result.update({f"eligible_{level}r":len(eligible), f"probability_{level}r":hits/len(eligible) if eligible else "",
                       f"{level}r_ci_low":lower, f"{level}r_ci_high":upper})
        times=[item[f"seconds_to_{level}r"] for item in eligible if item[field]]
        result[f"mean_seconds_to_{level}r"]=round(mean(times),3) if times else ""
    for field in ("entry_delay_seconds","signal_age_seconds","entry_extension_r","structural_padding_r",
                  "spread_to_risk","mfe_r","mae_r","false_breakout","execution_cost_r","giveback_r","hypothetical_net_r"):
        values=[item[field] for item in filled if item[field]!=""]
        result[f"mean_{field}"]=round(mean(values),6) if values else ""
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", nargs=4, action="append", required=True,
                        metavar=("LABEL","SYMBOL","JOURNAL","QUOTES_FOLDER"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--delay-ms", type=int, default=250)
    parser.add_argument("--round-trip-usd-per-lot", type=float, default=7)
    args=parser.parse_args()
    if args.delay_ms<0 or args.round_trip_usd_per_lot<0:
        parser.error("Delay and cost must be non-negative.")
    args.output.mkdir(parents=True,exist_ok=True)
    outcomes, summaries, blocking=[],[],[]
    for label,symbol,journal,root in args.sample:
        root=Path(root)
        specs=json.loads((root/"coverage.json").read_text())
        spec=next(item for item in specs if item["symbol"]==symbol)
        with (root/f"{symbol}.npz").open("rb") as data:
            if hashlib.file_digest(data,"sha256").hexdigest()!=spec["sha256"]:
                raise ValueError(f"Quote hash mismatch for {label}/{symbol}")
        with np.load(root/f"{symbol}.npz",allow_pickle=False) as bundle:
            tape=(bundle["time_msc"],bundle["bid"],bundle["ask"])
        preset=instrument_input(symbol)
        if spec["price_currency"] not in {"USD","JPY"}:
            raise ValueError("USD account quotes currently support USD or USDJPY.")
        native=journal_rows(Path(journal))
        groups=defaultdict(list)
        incumbents=[item for item in native if item["event"]=="closed" and int(item.get("opened_msc") or 0)>0]
        seen=set()
        for item in native:
            if item["event"]!="signal" or item["direction"] not in {"1","-1"}:
                continue
            key=(item["setup"],item["session_id"],item["time"],item.get("decision_msc",""))
            if key in seen:
                raise ValueError(f"Duplicate opportunity {label}/{symbol}/{key}")
            seen.add(key)
            data=model_outcome(item,tape,spec,preset,args.delay_ms,args.round_trip_usd_per_lot)
            matched_incumbents=[pos for pos in incumbents if int(pos["opened_msc"])<=data["decision_msc"]<int(pos["closed_msc"])]
            incumbent=matched_incumbents[0] if len(matched_incumbents)==1 else None
            row=dict(sample=label,symbol=symbol,time=item["time"],strategy=item["strategy"],setup=item["setup"],
                     direction=item["direction"],regime=item["regime"],session=item["session_id"],
                     qualification=item["qualification"],disposition=item["status"],method=item["method"],
                     signal_score=item["score"],incumbent_score=item["occupant_score"],
                     incumbent_setup=incumbent["setup"] if incumbent and item["status"]=="occupied_shadow" else "",
                     incumbent_realized_r=incumbent["net_r"] if incumbent and item["status"]=="occupied_shadow" else "",
                     incumbent_age_seconds=round((data["decision_msc"]-int(incumbent["opened_msc"]))/1000,3)
                     if incumbent and item["status"]=="occupied_shadow" else "",
                     **data)
            outcomes.append(row)
            groups[(item["strategy"],item["qualification"],item["status"])].append(row)
            groups[(item["strategy"],"All","All")].append(row)
        for model in MODELS:
            groups.setdefault((model,"All","All"),[])
        summaries.extend(summarize(batch,label,symbol,*key) for key,batch in sorted(groups.items()))
        occupied=[row for row in outcomes if row["sample"]==label and row["symbol"]==symbol
                  and row["disposition"]=="occupied_shadow"]
        higher=[row for row in occupied if 0<=int(row["incumbent_score"])<int(row["signal_score"])]
        one_r=[row for row in higher if row["hit_1r"]==1]
        blocking.append(dict(sample=label,symbol=symbol,occupied=len(occupied),
                             occupied_replay_fills=sum(row["replay_status"]=="filled" for row in occupied),
                             higher_score=len(higher),higher_reached_1r=len(one_r),
                             higher_reached_1r_with_losing_incumbent=sum(
                                 row["incumbent_realized_r"]!="" and float(row["incumbent_realized_r"])<0 for row in one_r)))
        print(f"{label}/{symbol} {sum(len(batch) for key,batch in groups.items() if key[1]=='All')} emitted",flush=True)
    csv_output(args.output/"opportunity_paths.csv",outcomes)
    csv_output(args.output/"opportunity_summary.csv",summaries)
    csv_output(args.output/"position_blocking.csv",blocking)


if __name__=="__main__":
    main()
