"""Run preregistered development-screen cases using the frozen binary."""
import importlib.util
import json
import shutil
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
PLAN=json.loads((HERE/'plan.json').read_text(encoding='utf-8'))
spec=importlib.util.spec_from_file_location('vwap_research_runner',PROJECT/'checks/vwap_confirmation_2026-11-29/run.py')
runner=importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
runner.HERE=HERE
runner.PLAN_PATH=HERE/'plan.json'
runner.PERIODS={'development':tuple(PLAN['development_end_exclusive'])}
mt5=runner.mt5

def make_set(symbol,variant,folder):
    text,values=mt5.read_set(mt5.FROZEN_PRESETS/f'ORB_{symbol}_DEMO.set')
    if len(values)!=76 or values.get('InpBreakEven')!='true' or values.get('InpBreakEvenR')!='1.0' or values.get('InpRangeFilter')!='false':
        raise RuntimeError(f'Unexpected frozen preset: {symbol}')
    for k,v in PLAN['variants'][variant].items():
        text=mt5.set_value(text,k,v); values[k]=v
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/f'{symbol}_{variant}.set'
    path.write_bytes(text.encode('utf-16'))
    if mt5.file_inputs(path)!=values: raise RuntimeError('Preset roundtrip mismatch')
    shutil.copyfile(path,mt5.TERMINAL/'MQL5/Profiles/Tester'/path.name)
    return path,values

runner.make_set=make_set

def main():
    if mt5.is_research_process_running(): raise RuntimeError('Research terminal is in use; do not interrupt the prior study')
    live=mt5.live_terminal_snapshot()
    if len(live)!=1: raise RuntimeError('Expected exactly one connected terminal process')
    pids=[live[0]['pid']]; results={}
    for symbol in PLAN['symbols']:
        results[symbol]={}
        for variant in PLAN['variants']:
            r=runner.run_case('development',symbol,variant,pids)
            results[symbol][variant]=r
            runner.save(HERE/'screen_progress.json',{'plan_sha256':runner.plan_hash(),'completed':f'{symbol}/{variant}','results':results})
    runner.save(HERE/'screen_results.json',{'plan_sha256':runner.plan_hash(),'status':'development_complete_not_a_holdout','results':results})

if __name__=='__main__': main()
