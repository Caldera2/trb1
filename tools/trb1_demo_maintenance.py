"""Own the existing Headway demo terminal during an explicitly requested, reversible test."""

import argparse
from contextlib import contextmanager
import csv
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import uuid

import MetaTrader5 as mt5
import psutil

from run_trb1_v32 import instrument_input

TERMINAL = Path(r"C:\Program Files\MetaTrader 5\terminal64.exe")
DATA_ROOT = Path(os.environ["APPDATA"])/"MetaQuotes/Terminal"
PRIVATE = Path(os.environ["LOCALAPPDATA"])/"TRB1"/"demo-maintenance"
TASKS = {
    "MT5 Autonomous Demo Forward Scanner (Research)":("start-autonomous-demo-forward.ps1","run_autonomous_demo_forward.py"),
    "MT5 Demo Execution Consumer (Shadow)":("start-mt5-execution-consumer.ps1",r"mt5-execution\consumer.py"),
    "MT5 Natural Outcome Test Waiter (Demo)":("start-natural-outcome-waiter.ps1","run_natural_outcome_test.py"),
    "MT5 Demo Bot":(r"mt5-agent\agent.py",),
}
SYMBOLS=("EURUSD","GBPUSD","USDJPY","XAUUSD","XAGUSD")
DONE = {mt5.TRADE_RETCODE_DONE,mt5.TRADE_RETCODE_PLACED,mt5.TRADE_RETCODE_DONE_PARTIAL}
RISK = .001
ROOT=Path(__file__).resolve().parents[1]
CREATE_NO_WINDOW=0x08000000


class Halt(RuntimeError):
    pass


def ps(source):
    result=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",
                           "$ErrorActionPreference='Stop'\n"+source],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          encoding="utf-8",errors="replace",creationflags=CREATE_NO_WINDOW,timeout=20)
    if result.returncode:
        # Native PowerShell errors may include task action details. Keep them local.
        raise Halt("Windows maintenance command failed: "+result.stderr.splitlines()[0][:130])
    return result.stdout


def quoted(value):
    return "'"+str(value).replace("'","''")+"'"


def atomic(path,obj):
    tmp=path.with_suffix(".partial")
    tmp.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)


def hash_file(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()


def terminals():
    processes=[]
    for p in psutil.process_iter(["name","exe"]):
        try:
            if (p.info["name"] or "").casefold()=="terminal64.exe":
                processes.append((p.pid,Path(p.info["exe"]).resolve() if p.info["exe"] else None))
        except (OSError,psutil.Error):
            continue
    return processes


@contextmanager
def connect(run=None, trade=False):
    found=terminals()
    if len(found)!=1 or found[0][1]!=TERMINAL.resolve():
        raise Halt("Expected only the identified installed MetaTrader executable.")
    if not mt5.initialize(path=str(TERMINAL),timeout=3500):
        raise Halt("MT5 read-only connection failed.")
    try:
        term,account=mt5.terminal_info(),mt5.account_info()
        if not term or not account or Path(term.path).resolve()!=TERMINAL.parent.resolve():
            raise Halt("MT5 returned the wrong terminal identity.")
        if account.server!="Headway-Demo" or account.trade_mode!=mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise Halt("The terminal is not on Headway-Demo.")
        if run is not None:
            if account.login!=run["login"] or Path(term.data_path).resolve()!=Path(run["data"]).resolve():
                raise Halt("The account or data folder changed.")
            if trade and (not term.connected or not account.trade_allowed or not account.trade_expert or
                          not term.trade_allowed or term.tradeapi_disabled):
                raise Halt("The isolated demo is unavailable for fixture submission.")
        yield term,account
    finally:
        mt5.shutdown()


def account_inventory():
    positions,orders=mt5.positions_get(),mt5.orders_get()
    if positions is None or orders is None:
        raise Halt("Broker position and pending-order inventory is unavailable.")
    return positions,orders


def task_snapshot():
    names=",".join(quoted(n) for n in TASKS)
    rows=json.loads(ps(f"@({names}) | ForEach-Object {{ $t=Get-ScheduledTask -TaskPath '\\' -TaskName $_; "
                       "@{name=$_.ToString();state=$t.State.ToString();enabled=$t.Settings.Enabled} } | ConvertTo-Json"))
    if {r["name"] for r in rows}!=set(TASKS):
        raise Halt("The scheduled task inventory did not reconcile.")
    return rows


def bot_processes():
    active={}
    for p in psutil.process_iter(["name","cmdline","ppid","create_time"]):
        try:
            name=(p.info["name"] or "").lower()
            if name not in {"python.exe","pythonw.exe","powershell.exe","pwsh.exe"}:
                continue
            context=" ".join(p.info["cmdline"] or []).lower().replace("/","\\")
            roles=[task for task,markers in TASKS.items() if any(marker in context for marker in markers)]
            if len(roles)==1:
                active[p.pid]=dict(role=roles[0],name=name,ppid=p.info["ppid"],creation=p.info["create_time"])
            elif len(roles)>1:
                raise Halt("One active process matched several trading roles.")
        except (psutil.NoSuchProcess,psutil.AccessDenied):
            continue
    return active


def profile_name(data):
    ini=(data/"config/common.ini").read_text(encoding="utf-16")
    match=[l.split("=",1)[1].strip() for l in ini.splitlines() if l.startswith("ProfileLast=")]
    if len(match)!=1 or not match[0] or Path(match[0]).name!=match[0]:
        raise Halt("The original MT5 profile could not be identified.")
    return match[0]


def chart_fingerprint(profile):
    charts=[]
    for path in sorted(profile.glob("chart*.chr")):
        data=path.read_bytes()
        if data.startswith((b"\xff\xfe",b"\xfe\xff")): source=data.decode("utf-16")
        elif b"\0" in data[:120]: source=data.decode("utf-16-le")
        else: source=data.decode("utf-8",errors="replace")
        attachments=[]
        cursor=0
        while (start:=source.find("<expert>",cursor))>=0:
            end=source.index("</expert>",start)+len("</expert>")
            expert=source[start:end]
            fields={}
            for field in ("name","path","InpMagic"):
                entries=[l.split("=",1)[1].strip() for l in expert.splitlines() if l.startswith(field+"=")]
                if entries: fields[field]=entries[0]
            fields["settings_sha256"]=sha256(expert.encode()).hexdigest()
            attachments.append(fields)
            cursor=end
        symbol=next((line[7:].strip() for line in source.splitlines() if line.startswith("symbol=")),"")
        m5=bool(re.search(r"(?m)^period_type=0\s*$",source) and re.search(r"(?m)^period_size=5\s*$",source))
        charts.append(dict(file=path.name,symbol=symbol,m5=m5,attached=attachments))
    return charts


def backup(run, output):
    data=Path(run["data"])
    original=data/"MQL5/Profiles/Charts"/run["profile"]
    out=output/"backup";out.mkdir()
    items=(original,data/"config/common.ini",data/"bases/gvariables.dat",
           data/"MQL5/Experts/ORB_EA.ex5",Path(r"C:\MT5Bot\state"))
    index=[]
    for item in items:
        if not item.exists():
            index.append(dict(name=item.name,status="missing"));continue
        target=out/item.name
        if item.is_dir():
            ignore=shutil.ignore_patterns("*.lock") if item==Path(r"C:\MT5Bot\state") else None
            shutil.copytree(item,target,ignore=ignore)
            if ignore:
                index.extend(dict(name="state/"+p.name,status="active_process_lock_left_in_place")
                             for p in sorted(item.glob("*.lock")))
        else: shutil.copy2(item,target)
        files=target.rglob("*") if target.is_dir() else [target]
        index.extend(dict(name=str(p.relative_to(out)),bytes=p.stat().st_size,sha256=hash_file(p))
                     for p in sorted(files) if p.is_file())
    external=next((p for p in (Path.home()/"OneDrive/Desktop/trading bot",Path.home()/"Desktop/trading bot")
                   if p.is_dir()),None)
    if external is not None:
        target=out/"external";target.mkdir()
        for path in (external/".env",*(external/"reports"/name for name in (
                "natural_outcome_wait_state.json","current_natural_outcome_test.json","autonomous_demo_forward.json"))):
            if path.is_file():
                copy=target/path.name
                shutil.copy2(path,copy)
                index.append(dict(name=str(copy.relative_to(out)),bytes=copy.stat().st_size,sha256=hash_file(copy)))
    for i,name in enumerate(TASKS,1):
        xml=ps(f"Export-ScheduledTask -TaskPath '\\' -TaskName {quoted(name)}")
        target=out/f"task_{i}.xml"
        target.write_text(xml,encoding="utf-8")
        index.append(dict(name=target.name,bytes=target.stat().st_size,sha256=hash_file(target)))
    atomic(out/"hashes.json",index)
    return len(index)


def inventory(output):
    with connect() as (term,account):
        p,o=account_inventory()
        if not term.connected:
            raise Halt("The existing demo is disconnected.")
        data=Path(term.data_path).resolve()
        if not data.is_relative_to(DATA_ROOT.resolve()):
            raise Halt("Unexpected MT5 data folder.")
        original=profile_name(data)
        settings=(data/"config/common.ini").read_text(encoding="utf-16")
        proxies={}
        for l in settings.splitlines():
            if "=" in l and l.split("=",1)[0] in {"ProxyEnable","ProxyType","ProxyAddress"}:
                k,v=l.split("=",1)
                proxies[k]=v.strip()
        run=dict(login=account.login,data=str(data),profile=original,algo=term.trade_allowed,pid=terminals()[0][0],
                 python_disabled=term.tradeapi_disabled,proxy=proxies,charts=chart_fingerprint(data/"MQL5/Profiles/Charts"/original),
                 tasks=task_snapshot(),processes=bot_processes(),phase="inventory",suspended=[],disabled=[])
        proof=dict(demo=True,server=account.server,connected=term.connected,algo_enabled=term.trade_allowed,
                   external_submission_enabled=not term.tradeapi_disabled,hedging=account.margin_mode==mt5.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
                   open_positions=[dict(ticket=x.ticket,symbol=x.symbol,magic=x.magic) for x in p],
                   pending_orders=[dict(ticket=x.ticket,symbol=x.symbol,magic=x.magic) for x in o],
                   charts=len(run["charts"]),attached=[x for x in run["charts"] if x["attached"]],
                   tasks=run["tasks"],processes=run["processes"])
    proof["backed_up_files"]=backup(run,output)
    atomic(output/"preflight.json",proof)
    return run,proof


def all_empty(run):
    with connect(run) as (term,_):
        p,o=account_inventory()
        if not term.connected or p or o:
            raise Halt("The existing demo is disconnected or contains exposure. No positions or orders were changed.")


def change_task(name,enabled):
    action="Enable" if enabled else "Disable"
    ps(f"{action}-ScheduledTask -TaskPath '\\' -TaskName {quoted(name)} | Out-Null")


def suspension_counts(pid):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    api=ctypes.WinDLL("ntdll",use_last_error=True)
    kernel.OpenThread.restype=wintypes.HANDLE
    kernel.OpenThread.argtypes=(wintypes.DWORD,wintypes.BOOL,wintypes.DWORD)
    kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
    api.NtQueryInformationThread.argtypes=(wintypes.HANDLE,wintypes.ULONG,wintypes.LPVOID,
                                          wintypes.ULONG,ctypes.POINTER(wintypes.ULONG))
    threads=psutil.Process(pid).threads()
    counts={}
    for thread in threads:
        handle=kernel.OpenThread(0x0800,False,thread.id)
        if not handle:
            raise Halt("Could not open a trading worker thread for suspension verification.")
        try:
            count=wintypes.ULONG()
            if api.NtQueryInformationThread(handle,35,ctypes.byref(count),ctypes.sizeof(count),None)!=0:
                raise Halt("Could not read a trading worker thread's suspension count.")
            counts[str(thread.id)]=int(count.value)
        finally:
            kernel.CloseHandle(handle)
    return counts


def suspended(pid):
    counts=suspension_counts(pid)
    return bool(counts) and all(counts.values())


def change_thread_suspend(pid,tid,pause):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.OpenThread.restype=wintypes.HANDLE
    kernel.OpenThread.argtypes=(wintypes.DWORD,wintypes.BOOL,wintypes.DWORD)
    kernel.GetProcessIdOfThread.argtypes=(wintypes.HANDLE,)
    kernel.GetProcessIdOfThread.restype=wintypes.DWORD
    kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
    change=kernel.SuspendThread if pause else kernel.ResumeThread
    change.argtypes=(wintypes.HANDLE,)
    change.restype=wintypes.DWORD
    handle=kernel.OpenThread(0x0802,False,int(tid))
    if not handle:
        raise Halt("Could not confirm a trading thread for suspension control.")
    try:
        if kernel.GetProcessIdOfThread(handle)!=pid or change(handle)==0xFFFFFFFF:
            raise Halt("Could not change the suspension state of the identified trading thread.")
    finally:
        kernel.CloseHandle(handle)


def guard_isolated(run):
    snapshot=task_snapshot()
    if any(r["enabled"] for r in snapshot):
        raise Halt("A scheduled trading task remains enabled.")
    active=bot_processes()
    expected=set(run["suspended"])
    if set(active)!=expected:
        raise Halt("A new or missing trading process appeared.")
    for pid in active:
        original=run["processes"].get(pid,run["processes"].get(str(pid)))
        if active[pid]!=original:
            raise Halt("A trading process identity changed during maintenance.")
        for tid,count in suspension_counts(pid).items():
            if count==0:
                change_thread_suspend(pid,tid,True)
    if not all(suspended(pid) for pid in active):
        raise Halt("Could not prove all trading processes are suspended.")
    charts=chart_fingerprint(Path(run["data"])/"MQL5/Profiles/Charts"/run["maintenance"])
    if not charts or any(row["attached"] for row in charts) or not any(row["symbol"]=="EURUSD" and row["m5"] for row in charts):
        raise Halt("The maintenance profile is missing its EURUSD M5 chart or contains an EA.")


def suspend(run,journal):
    for task in run["tasks"]:
        if task["enabled"]:
            run["disabled"].append(task["name"])
            atomic(journal,run)
            change_task(task["name"],False)
    processes=bot_processes()
    if set(processes)!=set(run["processes"]):
        raise Halt("Trading process inventory changed after the backup.")
    run["original_suspensions"]={str(pid):suspension_counts(pid) for pid in processes}
    atomic(journal,run)
    for pid in sorted(processes,key=lambda i: processes[i]["name"] not in {"powershell.exe","pwsh.exe"}):
        p=psutil.Process(pid)
        if p.create_time()!=processes[pid]["creation"]:
            raise Halt("Trading process identity changed.")
        run["suspended"].append(pid)
        atomic(journal,run)
        for tid,count in suspension_counts(pid).items():
            if count==0:
                change_thread_suspend(pid,tid,True)
    if not all(suspended(pid) for pid in run["suspended"]):
        raise Halt("Windows did not confirm suspended trading threads.")
    all_empty(run)


def close_terminal():
    found=terminals()
    if not found:
        return
    if len(found)!=1 or found[0][1]!=TERMINAL.resolve():
        raise Halt("Cannot close an unidentified terminal.")
    pid=found[0][0]
    user=ctypes.WinDLL("user32",use_last_error=True)
    windows=[]
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user.GetWindowThreadProcessId.argtypes=(wintypes.HWND,ctypes.POINTER(wintypes.DWORD))
    user.GetClassNameW.argtypes=(wintypes.HWND,wintypes.LPWSTR,ctypes.c_int)
    user.GetWindow.argtypes=(wintypes.HWND,wintypes.UINT)
    user.GetWindow.restype=wintypes.HWND
    user.EnumWindows.argtypes=(callback,wintypes.LPARAM)
    user.IsWindowVisible.argtypes=(wintypes.HWND,)
    user.PostMessageW.argtypes=(wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM)
    @callback
    def select(hwnd,_):
        current=wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(current))
        klass=ctypes.create_unicode_buffer(128)
        user.GetClassNameW(hwnd,klass,128)
        if current.value==pid and klass.value=="MetaQuotes::MetaTrader::5.00" and not user.GetWindow(hwnd,4):
            windows.append(hwnd)
        return True
    user.EnumWindows(select,0)
    if len(windows)>1:
        windows=[hwnd for hwnd in windows if user.IsWindowVisible(hwnd)]
    if len(windows)!=1:
        raise Halt(f"Could not identify the terminal main window ({len(windows)} matches).")
    if not user.PostMessageW(windows[0],0x0010,0,0):
        raise Halt(f"Windows rejected the terminal shutdown request (code {ctypes.get_last_error()}).")
    try:
        psutil.Process(pid).wait(timeout=15)
    except psutil.TimeoutExpired as error:
        raise Halt("MT5 did not close cleanly. No forced stop was attempted.") from error


def maintenance_profile(run):
    data=Path(run["data"])
    original=data/"MQL5/Profiles/Charts"/run["profile"]
    target=original.parent/run["maintenance"]
    target.mkdir()
    for item in run["charts"]:
        if item["symbol"]=="EURUSD" and item["m5"] and not item["attached"]:
            shutil.copy2(original/item["file"],target/"chart01.chr")
            break
    guard_isolated(run)


def launch(run,output,label,production=False,blocked=False,fixture=None,arm=False,verify_algo=True):
    expected=run["profile"] if production else run["maintenance"]
    close_terminal()
    proxies=run["proxy"]|({"ProxyEnable":"1","ProxyType":"0","ProxyAddress":"127.0.0.1:1"} if blocked else {})
    if "ProxyEnable" not in proxies: proxies["ProxyEnable"]="0"
    config=output/(label+".ini")
    common=["[Common]",f"Login={run['login']}","Server=Headway-Demo","KeepPrivate=1",
            *(f"{k}={v}" for k,v in proxies.items())]
    algo=bool(run['algo'] if production else arm)
    expert=["[Experts]","Enabled=1",f"AllowLiveTrading={int(algo)}"]
    if not production:
        expert.extend(["Account=0","Profile=0","AllowDllImport=0"])
    options=common+["[Charts]",f"ProfileLast={expected}"]+expert
    if production:
        original=(output/"backup/common.ini").read_text(encoding="utf-16")
        original=re.sub(r"(?im)^\[StartUp\][^\[]*", "", original)
        original=re.sub(r"(?im)^AllowLiveTrading=.*\n", "", original)
        original=re.sub(r"(?im)^\[Experts\]\n", f"[Experts]\nAllowLiveTrading={int(algo)}\n", original)
        options=original.splitlines()
    elif fixture:
        name,setfile=fixture
        options.extend(["[StartUp]",f"Script={name}",f"ScriptParameters={setfile}","Symbol=EURUSD","Period=M5","ShutdownTerminal=0"])
    config.write_text("\n".join(options)+"\n",encoding="utf-16")
    startup=None
    if not production:
        startup=subprocess.STARTUPINFO()
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=0
    subprocess.Popen([str(TERMINAL),f"/config:{config}",f"/profile:{expected}"],
                     cwd=TERMINAL.parent,startupinfo=startup)
    expiration=time.monotonic()+24
    reason="no terminal IPC"
    while time.monotonic()<expiration:
        time.sleep(.8)
        try:
            with connect(run) as (term,_):
                pid=terminals()[0][0]
                command=psutil.Process(pid).cmdline()
                if f"/profile:{expected}" not in command or f"/config:{config}" not in command:
                    reason="terminal launch arguments did not match"
                    continue
                if production and profile_name(Path(run["data"]))!=expected:
                    reason="original profile setting did not match"
                    continue
                if bool(term.connected)==blocked:
                    reason="server connection did not match"
                    continue
                if verify_algo and bool(term.trade_allowed)!=algo:
                    reason="algorithmic trading state did not match"
                    continue
                return dict(pid=pid,connected=term.connected,algo=term.trade_allowed)
        except Halt as error:
            reason=str(error)
    raise Halt(f"Terminal launch {label} did not verify: {reason}.")


def resume(run,journal):
    errors=[]
    current_tasks={r["name"]:r for r in task_snapshot()}
    for name in reversed(run["disabled"]):
        try:
            if not current_tasks[name]["enabled"]: change_task(name,True)
        except Halt as error: errors.append(str(error))
    for pid in reversed(run["suspended"]):
        try:
            current=psutil.Process(pid)
            baseline=run["processes"].get(pid,run["processes"].get(str(pid)))
            if current.create_time()!=baseline["creation"]:
                raise Halt("A trading PID was reused.")
            before=run.get("original_suspensions",{}).get(str(pid),{})
            for tid,count in suspension_counts(pid).items():
                for _ in range(count-before.get(tid,0)):
                    change_thread_suspend(pid,tid,False)
            if any(count>before.get(tid,0) for tid,count in suspension_counts(pid).items()):
                raise Halt("A trading worker retained maintenance suspension counts.")
        except (psutil.Error,Halt) as error:
            errors.append(str(error))
    if errors:
        raise Halt("Could not fully restore external trading: "+" | ".join(errors))
    run["disabled"]=[];run["suspended"]=[]
    atomic(journal,run)


def owns(run,item):
    return item.magic in run["magics"].values() and (
        str(item.comment).startswith(run["tag"]) or
        (item.magic==run["magics"]["native"] and str(item.comment).startswith("ORB|D"+run["tag"]+"|")))


def owned_inventory(run):
    p,o=account_inventory()
    if any(not owns(run,item) for item in (*p,*o)):
        raise Halt("Foreign broker exposure appeared. It was left untouched.")
    return p,o


def fresh_tick(symbol):
    if not mt5.symbol_select(symbol,True):
        return None
    latest=mt5.symbol_info_tick(symbol)
    first=latest.time_msc if latest else 0
    end=time.monotonic()+4
    while time.monotonic()<end:
        t=mt5.symbol_info_tick(symbol)
        if t and t.time_msc>first and t.ask>=t.bid>0:
            return t
        time.sleep(.15)
    return None


def limits(symbol):
    cfg=instrument_input(symbol)
    return tuple(float(cfg.get(k,v)) for k,v in (
        ("InpMaxSpreadPoints",40),("InpV3SpreadRisk",.20),("InpV32SpreadReward",.15),
        ("InpV3PortfolioRisk",2),("InpV3CurrencyRisk",1),("InpV32MetalRisk",1),("InpV3PortfolioPositions",3)))


def portfolio(run,symbol,initial):
    p,o=owned_inventory(run)
    _,_,_,pool,shared,metal,count=limits(symbol)
    account=mt5.account_info()
    if len(p)+len(o)>=count:
        return False
    names=mt5.symbol_info(symbol)
    others=set((names.currency_base,names.currency_profit))
    gross=joint=metals=initial
    for item in (*p,*o):
        spec=mt5.symbol_info(item.symbol)
        if not spec or not item.sl:
            return False
        amount=getattr(item,"volume",getattr(item,"volume_current",0))
        side=mt5.ORDER_TYPE_BUY if item.type in (mt5.ORDER_TYPE_BUY,mt5.ORDER_TYPE_BUY_LIMIT,mt5.ORDER_TYPE_BUY_STOP) else mt5.ORDER_TYPE_SELL
        cost=mt5.order_calc_profit(side,item.symbol,amount,item.price_open,item.sl)
        if cost is None:
            return False
        loss=max(0,-cost)
        gross+=loss
        if others&{spec.currency_base,spec.currency_profit}: joint+=loss
        if item.symbol in ("XAUUSD","XAGUSD"): metals+=loss
    return bool(account and gross<=account.equity*pool/100 and joint<=account.equity*shared/100 and
                (symbol not in ("XAUUSD","XAGUSD") or metals<=account.equity*metal/100))


def plan(run,symbol,lots_multiple=1,pending=False):
    tick=fresh_tick(symbol)
    spec=mt5.symbol_info(symbol)
    if not tick or not spec or not spec.trade_tick_size or spec.trade_mode!=mt5.SYMBOL_TRADE_MODE_FULL:
        return None,"fresh_executable_quotes_unavailable"
    spread=tick.ask-tick.bid
    if spread<=0:
        return None,"invalid_spread"
    point_cap,stop_cap,reward_cap,*_=limits(symbol)
    if spread/spec.point>point_cap+1e-7:
        return None,"absolute_spread_limit"
    unit=spec.trade_tick_size
    floor=lambda v: round(math.floor(v/unit+1e-9)*unit,spec.digits)
    ceil=lambda v: round(math.ceil(v/unit-1e-9)*unit,spec.digits)
    clearance=max(spec.trade_stops_level,spec.trade_freeze_level)*spec.point+unit
    entry=floor(tick.bid-max(clearance+unit,spread)) if pending else tick.ask
    distance=max(spread/stop_cap+unit,spread/(2*reward_cap)+unit,clearance+spread+unit)
    stop=floor(entry-distance)
    goal=ceil(entry+max(2*(entry-stop),clearance+spread+unit))
    amount=round(spec.volume_min*lots_multiple,8)
    loss=mt5.order_calc_profit(mt5.ORDER_TYPE_BUY,symbol,amount,entry,stop)
    margin=mt5.order_calc_margin(mt5.ORDER_TYPE_BUY,symbol,amount,entry)
    account=mt5.account_info()
    if loss is None or margin is None or not account or not (0 < -loss <= account.equity*RISK and margin<=account.margin_free):
        return None,"fixture_risk_or_margin_limit"
    if not portfolio(run,symbol,-loss):
        return None,"central_portfolio_geometry_or_limit"
    filling=mt5.ORDER_FILLING_RETURN if pending else (mt5.ORDER_FILLING_FOK if spec.filling_mode&1 else mt5.ORDER_FILLING_IOC)
    request=dict(action=mt5.TRADE_ACTION_PENDING if pending else mt5.TRADE_ACTION_DEAL,symbol=symbol,volume=amount,
                 type=mt5.ORDER_TYPE_BUY_LIMIT if pending else mt5.ORDER_TYPE_BUY,price=entry,sl=stop,tp=goal,
                 deviation=5,magic=run["magics"][symbol],comment=run["tag"]+("L" if pending else "M"),
                 type_time=mt5.ORDER_TIME_GTC,type_filling=filling)
    if pending:
        if not spec.expiration_mode&2:
            return None,"broker_day_expiration_unavailable"
        request.update(type_time=mt5.ORDER_TIME_DAY)
    worst_loss=mt5.order_calc_profit(mt5.ORDER_TYPE_BUY,symbol,amount,entry+5*spec.point,stop)
    if not pending and (worst_loss is None or -worst_loss>account.equity*RISK):
        return None,"fixture_risk_at_maximum_deviation"
    return request,"eligible"


def ensure_trade_identity(run):
    term,account=mt5.terminal_info(),mt5.account_info()
    if (not term or not account or account.login!=run["login"] or account.server!="Headway-Demo" or
            account.trade_mode!=mt5.ACCOUNT_TRADE_MODE_DEMO or not term.connected or not term.trade_allowed or
            term.tradeapi_disabled or not account.trade_allowed or not account.trade_expert or
            Path(term.data_path).resolve()!=Path(run["data"]).resolve()):
        raise Halt("Refused a broker request after an account or terminal identity change.")


def checked_send(run,request):
    ensure_trade_identity(run)
    owned_inventory(run)
    check=mt5.order_check(request)
    if check is None or check.retcode!=0:
        return dict(status="broker_check_rejected",check_code=check.retcode if check else None)
    result=mt5.order_send(request)
    return dict(status="accepted" if result and result.retcode in DONE else "sent_unconfirmed",
                retcode=result.retcode if result else None,order=result.order if result else None,
                deal=result.deal if result else None,price=result.price if result else None,volume=result.volume if result else None)


def direct_close(run,row,volume):
    ensure_trade_identity(run)
    if not owns(run,row):
        raise Halt("Refused an unowned position close.")
    tick=mt5.symbol_info_tick(row.symbol)
    spec=mt5.symbol_info(row.symbol)
    if not tick or not spec:
        raise Halt("Owned position could not be closed without a current quote.")
    is_long=row.type==mt5.POSITION_TYPE_BUY
    result=mt5.order_send(dict(action=mt5.TRADE_ACTION_DEAL,position=row.ticket,symbol=row.symbol,volume=volume,
                        type=mt5.ORDER_TYPE_SELL if is_long else mt5.ORDER_TYPE_BUY,price=tick.bid if is_long else tick.ask,
                        deviation=10,magic=row.magic,comment=run["tag"]+"C",
                        type_filling=mt5.ORDER_FILLING_FOK if spec.filling_mode&1 else mt5.ORDER_FILLING_IOC))
    time.sleep(.7)
    return dict(retcode=result.retcode if result else None,deal=result.deal if result else None)


def cleanup(run):
    with connect(run,trade=True):
        p,o=account_inventory()
        for order in o:
            if owns(run,order):
                ensure_trade_identity(run)
                mt5.order_send(dict(action=mt5.TRADE_ACTION_REMOVE,order=order.ticket,magic=order.magic))
        time.sleep(.6)
        p,_=account_inventory()
        for position in p:
            if owns(run,position):
                direct_close(run,position,position.volume)
        p,o=account_inventory()
        if any(owns(run,row) for row in (*p,*o)):
            raise Halt("Fixture exposure remains after tagged cleanup. Leave automation suspended.")
        return dict(owned_remaining=0,foreign_remaining=len(p)+len(o))


def native_run(run,output,binary,phase,label):
    guard_isolated(run)
    data=Path(run["data"])
    alias="TRB1Ops_"+run["tag"]
    script=data/"MQL5/Scripts"/(alias+".ex5")
    preset=data/"MQL5/Presets"/(f"{alias}_{phase}.set")
    script.parent.mkdir(parents=True,exist_ok=True)
    preset.parent.mkdir(parents=True,exist_ok=True)
    if not script.exists():
        shutil.copy2(binary,script)
    elif hash_file(script)!=hash_file(binary):
        raise Halt("Maintenance fixture binary changed.")
    settings=instrument_input("EURUSD")
    settings.update(InpMaintenanceRun=run["tag"],InpFixturePhase=str(phase),InpFixtureRiskPct="0.10",
                    InpMagic=str(run["magics"]["native"]),InpV32DemoLogin=str(run["login"]),
                    InpV32DemoServer="Headway-Demo",InpV3AllowDemo="true",InpV32ShadowMask="2097151",
                    InpV32RestrictedMask="0",InpV32ValidatedCells="",InpV31Fault="0",
                    InpV31ResearchCase="0",InpV32ResearchCase="0",InpV33ExitCase="0",
                    InpV3SMTSymbol="",InpPanel="false",InpAlerts="false",InpPush="false",
                    InpV3JournalRun=run["tag"])
    preset.write_text("\n".join(f"{k}={v}" for k,v in settings.items())+"\n",encoding="utf-16")
    log=data/"MQL5/Files"/(f"TRB1Ops_{run['tag']}_{phase}.csv")
    def log_rows(blob):
        text=blob.decode("utf-16") if blob.startswith(b"\xff\xfe") else blob.decode("utf-8-sig")
        return list(csv.DictReader(text.splitlines()))
    existing=len(log_rows(log.read_bytes())) if log.exists() else 0
    terminal=launch(run,output,label,fixture=(alias,preset.name),arm=phase!=-1,verify_algo=phase!=-1)
    bound=time.monotonic()+24
    while time.monotonic()<bound:
        time.sleep(.5)
        if log.exists():
            try:
                rows=log_rows(log.read_bytes())[existing:]
            except (OSError,UnicodeError,csv.Error):
                continue
            if rows and rows[-1].get("stage")=="result":
                final=rows[-1]
                if final["run"]!=run["tag"] or int(final["phase"])!=phase:
                    raise Halt("Native evidence does not match this fixture phase.")
                return [dict(stage="terminal",status="connected",**terminal),*rows]
    return [dict(stage="result",status="no_fixture_result")]


def positions_protected(run,expected_request=None):
    p,o=owned_inventory(run)
    for item in (*p,*o):
        if not (0<item.sl<item.price_open<item.tp):
            raise Halt("A fixture order or position was missing broker protection.")
        volume=getattr(item,"volume",getattr(item,"volume_current",0))
        loss=mt5.order_calc_profit(mt5.ORDER_TYPE_BUY,item.symbol,volume,item.price_open,item.sl)
        account=mt5.account_info()
        if not account or loss is None or not 0 < -loss <= account.equity*RISK:
            raise Halt("Broker-confirmed entry exceeded the fixture's position risk cap.")
    if expected_request:
        matching=[x for x in (*p,*o) if x.symbol==expected_request["symbol"] and x.magic==expected_request["magic"]]
        if len(matching)!=1 or any(
            abs(getattr(matching[0],level)-expected_request[level])>mt5.symbol_info(matching[0].symbol).point/2
            for level in ("sl","tp")):
            raise Halt("Broker-side SL/TP did not match the protected request.")
    return p,o


def pending_broker(run,proof):
    request,reason=plan(run,"EURUSD",pending=True)
    if request is None:
        proof["pending"]={"status":reason}
        return
    proof["pending"]=checked_send(run,request)
    evidence=proof["pending"]
    evidence["expiration_mode"]="day"
    time.sleep(.8)
    if evidence["status"]=="accepted":
        _,orders=positions_protected(run,request)
        visible=[order for order in orders if order.ticket==evidence["order"] and owns(run,order)]
        evidence["broker_pending_confirmed"]=bool(visible)
        deadline=time.monotonic()+24
        while visible and time.monotonic()<deadline:
            time.sleep(.6)
            _,orders=owned_inventory(run)
            visible=[order for order in orders if order.ticket==evidence["order"] and owns(run,order)]
        positions,_=owned_inventory(run)
        activated=[item for item in positions if item.magic==request["magic"]]
        evidence["position_after_trigger"]=bool(activated)
        if visible:
            ensure_trade_identity(run)
            result=mt5.order_send(dict(action=mt5.TRADE_ACTION_REMOVE,order=visible[0].ticket,magic=visible[0].magic))
            evidence["cancel_retcode"]=result.retcode if result else None
            time.sleep(.5)
        if activated:
            positions_protected(run,request)
            evidence["filled_position_close"]=[direct_close(run,item,item.volume) for item in activated]
    positions,orders=owned_inventory(run)
    if positions or orders:
        raise Halt("Pending test did not return to an empty account.")
    evidence["empty_after_pending_test"]=True


def broker_ops(run,proof):
    guard_isolated(run)
    with connect(run,trade=True):
        owned_inventory(run)
        pending_broker(run,proof)
        request,reason=plan(run,"EURUSD")
        if request is None:
            proof["minimum_lot"]={"status":reason}
        else:
            ensure_trade_identity(run)
            volume=mt5.symbol_info("EURUSD").volume_min/2
            below_minimum=mt5.order_check(request|{"volume":volume})
            proof["minimum_lot"]={"submitted":False,"check_volume":volume,
                                   "check_retcode":below_minimum.retcode if below_minimum else None}
        proof["market_routes"]=[]
        for symbol in ("GBPUSD","USDJPY","XAUUSD","XAGUSD"):
            if not mt5.terminal_info().trade_allowed: raise Halt("The test terminal disabled trading.")
            p,o=owned_inventory(run)
            if p or o: raise Halt("Sequential instrument test encountered existing exposure.")
            request,reason=plan(run,symbol)
            row=dict(symbol=symbol,status=reason)
            proof["market_routes"].append(row)
            if request is None: continue
            row.update(checked_send(run,request))
            time.sleep(.8)
            if row["status"]=="accepted":
                p,_=positions_protected(run,request)
                row["protected_position"]=any(x.symbol==symbol for x in p)
                for position in p:
                    direct_close(run,position,position.volume)
            else:
                p,o=owned_inventory(run)
                if p or o: raise Halt("Unconfirmed market request produced exposure.")
        proof["portfolio"]={"symbols":[]}
        for symbol in ("EURUSD","USDJPY","XAUUSD","XAGUSD"):
            request,reason=plan(run,symbol)
            if request is None:
                proof["portfolio"]["symbols"].append(dict(symbol=symbol,status=reason));continue
            status=checked_send(run,request)
            proof["portfolio"]["symbols"].append(dict(symbol=symbol,**status))
            time.sleep(.6)
            if status["status"]=="accepted": positions_protected(run,request)
            else: raise Halt("Portfolio order could not be reconciled.")
        p,o=owned_inventory(run)
        proof["portfolio"]["simultaneous_symbols"]=sorted({x.symbol for x in p})
        proof["portfolio"]["maximum_risk_request_blocked"]=plan(run,"GBPUSD",lots_multiple=100)[1]
        for position in p:
            direct_close(run,position,position.volume)
        p,o=owned_inventory(run)
        if p or o:
            raise Halt("Portfolio fixture did not return to an empty account.")
        proof["partial"]={"status":"minimum_partial_cap_not_met"}
        for symbol in ("EURUSD","USDJPY","GBPUSD"):
            request,reason=plan(run,symbol,lots_multiple=2)
            if request is None: continue
            submitted=checked_send(run,request)
            proof["partial"]=dict(symbol=symbol,**submitted)
            time.sleep(.7)
            if submitted["status"]!="accepted":
                raise Halt("Partial-close opening request could not be reconciled.")
            p,_=positions_protected(run,request)
            position,=p
            minimum=mt5.symbol_info(symbol).volume_min
            remainder=round(position.volume-minimum,8)
            if remainder<minimum: raise Halt("Broker fill cannot be split into two minimum lots.")
            proof["partial"].update(volume_before=position.volume,reduce=direct_close(run,position,minimum))
            after,_=positions_protected(run)
            proof["partial"]["remaining"]=after[0].volume if len(after)==1 else None
            if len(after)==1: proof["partial"]["final_close"]=direct_close(run,after[0],after[0].volume)
            break
        p,o=owned_inventory(run)
        if p or o: raise Halt("Partial-close fixture left broker exposure.")


def restore(run,output,journal,proof):
    if run.get("terminal_changed"):
        ready=False; already_original=False
        try:
            with connect(run) as (term,_):
                current=profile_name(Path(run["data"]))
                ready=term.connected and term.trade_allowed
                already_original=(not proof.get("maintenance_started") and term.connected and
                                  terminals()[0][0]==run.get("pid") and current==run["profile"] and
                                  bool(term.trade_allowed)==bool(run["algo"]))
        except Halt:
            pass
        if already_original:
            all_empty(run)
            proof["restore_terminal"]={"original_terminal_untouched":True}
        else:
            if proof.get("maintenance_started"):
                if not ready:
                    guard_isolated(run)
                    launch(run,output,"rescue_maintenance",arm=True)
                proof["cleanup"]=cleanup(run)
                if proof["cleanup"]["foreign_remaining"]:
                    raise Halt("Foreign exposure remains. Existing bots stay suspended pending review.")
            proof["restore_terminal"]=launch(run,output,"restore_production",production=True)
        with connect(run) as (term,_):
            profile=Path(run["data"])/"MQL5/Profiles/Charts"/run["profile"]
            original={x["file"]:x["attached"] for x in run["charts"] if x["attached"]}
            observed={x["file"]:x["attached"] for x in chart_fingerprint(profile) if x["attached"]}
            proof["restore_terminal"]["matched_ea_settings"]=observed==original
            if observed!=original or bool(term.trade_allowed)!=bool(run["algo"]) or term.tradeapi_disabled!=run["python_disabled"]:
                raise Halt("Restored terminal settings did not match the original trading environment.")
    resume(run,journal)
    proof["restore_tasks"]=task_snapshot()
    proof["restore_processes"]=bot_processes()
    expected={int(pid):item for pid,item in run["processes"].items()}
    proof["matching_resumed_workers"]=[]
    for pid,item in proof["restore_processes"].items():
        original=run.get("original_suspensions",{}).get(str(pid),{})
        if expected.get(pid)==item and all(count<=original.get(tid,0) for tid,count in suspension_counts(pid).items()):
            proof["matching_resumed_workers"].append(pid)
    if not set(expected).issubset(proof["matching_resumed_workers"]):
        raise Halt("A backed-up trading process did not return to its original running state.")
    for task in run["tasks"]:
        actual=next(r for r in proof["restore_tasks"] if r["name"]==task["name"])
        if task["enabled"]!=actual["enabled"] or (task["state"]=="Running" and actual["state"]!="Running"):
            raise Halt("A task did not recover its expected operational state.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("backup","execute","restore"),required=True)
    parser.add_argument("--fixture",type=Path)
    parser.add_argument("--private-run",type=Path)
    parser.add_argument("--skip-proxy-probe",action="store_true",help="Skip the already recorded proxy connectivity attempt.")
    parser.add_argument("--pending-only",action="store_true",help="Run only the protected pending-order broker test.")
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    args.report.parent.mkdir(parents=True,exist_ok=True)
    if args.mode=="restore":
        if not args.private_run: parser.error("Restore requires the existing private run directory.")
        path=args.private_run.resolve()
        if not path.is_relative_to(PRIVATE.resolve()): parser.error("Invalid private run directory.")
        journal=path/"maintenance.json"
        run=json.loads(journal.read_text())
        proof=json.loads(args.report.read_text()) if args.report.is_file() else {}
        restore(run,path,journal,proof)
        atomic(args.report,proof)
        return
    if args.mode=="execute" and (not args.fixture or not args.fixture.is_file()):
        parser.error("Compile and supply the protected demo maintenance fixture first.")
    tag="TR"+uuid.uuid4().hex[:6]
    output=PRIVATE/tag
    output.mkdir(parents=True)
    run,preflight=inventory(output)
    proof=dict(run=tag,preflight=preflight,tests={},maintenance_started=False)
    run.update(tag=tag,maintenance=tag,terminal_changed=False,
               magics={symbol:270000000+int(tag[2:],16)%8000000+i for i,symbol in enumerate(("native",*SYMBOLS))})
    journal=output/"maintenance.json";atomic(journal,run)
    atomic(args.report,proof)
    if args.mode=="backup": print(f"Backup verified under private run {tag}.");return
    try:
        if preflight["open_positions"] or preflight["pending_orders"]:
            raise Halt("Original positions or pending orders exist. They were untouched.")
        suspend(run,journal)
        maintenance_profile(run)
        run["terminal_changed"]=True;atomic(journal,run)
        results=proof["tests"]
        results["native_isolation"]=native_run(run,output,args.fixture.resolve(),-1,"start_maintenance")
        atomic(args.report,proof)
        if results["native_isolation"][-1]["status"]!="ISOLATION_CONFIRMED":
            raise Halt("The read-only native audit did not confirm runtime chart isolation.")
        guard_isolated(run); all_empty(run)
        proof["maintenance_started"]=True;atomic(args.report,proof)
        if args.pending_only:
            with connect(run,trade=True):
                pending_broker(run,results)
            proof["status"]="maintenance_completed"
            return
        results["native_market"]=native_run(run,output,args.fixture.resolve(),0,"native_open")
        atomic(args.report,proof)
        native_result=results["native_market"][-1]
        if (native_result["status"]=="no_fixture_result" or
                native_result.get("details","").startswith("running_chart_isolation_failed")):
            raise Halt("The armed terminal did not confirm native runtime isolation.")
        with connect(run,trade=True):
            positions,_=positions_protected(run)
            saved=[x for x in positions if x.magic==run["magics"]["native"]]
        if len(saved)==1:
            results["restart_and_recovery"]=native_run(run,output,args.fixture.resolve(),1,"native_recover")
            with connect(run,trade=True):
                current,_=positions_protected(run)
                results["same_position_after_restart"]=len(current)==1 and current[0].identifier==saved[0].identifier
            atomic(args.report,proof)
            if (results["same_position_after_restart"] and not args.skip_proxy_probe and
                    run["proxy"].get("ProxyEnable","0")=="0"):
                try:
                    results["connectivity_interruption"]=launch(run,output,"proxy_unreachable",blocked=True,arm=True)
                except Halt as error:
                    results["connectivity_interruption"]=dict(status="not_verified",reason=str(error))
                results["reconnection"]=launch(run,output,"proxy_restored",arm=True)
                with connect(run,trade=True):
                    positions,_=positions_protected(run)
                    results["same_position_after_reconnect"]=len(positions)==1 and positions[0].identifier==saved[0].identifier
            results["native_duplicate_entry"]=native_run(run,output,args.fixture.resolve(),0,"native_duplicate_open")
            atomic(args.report,proof)
            results["native_full_close"]=native_run(run,output,args.fixture.resolve(),2,"native_close")
            with connect(run,trade=True):
                positions,orders=owned_inventory(run)
                results["native_empty_after_close"]=not positions and not orders
            if results["native_empty_after_close"]:
                results["native_duplicate_exit"]=native_run(run,output,args.fixture.resolve(),2,"native_duplicate_close")
        if not results.get("native_empty_after_close",True):
            raise Halt("The frozen native fixture remained open after its exit attempt.")
        last=next((results[key][-1] for key in ("native_duplicate_exit","native_full_close","native_market")
                   if key in results),{})
        if last.get("status")=="no_fixture_result" or last.get("details","").startswith("running_chart_isolation_failed"):
            raise Halt("The most recent terminal launch did not verify runtime isolation.")
        broker_ops(run,results)
        proof["status"]="maintenance_completed"
    except (Halt,psutil.Error,OSError,ValueError) as error:
        proof["status"]="blocked_or_partial";proof["reason"]=str(error)
    finally:
        try:
            if run["disabled"] or run["suspended"] or run["terminal_changed"]:
                restore(run,output,journal,proof)
        except (Halt,psutil.Error,OSError,ValueError) as error:
            proof["restoration_blocker"]=str(error)
        atomic(args.report,proof)
        if "restoration_blocker" in proof:
            raise Halt(f"Restoration requires intervention for private run {tag}.")
    print(json.dumps({k:proof[k] for k in ("run","maintenance_started","status")},indent=2))


if __name__=="__main__":
    main()
