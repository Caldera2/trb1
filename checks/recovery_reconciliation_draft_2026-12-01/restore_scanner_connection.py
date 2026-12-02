"""Restore the research scanner's original terminal binding after tester use."""
import ast
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import psutil

HERE=Path(__file__).resolve().parent
target=Path(r'C:\Users\HP\OneDrive\Desktop\trading bot\scripts\run_autonomous_demo_forward.py')
backup=(HERE/'scanner_before_path_binding.py').read_bytes()
draft=(HERE/'scanner_pinned_draft.py').read_bytes()
ast.parse(draft.decode('utf-8'))
if target.read_bytes()!=backup:
    raise RuntimeError('Scanner source changed since review; do not overwrite it')
matches=[]
for p in psutil.process_iter(['name','cmdline']):
    if (p.info['name'] or '').lower()=='python.exe' and any(str(a).lower()==str(target).lower() for a in p.info['cmdline'] or []):
        matches.append(p)
if len(matches)!=1:
    raise RuntimeError('Scanner process identity is not unique')
old=matches[0]
if old.status()==psutil.STATUS_STOPPED:
    raise RuntimeError('Scanner is paused by another owner')
old_identity={'pid':old.pid,'created':old.create_time(),'cmdline':old.cmdline(),'cwd':old.cwd()}
environment=old.environ()
if environment.get('MT5_PATH'):
    raise RuntimeError('Unexpected MT5_PATH override; inspect before binding')
# This helper performs only a read-only connection to the already running main
# terminal. It never changes account, chart, Algo Trading or trade parameters.
from run_atomic_validation import inspect_existing_main_terminal
original=inspect_existing_main_terminal()
if original['positions'] or original['orders']:
    raise RuntimeError('Account is not flat; stop and review before scanner restart')
startup=subprocess.STARTUPINFO()
startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow=0
result={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'old_scanner':old_identity,'original_terminal':original,
        'old_source_sha256':hashlib.sha256(backup).hexdigest(),
        'new_source_sha256':hashlib.sha256(draft).hexdigest(),
        'purpose':'bind the research-only scanner to the original terminal; strategy/execution configuration unchanged',
        'natural_outcome_monitor_rearmed':False}
target.write_bytes(draft)
try:
    if abs(old.create_time()-old_identity['created'])>=0.01:
        raise RuntimeError('Scanner process identity changed')
    old.terminate()
    old.wait(timeout=15)
    with (HERE/'scanner_restored.stdout.log').open('ab') as out, (HERE/'scanner_restored.stderr.log').open('ab') as err:
        new=subprocess.Popen(old_identity['cmdline'],cwd=old_identity['cwd'],env=environment,
                             startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW,
                             stdout=out,stderr=err)
    result['new_scanner']={'pid':new.pid,'created':psutil.Process(new.pid).create_time()}
    result['status']='RESTARTED_AWAITING_REPORT'
except BaseException as error:
    result['status']='FAILED';result['error']=str(error)
    if target.read_bytes()==draft:
        target.write_bytes(backup)
    raise
finally:
    (HERE/'SCANNER_CONNECTION_RESTORATION.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
