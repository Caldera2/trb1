"""Read-only preflight and future supervisor for the exact authorized demo account."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import time

from trb1_demo_maintenance import account_inventory, atomic, bot_processes, chart_fingerprint, connect, mt5, profile_name, task_snapshot
from trb1_forward_plan import (DAILY_LOSS_PERCENT, EXECUTION_COST_RESERVE,
                               MAX_SPREAD_POINTS_BY_SYMBOL, PORTFOLIO_RISK_PERCENT,
                               SAFETY, SERVER, SYMBOLS, TRADE_RISK_PERCENT,
                               approval, run_magics, utc)

MAX_DRAWDOWN_PERCENT = SAFETY[0]
MAX_CONSECUTIVE_LOSSES = SAFETY[1]
SYMBOL_EXPIRATION_DAY_FLAG = 2
SYMBOL_ORDER_LIMIT_FLAG = 2
MAX_DEVIATION_POINTS = EXECUTION_COST_RESERVE["maximum_adverse_deviation_points"]
ROUND_TRIP_COMMISSION_USD_PER_LOT = EXECUTION_COST_RESERVE["round_trip_commission_usd_per_lot"]


def inspect(terminal, account):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING, symbol_info

    data = Path(terminal.data_path)
    active = profile_name(data)
    charts = chart_fingerprint(data/"MQL5/Profiles/Charts"/active)
    positions, pending = account_inventory()
    equity = account.equity
    cash = {"per_trade_by_symbol": {symbol: equity*risk/100 for symbol,risk in TRADE_RISK_PERCENT.items()},
            "aggregate_stop_risk": equity*PORTFOLIO_RISK_PERCENT/100,
            "broker_day_loss": equity*DAILY_LOSS_PERCENT/100,
            "run_drawdown_stop": equity*MAX_DRAWDOWN_PERCENT/100}
    contracts = {}
    for symbol in SYMBOLS:
        spec = symbol_info(symbol)
        if spec is None:
            contracts[symbol] = {"available": False}
            continue
        risk_per_tick = spec.trade_tick_value_loss*spec.volume_min
        tick = mt5.symbol_info_tick(symbol)
        spread_points = ((tick.ask-tick.bid)/spec.point
                         if tick and tick.ask>=tick.bid and spec.point>0 else None)
        costs = (ROUND_TRIP_COMMISSION_USD_PER_LOT*spec.volume_min
                 if account.currency=="USD" else None)
        trade_cash = cash["per_trade_by_symbol"][symbol]
        stop_budget_ticks = (math.floor((trade_cash-costs)/risk_per_tick -
                            MAX_DEVIATION_POINTS*spec.point/spec.trade_tick_size -
                            max(spread_points or 0,MAX_SPREAD_POINTS_BY_SYMBOL[symbol])*spec.point/spec.trade_tick_size)
                            if risk_per_tick>0 and costs is not None and spec.trade_tick_size>0 else None)
        contracts[symbol] = dict(available=True, trade_mode=spec.trade_mode, volume_min=spec.volume_min,
            volume_step=spec.volume_step, tick_size=spec.trade_tick_size, tick_value_loss_per_lot=spec.trade_tick_value_loss,
            contract_size=spec.trade_contract_size, stop_level_points=spec.trade_stops_level,
            freeze_level_points=spec.trade_freeze_level, expiration_mode=spec.expiration_mode,
            day_expiration_supported=bool(spec.expiration_mode & SYMBOL_EXPIRATION_DAY_FLAG),
            limit_orders_supported=bool(spec.order_mode & SYMBOL_ORDER_LIMIT_FLAG),
            per_trade_risk_percent=TRADE_RISK_PERCENT[symbol], per_trade_cash_cap=trade_cash,
            spread_points_observed=spread_points,
            spread_points_reserved=max(spread_points or 0,MAX_SPREAD_POINTS_BY_SYMBOL[symbol]),
            commission_buffer_at_minimum_lot=costs,
            maximum_structural_stop_ticks_after_cost_reserves=stop_budget_ticks)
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


def risk_state_identity(plan,proof):
    return {
        "schema_version":1,
        "run_id":plan["run_id"],
        "approval_sha256":proof,
        "demo_login":plan["demo_login"],
        "server":SERVER,
        "terminal_data_path":str(Path(plan["terminal_data_path"]).resolve()),
        "start_utc":plan["start_utc"],
        "end_utc":plan["end_utc"],
        "max_drawdown_percent":MAX_DRAWDOWN_PERCENT,
        "max_consecutive_losses":MAX_CONSECUTIVE_LOSSES,
    }


def new_risk_state(plan,proof,equity,now=None):
    equity=float(equity)
    if not math.isfinite(equity) or equity<=0:
        raise ValueError("A positive finite account equity is required to seed the drawdown high-water mark.")
    observed=(now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    return risk_state_identity(plan,proof) | {
        "equity_high_water":equity,
        "last_equity":equity,
        "last_drawdown_percent":0.0,
        "consecutive_losses":0,
        "last_closed_position_id":None,
        "drawdown_halt":False,
        "consecutive_loss_halt":False,
        "updated_utc":observed,
    }


def verify_or_create_risk_state(directory,plan,proof,create=False,equity=None,now=None):
    path=directory/"risk_state.json"
    expected=risk_state_identity(plan,proof)
    if path.exists():
        try:
            observed=json.loads(path.read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError) as error:
            raise ValueError("Persistent drawdown state is unreadable; fail closed for manual recovery review.") from error
        if not isinstance(observed,dict) or any(observed.get(k)!=v for k,v in expected.items()):
            raise ValueError("Persistent drawdown state does not match the exact run and approved safety limits.")
        required=("equity_high_water","last_equity","last_drawdown_percent","consecutive_losses",
                  "drawdown_halt","consecutive_loss_halt","updated_utc")
        if any(k not in observed for k in required):
            raise ValueError("Persistent drawdown state is incomplete; automatic reset is forbidden.")
        for key in ("equity_high_water","last_equity","last_drawdown_percent"):
            value=observed[key]
            if type(value) not in (int,float) or not math.isfinite(value):
                raise ValueError("Persistent drawdown state contains invalid equity values.")
        if observed["equity_high_water"]<=0 or observed["last_equity"]<=0 or \
                type(observed["consecutive_losses"]) is not int or not 0<=observed["consecutive_losses"]<=MAX_CONSECUTIVE_LOSSES or \
                type(observed["drawdown_halt"]) is not bool or type(observed["consecutive_loss_halt"]) is not bool:
            raise ValueError("Persistent safety state is invalid; fail closed.")
        return observed
    if not create:
        raise ValueError("Persistent drawdown state is missing; restart must not reset the equity high-water mark.")
    if equity is None:
        raise ValueError("A fresh flat enrollment requires a verified equity snapshot.")
    state=new_risk_state(plan,proof,equity,now)
    atomic(path,state)
    return state


def advance_risk_state(state,equity,consecutive_losses,last_closed_position_id=None,now=None):
    equity=float(equity)
    if not math.isfinite(equity) or equity<=0:
        raise ValueError("Unable to verify current positive account equity.")
    if type(consecutive_losses) is not int or consecutive_losses<0:
        raise ValueError("Unable to reconcile the consecutive closed-trade loss count.")
    high=max(float(state["equity_high_water"]),equity)
    drawdown=max(0.0,(high-equity)/high*100.0)
    return state | {
        "equity_high_water":high,
        "last_equity":equity,
        "last_drawdown_percent":drawdown,
        "consecutive_losses":min(consecutive_losses,MAX_CONSECUTIVE_LOSSES),
        "last_closed_position_id":last_closed_position_id,
        "drawdown_halt":bool(state["drawdown_halt"] or drawdown>=MAX_DRAWDOWN_PERCENT),
        "consecutive_loss_halt":bool(state["consecutive_loss_halt"] or consecutive_losses>=MAX_CONSECUTIVE_LOSSES),
        "updated_utc":(now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(),
    }


def closed_run_loss_streak(plan,positions,now=None):
    """Return the latest consecutive losing, fully closed run-owned positions."""
    import MetaTrader5 as mt5

    start=utc(plan["start_utc"])
    end=now or datetime.now(timezone.utc)
    deals=mt5.history_deals_get(start,end)
    if deals is None:
        raise ValueError("Broker deal history is unavailable; consecutive-loss protection cannot be verified.")
    magics=set(run_magics(plan["run_id"]).values())
    return consecutive_loss_streak_from_deals(deals,positions,magics,mt5.DEAL_ENTRY_IN,
        mt5.DEAL_ENTRY_OUT,mt5.DEAL_ENTRY_OUT_BY,mt5.DEAL_ENTRY_INOUT)


def consecutive_loss_streak_from_deals(deals,positions,magics,entry_in,entry_out,entry_out_by,entry_inout):
    candidates={int(d.position_id) for d in deals if int(getattr(d,"magic",0)) in magics and
                int(getattr(d,"position_id",0))>0}
    groups={}
    for deal in deals:
        pid=int(getattr(deal,"position_id",0))
        if pid not in candidates:
            continue
        row=groups.setdefault(pid,{"pnl":0.0,"entry":False,"exit":False,"close_msc":0})
        row["pnl"]+=sum(float(getattr(deal,name,0.0) or 0.0) for name in ("profit","commission","swap","fee"))
        kind=int(getattr(deal,"entry",-1))
        if kind in (entry_in,entry_inout):
            row["entry"]=True
        if kind in (entry_out,entry_out_by,entry_inout):
            row["exit"]=True
            row["close_msc"]=max(row["close_msc"],int(getattr(deal,"time_msc",0)))
    active=set()
    for position in positions:
        for name in ("identifier","ticket"):
            value=int(getattr(position,name,0) or 0)
            if value:
                active.add(value)
    completed=[(row["close_msc"],pid,row["pnl"]) for pid,row in groups.items()
               if row["entry"] and row["exit"] and pid not in active]
    completed.sort()
    streak=0
    latest=None
    for _,pid,pnl in completed:
        latest=pid
        streak=streak+1 if pnl<0 else 0
    return streak,latest


def initialize_risk_state(plan,proof,directory):
    with connect({"login":plan["demo_login"],"data":plan["terminal_data_path"]}) as (terminal,account):
        if not terminal.connected or account.margin_free<=0:
            raise ValueError("Connected demo equity and free margin are required at enrollment.")
        positions,pending=account_inventory()
        if positions or pending:
            raise ValueError("Fresh enrollment must begin flat; existing exposure will not be closed or cancelled.")
        verify_or_create_risk_state(directory,plan,proof,create=True,equity=account.equity)


def update_risk_state(plan,proof,directory):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING

    with connect({"login":plan["demo_login"],"data":plan["terminal_data_path"]}) as (terminal,account):
        if (not terminal.connected or account.margin_mode!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING or
                account.margin_free<=0):
            raise ValueError("The exact connected Headway hedging demo is unavailable to the safety monitor.")
        positions,pending=account_inventory()
        verify_owned_inventory(positions,pending,run_magics(plan["run_id"]),account.equity)
        state=verify_or_create_risk_state(directory,plan,proof)
        streak,latest=closed_run_loss_streak(plan,positions)
        advanced=advance_risk_state(state,account.equity,streak,latest)
        atomic(directory/"risk_state.json",advanced)
        return advanced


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


def buffered_inventory_risk(symbol,side,volume,open_price,stop):
    spec=mt5.symbol_info(symbol)
    tick=mt5.symbol_info_tick(symbol)
    account=mt5.account_info()
    if (spec is None or tick is None or account is None or account.currency!="USD" or spec.point<=0 or
            tick.bid<=0 or tick.ask<tick.bid or volume<=0 or open_price<=0 or stop<=0):
        raise ValueError("A USD account, valid contract and quote are required for buffered exposure validation.")
    if side not in (mt5.ORDER_TYPE_BUY,mt5.ORDER_TYPE_SELL):
        raise ValueError("Unsupported position or pending-order direction.")
    direction=1 if side==mt5.ORDER_TYPE_BUY else -1
    spread_reserve=max(tick.ask-tick.bid,MAX_SPREAD_POINTS_BY_SYMBOL[symbol]*spec.point)
    stressed_open=open_price+direction*MAX_DEVIATION_POINTS*spec.point
    stressed_stop=stop-direction*spread_reserve
    profit=mt5.order_calc_profit(side,symbol,volume,stressed_open,stressed_stop)
    if profit is None or not math.isfinite(profit):
        raise ValueError("Buffered exposure could not be calculated with OrderCalcProfit.")
    return max(0.0,-float(profit))+volume*ROUND_TRIP_COMMISSION_USD_PER_LOT


def verify_owned_inventory(positions,pending,magics,equity=None):
    counts={symbol:0 for symbol in SYMBOLS}
    total=0.0
    for item in (*positions,*pending):
        if magics.get(item.symbol)!=item.magic or "|V" not in item.comment or item.sl<=0 or item.tp<=0:
            raise ValueError("Foreign or unprotected exposure detected.")
        if item.symbol not in counts:
            raise ValueError("Unsupported symbol exposure detected.")
        counts[item.symbol]+=1
        if counts[item.symbol]>1:
            raise ValueError("More than one position or pending order exists on a symbol.")
        if equity is not None:
            if hasattr(item,"price_open"):
                side=mt5.ORDER_TYPE_BUY if item.type==mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_SELL
                volume=item.volume
                open_price=item.price_open
            else:
                side=mt5.ORDER_TYPE_BUY if item.type in (mt5.ORDER_TYPE_BUY_LIMIT,mt5.ORDER_TYPE_BUY_STOP,mt5.ORDER_TYPE_BUY_STOP_LIMIT) else mt5.ORDER_TYPE_SELL
                volume=getattr(item,"volume_current",getattr(item,"volume_initial",0.0))
                open_price=item.price_open
            risk=buffered_inventory_risk(item.symbol,side,volume,open_price,item.sl)
            ceiling=equity*TRADE_RISK_PERCENT[item.symbol]/100.0
            if risk>ceiling+1e-8:
                raise ValueError("Per-trade buffered risk exceeds its symbol-specific approved ceiling.")
            total+=risk
    if equity is not None and (len(positions)+len(pending)>3 or
                               total>equity*PORTFOLIO_RISK_PERCENT/100.0+1e-8):
        raise ValueError("Buffered exposure exceeds the three-order or 0.50 percent portfolio ceiling.")


def isolate(plan, require_flat):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING

    now=datetime.now(timezone.utc)
    if not utc(plan["start_utc"])<=now<utc(plan["end_utc"]):
        raise ValueError("Outside the exact approved exploratory run window.")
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
        verify_owned_inventory(positions,pending,magics,account.equity)
        return control_path(Path(terminal.commondata_path),plan["run_id"])


def supervise(plan_file):
    plan,proof=approval(plan_file)
    directory=isolate(plan,require_flat=False)
    directory.mkdir(parents=True,exist_ok=True)
    with supervisor_lock(directory/"supervisor.lock"):
        try:
            # Enrollment must be flat. A restart may recover only the exact same
            # durable run, and only if all remaining exposure is protected and owned.
            state_path=directory/"run_state.json"
            if state_path.exists():
                verify_or_create_run_state(directory,plan,proof)
                verify_or_create_risk_state(directory,plan,proof)
                if isolate(plan,require_flat=False)!=directory:
                    raise ValueError("MT5 common data directory changed.")
            else:
                if (directory/"risk_state.json").exists():
                    raise ValueError("Orphaned drawdown state without its run record; operator recovery is required.")
                isolate(plan,require_flat=True)
                initialize_risk_state(plan,proof,directory)
                verify_or_create_run_state(directory,plan,proof,create=True)
        except Exception:
            stop(directory)
            raise
        if (directory/"STOP").exists():
            raise ValueError("STOP is latched. Use the documented operator review procedure.")
        try:
            while not (directory/"STOP").exists():
                if isolate(plan,require_flat=False)!=directory:
                    raise ValueError("MT5 common data directory changed.")
                if not (directory/"run_state.json").exists() or json.loads(
                        (directory/"run_state.json").read_text(encoding="utf-8"))!=run_state(plan,proof):
                    raise ValueError("Durable run state changed; operator review is required.")
                try:
                    risk=update_risk_state(plan,proof,directory)
                except Exception:
                    # A broken equity or trade-history read must not renew the lease.
                    stop(directory)
                    raise
                if risk["drawdown_halt"] or risk["consecutive_loss_halt"]:
                    stop(directory)
                    break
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
