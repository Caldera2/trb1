"""Measure prospective price behaviour with the frozen V4 Bid/Ask replay."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

from run_trb1_v42_smoke import rows
from trb1_v41_funnel import write
from trb1_v41_history import TAPE, digest
from trb1_v4_replay import Market, Tape, replay, row_result

ROOT = Path(__file__).resolve().parents[1]
FIRST_DAY = int(datetime(2027, 9, 1, tzinfo=timezone.utc).timestamp())*1000
OUTCOME_RELEASE = datetime(2028, 3, 1, tzinfo=timezone.utc)
LAST_DAY = int(OUTCOME_RELEASE.timestamp())*1000
V4_PROTOCOL = ROOT/"checks/orb_v4/protocol.json"


def market_data(row):
    return Market(
        point=float(row["point"]), tick_size=float(row["tick_size"]),
        minimum_lot=float(row["minimum_lot"]), contract=float(row["contract"]), price_currency=row["currency"],
        spread_points=float(row["spread_points_cap"]), spread_reward_ratio=float(row["spread_reward_cap"]),
        spread_stop_ratio=float(row["spread_stop_cap"]), minimum_stop_distance=float(row["min_stop_distance"]),
        max_chase_atr=float(row["max_chase_atr"]), limit_distance_atr=float(row["limit_distance_atr"]),
    )


def follow(row, tape, policy):
    if row["native_reason"]!="shadow_eligible":
        return row_result("native_gate_rejected")
    limit = row["method"]=="V3_LIMIT"
    return replay(dict(decision_msc=int(row["decision_msc"]), strict_quote=True,
                       decision_bid=float(row["bid"]), decision_ask=float(row["ask"]),
                       method=row["method"], direction=int(row["direction"]),
                       entry_reference=float(row["entry"] if limit else row["reference"]),
                       trigger=float(row["trigger"]), stop=float(row["stop"]), atr=float(row["atr"]),
                       min_stop_distance=float(row["min_stop_distance"]), expiry_msc=int(row["expiry"])*1000,
                       session_end_msc=int(row["end"])*1000), tape, market_data(row), policy)


def load_prospective(signals, quotes, marker):
    state, = rows(marker)
    start, end = int(state["from"])*1000, int(state["until"])*1000
    if state["status"]!="closed" or not FIRST_DAY <= start < end <= LAST_DAY:
        raise ValueError("Follow-up accepts completed captures inside the registered prospective blocks only.")
    count = int(state["quote_count"])
    if count<=0 or quotes.stat().st_size!=count*TAPE.itemsize:
        raise ValueError("Quote file size disagrees with the completion marker.")
    data = np.memmap(quotes, dtype=TAPE, mode="r")
    t, bid, ask = (data[name] for name in ("time_msc","bid","ask"))
    if not (start<=t[0]<=t[-1]<end and int(state["last_quote"])==t[-1] and np.all(t[:-1]<=t[1:])
            and np.all((0<bid) & (bid<=ask) & np.isfinite(ask))):
        raise ValueError("Quote bounds or Bid/Ask order failed.")
    captured = rows(signals)
    if len(captured)!=int(state["signal_count"]):
        raise ValueError("Signal row count disagrees with the completion marker.")
    if any(row["qualification"]!="Shadow" or not start<=int(row["decision_msc"])<end for row in captured):
        raise ValueError("Unexpected signal qualification or timestamp.")
    if len({(row["symbol"],row["arm"]) for row in captured})>1:
        raise ValueError("Use a single monitor capture per input.")
    return captured,Tape(t,bid,ask)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("signals","quotes","complete","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    if datetime.now(timezone.utc)<OUTCOME_RELEASE:
        parser.error("Prospective outcome review opens after both registered blocks close.")
    signals,tape=load_prospective(args.signals,args.quotes,args.complete)
    policy=json.loads(V4_PROTOCOL.read_text(encoding="utf-8"))["policy"]
    outcomes=[row | follow(row,tape,policy) for row in signals]
    if outcomes:
        write(args.output,outcomes)
    else:
        args.output.write_text("symbol,arm,strategy,setup,qualification,replay_status\n",encoding="utf-8")
    evidence=dict(rows=len(outcomes), result_type="prospective hypothetical fixed exits",
                  source_sha256={name:digest(getattr(args,name)) for name in ("signals","quotes","complete")},
                  frozen_protocol_sha256=digest(V4_PROTOCOL), output_sha256=digest(args.output))
    args.output.with_suffix(".manifest.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
