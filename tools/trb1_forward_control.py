"""Read-only preflight and future supervisor for the exact authorized demo account."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
from trb1_notices import INDEX, VERSION, snapshot as fetch_notices

from trb1_demo_maintenance import account_inventory, atomic, bot_processes, chart_fingerprint, connect, mt5, profile_name, task_snapshot
from trb1_forward_plan import (DAILY_LOSS_PERCENT, EXECUTION_COST_RESERVE,
                               CAPITAL_ALLOCATION_PERCENT, MAX_MARGIN_UTILIZATION_PERCENT,
                               MAX_SPREAD_POINTS_BY_SYMBOL, PORTFOLIO_RISK_PERCENT,
                               SAFETY, SERVER, SYMBOLS, TRADE_RISK_PERCENT,
                               approval, run_magics, utc, runtime_identity, monitoring_plan)
from trb1_calendar import (MAX_CLOCK_SKEW_SECONDS, MAX_OFFICIAL_CHECK_AGE, MAX_RUNTIME_LEASE_AGE_SECONDS,
                           MAX_SESSION_SPEC_AGE, advance_calendar_progress,
                           official_headway_url, validate_journal, write_runtime_lease)

MAX_DRAWDOWN_PERCENT = SAFETY[0]
MAX_CONSECUTIVE_LOSSES = SAFETY[1]
SYMBOL_EXPIRATION_DAY_FLAG = 2
SYMBOL_ORDER_LIMIT_FLAG = 2
MAX_DEVIATION_POINTS = EXECUTION_COST_RESERVE["maximum_adverse_deviation_points"]
ROUND_TRIP_COMMISSION_USD_PER_LOT = EXECUTION_COST_RESERVE["round_trip_commission_usd_per_lot"]
HEADWAY_NEWS_INDEX = INDEX
_NOTICE_INDEX_CACHE = {"until": 0.0, "snapshot": None}


def headway_notice_snapshot(now=None, *, force=False):
    """Fetch the official notice index and cache its content hash for five minutes."""
    now = now or datetime.now(timezone.utc)
    monotonic = time.monotonic()
    if not force and monotonic < _NOTICE_INDEX_CACHE["until"]:
        return _NOTICE_INDEX_CACHE["snapshot"]
    try:
        snapshot = fetch_notices()
    except Exception as error:
        snapshot = {"source_url": HEADWAY_NEWS_INDEX, "verified": False,
                    "reason": type(error).__name__}
        _NOTICE_INDEX_CACHE.update(until=monotonic + 30.0, snapshot=snapshot)
        return snapshot
    _NOTICE_INDEX_CACHE.update(until=monotonic + 300.0, snapshot=snapshot)
    return snapshot


def clear_calendar_leases(directory):
    for symbol in SYMBOLS:
        (directory/f"calendar_{symbol}.txt").unlink(missing_ok=True)


def inspect(terminal, account):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING, symbol_info

    data = Path(terminal.data_path)
    active = profile_name(data)
    charts = chart_fingerprint(data/"MQL5/Profiles/Charts"/active)
    positions, pending = account_inventory()
    equity = account.equity
    open_margin=float(getattr(account,"margin",float("nan")))
    pending_margin=float(getattr(account,"margin_initial",float("nan")))
    free_margin=float(account.margin_free)
    margin_values=(open_margin,pending_margin,free_margin)
    margin_verified=all(math.isfinite(v) and v>=0 for v in margin_values)
    margin_used=open_margin+pending_margin if margin_verified else None
    margin_cap=equity*MAX_MARGIN_UTILIZATION_PERCENT/100 if equity>0 else None
    margin_available=max(0.0,min(margin_cap-margin_used,free_margin)) if margin_verified and margin_cap is not None else None
    open_risk=0.0
    risk_verified=True
    for item in (*positions,*pending):
        try:
            if hasattr(item,"volume"):
                side=mt5.ORDER_TYPE_BUY if item.type==mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_SELL
                volume=float(item.volume); price=float(item.price_open); stop=float(item.sl)
            else:
                side=mt5.ORDER_TYPE_BUY if item.type in (mt5.ORDER_TYPE_BUY_LIMIT,mt5.ORDER_TYPE_BUY_STOP,mt5.ORDER_TYPE_BUY_STOP_LIMIT) else mt5.ORDER_TYPE_SELL
                volume=float(getattr(item,"volume_current",getattr(item,"volume_initial",0.0)))
                price=float(item.price_open); stop=float(item.sl)
            open_risk+=buffered_inventory_risk(item.symbol,side,volume,price,stop)
        except (ValueError,TypeError,AttributeError):
            risk_verified=False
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
                capital_allocation=dict(current_equity=equity,
                    allocated_trading_capital=equity*CAPITAL_ALLOCATION_PERCENT/100 if equity>0 else None,
                    max_margin_percent=MAX_MARGIN_UTILIZATION_PERCENT,
                    broker_open_margin=open_margin if margin_verified else None,
                    broker_pending_order_margin=pending_margin if margin_verified else None,
                    unresolved_local_reservation=None,
                    margin_usage=margin_used,margin_cap=margin_cap,
                    available_margin_budget=margin_available,
                    margin_utilization_percent=(margin_used/equity*100 if margin_verified and equity>0 else None),
                    aggregate_open_stop_risk=open_risk if risk_verified else None,
                    aggregate_stop_risk_cap=equity*PORTFOLIO_RISK_PERCENT/100 if equity>0 else None,
                    remaining_aggregate_stop_risk=(max(0,equity*PORTFOLIO_RISK_PERCENT/100-open_risk) if risk_verified and equity>0 else None),
                    per_symbol_risk_allowances=cash["per_trade_by_symbol"],
                    broker_margin_verified=margin_verified,existing_inventory_risk_verified=risk_verified),
                positions=len(positions),pending_orders=len(pending),chart_count=len(charts),
                existing_ea_charts=[{"symbol":c["symbol"],"expert":a.get("name",""),"magic":a.get("InpMagic","")}
                                    for c in charts for a in c["attached"]],
                scheduled_tasks=task_snapshot(),running_worker_count=len(bot_processes()),contracts=contracts,
                broker_history_opened=False,read_only=True,activation_authorized=False)


def control_path(common, run):
    run_magics(run)  # Also validates the directory component.
    return common/"Files"/("TRB1Rehearsal" if run.startswith("nosend-") else "TRB1Forward")/run


def stop(directory):
    directory.mkdir(parents=True,exist_ok=True)
    (directory/"STOP").touch()
    (directory/"lease.txt").unlink(missing_ok=True)
    clear_calendar_leases(directory)


def clear_lease(directory):
    (directory/"lease.txt").unlink(missing_ok=True)
    clear_calendar_leases(directory)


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
        "runtime_sha256":plan.get("_lease_approval_sha256"),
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
        "runtime_sha256":plan.get("_lease_approval_sha256"),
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
        if (not terminal.connected or account.margin_free<=0 or account.equity<=0 or
                not math.isfinite(float(getattr(account,"margin",float("nan")))) or
                not math.isfinite(float(getattr(account,"margin_initial",float("nan"))))):
            raise ValueError("Connected demo equity, free margin, and broker margin fields are required at enrollment.")
        positions,pending=account_inventory()
        if positions or pending:
            raise ValueError("Fresh enrollment must begin flat; existing exposure will not be closed or cancelled.")
        snapshot=capital_margin_snapshot(account,positions,pending,plan,proof,directory)
        if snapshot["over_allocated"]:
            raise ValueError("Fresh enrollment margin already exceeds the 10% allocation; do not liquidate to force enrollment.")
        state=verify_or_create_risk_state(directory,plan,proof,create=True,equity=account.equity)
        atomic(directory/"risk_state.json",state|{"capital_margin_snapshot":snapshot})


def update_risk_state(plan,proof,directory):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING

    with connect({"login":plan["demo_login"],"data":plan["terminal_data_path"]}) as (terminal,account):
        if (not terminal.connected or account.margin_mode!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING or
                not math.isfinite(float(account.margin_free)) or account.margin_free<0):
            raise ValueError("The exact connected Headway hedging demo is unavailable to the safety monitor.")
        positions,pending=account_inventory()
        verify_owned_inventory(positions,pending,run_magics(plan["run_id"]),account.equity)
        state=verify_or_create_risk_state(directory,plan,proof)
        if plan.get("_rehearsal"):
            if terminal.trade_allowed or positions or pending:
                raise ValueError("Read-only rehearsal requires Algo off and a flat account.")
            streak,latest=state["consecutive_losses"],state["last_closed_position_id"]
        else:
            streak,latest=closed_run_loss_streak(plan,positions)
        advanced=advance_risk_state(state,account.equity,streak,latest)
        margin=capital_margin_snapshot(account,positions,pending,plan,proof,directory)
        advanced=advanced|{"capital_margin_snapshot":margin}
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
        if (magics.get(item.symbol)!=item.magic or
                not re.fullmatch(r"ORB\|(?:[01]\|\d{8}\||SB\|[123]\|\d{8}\|)?V[1-9]\d*",item.comment) or
                not all(math.isfinite(x) and x>0 for x in (item.sl,item.tp))):
            raise ValueError("Foreign or unprotected exposure detected.")
        if item.symbol not in counts:
            raise ValueError("Unsupported symbol exposure detected.")
        counts[item.symbol]+=1
        if counts[item.symbol]>1:
            raise ValueError("More than one position or pending order exists on a symbol.")
        if equity is not None:
            if hasattr(item,"volume"):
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


def unresolved_margin_reservation(directory,plan,positions,pending,now=None):
    path=directory/"margin_reservation.txt"
    # An atomic publish may be in flight. Never admit against a partial file.
    for stage in directory.glob("margin_reservation.txt.*.partial"):
        for _ in range(5):
            if not stage.exists():
                break
            time.sleep(0.02)
        if stage.exists():
            raise ValueError("Unfinished reservation write requires reconciliation.")
    if not path.exists():
        return 0.0
    try:
        raw=path.read_bytes()
        if len(raw)>512 or not raw.endswith(b"\n"):
            raise ValueError
        payload,checksum=raw.removesuffix(b"\n").removesuffix(b"\r").decode("ascii").rsplit("|",1)
        if checksum!=sha256(payload.encode("ascii")).hexdigest():
            raise ValueError
        run,login,server,proof,amount,symbol,magic,setup,stamp=payload.split("|")
        if (not re.fullmatch(r"(?:0|[1-9]\d*)\.\d{8}",amount) or
                not all(re.fullmatch(r"[1-9]\d*",v) for v in (magic,setup,stamp))):
            raise ValueError
        reserved=float(amount); magic=int(magic); setup=int(setup); stamp=int(stamp)
    except (OSError,UnicodeError,ValueError) as error:
        raise ValueError("Unresolved margin reservation is corrupt; fail closed.") from error
    if (run!=plan["run_id"] or login!=str(plan["demo_login"]) or server!=SERVER or
            stamp<int(utc(plan["start_utc"]).timestamp()) or stamp>=int(utc(plan["end_utc"]).timestamp()) or
            proof!=plan.get("_runtime_identity") or symbol not in SYMBOLS or
            magic!=run_magics(plan["run_id"])[symbol] or not 0<setup<2**64 or stamp<=0 or stamp>int(time.time() if now is None else now)+90 or
            not math.isfinite(reserved) or reserved<=0):
        raise ValueError("Unresolved margin reservation is not bound to this run.")
    # A broker-visible exact request is already included in ACCOUNT_MARGIN or
    # ACCOUNT_MARGIN_INITIAL, so do not add its local reservation a second time.
    for item in (*positions,*pending):
        if item.symbol==symbol or item.magic==magic:
            if (item.symbol!=symbol or item.magic!=magic or
                    not re.fullmatch(r"ORB\|(?:[01]|SB\|[123])\|[0-9]{8}\|V"+str(setup),str(getattr(item,"comment","")))):
                raise ValueError("Reservation conflicts with broker setup identity.")
            return 0.0
    return reserved


def capital_margin_snapshot(account,positions,pending,plan,proof,directory):
    equity=float(getattr(account,"equity",float("nan")))
    balance=float(getattr(account,"balance",float("nan")))
    free=float(getattr(account,"margin_free",float("nan")))
    open_margin=float(getattr(account,"margin",float("nan")))
    pending_margin=float(getattr(account,"margin_initial",float("nan")))
    if any(not math.isfinite(value) or value<0 for value in (equity,balance,free,open_margin,pending_margin)) or equity<=0:
        raise ValueError("Current account balance, equity, broker margin and free margin must be verifiable.")
    if (plan.get("server",SERVER)!=SERVER or
            getattr(account,"login",plan["demo_login"])!=plan["demo_login"] or
            getattr(account,"server",SERVER)!=SERVER):
        raise ValueError("Foreign margin account.")
    plan_with_proof=plan | {"_runtime_identity":runtime_identity(plan,proof)}
    reservation=unresolved_margin_reservation(directory,plan_with_proof,positions,pending)
    used=open_margin+pending_margin+reservation
    cap=equity*MAX_MARGIN_UTILIZATION_PERCENT/100.0
    available=max(0.0,min(cap-used,free-reservation))
    aggregate_risk=sum(
        buffered_inventory_risk(item.symbol,
            mt5.ORDER_TYPE_BUY if (item.type==mt5.POSITION_TYPE_BUY if hasattr(item,"volume") else
                item.type in (mt5.ORDER_TYPE_BUY_LIMIT,mt5.ORDER_TYPE_BUY_STOP,mt5.ORDER_TYPE_BUY_STOP_LIMIT))
            else mt5.ORDER_TYPE_SELL,
            float(item.volume if hasattr(item,"volume") else
                getattr(item,"volume_current",getattr(item,"volume_initial",0.0))),
            float(item.price_open),float(item.sl))
        for item in (*positions,*pending))
    risk_cap=equity*PORTFOLIO_RISK_PERCENT/100.0
    return {
        "balance":balance,
        "equity":equity,
        "allocated_trading_capital":equity*CAPITAL_ALLOCATION_PERCENT/100.0,
        "margin_cap":cap,
        "broker_open_margin":open_margin,
        "broker_pending_order_margin":pending_margin,
        "unresolved_local_request_reservation":reservation,
        "used_margin_including_unresolved":used,
        "free_margin":free,
        "available_margin_budget":available,
        "margin_utilization_percent":used/equity*100.0,
        "over_allocated":used>cap+1e-8,
        "aggregate_open_stop_risk":aggregate_risk,
        "aggregate_stop_risk_cap":risk_cap,
        "remaining_aggregate_stop_risk":max(0.0,risk_cap-aggregate_risk),
    }


def parse_w32tm_status(output,now=None):
    now=(now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    fields={}
    for line in output.splitlines():
        if ":" in line:
            key,value=line.split(":",1)
            fields[key.strip().lower()]=value.strip()
    source=fields.get("source","")
    leap_raw=fields.get("leap indicator","").split("(",1)[0].strip()
    stratum_raw=fields.get("stratum","").split("(",1)[0].strip().split()[0:1]
    try:
        leap_indicator=int(leap_raw)
        stratum=int(stratum_raw[0])
    except (ValueError,IndexError):
        return {"verified":False,"reason":"windows_time_sync_state_unreadable",
                "source":source or None,"leap_indicator":leap_raw or None,
                "stratum":stratum_raw[0] if stratum_raw else None}
    if leap_indicator!=0 or not 1<=stratum<=15:
        return {"verified":False,"reason":"windows_time_service_unsynchronized",
                "source":source or None,"leap_indicator":leap_indicator,"stratum":stratum}
    raw=fields.get("last successful sync time","")
    if not source or source.lower() in {"local cmos clock","free-running system clock","unsynchronized"}:
        return {"verified":False,"reason":"trusted_windows_time_source_unavailable","source":source or None}
    synced=None
    for fmt in ("%m/%d/%Y %I:%M:%S %p","%d/%m/%Y %H:%M:%S","%Y-%m-%d %H:%M:%S"):
        try:
            parsed=datetime.strptime(raw,fmt)
            synced=parsed.astimezone(timezone.utc)
            break
        except ValueError:
            continue
    if synced is None or not timedelta(0)<=now-synced<=MAX_OFFICIAL_CHECK_AGE:
        return {"verified":False,"reason":"windows_time_sync_stale_or_unreadable","source":source,
                "last_successful_sync":raw or None}
    return {"verified":True,"source":source,"last_successful_sync_utc":synced.isoformat(),
            "leap_indicator":leap_indicator,"stratum":stratum}


_TIME_SYNC_CACHE={"checked_monotonic":0.0,"result":{"verified":False}}

def windows_time_sync(now=None):
    now=now or datetime.now(timezone.utc)
    current=time.monotonic()
    if current-_TIME_SYNC_CACHE["checked_monotonic"]<60:
        return _TIME_SYNC_CACHE["result"]
    try:
        result=subprocess.run(["w32tm","/query","/status"],capture_output=True,text=True,timeout=3,check=True)
        state=parse_w32tm_status(result.stdout,now)
    except (OSError,subprocess.SubprocessError):
        state={"verified":False,"reason":"windows_time_service_query_failed"}
    _TIME_SYNC_CACHE.update(checked_monotonic=current,result=state)
    return state


def refresh_calendar_leases(directory,plan,proof,now=None,lease_proof=None):
    """Renew per-symbol calendar leases only from fresh, journaled evidence."""
    real_clock=now is None
    now=now or datetime.now(timezone.utc)
    expected=runtime_identity(plan,proof)
    if (directory/"STOP").exists() or lease_proof not in (None,expected):
        clear_lease(directory)
        return {}
    lease_proof=expected
    journal=directory/"calendar_journal.jsonl"
    auth_path=directory/"calendar_authorization.json"
    try:
        rows=validate_journal(journal)
        authorization=json.loads(auth_path.read_text(encoding="utf-8"))
    except (OSError,ValueError,json.JSONDecodeError):
        for symbol in SYMBOLS:
            (directory/f"calendar_{symbol}.txt").unlink(missing_ok=True)
        return {}
    record_id=authorization.get("record_sha256")
    matches=[row for row in rows if row.get("record_sha256")==record_id]
    latest_for_date=[row for row in rows if row.get("broker_date")==authorization.get("broker_date")]
    if (len(matches)!=1 or matches[0]!=authorization or not latest_for_date or latest_for_date[-1].get("record_sha256")!=record_id or
            authorization.get("run_id")!=plan["run_id"] or authorization.get("demo_login")!=plan["demo_login"] or
            authorization.get("server")!=SERVER or authorization.get("approval_sha256")!=proof or
            authorization.get("policy_sha256")!=plan["calendar_policy_binding_sha256"] or
            authorization.get("entry_allowed") is not True):
        for symbol in SYMBOLS:
            (directory/f"calendar_{symbol}.txt").unlink(missing_ok=True)
        return {}
    review = directory/"notice_review_required.json"
    if review.exists() and json.loads(review.read_text(encoding="utf8"))["blocked_record"]==record_id:
        clear_lease(directory)
        return {}
    live_notice = headway_notice_snapshot(now)
    if (directory/"STOP").exists():
        clear_lease(directory)
        return {}
    if real_clock:
        now=datetime.now(timezone.utc)
    if live_notice.get("verified") and isinstance(live_notice.get("retrieved_utc"),str):
        audit=directory/"notice_checks"/(sha256(live_notice["retrieved_utc"].encode()).hexdigest()+".json")
        if not audit.exists():
            audit.parent.mkdir(exist_ok=True)
            atomic(audit,{k:v for k,v in live_notice.items() if k!="content"})
    try:
        live_age = now - utc(live_notice["retrieved_utc"])
    except (ValueError,KeyError,TypeError,AttributeError):
        live_age = timedelta(days=1)
    if (not live_notice.get("verified") or not -timedelta(seconds=5)<=live_age<=timedelta(seconds=300) or
            live_notice.get("fingerprint_version") != VERSION or
            authorization.get("notice_version") != VERSION or
            live_notice.get("content_sha256") != authorization.get("notice_content_sha256") or
            not live_notice.get("content_sha256")):
        clear_lease(directory)
        if live_notice.get("verified") and live_notice.get("content_sha256")!=authorization.get("notice_content_sha256"):
            atomic(directory/"notice_review_required.json",{"blocked_record":record_id,
                   "observed":live_notice.get("content_sha256"),"raw":live_notice.get("page_sha256")})
        return {symbol: "official_notice_changed_or_unavailable" for symbol in SYMBOLS}
    try:
        retrieved=datetime.fromisoformat(authorization["notice_retrieved_utc"].replace("Z","+00:00"))
        if not timedelta(0)<=now-retrieved<=MAX_OFFICIAL_CHECK_AGE or not official_headway_url(authorization["source_url"]):
            raise ValueError
        ntp_synced=datetime.fromisoformat(authorization["ntp_last_successful_sync_utc"].replace("Z","+00:00"))
        if not timedelta(0)<=now-ntp_synced<=MAX_OFFICIAL_CHECK_AGE:
            raise ValueError
        session_times=authorization["session_spec_verified_utc"]
        if set(session_times)!=set(SYMBOLS):
            raise ValueError
        for value in session_times.values():
            verified=datetime.fromisoformat(value.replace("Z","+00:00"))
            if not timedelta(0)<=now-verified<=MAX_SESSION_SPEC_AGE:
                raise ValueError
    except (KeyError,TypeError,ValueError):
        for symbol in SYMBOLS:
            (directory/f"calendar_{symbol}.txt").unlink(missing_ok=True)
        return {}
    ntp=windows_time_sync(now)
    if not ntp.get("verified"):
        for symbol in SYMBOLS:
            (directory/f"calendar_{symbol}.txt").unlink(missing_ok=True)
        return {}
    magics=run_magics(plan["run_id"])
    states={}
    expected_date=authorization["broker_date"].replace("-",".")
    expected_offset=authorization["offset_minutes"]
    for symbol in SYMBOLS:
        path=directory/f"clock_{symbol}.txt"
        try:
            fields=path.read_text(encoding="ascii").strip().split("|")
            if len(fields)!=9:
                raise ValueError
            run,login,server,utc_epoch,server_epoch,broker_date,observed_symbol,magic,tick_epoch=fields
            utc_epoch=int(utc_epoch); server_epoch=int(server_epoch); tick_epoch=int(tick_epoch); magic=int(magic)
            system_skew=abs(datetime.fromtimestamp(utc_epoch,timezone.utc).timestamp()-now.timestamp())
            offset_skew=abs((server_epoch-utc_epoch)-expected_offset*60)
            tick_age=abs(server_epoch-tick_epoch)
            valid=(run==plan["run_id"] and login==str(plan["demo_login"]) and server==SERVER and
                   broker_date==expected_date and observed_symbol==symbol and magic==magics[symbol] and
                   system_skew<=MAX_CLOCK_SKEW_SECONDS and offset_skew<=MAX_CLOCK_SKEW_SECONDS and
                   tick_age<=60 and 0<=tick_epoch)
            if not valid:
                raise ValueError
            row=authorization | {"record_sha256":record_id}
            lease_decision=row | {"approval_sha256":lease_proof}
            write_runtime_lease(directory/f"calendar_{symbol}.txt",run_id=plan["run_id"],
                login=plan["demo_login"],approval_sha256=lease_proof,
                policy_sha256=plan["calendar_policy_binding_sha256"],decision=lease_decision,
                broker_date=authorization["broker_date"],offset_minutes=expected_offset,
                now_epoch=int(now.timestamp()),symbol=symbol)
            states[symbol]="verified"
        except (OSError,ValueError,KeyError,OverflowError):
            (directory/f"calendar_{symbol}.txt").unlink(missing_ok=True)
            states[symbol]="blocked_clock_session_or_quote"
    return states


def record_calendar_authorization(plan_path,evidence_path):
    plan,proof=monitoring_plan(plan_path)
    runtime_identity(plan, proof)
    evidence=json.loads(evidence_path.read_text(encoding="utf-8"))
    notice=evidence.get("headway_notice_check",{})
    live_notice=headway_notice_snapshot(force=True)
    if (not live_notice.get("verified") or notice.get("source_url")!=HEADWAY_NEWS_INDEX or
            notice.get("fingerprint_version")!=VERSION or not notice.get("content_sha256") or
            notice.get("content_sha256")!=live_notice.get("content_sha256") or
            notice.get("content")!=live_notice.get("content") or
            set(notice.get("article_raw_sha256",{}))!=set(live_notice["article_raw_sha256"]) or
            not all(re.fullmatch("[0-9a-f]{64}",v) for v in [notice.get("page_sha256",""),
                *notice.get("article_raw_sha256",{}).values()])):
        raise ValueError("Calendar evidence must match a fresh retrieval of Headway's official notice index.")
    with connect({"login":plan["demo_login"],"data":plan["terminal_data_path"]}) as (terminal,account):
        if ((plan.get("_rehearsal") and terminal.trade_allowed) or
                Path(terminal.commondata_path).resolve()!=Path(plan["terminal_data_path"]).resolve().parent/"Common" or
                not terminal.connected or account.login!=plan["demo_login"] or account.server!=SERVER or
                account.currency!="USD" or account.trade_mode!=mt5.ACCOUNT_TRADE_MODE_DEMO):
            raise ValueError("Exact USD Headway-Demo identity is required to record daily calendar evidence.")
        directory=control_path(Path(terminal.commondata_path),plan["run_id"])
    directory.mkdir(parents=True,exist_ok=True)
    journal=directory/"calendar_journal.jsonl"
    existing=validate_journal(journal)
    previous=next((row["offset_minutes"] for row in reversed(existing)
                   if row.get("offset_verified") is True and type(row.get("offset_minutes")) is int),None)
    from trb1_calendar import append_hash_chained,evaluate_day
    if (directory/"STOP").exists():
        raise ValueError("STOP prevents calendar enrollment.")
    decision=evaluate_day(evidence,expected_run=plan["run_id"],expected_login=plan["demo_login"],
        approval_sha256=proof,policy_sha256=plan["calendar_policy_binding_sha256"],
        previous_confirmed_offset=previous)
    from trb1_calendar import verified_calendar, canonical_hash, GENESIS
    trial = decision | {"previous_sha256":existing[-1]["record_sha256"] if existing else GENESIS}
    verified_calendar([*existing,trial | {"record_sha256":canonical_hash(trial)}],plan,proof,datetime.now(timezone.utc))
    decision["independent_notice_raw_sha256"]=live_notice["page_sha256"]
    decision["independent_article_raw_sha256"]=live_notice["article_raw_sha256"]
    row=append_hash_chained(journal,decision)
    atomic(directory/"calendar_authorization.json",row)
    return {"record_sha256":row["record_sha256"],"broker_date":row["broker_date"],
            "counted":row["counted_toward_90_day_objective"],
            "entry_allowed":row["entry_allowed"],"blockers":row["blockers"]}


def isolate(plan, require_flat):
    from MetaTrader5 import ACCOUNT_MARGIN_MODE_RETAIL_HEDGING

    now=datetime.now(timezone.utc)
    if not utc(plan["start_utc"])<=now<utc(plan["end_utc"]):
        raise ValueError("Outside the exact approved exploratory run window.")
    magics=run_magics(plan["run_id"])
    with connect({"login":plan["demo_login"],"data":plan["terminal_data_path"]}) as (terminal, account):
        if (Path(terminal.commondata_path).resolve()!=Path(plan["terminal_data_path"]).resolve().parent/"Common" or
                account.margin_mode!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING or account.equity<=0 or
                (require_flat and account.margin_free<=0) or
                not terminal.connected or terminal.trade_allowed == bool(plan.get("_rehearsal")) or
                not account.trade_allowed or not account.trade_expert):
            raise ValueError("Exact hedging demo with available funds is required.")
        if any(row["enabled"] or row["state"]=="Running" for row in task_snapshot()) or bot_processes():
            raise ValueError("Existing Headway trading tasks or worker processes are present.")
        if not reconcile_charts(Path(terminal.data_path),magics):
            raise ValueError("The isolated profile is missing the five exact experiment charts or contains another EA.")
        expected_binary=plan.get("artifact_binary_sha256")
        if plan.get("_rehearsal"):
            if profile_name(Path(terminal.data_path)) != plan["run_id"]:
                raise ValueError("Diagnostic profile was replaced.")
        if expected_binary:
            installed=Path(terminal.data_path)/"MQL5/Experts/ORB_TRB1_Forward_Demo.ex5"
            if not installed.is_file() or sha256(installed.read_bytes()).hexdigest()!=expected_binary:
                raise ValueError("The installed EA does not match the final-approved artifact binary hash.")
        positions,pending=account_inventory()
        if (require_flat or plan.get("_rehearsal")) and (positions or pending):
            raise ValueError("Fresh experiment enrollment requires a flat account with zero orders.")
        verify_owned_inventory(positions,pending,magics,account.equity)
        return control_path(Path(terminal.commondata_path),plan["run_id"])


def supervise(plan_file):
    plan,proof=approval(plan_file)
    _supervisor(plan,proof)


def rehearse(plan_file):
    plan,proof=monitoring_plan(plan_file)
    if not plan.get("_rehearsal") or plan["authorize_demo_orders"] is not False:
        raise ValueError("Only a non-authorizing diagnostics plan is permitted.")
    _supervisor(plan,proof)


def _supervisor(plan,proof):
    lease_proof=runtime_identity(plan,proof)
    directory=isolate(plan,require_flat=False)
    directory.mkdir(parents=True,exist_ok=True)
    with supervisor_lock(directory/"supervisor.lock"):
        if (directory/"STOP").exists():
            clear_lease(directory)
            raise ValueError("STOP is latched. No supervisor enrollment.")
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
                journal_rows=validate_journal(directory/"calendar_journal.jsonl")
                if journal_rows:
                    from trb1_calendar import verified_calendar
                    verified_calendar(journal_rows,plan,proof,datetime.now(timezone.utc))
                progress=advance_calendar_progress(directory/"calendar_progress.json",
                    start_utc=utc(plan["start_utc"]),deadline_utc=utc(plan["end_utc"]),
                    now=datetime.now(timezone.utc),decisions=journal_rows)
                if progress["status"] in {"complete_90_days","deadline_incomplete"}:
                    atomic(directory/"calendar_completion.json",progress)
                    stop(directory)
                    break
                if risk["drawdown_halt"] or risk["consecutive_loss_halt"]:
                    atomic(directory/"termination.json",{
                        "reason":"peak_equity_drawdown" if risk["drawdown_halt"] else "three_consecutive_losses",
                        "completed_counted_broker_days":progress["count"],
                        "calendar_progress_status":progress["status"],
                        "updated_utc":datetime.now(timezone.utc).isoformat()})
                    stop(directory)
                    break
                states=refresh_calendar_leases(directory,plan,proof,lease_proof=lease_proof)
                if "verified" not in states.values() or (directory/"STOP").exists():
                    clear_lease(directory)
                    time.sleep(3)
                    continue
                lease=directory/"lease.txt"
                temporary=lease.with_suffix(".partial")
                temporary.write_text(f"{plan['run_id']}|{plan['demo_login']}|{SERVER}|{lease_proof}|{int(time.time())}\n",encoding="ascii")
                if (directory/"STOP").exists():
                    temporary.unlink(missing_ok=True)
                    break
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
    diagnostic=actions.add_parser("rehearse")
    diagnostic.add_argument("--plan",type=Path,required=True)
    watch=actions.add_parser("supervise")
    watch.add_argument("--approved-plan",type=Path,required=True)
    calendar=actions.add_parser("calendar-record")
    calendar.add_argument("--approved-plan",type=Path,required=True)
    calendar.add_argument("--evidence",type=Path,required=True)
    actions.add_parser("calendar-notice",help="Fetch and hash Headway's official company notice index")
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
    elif args.action=="rehearse":
        rehearse(args.plan)
    elif args.action=="stop":
        stop(control_path(args.common_data.resolve(),args.run_id))
    elif args.action=="calendar-record":
        result=record_calendar_authorization(args.approved_plan,args.evidence)
        print(json.dumps(result,sort_keys=True))
    elif args.action=="calendar-notice":
        print(json.dumps(headway_notice_snapshot(force=True),sort_keys=True))
    else:
        supervise(args.approved_plan)


if __name__=="__main__":
    main()
