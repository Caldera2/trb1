"""Read-only preflight and future supervisor for the exact authorized demo account."""

import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import time

from trb1_demo_maintenance import account_inventory, atomic, bot_processes, chart_fingerprint, connect, profile_name, task_snapshot
from trb1_forward_plan import HOLDOUT_END, RISK, SERVER, SYMBOLS, approval, run_magics, utc


def inspect(terminal, account):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING, symbol_info

    data = Path(terminal.data_path)
    active = profile_name(data)
    charts = chart_fingerprint(data/"MQL5/Profiles/Charts"/active)
    positions, pending = account_inventory()
    equity = account.equity
    cash = dict(zip(("per_trade", "aggregate_stop_risk", "broker_day_loss"), (equity*r/100 for r in RISK)))
    contracts = {}
    for symbol in SYMBOLS:
        spec = symbol_info(symbol)
        if spec is None:
            contracts[symbol] = {"available": False}
            continue
        risk_per_tick = spec.trade_tick_value_loss*spec.volume_min
        contracts[symbol] = dict(available=True, trade_mode=spec.trade_mode, volume_min=spec.volume_min,
            volume_step=spec.volume_step, tick_size=spec.trade_tick_size, tick_value_loss_per_lot=spec.trade_tick_value_loss,
            contract_size=spec.trade_contract_size, stop_level_points=spec.trade_stops_level,
            freeze_level_points=spec.trade_freeze_level, expiration_mode=spec.expiration_mode,
            maximum_stop_ticks_before_cost_and_deviation=math.floor(cash["per_trade"]/risk_per_tick)
            if risk_per_tick>0 else None)
    return dict(observed_utc=datetime.now(timezone.utc).isoformat(),server=SERVER,demo=True,
                connected=terminal.connected,hedging=account.margin_mode==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
                currency=account.currency,equity=equity,free_margin=account.margin_free,cash_ceilings=cash,
                positions=len(positions),pending_orders=len(pending),chart_count=len(charts),
                existing_ea_charts=[{"symbol":c["symbol"],"expert":a.get("name",""),"magic":a.get("InpMagic","")}
                                    for c in charts for a in c["attached"]],
                scheduled_tasks=task_snapshot(),running_worker_count=len(bot_processes()),contracts=contracts,
                broker_history_opened=False,read_only=True,activation_authorized=False)


def control_path(common, run):
    run_magics(run)  # Also validates the directory component.
    return common/"Files"/"TRB1Forward"/run


def stop(directory):
    directory.mkdir(parents=True,exist_ok=True)
    (directory/"STOP").touch()
    (directory/"lease.txt").unlink(missing_ok=True)


def reconcile_charts(data, magics):
    name=profile_name(data)
    charts=chart_fingerprint(data/"MQL5/Profiles/Charts"/name)
    observed={}
    for chart in charts:
        symbol=chart["symbol"]
        if symbol not in magics or symbol in observed or not chart["m5"] or len(chart["attached"])!=1:
            return False
        settings=chart["attached"][0]
        configured=Path(settings.get("path", "")).stem
        if configured != "ORB_TRB1_Forward_Demo" or settings.get("InpMagic") != str(magics[symbol]):
            return False
        observed[symbol]=True
    return set(observed)==set(magics)


def isolate(plan, require_flat):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING

    now=datetime.now(timezone.utc)
    if not utc(plan["start_utc"])<=now<utc(plan["end_utc"]):
        raise ValueError("Outside the approved post-holdout run window.")
    magics=run_magics(plan["run_id"])
    with connect({"login":plan["demo_login"],"data":plan["terminal_data_path"]}) as (terminal, account):
        if (account.margin_mode!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING or account.equity<=0 or account.margin_free<=0 or
                not terminal.connected or not terminal.trade_allowed or not account.trade_allowed or not account.trade_expert):
            raise ValueError("Exact hedging demo with available funds is required.")
        if any(row["enabled"] or row["state"]=="Running" for row in task_snapshot()) or bot_processes():
            raise ValueError("Existing Headway trading tasks or worker processes are present.")
        if not reconcile_charts(Path(terminal.data_path),magics):
            raise ValueError("The isolated profile is missing the five exact experiment charts or contains another EA.")
        positions,pending=account_inventory()
        if require_flat and (positions or pending):
            raise ValueError("Fresh experiment enrollment requires a flat account with zero orders.")
        for item in (*positions,*pending):
            if magics.get(item.symbol)!=item.magic or "|V" not in item.comment or item.sl<=0 or item.tp<=0:
                raise ValueError("Foreign or unprotected exposure detected.")
        return control_path(Path(terminal.commondata_path),plan["run_id"])


def supervise(plan_file):
    # Reject before reading an approval file or contacting a terminal.
    if datetime.now(timezone.utc)<HOLDOUT_END:
        raise ValueError("Forward arming is embargoed through May 2027.")
    plan,proof=approval(plan_file)
    directory=isolate(plan,require_flat=True)
    directory.mkdir(parents=True,exist_ok=True)
    lock=directory/"supervisor.lock"
    with lock.open("x",encoding="ascii") as log:
        log.write(proof+"\n")
    try:
        if (directory/"STOP").exists():
            raise ValueError("STOP is latched. Use the documented operator review procedure.")
        while not (directory/"STOP").exists():
            if isolate(plan,require_flat=False)!=directory:
                raise ValueError("MT5 common data directory changed.")
            lease=directory/"lease.txt"
            temporary=lease.with_suffix(".partial")
            temporary.write_text(f"{plan['run_id']}|{plan['demo_login']}|{SERVER}|{proof}|{int(time.time())}\n",encoding="ascii")
            temporary.replace(lease)
            time.sleep(3)
    finally:
        stop(directory)
        lock.unlink()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    actions=parser.add_subparsers(dest="action",required=True)
    pre=actions.add_parser("preflight")
    pre.add_argument("--output",type=Path,required=True)
    watch=actions.add_parser("supervise")
    watch.add_argument("--approved-plan",type=Path,required=True)
    kill=actions.add_parser("stop")
    kill.add_argument("--common-data",type=Path,required=True)
    kill.add_argument("--run-id",required=True)
    args=parser.parse_args()
    if args.action=="preflight":
        with connect() as (terminal,account):
            result=inspect(terminal,account)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        atomic(args.output,result)
        print(f"Read-only report saved to {args.output}")
    elif args.action=="stop":
        stop(control_path(args.common_data.resolve(),args.run_id))
    else:
        supervise(args.approved_plan)


if __name__=="__main__":
    main()
