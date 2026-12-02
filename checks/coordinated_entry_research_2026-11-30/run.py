"""Use the reviewed native runner with this study's independent terminal and rules."""
import importlib.util,json,shutil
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
r.mt5.TERMINAL=HERE/'terminal';r.mt5.EXE=r.mt5.TERMINAL/'terminal64.exe'
FLAGS={'InpResearchCandleQuality','InpResearchEMASlope'}

def make_set(symbol,variant,folder):
    text,values=r.mt5.read_set(r.mt5.FROZEN_PRESETS/f'ORB_{symbol}_DEMO.set')
    required={'InpBreakEven':'true','InpBreakEvenR':'1.0','InpTargetR':'2.0','InpStopMode':'0',
              'InpRiskPercent':'0.5','InpEMAFilter':'true','InpTrendTF':'16385','InpEMAPeriod':'200',
              'InpTouchEntry':'false','InpMaxTrades':'1','InpMaxDailyLoss':'2.0','InpCutoffA':'12:00'}
    if len(values)!=76 or any(not r.mt5.same(values.get(k),v) for k,v in required.items()):raise RuntimeError('Frozen preset mismatch')
    for flag in sorted(FLAGS):
        text=text.rstrip('\r\n')+f'\r\n{flag}=false\r\n';values[flag]='false'
    for k,v in PLAN['variants'][variant].items():text=r.mt5.set_value(text,k,v);values[k]=v
    path=folder/f'{symbol}_{variant}.set';path.write_bytes(text.encode('utf-16'))
    if r.mt5.file_inputs(path)!=values:raise RuntimeError('Preset round trip failed')
    shutil.copy2(path,r.mt5.TERMINAL/'MQL5/Profiles/Tester'/path.name)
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
    r.engine.save(HERE/f'parity_{symbol}.json',{'checks':checks,'passed':all(checks.values()),'frozen_report':str(folder/'report.htm'),'research_report':result['report']})
    if not all(checks.values()):raise RuntimeError(f'Control parity failed: {symbol} {checks}')
    return checks

r.engine.make_set=make_set;r.parity=parity

if __name__=='__main__':r.main()
