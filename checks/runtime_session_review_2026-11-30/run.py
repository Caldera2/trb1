"""One preregistered anchor comparison; never touches live terminal files."""
import hashlib, importlib.util, json, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
PLAN=json.loads((HERE/'plan.json').read_text())
BUILD=json.loads((HERE/'build_manifest.json').read_text())
spec=importlib.util.spec_from_file_location('reviewed_entry_runner',PROJECT/'checks/entry_quality_2026-11-30/run.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.HERE=HERE;r.PLAN=PLAN;r.BUILD=BUILD
r.engine.HERE=HERE;r.engine.PLAN_PATH=HERE/'build_manifest.json'
r.engine.FROZEN=BUILD['build_sha256'];r.engine.FROZEN_SOURCE=BUILD['research_source_sha256']
r.engine.PERIODS={'development':tuple(PLAN['development_end_exclusive'])}
r.mt5.TERMINAL=PROJECT/'checks/coordinated_entry_research_2026-11-30/terminal'
r.mt5.EXE=r.mt5.TERMINAL/'terminal64.exe'
FLAGS={'InpResearchCandleQuality','InpResearchEMASlope'}

def make_set(symbol,variant,folder):
    text,values=r.mt5.read_set(r.mt5.FROZEN_PRESETS/f'ORB_{symbol}_DEMO.set')
    if len(values)!=76:raise RuntimeError('Frozen input count mismatch')
    for flag in sorted(FLAGS):
        text=text.rstrip('\r\n')+f'\r\n{flag}=false\r\n';values[flag]='false'
    for k,v in PLAN['variants'][variant].items():text=r.mt5.set_value(text,k,v);values[k]=v
    path=folder/f'LondonStudy_{symbol}_{variant}.set';path.write_bytes(text.encode('utf-16'))
    if r.mt5.file_inputs(path)!=values:raise RuntimeError('Preset round trip failed')
    target=r.mt5.TERMINAL/'MQL5/Profiles/Tester'/path.name
    if target.exists():raise RuntimeError(f'Preserving existing terminal preset: {target}')
    shutil.copy2(path,target)
    return path,values

def parity(symbol,result):
    folder=PROJECT/'checks/be_review_2026-11-30/study/development'/symbol/'baseline_1R'
    old=json.loads((folder/'metrics.json').read_text())
    a,ao,ad=r.engine.parsed_report(folder/'report.htm')
    b,bo,bd=r.engine.parsed_report(Path(result['report']))
    checks={'normalized_deals_identical':r.engine.helpers.normalized_deals(ad)==r.engine.helpers.normalized_deals(bd),
      'normalized_orders_identical':r.engine.helpers.normalized_orders(ao)==r.engine.helpers.normalized_orders(bo),
      'bars_ticks_identical':(old['bars'],old['ticks'])==(result['bars'],result['ticks']),
      'original_inputs_identical':all(r.mt5.same(b['_native_inputs'].get(k),v) for k,v in a['_native_inputs'].items()),
      'only_two_false_research_inputs_added':set(b['_native_inputs'])-set(a['_native_inputs'])==FLAGS and all(b['_native_inputs'][f]=='false' for f in FLAGS),
      'count_net_identical':old['metrics']['trades']==result['metrics']['trades'] and old['metrics']['net']==result['metrics']['net']}
    r.engine.save(HERE/f'parity_{symbol}.json',{'checks':checks,'passed':all(checks.values())})
    if not all(checks.values()):raise RuntimeError(f'Control parity failed {symbol}: {checks}')
    return checks

r.engine.make_set=make_set;r.parity=parity
def main():
    if r.digest(HERE/'plan.json')!=BUILD['plan_sha256'] or r.digest(HERE/'PREREGISTRATION.md')!=BUILD['preregistration_sha256']:
        raise RuntimeError('Registration changed')
    if r.mt5.is_research_process_running():raise RuntimeError('Isolated terminal already active; leave it alone')
    live=r.mt5.live_terminal_snapshot()
    if len(live)!=1:raise RuntimeError('Expected one main terminal')
    pids=[p['pid'] for p in live];results={s:{} for s in PLAN['symbols']}
    for variant in PLAN['variants']:
        for symbol in PLAN['symbols']:
            result=r.engine.run_case('development',symbol,variant,pids)
            if variant=='control':parity(symbol,result)
            elif (result['bars'],result['ticks'])!=(results[symbol]['control']['bars'],results[symbol]['control']['ticks']):
                raise RuntimeError('A/B data differs')
            results[symbol][variant]=result
            r.engine.save(HERE/'progress.json',{'completed':f'{symbol}/{variant}','results':results})
    r.engine.save(HERE/'screen_results.json',{'status':'complete_exploratory','results':results,
        'main_pids_before':pids,'main_pids_after':[p['pid'] for p in r.mt5.live_terminal_snapshot()]})
    print('SIX NATIVE RUNS COMPLETE; FROZEN PARITY PASSED',flush=True)
if __name__=='__main__':main()
