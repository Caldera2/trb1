"""Final evidence integrity checks; read-only MT5 account snapshot, never orders."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal
import csv
import hashlib
import json
import numpy as np

ROOT=Path(__file__).resolve().parent
SYMBOLS=['EURUSD','GBPUSD','USDJPY','BTCUSD','ETHUSD','SOLUSD']
env=json.loads((ROOT/'environment_before.json').read_text())
manifest={}
for name,before in env['build_manifest'].items():
    path=Path(before['path'])
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==before['sha256'] and path.stat().st_size==before['size'],('Production file changed',name)
    assert hashlib.sha256((ROOT.parent.parent/name).read_bytes()).hexdigest()==digest,('Project copy differs',name)
    manifest[name]={'path':str(path),'sha256':digest,'size':path.stat().st_size,'modified_UTC':datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),'unchanged':True}
audits={s:json.loads((ROOT/s/'audit_results.json').read_text()) for s in SYMBOLS}
net=Decimal(0);trades=0;completed=[];excluded=[]
for s,a in audits.items():
    folder=ROOT/s
    for name in ('RESULTS.md','orders.csv','deals.csv','trade_audit.csv',f'tester_{s}.ini',f'tester_{s}_used.ini',f'basket_{s}.set','symbol_specification.json','sizing_margin_example.json'):
        assert (folder/name).exists(),(s,name)
    rows=list(csv.DictReader((folder/'trade_audit.csv').open()))
    if a.get('excluded'):
        assert not rows and not (folder/f'{s}.htm').exists()
        failures=list(folder.glob('attempt_*/attempt_failure.json'))
        assert failures and all(not json.loads(p.read_text())['EA_initialized'] for p in failures)
        excluded.append(s)
    else:
        assert (folder/f'{s}.htm').exists() and a['all_76_inputs_match'] and not a['execution_issues'] and not a.get('risk_anomalies')
        assert len(rows)==a['trades']
        assert 'Test passed' in (folder/'agent.log').read_text()
        assert all(float(r['actual_initial_SL_risk_USD'])<=float(r['intended_budget_USD'])+1e-6 for r in rows)
        net+=sum((Decimal(r['net_profit_USD']) for r in rows),Decimal(0))
        trades+=len(rows);completed.append(s)
    verified=folder/'ranges/verified.json'
    if verified.exists():assert len(json.loads(verified.read_text()))==8
combined=json.loads((ROOT/'combined_results.json').read_text())
assert abs(float(net)-combined['net_reconstructed_profit_USD'])<1e-7
assert trades==combined['trades'] and completed==combined['completed_symbols'] and excluded==combined['excluded_symbols']
with np.load(ROOT/'combined_equity_tick_events.npz') as data:
    equity=data['equity'];peak=np.maximum.accumulate(equity)
    assert abs(float(np.max(peak-equity))-combined['max_equity_drawdown_USD'])<1e-7
    assert abs(float(equity[-1])-(993+float(net)))<1e-7
import MetaTrader5 as m
assert m.initialize(path=r'C:\Program Files\MetaTrader 5\terminal64.exe',timeout=10000),m.last_error()
account=m.account_info();positions=m.positions_get();orders=m.orders_get()
assert account is not None and account.trade_mode==m.ACCOUNT_TRADE_MODE_DEMO
assert positions is not None and orders is not None
snapshot={'captured_UTC':datetime.now(timezone.utc).isoformat(),'login':account.login,'server':account.server,'balance':account.balance,'equity':account.equity,'open_positions':len(positions),'pending_orders':len(orders)}
m.shutdown()
result={'verified_UTC':datetime.now(timezone.utc).isoformat(),'production_files':manifest,'completed_symbols':completed,'excluded_symbols':excluded,'audited_trades':trades,'reconstruction_reconciles':True,'account_snapshot':snapshot,'no_live_or_demo_EA_activated':True}
(ROOT/'final_integrity.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
