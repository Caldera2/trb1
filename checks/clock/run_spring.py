"""Read-only diagnostic tester runs; never initializes ORB_EA or sends orders."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
import ctypes,json,runpy,sys,time,shutil
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'basket_run'))
import run_control as c
DATES=['2025-03-07','2025-03-10','2025-03-28','2025-03-31']

def prepare():
    base=(ROOT.parent/'basket_run/ui_start.py').read_text(encoding='utf-8')
    base=base.replace('symbol=sys.argv[1]\nfolder=c.ROOT/symbol','case=sys.argv[1]\nsymbol=case.split("_")[0]\nfolder=c.ROOT/case')
    base=base.replace('assert symbol in ("BTCUSD","ETHUSD","SOLUSD")','assert symbol in ("EURUSD","USDJPY")')
    base=base.replace('=="ORB_EA.ex5"','=="ORB_Clock_Range_Check.ex5"')
    base=base.replace('select("Every tick based on real ticks")','select("1 minute OHLC")')
    (ROOT/'spring_ui_start.py').write_text(base,encoding='utf-8')
    for symbol in ['EURUSD','USDJPY']:
        for day in DATES:
            case=symbol+'_'+day.replace('-','');f=ROOT/'tester_spring'/case;f.mkdir(parents=True,exist_ok=True)
            preset=f'InpSymbol={symbol}\nInpDate={day.replace("-",".")} 00:00:00\nInpZone=0\nInpStart=08:00\nInpRangeMinutes=30\nInpBrokerUTCMinutes=120\nInpBrokerDST=1\n'
            (f/'clock.set').write_text(preset,encoding='utf-16')
            end=(datetime.fromisoformat(day)+timedelta(days=1)).strftime('%Y.%m.%d')
            config=f'[Tester]\nExpert=ORB_Clock_Range_Check.ex5\nExpertParameters=clock.set\nSymbol={symbol}\nPeriod=M5\nModel=1\nExecutionMode=0\nOptimization=0\nFromDate={day.replace("-",".")}\nToDate={end}\nForwardMode=0\nDeposit=993\nCurrency=USD\nLeverage=1:1000\nVisual=0\nShutdownTerminal=0\n'
            (f/f'tester_{symbol}.ini').write_text(config,encoding='utf-16')
    print('Prepared eight read-only spring diagnostic presets',flush=True)

def run(case):
    c.ROOT=ROOT/'tester_spring';f=c.ROOT/case;symbol,day=case.split('_')
    sys.argv=['spring_ui_start.py',case]
    runpy.run_path(str(ROOT/'spring_ui_start.py'),run_name='__main__')
    deadline=time.monotonic()+300
    while time.monotonic()<deadline:
        logs=c.logs(f)
        if f'CLOCK_WRAPPER_DONE symbol={symbol} date={day}' in logs['agent'] and 'Test passed' in logs['agent']:
            for name,value in logs.items():(f/f'{name}.log').write_text(value,encoding='utf-8')
            for tf in ['M1','M5']:
                source=c.AGENT.parent/'MQL5/Files'/f'ORB_CLOCK_{symbol}_{day}_{tf}.csv'
                assert source.exists(),source
                shutil.copy2(source,f/f'{tf}.csv')
            assert 'final balance 993.00 USD' in logs['agent']
            print('Captured diagnostic',case,flush=True);return
        time.sleep(2)
    for name,value in c.logs(f).items():(f/f'{name}.log').write_text(value,encoding='utf-8')
    raise RuntimeError('Diagnostic did not finish: '+case)

if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='prepare':prepare()
    else:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
        try:
            for case in sys.argv[1:] or [s+'_'+d.replace('-','') for s in ['EURUSD','USDJPY'] for d in DATES]:run(case)
        finally:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
