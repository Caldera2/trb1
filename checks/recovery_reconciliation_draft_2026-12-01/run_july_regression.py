from pathlib import Path
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import psutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TERMINAL=HERE/'detail_terminal'
RESULTS=HERE/'july_regression'
BASELINE=ROOT/'checks/signal_retry_draft_2026-11-30/ORB_EA_worktree_baseline.ex5'
CANDIDATE=HERE/'ORB_EA_reconciliation_queue_draft.ex5'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def guard():
    if shutil.disk_usage(HERE).free<2*1024**3:raise RuntimeError('Below 2GiB free-space floor')
    for p in psutil.process_iter(['name','exe','cmdline']):
        if (p.info['name'] or '').lower()=='metatester64.exe':raise RuntimeError('Another tester is running')
        if p.info['exe'] and Path(p.info['exe']).resolve()==(TERMINAL/'terminal64.exe').resolve():
            raise RuntimeError('detail_terminal is already active')
        if any('run_natural_outcome_test.py' in a.lower() for a in p.info['cmdline'] or []):
            raise RuntimeError('Unqualified automatic-terminal monitor appeared')
    scanner=Path(r'C:\Users\HP\OneDrive\Desktop\trading bot\scripts\run_autonomous_demo_forward.py')
    if 'mt5.initialize(os.getenv("MT5_PATH") or r"C:\\Program Files\\MetaTrader 5\\terminal64.exe")' not in scanner.read_text(encoding='utf-8'):
        raise RuntimeError('Scanner main-terminal binding changed')

def main():
    guard()
    continuing='--continue-registered-cases' in sys.argv
    if RESULTS.exists() and not continuing:raise RuntimeError('Preserve existing July batch')
    if continuing:
        manifest=json.loads((RESULTS/'continuation_summary.json').read_text(encoding='utf-8'))
        summary_path=RESULTS/'continuation_summary.json'
    else:
        RESULTS.mkdir()
        manifest={'registered_plan_sha256':sha(HERE/'JULY_REGRESSION_PLAN.md'),
              'baseline_sha256':sha(BASELINE),'candidate_sha256':sha(CANDIDATE),
              'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'status':'running','cases':{},'clients_paused':False}
        summary_path=RESULTS/'summary.json'
        (RESULTS/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    sys.path.insert(0,str(ROOT/'checks/ablation'));import run_ablation as native
    native.TERMINAL=TERMINAL;native.EXE=TERMINAL/'terminal64.exe'
    sys.path.insert(0,str(ROOT/'checks/risk_study'));import analyze
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    try:
        for symbol in ('EURUSD','GBPUSD','USDJPY'):
            for arm,source in [('baseline',BASELINE),('candidate',CANDIDATE)]:
                guard()
                if sha(BASELINE)!=manifest['baseline_sha256'] or sha(CANDIDATE)!=manifest['candidate_sha256']:
                    raise RuntimeError('A registered binary changed')
                label=symbol+'_'+arm;alias='ORB_July_Atomic_'+label
                if label in manifest['cases']:
                    if not (RESULTS/label/'report.htm').exists():raise RuntimeError('Reused report disappeared')
                    print('PRESERVED '+label,flush=True)
                    continue
                folder=RESULTS/label;folder.mkdir()
                expert=TERMINAL/'MQL5/Experts'/(alias+'.ex5')
                preset=TERMINAL/'MQL5/Profiles/Tester'/(alias+'.set')
                if expert.exists() or preset.exists():raise RuntimeError('Do not overwrite alias or preset')
                shutil.copy2(source,expert)
                original=(ROOT/f'checks/demo_package/settings/ORB_{symbol}_DEMO.set').read_text(encoding='utf-16')
                preset.write_text(original.rstrip()+'\r\nInpBreakEvenCostPoints=0.0\r\n',encoding='utf-16')
                shutil.copy2(preset,folder/'inputs.set')
                cfg=native.config_text(symbol,alias,preset.name,folder/'report.htm')
                for key,value in {'FromDate':'2025.07.01','ToDate':'2025.08.01','Deposit':'993','ExecutionMode':'250'}.items():
                    cfg,n=re.subn(rf'(?m)^{key}=.*$',f'{key}={value}',cfg)
                    if n!=1:raise RuntimeError('Config field missing: '+key)
                cfgpath=(folder/'tester.ini').resolve();cfgpath.write_text(cfg,encoding='ascii')
                offsets={str(p):p.stat().st_size for p in native.native_log_files()}
                (folder/'log_offsets.json').write_text(json.dumps(offsets,indent=2)+'\n',encoding='utf-8')
                print('START '+label,flush=True)
                proc=subprocess.Popen([str(native.EXE.resolve()),'/portable','/skipupdate','/config:'+str(cfgpath)],cwd=TERMINAL,startupinfo=startup)
                try:proc.wait(timeout=600)
                except subprocess.TimeoutExpired:
                    proc.terminate();proc.wait(timeout=15);raise RuntimeError('Own tester child timed out')
                # MT5's updater may return from the initial launcher and pass
                # the identical config to a replacement terminal process.
                deadline=time.monotonic()+600
                while True:
                    owned=[]
                    for p in psutil.process_iter(['exe','cmdline']):
                        if p.info['exe'] and Path(p.info['exe']).resolve()==native.EXE.resolve() and any(
                            a.lower()==('/config:'+str(cfgpath)).lower() for a in p.info['cmdline'] or []):owned.append(p.pid)
                    if not owned and (folder/'report.htm').exists():break
                    if time.monotonic()>deadline:raise RuntimeError('Native updater/test did not finish; leave it for inspection')
                    time.sleep(2)
                native.collect_case_logs(folder,offsets)
                if not (folder/'report.htm').exists():raise RuntimeError('Native report missing')
                fields,orders,deals=analyze.parsed_report(folder/'report.htm')
                core_files=list((folder/'native_logs').glob('*Agent-127.0.0.1-3000*'))
                if len(core_files)!=1:raise RuntimeError('Complete native core log not uniquely available')
                core=core_files[0].read_text(encoding='utf-8')
                stats={
                    'safety_closes':sum('Close: original risk/session cannot be recovered safely' in line for line in core.splitlines()),
                    'open_notifications':sum(' ORB '+symbol+' OPEN ' in line for line in core.splitlines()),
                    'close_notifications':sum(' ORB '+symbol+' CLOSE ' in line for line in core.splitlines()),
                    'recoveries':sum('Recovered position ' in line for line in core.splitlines()),
                    'break_even_stop_changes':sum('SL improved to' in line for line in core.splitlines()),
                    'history_read_failures':sum('History snapshot incomplete at ' in line for line in core.splitlines()),
                }
                manifest['cases'][label]={'bars':fields.get('Bars'),'ticks':fields.get('Ticks'),'quality':fields.get('History Quality'),
                    'inputs':fields.get('_native_inputs'),'orders':orders,'deals':deals,'log_counts':stats,
                    'net_profit':fields.get('Total Net Profit'),'trades':fields.get('Total Trades')}
                summary_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
                print('DONE '+label+' '+json.dumps(stats),flush=True)
        manifest['status']='complete'
    except BaseException as error:
        manifest['status']='failed';manifest['error']=str(error);raise
    finally:
        manifest['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        summary_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
