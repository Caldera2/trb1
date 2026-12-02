"""Preregistered two-candidate screen, in its own tester terminal."""
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PLAN = json.loads((HERE/'plan.json').read_text())
BUILD = json.loads((HERE/'build_manifest.json').read_text())
spec = importlib.util.spec_from_file_location('entry_screen_engine', PROJECT/'checks/vwap_confirmation_2026-11-29/run.py')
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)
engine.HERE = HERE
engine.PLAN_PATH = HERE/'build_manifest.json'
engine.FROZEN = BUILD['build_sha256']
engine.FROZEN_SOURCE = BUILD['research_source_sha256']
engine.PERIODS = {'development':tuple(PLAN['development_end_exclusive'])}
mt5 = engine.mt5
mt5.TERMINAL = HERE/'terminal'
mt5.EXE = mt5.TERMINAL/'terminal64.exe'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def make_set(symbol,variant,folder):
    text, values = mt5.read_set(mt5.FROZEN_PRESETS/f'ORB_{symbol}_DEMO.set')
    required = {'InpBreakEven':'true','InpBreakEvenR':'1.0','InpStopMode':'0','InpTargetR':'2.0',
                'InpRiskPercent':'0.5','InpEMAFilter':'true','InpMaxDailyLoss':'2.0','InpMaxTrades':'1',
                'InpCutoffA':'12:00','InpRangeFilter':'false','InpVWAPFilter':'false'}
    if len(values)!=76 or any(not mt5.same(values.get(k),v) for k,v in required.items()):
        raise RuntimeError(f'Frozen preset mismatch: {symbol}')
    text = text.rstrip('\r\n')+'\r\nInpResearchSpreadStop=false\r\n'
    values['InpResearchSpreadStop']='false'
    for key,value in PLAN['variants'][variant].items():
        text=mt5.set_value(text,key,value); values[key]=value
    path=folder/f'{symbol}_{variant}.set'
    path.write_bytes(text.encode('utf-16'))
    if mt5.file_inputs(path)!=values: raise RuntimeError('Preset round trip failed')
    shutil.copy2(path,mt5.TERMINAL/'MQL5/Profiles/Tester'/path.name)
    return path,values

engine.make_set=make_set

def parity(symbol,result):
    frozen=PROJECT/'checks/be_review_2026-11-30/study/development'/symbol/'baseline_1R'
    reference=json.loads((frozen/'metrics.json').read_text())
    a,ao,ad=engine.parsed_report(frozen/'report.htm')
    b,bo,bd=engine.parsed_report(Path(result['report']))
    checks={
        'normalized_deals_identical':engine.helpers.normalized_deals(ad)==engine.helpers.normalized_deals(bd),
        'normalized_orders_identical':engine.helpers.normalized_orders(ao)==engine.helpers.normalized_orders(bo),
        'bars_ticks_identical':(reference['bars'],reference['ticks'])==(result['bars'],result['ticks']),
        'native_inputs_match_except_false_research_flag':set(b['_native_inputs'])-set(a['_native_inputs'])=={'InpResearchSpreadStop'}
          and all(mt5.same(b['_native_inputs'].get(k),v) for k,v in a['_native_inputs'].items())
          and b['_native_inputs']['InpResearchSpreadStop']=='false',
        'net_and_count_identical':reference['metrics']['net']==result['metrics']['net'] and reference['metrics']['trades']==result['metrics']['trades'],
    }
    engine.save(HERE/f'parity_{symbol}.json',{'checks':checks,'passed':all(checks.values()),
                                             'frozen_report':str(frozen/'report.htm'),'new_report':result['report']})
    if not all(checks.values()): raise RuntimeError(f'Frozen parity failed for {symbol}: {checks}')
    return checks

def main():
    if digest(HERE/'plan.json')!=BUILD['plan_sha256'] or digest(HERE/'PREREGISTRATION.md')!=BUILD['preregistration_sha256']:
        raise RuntimeError('Preregistered rules changed; refusing to run')
    if mt5.is_research_process_running(): raise RuntimeError('Own isolated tester already running; leave it alone')
    live=mt5.live_terminal_snapshot()
    if len(live)!=1: raise RuntimeError('Expected one main MT5 terminal')
    pids=[p['pid'] for p in live]
    results={s:{} for s in PLAN['symbols']}
    for variant in PLAN['variants']:
        for symbol in PLAN['symbols']:
            r=engine.run_case('development',symbol,variant,pids)
            if variant=='control': parity(symbol,r)
            else:
                c=results[symbol]['control']
                if (r['bars'],r['ticks'])!=(c['bars'],c['ticks']): raise RuntimeError('A/B bar/tick counts differ')
            results[symbol][variant]=r
            engine.save(HERE/'progress.json',{'completed':f'{symbol}/{variant}','results':results})
    engine.save(HERE/'screen_results.json',{'status':'complete_exploratory_not_holdout',
                 'plan_sha256':BUILD['plan_sha256'],'build_sha256':engine.FROZEN,
                 'main_terminal_pids_before_after':{'before':pids,'after':[p['pid'] for p in mt5.live_terminal_snapshot()]},
                 'results':results})
    print('NINE NATIVE TESTER RUNS COMPLETED; FROZEN CONTROL PARITY PASSED',flush=True)

if __name__=='__main__': main()
