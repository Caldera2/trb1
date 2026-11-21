"""Native tester orchestration for Prompt 3; never submits account orders."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes,json,runpy,sys,time,shutil
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'basket_run'))
import run_control as c

def select_expert(name,refresh=False):
    app,main=c.connect()
    import pyautogui
    if refresh:
        nav=app.window(title='Navigator')
        if not nav.exists() or not nav.is_visible():main.type_keys('^n');time.sleep(.3)
        tree=nav.child_window(class_name='SysTreeView32').wrapper_object()
        tree.get_item(['MetaTrader 5','Expert Advisors']).click_input(button='right');time.sleep(.3)
        rect=app.window(class_name='#32768').rectangle();pyautogui.click(rect.left+60,rect.bottom-18);time.sleep(.5)
    tabs=next(t for t in main.descendants(class_name='SysTabControl32') if t.is_visible() and 'Settings' in t.texts())
    tabs.select('Settings');box=main.child_window(control_id=10485,class_name='ComboBox')
    if box.window_text()!=name:
        box.click_input();time.sleep(.25)
        tree=app.window(class_name='SysTreeView32').wrapper_object();item=tree.get_item([name]);assert item.text()==name
        item.click_input(double=True);time.sleep(.3)
    assert box.window_text()==name

def prepare():
    for symbol in ['EURUSD','GBPUSD','USDJPY']:
        f=ROOT/symbol;f.mkdir(exist_ok=False)
        for name in [f'basket_{symbol}.set',f'tester_{symbol}.ini']:
            source=ROOT.parent/'sizing_fix'/symbol/name
            text=source.read_text(encoding='utf-16')
            text=text.replace(str(ROOT.parent/'basket_run'/symbol/symbol),str(f/symbol))
            text=text.replace(str(ROOT.parent/'sizing_fix'/symbol/symbol),str(f/symbol))
            (f/name).write_text(text,encoding='utf-16')
    f=ROOT/'harness/EURUSD';f.mkdir(parents=True,exist_ok=False)
    shutil.copy2(ROOT/'EURUSD/basket_EURUSD.set',f/'basket_EURUSD.set')
    config=(ROOT/'EURUSD/tester_EURUSD.ini').read_text(encoding='utf-16').replace('Expert=ORB_EA.ex5','Expert=ORB_Restart_Check.ex5')
    config=config.replace(str(ROOT/'EURUSD/EURUSD'),str(f/'EURUSD'))
    (f/'tester_EURUSD.ini').write_text(config,encoding='utf-16')
    driver=(ROOT.parent/'sizing_fix/ui_start.py').read_text(encoding='utf-8')
    (ROOT/'ui_production.py').write_text(driver,encoding='utf-8')
    (ROOT/'ui_harness.py').write_text(driver.replace('=="ORB_EA.ex5"','=="ORB_Restart_Check.ex5"'),encoding='utf-8')
    print('Prepared retained-state harness plus three identical production presets',flush=True)

def run(symbol,harness=False):
    c.ROOT=ROOT/'harness' if harness else ROOT
    f=c.ROOT/symbol;select_expert('ORB_Restart_Check.ex5' if harness else 'ORB_EA.ex5',refresh=harness)
    sys.argv=['ui_start.py',symbol]
    runpy.run_path(str(ROOT/('ui_harness.py' if harness else 'ui_production.py')),run_name='__main__')
    end=time.monotonic()+1800
    while time.monotonic()<end:
        logs=c.logs(f)
        done='Test passed' in logs['agent']
        if done:
            time.sleep(2)
            if harness:
                for name,value in logs.items():(f/f'{name}.log').write_text(value,encoding='utf-8')
                (f/'EA_Journal.txt').write_text('\n'.join(x for x in logs['agent'].splitlines() if '\tORB_Restart_Check (' in x)+'\n',encoding='utf-8')
                assert 'ORB_RESTART_RESULT' in logs['agent'],'Harness result missing'
                c.export_native(f,symbol)
                print('Captured restart harness',flush=True)
            else:c.capture(symbol)
            return
        time.sleep(3)
    for name,value in c.logs(f).items():(f/f'{name}.log').write_text(value,encoding='utf-8')
    raise RuntimeError('Tester timeout; preserved journals for '+symbol)

if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='prepare':prepare()
    else:
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)
        try:
            if sys.argv[1:] and sys.argv[1]=='harness':run('EURUSD',True)
            else:
                for symbol in sys.argv[1:] or ['EURUSD','GBPUSD','USDJPY']:run(symbol)
        finally:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
