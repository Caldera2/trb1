"""Run the no-send MQL break-even harness in the isolated portable tester."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
sys.path.insert(0,str(PROJECT/'checks/ablation'))
import run_ablation as mt5

def main():
    mt5.guard_window()
    if mt5.is_research_process_running(): raise RuntimeError('Research terminal busy; do not interrupt it')
    if shutil.disk_usage(HERE).free<mt5.DISK_FLOOR: raise RuntimeError('Low disk space')
    live_before=[p['pid'] for p in mt5.live_terminal_snapshot()]
    if len(live_before)!=1: raise RuntimeError('Unexpected connected-terminal state')
    source=HERE/'build/tests/ORB_BreakEven_Research.ex5'
    dest=mt5.TERMINAL/'MQL5/Experts/ORB_BreakEven_Research.ex5'
    shutil.copyfile(source,dest)
    if mt5.digest(source)!=mt5.digest(dest): raise RuntimeError('Harness copy mismatch')
    results=[]
    for points in (0,10):
        folder=HERE/'harness'/f'cost_{points}'
        if folder.exists(): raise RuntimeError(f'Preserve existing case: {folder}')
        folder.mkdir(parents=True)
        preset=folder/f'be_cost_{points}.set'
        preset.write_text(f'InpBreakEvenCostPoints={points}.0\r\n',encoding='utf-16')
        shutil.copyfile(preset,mt5.TERMINAL/'MQL5/Profiles/Tester'/preset.name)
        report=folder/'report.htm'
        cfg=mt5.config_text('EURUSD','ORB_BreakEven_Research',preset.name,report)
        cfg=re.sub(r'(?m)^FromDate=.*$', 'FromDate=2026.10.14',cfg)
        cfg=re.sub(r'(?m)^ToDate=.*$', 'ToDate=2026.10.15',cfg)
        config=folder/'tester.ini';config.write_text(cfg,encoding='ascii')
        offsets={str(p):p.stat().st_size for p in mt5.native_log_files()}
        startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
        print(f'START synthetic no-send harness cost_points={points}',flush=True)
        with subprocess.Popen([str(mt5.EXE),'/portable','/skipupdate',f'/config:{config}'],cwd=mt5.TERMINAL,startupinfo=startup) as proc:
            try: proc.wait(timeout=600)
            except subprocess.TimeoutExpired:
                proc.terminate(); proc.wait(timeout=15)
        mt5.close_idle_research_terminal()
        logs=mt5.collect_case_logs(folder,offsets)
        matches=re.findall(r'BE_RESEARCH_RESULT checks=(\d+) failures=(\d+) cost_points=([\d.]+) native_order_requests=0',logs)
        if not matches: raise RuntimeError(f'No harness result; inspect {folder}')
        checks,failures,cost=matches[-1]
        result={'cost_points':float(cost),'checks':int(checks),'failures':int(failures),'native_order_requests':0,'harness_sha256':mt5.digest(source),'live_pids_before':live_before,'live_pids_after':[p['pid'] for p in mt5.live_terminal_snapshot()]}
        if result['failures'] or result['live_pids_after']!=live_before or float(cost)!=points:
            mt5.save(folder/'result.json',result); raise RuntimeError(f'Harness failure: {result}')
        mt5.save(folder/'result.json',result);results.append(result)
        print('DONE',json.dumps(result),flush=True)
    mt5.save(HERE/'harness_results.json',results)

if __name__=='__main__': main()
