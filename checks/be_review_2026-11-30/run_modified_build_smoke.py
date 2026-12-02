"""Run one isolated tester smoke check with the project BE-cost build."""
from __future__ import annotations
import datetime as dt
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
OUT=HERE/'build'/'smoke_cost10'
OUT.mkdir(parents=True,exist_ok=True)
if any(OUT.iterdir()): raise RuntimeError(f'Preserving nonempty output folder: {OUT}')
spec=importlib.util.spec_from_file_location('vwap_runner',PROJECT/'checks/vwap_confirmation_2026-11-29/run.py')
runner=importlib.util.module_from_spec(spec); spec.loader.exec_module(runner)
mt5=runner.mt5
frozen=mt5.TERMINAL/'MQL5/Experts/ORB_EA.ex5'
custom=HERE/'build'/'ORB_EA.ex5'
FROZEN_HASH='4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
if mt5.is_research_process_running(): raise RuntimeError('Research terminal is already running')
mt5.guard_window()
if sha(frozen)!=FROZEN_HASH: raise RuntimeError(f'Portable terminal reference build changed: {sha(frozen)}')
if not custom.is_file(): raise RuntimeError(f'Missing isolated compiled EA: {custom}')
before=[p['pid'] for p in mt5.live_terminal_snapshot()]
if len(before)!=1: raise RuntimeError(f'Expected one live terminal PID, found {before}')
backup=OUT/'ORB_EA_frozen_backup.ex5'; shutil.copy2(frozen,backup)
try:
    shutil.copy2(custom,frozen)
    # Build a separate test preset from the verified frozen one; only new cost input is added.
    raw,values=mt5.read_set(mt5.FROZEN_PRESETS/'ORB_EURUSD_DEMO.set')
    if len(values)!=76 or values.get('InpBreakEven')!='true' or values.get('InpBreakEvenR')!='1.0':
        raise RuntimeError('Frozen EURUSD preset identity or BE settings mismatch')
    preset_text=raw.rstrip()+"\r\nInpBreakEvenCostPoints=10.0\r\n"
    preset=OUT/'EURUSD_project_build_cost10.set'; preset.write_bytes(preset_text.encode('utf-16'))
    inputs=mt5.file_inputs(preset)
    if inputs.get('InpBreakEvenCostPoints')!='10.0' or len(inputs)!=77: raise RuntimeError('Smoke preset roundtrip failed')
    shutil.copy2(preset,mt5.TERMINAL/'MQL5/Profiles/Tester'/preset.name)
    report=OUT/'report.htm'
    cfg=mt5.config_text('EURUSD','ORB_EA',preset.name,report)
    for key,val in {'FromDate':'2025.07.01','ToDate':'2025.08.01','Deposit':'993','ExecutionMode':'250'}.items():
        cfg,n=re.subn(rf'(?m)^{key}=.*$',f'{key}={val}',cfg)
        if n!=1: raise RuntimeError(f'Expected one {key} key in tester config; found {n}')
    cfg_path=OUT/'tester.ini'; cfg_path.write_text(cfg,encoding='ascii')
    offsets={str(p):p.stat().st_size for p in mt5.native_log_files()}
    (OUT/'run.json').write_text(json.dumps({'started_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
        'period_end_exclusive':['2025.07.01','2025.08.01'],'symbol':'EURUSD','timeframe':'M5',
        'tester_model':'Every tick based on real ticks','execution_delay_ms':250,'deposit_usd':993,
        'build_sha256':sha(custom),'source_sha256':sha(HERE/'build'/'ORB_EA.mq5'),
        'new_setting':{'InpBreakEvenCostPoints':'10.0'},'live_pids_before':before},indent=2)+'\n',encoding='utf-8')
    startup=subprocess.STARTUPINFO(); startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW; startup.wShowWindow=0
    cmd=[str(mt5.EXE),'/portable','/skipupdate',f'/config:{cfg_path}']
    with subprocess.Popen(cmd,cwd=mt5.TERMINAL,startupinfo=startup) as proc:
        proc.wait(timeout=3600)
    mt5.close_idle_research_terminal()
    parts=[]
    for p in mt5.native_log_files():
        off=offsets.get(str(p),0)
        if p.stat().st_size<=off: continue
        content=p.read_bytes()[off:].decode('utf-16-le',errors='replace').lstrip('\ufeff')
        name='__'.join(p.relative_to(mt5.TERMINAL).parts)
        (OUT/'native_logs').mkdir(exist_ok=True)
        (OUT/'native_logs'/f'{name}.txt').write_text(content,encoding='utf-8')
        parts.append(content)
    alltext='\n'.join(parts)
    ea='\n'.join(line for line in alltext.splitlines() if 'ORB_EA' in line)
    (OUT/'EA_Journal.txt').write_text(ea+'\n',encoding='utf-8')
    if not report.is_file(): raise RuntimeError('Tester report missing')
    fields,orders,deals=runner.helpers.parsed_report(report)
    rows=runner.helpers.trade_rows(deals)
    metrics=runner.helpers.summarize_trades(rows)
    events=[]
    for line in ea.splitlines():
        m=re.search(r'(20\d\d\.\d\d\.\d\d \d\d:\d\d:\d\d).*?SL improved to\s+([0-9.]+)',line)
        if m: events.append((dt.datetime.strptime(m.group(1),'%Y.%m.%d %H:%M:%S'),float(m.group(2))))
    matches=[]
    for event_time,stop in events:
        hits=[row for row in rows if dt.datetime.strptime(row['entry_time'],'%Y.%m.%d %H:%M:%S')<=event_time<=dt.datetime.strptime(row['exit_time'],'%Y.%m.%d %H:%M:%S')]
        if len(hits)==1:
            row=hits[0]; entry=float(row['entry_price']); expected=entry+(0.0001 if row['side']=='BUY' else -0.0001)
            matches.append({'entry_time':row['entry_time'],'side':row['side'],'entry':entry,'logged_stop':stop,
                'expected_stop':round(expected,5),'matches_expected':abs(stop-expected)<=0.00001})
    report_data={'status':'complete','history_quality':fields.get('History Quality'),
      'report_sha256':sha(report),'build_sha256':sha(custom),'source_sha256':sha(HERE/'build'/'ORB_EA.mq5'),
      'tester':{'dates':['2025.07.01','2025.08.01'],'symbol':'EURUSD','timeframe':'M5','tick_model':fields.get('Model'),
        'bars':fields.get('Bars'),'ticks':fields.get('Ticks'),'initial_deposit':fields.get('Initial Deposit')},
      'metrics':metrics,'accepted_entry_log_count':len(re.findall(r'Accepted ORB',ea)),
      'successful_stop_modifications':len(events),'buffered_stop_matches':sum(x['matches_expected'] for x in matches),
      'buffered_stop_mismatches':sum(not x['matches_expected'] for x in matches),'matches':matches,
      'order_or_modify_errors':len(re.findall(r'Entry attempt\s+\d+\s+retcode=|SL modification skipped/rejected:|Close failed:',ea,re.I)),
      'live_terminal_pids_before':before,'live_terminal_pids_after':None}
    report_data['live_terminal_pids_after']=[p['pid'] for p in mt5.live_terminal_snapshot()]
    if report_data['live_terminal_pids_after']!=before: raise RuntimeError('Live terminal PID changed')
    (OUT/'result.json').write_text(json.dumps(report_data,indent=2,default=str)+'\n',encoding='utf-8')
    print(json.dumps(report_data,indent=2,default=str))
finally:
    mt5.close_idle_research_terminal()
    shutil.copy2(backup,frozen)
    if sha(frozen)!=FROZEN_HASH: raise RuntimeError('Frozen research terminal binary was not restored')
