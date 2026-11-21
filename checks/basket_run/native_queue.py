"""Continue already-started ETH, then SOL and one final BTC attempt, sequentially."""
from pathlib import Path
from datetime import datetime,timezone
import json
import subprocess
import sys
import time
from pywinauto import Application
import run_control as c

ROOT=Path(__file__).resolve().parent
def execute(script,*args):
    subprocess.run([sys.executable,'-u',str(ROOT/script),*args],check=True)

def button():
    app=Application(backend='win32').connect(path=c.EXE)
    return app.window(class_name='MetaQuotes::MetaTrader::5.00').child_window(control_id=16790,class_name='Button').window_text()

def monitor(symbol):
    idle_since=None
    while True:
        text=c.logs(ROOT/symbol);state=button()
        progress={'symbol':symbol,'UTC':datetime.now(timezone.utc).isoformat(),'button':state,'agent_characters':len(text['agent']),'tester_characters':len(text['tester'])}
        (ROOT/'queue_progress.json').write_text(json.dumps(progress,indent=2))
        print(json.dumps(progress),flush=True)
        if 'Test passed' in text['agent']:return True
        if state=='Start':
            full='\n'.join(text.values()).lower()
            if any(s in full for s in ('no history data','history stopped due to timeout','history ticks canceled')):return False
            idle_since=idle_since or time.monotonic()
            if time.monotonic()-idle_since>90:
                raise RuntimeError(f'{symbol}: native tester idle without completion or known preload failure; inspect Journal, do not infer a result')
        else:idle_since=None
        time.sleep(30)

for symbol in ('ETHUSD','SOLUSD','BTCUSD'):
    folder=ROOT/symbol
    audit=folder/'audit_results.json'
    if audit.exists() and not json.loads(audit.read_text()).get('excluded'):
        print('Already completed; retained',symbol,flush=True);continue
    existing=list(folder.glob('attempt_*/attempt_failure.json'))
    limit=3 if symbol=='BTCUSD' else 2
    attempt=len(existing)+1
    already_running=symbol=='ETHUSD' and button()=='Stop'
    while True:
        if not already_running:execute('ui_start.py',symbol)
        already_running=False
        if monitor(symbol):
            c.capture(symbol)
            execute('audit_symbol.py',symbol)
            if (folder/'EXCLUDED.md').exists():
                (folder/'EXCLUDED.md').write_text('Earlier history-preparation exclusion superseded by the later completed run. Original failure evidence remains in attempt folders. See RESULTS.md and the native HTML for the final measured result.\n')
            print('COMPLETED AND AUDITED',symbol,flush=True)
            break
        excluded=attempt>=limit
        execute('collect_history_failure.py',symbol,str(attempt),*(['--exclude'] if excluded else []))
        if excluded:
            print('EXCLUDED: native history did not become usable in recorded attempts',symbol,flush=True);break
        attempt+=1
print('NATIVE QUEUE FINISHED; final analyses remain',flush=True)
