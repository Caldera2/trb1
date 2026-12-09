"""Read-only preflight and future supervisor for the exact authorized demo account."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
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


def clear_lease(directory):
    (directory/"lease.txt").unlink(missing_ok=True)


def lease_is_fresh(line,plan,proof,now=None):
    try:
        items=line.strip().split("|")
        if len(items)!=5:
            return False
        beat=int(items[4])
    except (AttributeError,ValueError):
        return False
    current=int(time.time()) if now is None else int(now)
    return (items[:4]==[plan["run_id"],str(plan["demo_login"]),SERVER,proof] and
            beat>0 and beat<=current and current-beat<=15)


@contextmanager
def supervisor_lock(path):
    """Use an OS lock so a crashed supervisor does not strand a lock file."""
    path.parent.mkdir(parents=True,exist_ok=True)
    handle=path.open("a+b")
    try:
        if os.name=="nt":
            import msvcrt
            handle.seek(0,os.SEEK_END)
            if handle.tell()==0:
                handle.write(b"\0")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as error:
                raise ValueError("Another forward supervisor holds the run lock.") from error
        else:
            import fcntl
            try:
                fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as error:
                raise ValueError("Another forward supervisor holds the run lock.") from error
        yield
    finally:
        try:
            if os.name=="nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(),fcntl.LOCK_UN)
        except OSError:
            pass
        handle.close()


def run_state(plan, proof):
    magics=run_magics(plan["run_id"])
    return {
        "schema_version":1,
        "run_id":plan["run_id"],
        "approval_sha256":proof,
        "demo_login":plan["demo_login"],
        "server":SERVER,
        "terminal_data_path":str(Path(plan["terminal_data_path"]).resolve()),
        "start_utc":plan["start_utc"],
        "end_utc":plan["end_utc"],
        "symbols":list(SYMBOLS),
        "magics":magics,
    }


def verify_or_create_run_state(directory,plan,proof,create=False):
    path=directory/"run_state.json"
    expected=run_state(plan,proof)
    if path.exists():
        try:
            observed=json.loads(path.read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError) as error:
            raise ValueError("Durable run state is missing or unreadable; manual recovery review is required.") from error
        if observed!=expected:
            raise ValueError("Durable run state does not match this exact approval and account binding.")
        return False
    if not create:
        return False
    atomic(path,expected)
    return True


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


def verify_owned_inventory(positions,pending,magics):
    for item in (*positions,*pending):
        if magics.get(item.symbol)!=item.magic or "|V" not in item.comment or item.sl<=0 or item.tp<=0:
            raise ValueError("Foreign or unprotected exposure detected.")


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
        verify_owned_inventory(positions,pending,magics)
        return control_path(Path(terminal.commondata_path),plan["run_id"])


def supervise(plan_file):
    # Reject before reading an approval file or contacting a terminal.
    if datetime.now(timezone.utc)<HOLDOUT_END:
        raise ValueError("Forward arming is embargoed through May 2027.")
    plan,proof=approval(plan_file)
    directory=isolate(plan,require_flat=False)
    directory.mkdir(parents=True,exist_ok=True)
    with supervisor_lock(directory/"supervisor.lock"):
        # Enrollment must be flat. A restart may recover only the exact same
        # durable run, and only if all remaining exposure is protected and owned.
        state_path=directory/"run_state.json"
        if state_path.exists():
            verify_or_create_run_state(directory,plan,proof)
            if isolate(plan,require_flat=False)!=directory:
                raise ValueError("MT5 common data directory changed.")
        else:
            isolate(plan,require_flat=True)
            verify_or_create_run_state(directory,plan,proof,create=True)
        if (directory/"STOP").exists():
            raise ValueError("STOP is latched. Use the documented operator review procedure.")
        try:
            while not (directory/"STOP").exists():
                if isolate(plan,require_flat=False)!=directory:
                    raise ValueError("MT5 common data directory changed.")
                if not (directory/"run_state.json").exists() or json.loads(
                        (directory/"run_state.json").read_text(encoding="utf-8"))!=run_state(plan,proof):
                    raise ValueError("Durable run state changed; operator review is required.")
                lease=directory/"lease.txt"
                temporary=lease.with_suffix(".partial")
                temporary.write_text(f"{plan['run_id']}|{plan['demo_login']}|{SERVER}|{proof}|{int(time.time())}\n",encoding="ascii")
                temporary.replace(lease)
                time.sleep(3)
        finally:
            # A stale lease fails closed at the EA. Do not create an emergency
            # STOP for transient supervisor failure: exact-run restart is safe.
            clear_lease(directory)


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
