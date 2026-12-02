"""Read-only terminal attachment, loaded-input comparison and evidence capture.

No login, selection, trading or account/chart mutation API is used.
The three *_loaded.set files were exported from live properties and Cancel used.
"""
import datetime as dt
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
import psutil
import MetaTrader5 as mt5

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DATA = Path.home()/'AppData/Roaming/MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075'
EXE = Path(r'C:\Program Files\MetaTrader 5\terminal64.exe')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def inputs(p):
    return dict(line.split('=', 1)[0:1]+[line.split('=',1)[1].split('||')[0]]
                for line in p.read_text(encoding='utf-16').splitlines()
                if '=' in line and not line.startswith(';'))
def equal(a,b):
    if a == b: return True
    try: return Decimal(a) == Decimal(b)
    except (InvalidOperation, TypeError): return False
def live():
    return [p.pid for p in psutil.process_iter(['pid','name','exe'])
            if (p.info['name'] or '').lower()=='terminal64.exe'
            and p.info['exe'] and Path(p.info['exe']).resolve()==EXE.resolve()]
before=live()
if len(before)!=1: raise RuntimeError('Expected one already-running live terminal; refusing initialize')
if not mt5.initialize(str(EXE), timeout=15000): raise RuntimeError(mt5.last_error())
try:
    terminal=mt5.terminal_info(); account=mt5.account_info()
    positions=mt5.positions_get(); orders=mt5.orders_get()
    if any(x is None for x in (terminal,account,positions,orders)): raise RuntimeError(mt5.last_error())
    # Capture only relevant fields; do not write credentials, broker IPs or account name.
    out={'captured_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
         'terminal':{k:getattr(terminal,k) for k in ('connected','trade_allowed','tradeapi_disabled','build','path','data_path')},
         'account':{k:getattr(account,k) for k in ('login','server','trade_mode','margin_mode','currency','balance','equity','margin_free','trade_allowed','trade_expert')},
         'positions':[x._asdict() for x in positions], 'orders':[x._asdict() for x in orders]}
finally: mt5.shutdown()
out['main_pid_before']=before;out['main_pid_after']=live()
if out['main_pid_after']!=before: raise RuntimeError('Main process changed during read-only snapshot')
out['loaded_inputs']={}
for symbol in ('EURUSD','GBPUSD','USDJPY'):
    actual=HERE/'runtime'/f'{symbol}_loaded.set'
    reference=PROJECT/'checks/demo_package/settings'/f'ORB_{symbol}_DEMO.set'
    a,b=inputs(actual),inputs(reference)
    out['loaded_inputs'][symbol]={'actual_sha256':sha(actual),'frozen_sha256':sha(reference),
        'actual_input_count':len(a),'frozen_input_count':len(b),'differences':{
            k:{'loaded':a.get(k),'frozen':b.get(k)} for k in sorted(a.keys()|b.keys()) if not equal(a.get(k),b.get(k))},
        'all_values':{k:{'loaded':a.get(k),'frozen':b.get(k)} for k in sorted(a.keys()|b.keys())},
        'chart_period_observed':'M5','per_expert_allow_algo_observed':True}
out['hashes']={str(p):{'sha256':sha(p),'bytes':p.stat().st_size} for p in [
    DATA/'MQL5/Experts/ORB_EA.ex5',PROJECT/'ORB_EA.mq5',PROJECT/'README.md']}
out['logger_files']=[{'path':str(p),'bytes':p.stat().st_size,'modified_utc':dt.datetime.fromtimestamp(p.stat().st_mtime,dt.timezone.utc).isoformat(),
    'last_row':p.read_text(encoding='utf-8-sig',errors='replace').splitlines()[-1]} for p in sorted((DATA/'MQL5/Files').glob('equity_log_*.csv'))]
out['logger_attached_observed']=False
out['ui_observation']='Global Experts list showed exactly ORB_EA on EURUSD M5, GBPUSD M5 and USDJPY M5; no Equity_Logger. All three Common permissions checked. Each properties dialog was canceled.'
(HERE/'runtime/snapshot.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:out[k] for k in ('captured_utc','terminal','account','main_pid_before','main_pid_after','positions','orders')},indent=2))
print({s:{'count':v['actual_input_count'],'differences':v['differences']} for s,v in out['loaded_inputs'].items()})
