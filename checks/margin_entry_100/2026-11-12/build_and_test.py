"""Build margin sizing from the current demo source; run only the private tester."""
from pathlib import Path
import datetime as dt
import difflib
import json
import os
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT/'checks/risk_study'))
import study

SOURCE_SHA='3fbc8f672384604d074b84dc657daa0ef8a88fae7a1be0c0f56749edda5050a6'
EXPERT='ORB_EA_Margin'


def replace_once(text,old,new):
    if text.count(old)!=1:raise RuntimeError('Expected unique source section: '+old[:60])
    return text.replace(old,new,1)


def case_folder(level,symbol):
    return HERE/('unit' if level=='unit' else 'backtests')/symbol


def copy(source,target):
    target=target.resolve()
    if not (target.is_relative_to(HERE) or target.is_relative_to(study.TERMINAL)):
        raise RuntimeError('Write outside new change/research directories refused')
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,target)


def config(symbol,preset,expert,unit=False):
    previous=study.ROOT
    study.ROOT=HERE
    try:value=study.settings_config('unit' if unit else 'margin100',symbol,preset)
    finally:study.ROOT=previous
    report=os.path.relpath(case_folder('unit' if unit else 'margin100',symbol)/'report.htm',study.TERMINAL)
    value='\n'.join('Report='+report if line.startswith('Report=') else line for line in value.splitlines())+'\n'
    value=value.replace('Expert=ORB_EA.ex5','Expert='+expert+'.ex5')
    if unit:
        value='\n'.join(line for line in value.splitlines() if not line.startswith('ExpertParameters='))+'\n'
        value=value.replace('FromDate=2026.07.22','FromDate=2026.10.14').replace('ToDate=2026.10.21','ToDate=2026.10.15')
    return value


def prepare():
    if (HERE/'prepared.json').exists():raise RuntimeError('Already prepared')
    source=PROJECT/'ORB_EA.mq5';study.verify(source,SOURCE_SHA)
    old=source.read_text(encoding='utf-8-sig');text=old
    text=replace_once(text,'#property version "1.03"','#property version "1.04"')
    text=replace_once(text,'#include <ORB_Sizing.mqh>','#include <ORB_Sizing.mqh>\n#include <ORB_Margin.mqh>')
    text=replace_once(text,'enum ORB_SIZE { SIZE_EQUITY=0, SIZE_FIXED=1 };','enum ORB_SIZE { SIZE_EQUITY=0, SIZE_FIXED=1, SIZE_MARGIN=2 };')
    text=replace_once(text,'input double InpFixedLots=0.01;','input double InpFixedLots=0.01;\ninput double InpEntryMargin=100.0;             // USD standalone margin per new entry; SL risk varies')
    text=replace_once(text,'    else lots=VolumeFloor(MathMin(lots,maximum));'.lstrip(),'''else if(InpSizing==SIZE_MARGIN)
    {
       double sized_margin=0;
       ORB_MARGIN_RESULT result=ORB_MarginVolume(_Symbol,direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,
                                               entry,InpEntryMargin,lots,sized_margin);
       if(result==ORB_MARGIN_MINIMUM) return Filter(false,"margin budget below broker minimum volume");
       if(result==ORB_MARGIN_LIMIT) return Filter(false,"margin sizing blocked by symbol volume limit");
       if(result!=ORB_MARGIN_OK) return Filter(false,"native margin sizing unavailable/invalid");
    }
    else lots=VolumeFloor(MathMin(lots,maximum));''')
    target='      margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)) return Filter(false,"insufficient/unavailable free margin");\n    return true;'
    # Source indentation is three spaces inside functions, not four.
    target=target.replace('\n    return true;','\n   return true;')
    block='''       margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)) return Filter(false,"insufficient/unavailable free margin");
   if(InpSizing==SIZE_MARGIN)
   {
      if(!MathIsValidNumber(margin) || margin<=0 || margin>InpEntryMargin)
         return Filter(false,"final native margin exceeds entry margin budget");
      double profit=0;
      if(!OrderCalcProfit(direction>0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,_Symbol,lots,entry,sl,profit) ||
         !MathIsValidNumber(profit) || profit>0) return Filter(false,"margin-mode SL loss unavailable/invalid");
      Log(2,StringFormat("MARGIN_SIZING budget_margin=%.8f final_volume=%.8f native_margin=%.8f planned_SL_loss=%.8f equity=%.8f entry=%s SL=%s currency=%s",
                        InpEntryMargin,lots,margin,-profit,AccountInfoDouble(ACCOUNT_EQUITY),DoubleToString(entry,_Digits),
                        DoubleToString(sl,_Digits),AccountInfoString(ACCOUNT_CURRENCY)));
   }
   return true;'''
    text=replace_once(text,target,block)
    text=replace_once(text,'bool ValidateInputs()\n{','''bool ValidateInputs()
{
   if(InpSizing!=SIZE_EQUITY && InpSizing!=SIZE_FIXED && InpSizing!=SIZE_MARGIN) return false;
   if(InpSizing==SIZE_MARGIN && (!MathIsValidNumber(InpEntryMargin) || InpEntryMargin<=0)) return false;''')
    text=replace_once(text,'int OnInit()\n{','''int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) && AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
   { Print("ORB_MARGIN: this build permits demo accounts and Strategy Tester only"); return INIT_FAILED; }
   if(InpSizing==SIZE_MARGIN && AccountInfoString(ACCOUNT_CURRENCY)!="USD")
   { Print("ORB_MARGIN: USD account required for dollar margin sizing"); return INIT_FAILED; }''')
    text=replace_once(text,'    if(!InpNewsFilter) Log(1,"News filter disabled by input");'.lstrip(),'''if(InpSizing==SIZE_MARGIN)
      Log(1,StringFormat("ENTRY MARGIN MODE: %.2f USD per entry; lot step rounded down; SL risk varies; risk-percent input inactive",InpEntryMargin));
   if(!InpNewsFilter) Log(1,"News filter disabled by input");''')
    out=HERE/'source'/f'{EXPERT}.mq5';out.write_text(text,encoding='utf-8')
    (HERE/'SOURCE.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile='original/ORB_EA_v1.03.mq5',tofile='new/ORB_EA_Margin_v1.04.mq5')),encoding='utf-8')
    for name in ['ORB_EA_Margin.mq5','ORB_Margin_Test.mq5']:
        copy(HERE/'source'/name,study.TERMINAL/'MQL5/Experts'/name)
    copy(HERE/'source/ORB_Margin.mqh',study.TERMINAL/'MQL5/Include/ORB_Margin.mqh')
    active=json.loads((HERE/'before_inputs.json').read_text())
    for symbol,item in active['charts'].items():
        old_values=item['values'];assert len(old_values)==77
        new=dict(old_values);new['InpSizing']='2';new['InpEntryMargin']='100.0'
        assert len(new)==78
        preset=f'margin100_{symbol}.set'
        # Native exports include optimizer columns; retain all existing values exactly.
        raw=Path(item['file']).read_bytes();lines=raw.decode('utf-16').splitlines(True)
        count=0
        for i,line in enumerate(lines):
            if line.startswith('InpSizing='):
                tail=line.split('||',1)
                lines[i]='InpSizing=2'+('||'+tail[1] if len(tail)>1 else '\r\n');count+=1
        assert count==1
        changed=(''.join(lines).rstrip('\r\n')+'\r\nInpEntryMargin=100.0\r\n').encode('utf-16')
        p=HERE/'presets'/preset;p.parent.mkdir(exist_ok=True);p.write_bytes(changed)
        copy(p,study.TERMINAL/'MQL5/Profiles/Tester'/preset)
        f=case_folder('margin100',symbol);f.mkdir(parents=True,exist_ok=False)
        copy(p,f/preset)
        (f/'tester.ini').write_text(config(symbol,preset,EXPERT),encoding='utf-16')
        study.save(f/'expected_inputs.json',new)
        study.save(f/'input_diff.json',{'existing_input_changes':{'InpSizing':{'before':old_values['InpSizing'],'after':'2'}},'new_input':{'InpEntryMargin':'100.0'},'other_existing_inputs_preserved':76,'source_chart_timeframe':item['chart']})
    f=case_folder('unit','EURUSD');f.mkdir(parents=True,exist_ok=False)
    (f/'tester.ini').write_text(config('EURUSD','', 'ORB_Margin_Test',True),encoding='utf-16')
    reg=f'''# $100 entry-margin test registration

Registered UTC: {study.stamp()}

User explicitly chose about $100 margin reserved per entry, with variable stop-loss risk, for demo and backtesting. Earlier fixed-$66 and fixed-$100 SL-risk ideas are superseded. No real-money/live deployment is authorized.

Create a separate v1.04 demo/tester-only EA from installed/workspace v1.03 ({SOURCE_SHA}). Add only margin-budget sizing, its validation/logging and demo/USD guards. Preserve all 77 existing loaded values except InpSizing (0 to 2); add InpEntryMargin=100. Existing percentage/lot modes remain available, and their existing logic is unchanged. In margin mode InpRiskPercent is inactive. The fixed margin is collateral, not a loss limit. Retain original source/binary and frozen manifest.

First run calculation-only native sizing tests. Then exactly one M5 real-tick backtest per EURUSD, GBPUSD and USDJPY, 22 July-20 October 2026 inclusive, tester end 21 October exclusive, $1,000 USD, leverage 1:1000, no tuning/optimization/forward/visual mode. Use the captured demo's inputs: EMA off, daily limit off, unlimited entries, consecutive-loss limit 3, hold losing to SL on. This is distinct from earlier frozen-strategy tests.

Verify all 78 native inputs per strategy run, standalone native margin <=100 at every sizing line, valid broker-volume steps, protective SL/TP at entry, and final-volume SL-loss disclosure. Historical price/fill/currency changes can make actual broker margin differ slightly from the pre-send calculation. Margin requires a nondecreasing native volume schedule; unit checks verify the final/next step on this broker.

Install only after sizing checks pass, while the intended demo account is flat and outside its entry window. Install under a separate EA name, preserve the logger and all three chart periods/magics/other inputs, export native readbacks, verify demo-only account type, and preserve rollback artifacts. Never modify the frozen manifest, never place a manual trade, never change unrelated settings or fix earlier audit defects in this task.
'''
    (HERE/'PREREGISTRATION.md').write_text(reg,encoding='utf-8')
    study.save(HERE/'preregistration_hash.json',{'registered_UTC':study.stamp(),'sha256':study.digest(HERE/'PREREGISTRATION.md')})
    study.save(HERE/'prepared.json',{'prepared_UTC':study.stamp(),'source_sha256':study.digest(out),'helper_sha256':study.digest(HERE/'source/ORB_Margin.mqh'),'parent_source_sha256':SOURCE_SHA,'cases':3,'unit_runs':1})
    print('Prepared $100 margin mode; all existing trade-rule inputs preserved.',flush=True)


def compile_all():
    builds={}
    for name in ['ORB_EA_Margin','ORB_Margin_Test']:
        source=study.TERMINAL/'MQL5/Experts'/(name+'.mq5');exe=source.with_suffix('.ex5')
        if exe.exists():raise RuntimeError('Refusing unrecorded rebuild')
        log=HERE/(name+'.compile.log')
        args=[str(study.TERMINAL/'MetaEditor64.exe'),'/portable',f'/compile:{source}',f'/inc:{study.TERMINAL / "MQL5"}',f'/log:{log}']
        startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
        p=subprocess.Popen(args,cwd=str(study.TERMINAL),startupinfo=startup);p.wait(timeout=120)
        raw=log.read_bytes();text=raw.decode('utf-16' if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig',errors='replace')
        if '0 errors, 0 warnings' not in text or not exe.exists():raise RuntimeError('Compilation failed: '+name)
        builds[name]={'source_sha256':study.digest(source),'binary_sha256':study.digest(exe),'bytes':exe.stat().st_size,'errors':0,'warnings':0}
        print(name+': 0 errors, 0 warnings',flush=True)
    study.save(HERE/'builds.json',builds)


def run_all():
    study.ROOT=HERE
    study.LEVELS=('unit','margin100');study.run_folder=case_folder
    reg=json.loads((HERE/'preregistration_hash.json').read_text())['sha256']
    unit=case_folder('unit','EURUSD')
    if not (unit/'completion.json').exists():study.run_case('unit','EURUSD')
    journal='\n'.join(p.read_text(encoding='utf-8') for p in (unit/'native_logs').glob('*.txt'))
    if 'ORB_MARGIN_TEST_RESULT checks=22 failures=0' not in journal:raise RuntimeError('Native margin unit checks failed; inspect evidence')
    for symbol in study.SYMBOLS:
        study.verify(HERE/'PREREGISTRATION.md',reg)
        build=json.loads((HERE/'builds.json').read_text())[EXPERT]
        study.verify(study.TERMINAL/'MQL5/Experts'/f'{EXPERT}.ex5',build['binary_sha256'])
        if not (case_folder('margin100',symbol)/'completion.json').exists():study.run_case('margin100',symbol)
    print('Unit checks and three native margin backtests complete.',flush=True)


if __name__=='__main__':
    study.run_folder=case_folder
    action=sys.argv[1]
    if action=='prepare':prepare()
    elif action=='compile':compile_all()
    elif action=='run':run_all()
    else:raise SystemExit('Use prepare, compile or run')
