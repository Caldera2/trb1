"""Native tester only. Keeps MT5 open; never sends actual account orders."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes,hashlib,json,runpy,sys,time

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'basket_run'
sys.path.insert(0,str(BASE))
import run_control as c

def prepare():
    driver=(BASE/'ui_start.py').read_text(encoding='utf-8').replace('("BTCUSD","ETHUSD","SOLUSD")','("EURUSD","GBPUSD","USDJPY","XAUUSD")')
    (ROOT/'ui_start.py').write_text(driver,encoding='utf-8')
    for symbol in ['EURUSD','GBPUSD','USDJPY','XAUUSD']:
        f=ROOT/symbol;f.mkdir(exist_ok=False)
        if symbol!='XAUUSD':
            preset=(BASE/symbol/f'basket_{symbol}.set').read_text(encoding='utf-16')
            config=(BASE/symbol/f'tester_{symbol}.ini').read_text(encoding='utf-16')
            config=config.replace(str(BASE/symbol/symbol),str(f/symbol))
        else:
            preset=(ROOT.parent/'fixed_lot_mechanics/fixed_001_defaults.set').read_text(encoding='utf-16')
            config=(BASE/'EURUSD/tester_EURUSD.ini').read_text(encoding='utf-16').replace('EURUSD','XAUUSD').replace('Deposit=993','Deposit=994')
            config=config.replace(str(BASE/'XAUUSD'/'XAUUSD'),str(f/symbol))
        (f/f'basket_{symbol}.set').write_text(preset,encoding='utf-16')
        (f/f'tester_{symbol}.ini').write_text(config,encoding='utf-16')

def run(symbol):
    c.ROOT=ROOT
    f=ROOT/symbol
    sys.argv=['ui_start.py',symbol]
    runpy.run_path(str(ROOT/'ui_start.py'),run_name='__main__')
    deadline=time.monotonic()+1800
    while time.monotonic()<deadline:
        text=c.logs(f)
        if 'Test passed' in text['agent']:
            time.sleep(2);c.capture(symbol);return
        _,main=c.connect()
        if main.child_window(control_id=16790,class_name='Button').window_text()=='Start':
            time.sleep(3)
            if 'Test passed' not in c.logs(f)['agent']:
                for key,value in c.logs(f).items():(f/f'{key}.log').write_text(value,encoding='utf-8')
                raise RuntimeError(f'{symbol} stopped without Test passed; logs preserved')
        time.sleep(5)
    raise RuntimeError(f'Tester timeout {symbol}')

if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='prepare':prepare();print('Prepared four native regression presets',flush=True)
    else:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
        try:
            for symbol in (sys.argv[1:] or ['EURUSD','GBPUSD','USDJPY','XAUUSD']):run(symbol)
            (ROOT/'native_runs_complete.json').write_text(json.dumps({'UTC':datetime.now(timezone.utc).isoformat(),'complete':True},indent=2))
        finally:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
