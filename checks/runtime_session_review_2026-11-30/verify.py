"""Independent configuration, arithmetic and preservation checks; no MT5 calls."""
import hashlib,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('registered_london_runner',HERE/'run.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
screen=json.loads((HERE/'screen_results.json').read_text());build=m.BUILD
checks={'plan_unchanged':m.r.digest(HERE/'plan.json')==build['plan_sha256'],
    'registration_unchanged':m.r.digest(HERE/'PREREGISTRATION.md')==build['preregistration_sha256'],
    'six_completed_runs':sum(len(x) for x in screen['results'].values())==6,
    'main_pid_unchanged':screen['main_pids_before']==screen['main_pids_after']==[4852],
    'source_preserved':m.r.digest(PROJECT/'ORB_EA.mq5')=='7a24afb6c52d80717ac6db0886ddac3681ca1681edfc862ff6fa84f22f82f519',
    'readme_preserved':m.r.digest(PROJECT/'README.md')=='d07f21ce613d947ed2235e6aba6ce741cc371fbed728fa763ffcfad1a953854d',
    'research_source_preserved':m.r.digest(m.r.mt5.TERMINAL/'MQL5/Experts/ORB_EA.mq5')==build['research_source_sha256'],
    'research_binary_preserved':m.r.digest(m.r.mt5.TERMINAL/'MQL5/Experts/ORB_EA.ex5')==build['build_sha256']}
case_checks={}
for sym,arms in screen['results'].items():
    _,frozen=m.r.mt5.read_set(PROJECT/'checks/demo_package/settings'/f'ORB_{sym}_DEMO.set')
    for arm,result in arms.items():
        fields,orders,deals=m.r.engine.parsed_report(Path(result['report']))
        actual=fields['_native_inputs'];allowed={} if arm=='control' else {'InpZoneA':'2','InpCutoffA':'10:00','InpEndA':'15:00'}
        diffs={k:actual[k] for k in frozen if not m.r.mt5.same(actual[k],frozen[k])}
        config=(Path(result['report']).parent/'tester.ini').read_text()
        case_checks[f'{sym}/{arm}']={
            'only_registered_input_differences':diffs==allowed,
            'two_research_flags_false':set(actual)-set(frozen)==m.FLAGS and all(actual[f]=='false' for f in m.FLAGS),
            'configured_delay_250ms':'ExecutionMode=250' in config,
            'no_live_trading':'AllowLiveTrading=0' in config,
            'real_tick_model':'Model=4' in config,
            'matched_bar_tick_counts':(result['bars'],result['ticks'])==(arms['control']['bars'],arms['control']['ticks']),
            'reported_100pct_real_ticks':result['history_quality']=='100% real ticks',
            'original_frozen_parity':json.loads((HERE/f'parity_{sym}.json').read_text())['passed']}
checks['all_case_checks']=all(all(v.values()) for v in case_checks.values())
output={'checks':checks,'cases':case_checks,'passed':all(checks.values()),
    'limits':'100% report label is not complete M1 coverage. The M1 integrity gate FAILED, as RESULTS.md records. Process interference excludes an exclusivity/continuous account-unchanged claim.'}
(HERE/'VERIFICATION.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
print(output)
assert output['passed']
