"""User-authorized ETH spread-off native diagnostic; production EA stays frozen."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes
import hashlib
import json
import runpy
import sys
import time
from pywinauto import Application
import run_control as c

BASE=Path(__file__).resolve().parent
DIAG=BASE/'diagnostic_spread_off'
folder=DIAG/'ETHUSD'
assert not folder.exists(),'Preserve prior diagnostic outputs; use a new folder for another run'
env=json.loads((BASE/'environment_before.json').read_text())
for name,record in env['build_manifest'].items():
    assert hashlib.sha256(Path(record['path']).read_bytes()).hexdigest()==record['sha256'],name
folder.mkdir(parents=True)
original=(BASE/'ETHUSD/basket_ETHUSD.set').read_text(encoding='utf-16')
assert original.count('InpSpreadFilter=true')==1
modified=original.replace('InpSpreadFilter=true','InpSpreadFilter=false')
before=dict(line.split('=',1) for line in original.splitlines())
after=dict(line.split('=',1) for line in modified.splitlines())
assert [k for k in before if before[k]!=after[k]]==['InpSpreadFilter']
for name in ('basket_ETHUSD.set','diagnostic_ETHUSD_spread_off.set'):
    (folder/name).write_text(modified,encoding='utf-16')
config=(BASE/'ETHUSD/tester_ETHUSD.ini').read_text(encoding='utf-16')
config=config.replace('ExpertParameters=basket_ETHUSD.set','ExpertParameters=diagnostic_ETHUSD_spread_off.set')
config=config.replace(str(BASE/'ETHUSD/ETHUSD'),str(folder/'ETHUSD'))
(folder/'tester_ETHUSD.ini').write_text(config,encoding='utf-16')
(folder/'authorization_and_input_diff.json').write_text(json.dumps({'UTC':datetime.now(timezone.utc).isoformat(),'authorization':'Latest user addendum permits one optional ETHUSD run with spread filter off, nothing else changed. Research only; known sizing defect is not fixed.','input_changes':{'InpSpreadFilter':{'before':'true','after':'false'}},'unchanged_input_count':75,'same_dates_deposit_model_leverage_magic':True,'no_production_changes':True},indent=2))
(folder/'README.md').write_text('RESEARCH ONLY, NOT TRADABLE ON THIS ACCOUNT. Optional ETHUSD diagnostic authorized by the latest addendum: only InpSpreadFilter=false, all other 75 inputs unchanged. Original baseline evidence remains untouched. The known sizing defect remains unfixed, and any virtual entries do not authorize forward deployment.\n')
ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
try:
    c.ROOT=DIAG
    sys.argv=['ui_start.py','ETHUSD']
    runpy.run_path(str(BASE/'ui_start.py'),run_name='__main__')
    idle_since=None
    while True:
        logs=c.logs(folder)
        app=Application(backend='win32').connect(path=c.EXE)
        main=app.window(class_name='MetaQuotes::MetaTrader::5.00')
        button=main.child_window(control_id=16790,class_name='Button').window_text()
        print('ETH diagnostic:',button,'agent chars',len(logs['agent']),flush=True)
        if 'Test passed' in logs['agent']:
            c.capture('ETHUSD')
            break
        if button=='Start':
            idle_since=idle_since or time.monotonic()
            if time.monotonic()-idle_since>45:
                for key,text in logs.items():(folder/f'{key}.log').write_text(text)
                raise RuntimeError('Diagnostic did not complete successfully; inspect saved logs, do not infer a result')
        else:idle_since=None
        time.sleep(5)
    import audit_symbol as audit
    audit.ROOT=DIAG
    fields,tables=audit.load('ETHUSD')
    actual=dict((k,v.strip()) for k,v in __import__('re').findall(r'\b(Inp\w+)=(.*)',(folder/'agent.log').read_text()))
    assert len(after)==76 and all(actual.get(k)==v for k,v in after.items()),'Actual native inputs differ from authorized diagnostic'
    assert fields['Symbol']=='ETHUSD' and fields['Initial Deposit']=='993.00'
    (folder/'report_fields.json').write_text(json.dumps(fields,indent=2))
    (folder/'actual_input_verification.json').write_text(json.dumps({'all_76_match_diagnostic_preset':True,'only_change_from_baseline':'InpSpreadFilter=true -> false','source_unchanged':True},indent=2))
    print('DIAGNOSTIC EXPORTED AND INPUTS VERIFIED',flush=True)
finally:
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
