from pathlib import Path
import datetime
import hashlib
import json
import sys
import time
import psutil

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
batch=HERE/'july_regression';case=batch/'GBPUSD_candidate'
alias='ORB_July_Atomic_GBPUSD_candidate'
exe=(HERE/'detail_terminal/terminal64.exe').resolve()
config=(case/'tester.ini').resolve()
deadline=time.monotonic()+600
while True:
    active=[p.pid for p in psutil.process_iter(['exe','cmdline']) if p.info['exe'] and Path(p.info['exe']).resolve()==exe
            and any(arg.lower()==('/config:'+str(config)).lower() for arg in p.info['cmdline'] or [])]
    if not active and (case/'report.htm').exists():break
    if time.monotonic()>deadline:raise RuntimeError('Late updater test has not completed; preserve and inspect')
    time.sleep(2)
sys.path.insert(0,str(ROOT/'checks/risk_study'));import analyze
fields,orders,deals=analyze.parsed_report(case/'report.htm')
log=HERE/'detail_terminal/Tester/logs/20261201.log'
data=log.read_bytes().decode('utf-16-le').lstrip('\ufeff')
lines=data.splitlines()
starts=[i for i,line in enumerate(lines) if ('"'+alias+'.ex5" X64') in line]
if len(starts)!=1:raise RuntimeError('Late candidate log start is not unique')
segment='\n'.join(lines[starts[0]:])+'\n'
if 'Test passed in' not in segment:raise RuntimeError('Late native completion evidence absent')
out=case/'recovered_native_logs';out.mkdir()
captured=out/'Tester__logs__20261201.log.txt';captured.write_text(segment,encoding='utf-8')
manifest=json.loads((batch/'summary.json').read_text(encoding='utf-8'))
manifest['raw_failed_summary_preserved']='summary.json'
manifest.pop('error',None);manifest.pop('finished_utc',None)
manifest['status']='continuing_registered_cases'
manifest['cases']['GBPUSD_candidate']={'bars':fields.get('Bars'),'ticks':fields.get('Ticks'),'quality':fields.get('History Quality'),
    'inputs':fields.get('_native_inputs'),'orders':orders,'deals':deals,'log_counts':None,
    'net_profit':fields.get('Total Net Profit'),'trades':fields.get('Total Trades')}
recovery={'reason':'original launcher handed config to MT5 updater; report completed under replacement child',
    'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_log':str(log),
    'source_log_sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'start_line_one_based':starts[0]+1,
    'segment_sha256':hashlib.sha256(captured.read_bytes()).hexdigest(),'report_sha256':hashlib.sha256((case/'report.htm').read_bytes()).hexdigest(),
    'case_was_not_rerun':True}
(case/'RECOVERY.json').write_text(json.dumps(recovery,indent=2)+'\n',encoding='utf-8')
(batch/'continuation_summary.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'recovered':'GBPUSD_candidate','bars':fields.get('Bars'),'ticks':fields.get('Ticks'),'trades':fields.get('Total Trades')},indent=2))
