"""Install the approved demo-only $100 margin mode, preserving actual chart inputs."""
from pathlib import Path
from decimal import Decimal,InvalidOperation
import hashlib,json,shutil,time,sys
import win32gui,win32con,win32process
from pywinauto import Application,Desktop

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT/'checks/risk_study'))
import study
DATA=study.LIVE
EXPERT='ORB_EA_Margin'


def values(path):
    return {line.split('=',1)[0]:line.split('=',1)[1].split('||',1)[0]
            for line in path.read_text(encoding='utf-16').splitlines() if line.startswith('Inp') and '=' in line}


def same(a,b):
    try:return Decimal(a)==Decimal(b)
    except (InvalidOperation,TypeError):return a==b


def assert_values(actual,expected):
    differences={k:(expected.get(k),actual.get(k)) for k in expected.keys()|actual.keys() if not same(expected.get(k),actual.get(k))}
    if differences:raise RuntimeError('Native input readback mismatch: '+str(differences))


def account():
    import MetaTrader5 as m
    if not m.initialize(path=str(study.PLATFORM/'terminal64.exe'),timeout=5000):raise RuntimeError(str(m.last_error()))
    try:
        a,t=m.account_info(),m.terminal_info();p,o=m.positions_get(),m.orders_get()
        if a is None or t is None or p is None or o is None:raise RuntimeError('Unavailable account state')
        if a.login!=5636781 or a.server!='Headway-Demo' or a.trade_mode!=0 or a.currency!='USD':raise RuntimeError('Wrong account; deployment refused')
        if p or o:raise RuntimeError('Account is not flat; deployment deferred')
        if not t.connected:raise RuntimeError('Demo disconnected')
        return {'login':a.login,'server':a.server,'trade_mode':a.trade_mode,'equity':a.equity,'balance':a.balance,
                'connected':t.connected,'algo_trading':t.trade_allowed,'positions':len(p),'orders':len(o)}
    finally:m.shutdown()


def dialogs():
    return [APP.window(handle=d.handle) for d in APP.windows() if d.class_name()=='#32770' and d.is_visible() and d.is_enabled()]


def wait_dialog(title=None,symbol=None):
    until=time.monotonic()+10
    while time.monotonic()<until:
        found=[d for d in dialogs() if (title is None or d.window_text()==title) and
               (symbol is None or f'({symbol},' in d.window_text())]
        if len(found)==1:return found[0]
        time.sleep(.12)
    raise RuntimeError('Expected dialog missing: '+str([(d.handle,d.window_text()) for d in dialogs()]))


def activate(symbol):
    hwnd=BEFORE['charts'][symbol]['hwnd']
    if not win32gui.IsWindow(hwnd) or win32gui.GetWindowText(hwnd)!=BEFORE['charts'][symbol]['chart']:
        raise RuntimeError('Original chart handle/title changed')
    win32gui.SendMessage(MDI,win32con.WM_MDIACTIVATE,hwnd,0)
    MAIN.set_focus()


def save_inputs(dialog,path):
    if path.exists():path=path.with_name(path.stem+'_'+str(time.time_ns())+path.suffix)
    path.parent.mkdir(parents=True,exist_ok=True)
    dialog.child_window(class_name='SysTabControl32').select('Inputs')
    dialog.set_focus();dialog.child_window(control_id=10324,class_name='Button').click_input()
    native=wait_dialog(title='Save As')
    field=Desktop(backend='uia').window(handle=native.handle).child_window(auto_id='1001',control_type='Edit',title='File name:')
    field.iface_value.SetValue(str(path));assert field.get_value()==str(path)
    native.child_window(control_id=1,class_name='Button').click_input();native.wait_not('visible',timeout=10)
    deadline=time.monotonic()+10
    while not path.exists() and time.monotonic()<deadline:time.sleep(.1)
    if not path.exists():raise RuntimeError('Missing saved preset')
    return values(path)


def properties(symbol):
    activate(symbol)
    win32gui.PostMessage(MAIN.handle,win32con.WM_KEYDOWN,win32con.VK_F7,0)
    win32gui.PostMessage(MAIN.handle,win32con.WM_KEYUP,win32con.VK_F7,0)
    return wait_dialog(symbol=symbol)


def navigator():
    global NAV_HANDLES,NAV_VISIBILITY
    frames=[]
    def root(hwnd,_):
        if (win32process.GetWindowThreadProcessId(hwnd)[1]==BEFORE['PID'] and
            win32gui.GetWindowText(hwnd)=='Navigator' and 'MiniFrame' in win32gui.GetClassName(hwnd)):
            frames.append(hwnd)
    win32gui.EnumWindows(root,None)
    if len(frames)!=1:raise RuntimeError('Expected one Navigator frame: '+str(frames))
    frame=frames[0];children=[]
    def collect(hwnd,_):
        children.append(hwnd)
    win32gui.EnumChildWindows(frame,collect,None)
    trees=[h for h in children if win32gui.GetClassName(h)=='SysTreeView32']
    bars=[h for h in children if 'ControlBar' in win32gui.GetClassName(h)]
    if len(trees)!=1 or len(bars)!=1:raise RuntimeError('Expected one Navigator tree and control bar')
    handle=trees[0];bar=bars[0]
    NAV_HANDLES=(frame,bar,handle)
    NAV_VISIBILITY=tuple(bool(win32gui.IsWindowVisible(h)) for h in NAV_HANDLES)
    # The Navigator is a floating mini-frame whose control bar can be hidden
    # independently. Show its existing tree for the attach operation only.
    for h in NAV_HANDLES:
        if not win32gui.IsWindowVisible(h):win32gui.ShowWindow(h,win32con.SW_SHOW)
    for h in NAV_HANDLES:win32gui.UpdateWindow(h)
    if not win32gui.IsWindowVisible(handle):raise RuntimeError('Navigator tree remained hidden')
    nav=APP.window(handle=frame)
    rect=nav.rectangle()
    if rect.left<0 or rect.top<0 or rect.right>1600 or rect.bottom>1000:
        nav.move_window(70,140,370,520,repaint=True)
    return nav,APP.window(handle=handle).wrapper_object()


def restore_navigator():
    if not NAV_HANDLES:return
    for h,was_visible in zip(NAV_HANDLES,NAV_VISIBILITY):
        if win32gui.IsWindow(h):win32gui.ShowWindow(h,win32con.SW_SHOW if was_visible else win32con.SW_HIDE)


def refresh(tree):
    tree.get_item(['MetaTrader 5','Expert Advisors']).click_input(button='right')
    time.sleep(.3)
    popups=[]
    def callback(hwnd,_):
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd)=='#32768' and win32process.GetWindowThreadProcessId(hwnd)[1]==BEFORE['PID']:
            popups.append(hwnd)
    win32gui.EnumWindows(callback,None)
    if len(popups)!=1:raise RuntimeError('Unexpected Navigator popup')
    menu=win32gui.SendMessage(popups[0],0x01E1,0,0) # MN_GETHMENU, standard Windows menu readback
    items=[(win32gui.GetMenuItemID(menu,i),win32gui.GetMenuString(menu,i,win32con.MF_BYPOSITION)) for i in range(win32gui.GetMenuItemCount(menu))]
    matches=[(i,text) for i,text in items if text.replace('&','').strip().startswith('Refresh')]
    if len(matches)!=1:raise RuntimeError('Refresh item not found: '+str(items))
    win32gui.PostMessage(popups[0],win32con.WM_KEYDOWN,win32con.VK_ESCAPE,0)
    time.sleep(.1)
    win32gui.PostMessage(MAIN.handle,win32con.WM_COMMAND,matches[0][0],0)
    time.sleep(.8)


def install_files():
    results=json.loads((HERE/'results.json').read_text())
    if len(results)!=3 or any(r['native_input_mismatches'] or r['execution_error_lines'] or r['maximum_native_margin']>100 for r in results):
        raise RuntimeError('Backtest sizing checks did not pass')
    builds=json.loads((HERE/'builds.json').read_text())
    expected=builds[EXPERT]['binary_sha256']
    native=study.TERMINAL/'MQL5/Experts'/f'{EXPERT}.ex5';study.verify(native,expected)
    for src,dest in [(native,DATA/'MQL5/Experts'/native.name),
                     (HERE/'source'/f'{EXPERT}.mq5',DATA/'MQL5/Experts'/f'{EXPERT}.mq5'),
                     (HERE/'source/ORB_Margin.mqh',DATA/'MQL5/Include/ORB_Margin.mqh')]:
        if dest.exists() and study.digest(dest)!=study.digest(src):raise RuntimeError('Unexpected existing destination: '+str(dest))
        if not dest.exists():shutil.copy2(src,dest)
        study.verify(dest,study.digest(src))
    study.save(HERE/'installed_files.json',{'binary_sha256':expected,'installed_UTC':study.stamp(),'file_name':EXPERT+'.ex5'})


def attach(symbol,permission):
    account();activate(symbol)
    nav,tree=navigator()
    node=tree.get_item(['MetaTrader 5','Expert Advisors',EXPERT]);node.ensure_visible();node.click_input(double=True)
    confirm=wait_dialog(title='MetaTrader 5')
    text=confirm.child_window(control_id=65535,class_name='Static').window_text()
    if BEFORE['charts'][symbol]['chart'] not in text:raise RuntimeError('Wrong replacement chart: '+text)
    confirm.child_window(control_id=6,class_name='Button').click_input()
    d=wait_dialog(symbol=symbol)
    if not d.window_text().startswith(EXPERT+' 1.04 '):raise RuntimeError('Wrong new EA dialog')
    d.child_window(class_name='SysTabControl32').select('Inputs')
    d.child_window(control_id=10322,class_name='Button').click_input()
    opened=wait_dialog(title='Open')
    opened.child_window(control_id=1148,class_name='Edit').set_edit_text(str(HERE/'presets'/f'margin100_{symbol}.set'))
    opened.child_window(control_id=1,class_name='Button').click_input();opened.wait_not('visible',timeout=10)
    expected=json.loads((HERE/'backtests'/symbol/'expected_inputs.json').read_text())
    actual=save_inputs(d,HERE/'activation'/f'{symbol}_loaded_before_apply.set')
    assert_values(actual,expected)
    d.child_window(class_name='SysTabControl32').select('Common')
    check=d.child_window(control_id=10318,class_name='Button')
    if check.get_check_state()!=permission:
        if permission:check.check()
        else:check.uncheck()
    assert check.get_check_state()==permission
    d.child_window(control_id=1,class_name='Button').click_input();d.wait_not('visible',timeout=10)
    time.sleep(.6)
    d=properties(symbol)
    if not d.window_text().startswith(EXPERT+' 1.04 '):raise RuntimeError('New EA not attached')
    after=save_inputs(d,HERE/'activation'/f'{symbol}_after.set');assert_values(after,expected)
    d.child_window(control_id=2,class_name='Button').click_input();d.wait_not('visible',timeout=10)
    return {'chart':BEFORE['charts'][symbol]['chart'],'input_count':len(after),'magic':after['InpMagic'],
            'mode':after['InpSizing'],'entry_margin':after['InpEntryMargin'],'other_original_inputs_match':True,'allow_algo_trading':bool(permission)}


def main():
    global BEFORE,APP,MAIN,MDI,NAV_HANDLES,NAV_VISIBILITY
    if (HERE/'DEPLOYMENT.json').exists():raise RuntimeError('Already deployed; no repeat')
    BEFORE=json.loads((HERE/'before_inputs_process_26592.json').read_text())
    NAV_HANDLES=();NAV_VISIBILITY=()
    APP=Application(backend='win32').connect(process=BEFORE['PID'])
    MAIN=APP.window(class_name='MetaQuotes::MetaTrader::5.00')
    if not MAIN.window_text().startswith('5636781 - Headway-Demo'):raise RuntimeError('Wrong terminal window')
    MDI=MAIN.child_window(class_name='MDIClient').handle
    if dialogs():raise RuntimeError('Unexpected open dialog; no action')
    before_account=account();study.save(HERE/'activation_account_before.json',before_account)
    original_active=win32gui.SendMessage(MDI,win32con.WM_MDIGETACTIVE,0,0)
    permissions={}
    # Re-read all active originals before replacing any EA; reject any intervening user change.
    for symbol in ['EURUSD','GBPUSD','USDJPY']:
        d=properties(symbol)
        if not d.window_text().startswith('ORB_EA 1.03 '):raise RuntimeError('Current EA changed')
        current=save_inputs(d,HERE/'activation'/f'{symbol}_before_install.set')
        assert_values(current,BEFORE['charts'][symbol]['values'])
        d.child_window(class_name='SysTabControl32').select('Common')
        permissions[symbol]=d.child_window(control_id=10318,class_name='Button').get_check_state()
        d.child_window(control_id=2,class_name='Button').click_input();d.wait_not('visible',timeout=10)
    # Preserve original artifacts, without replacing/removing the old installed program.
    rollback=HERE/'rollback';rollback.mkdir(exist_ok=True)
    for name in ['ORB_EA.mq5','ORB_EA.ex5']:
        target=rollback/name
        if not target.exists():shutil.copy2(DATA/'MQL5/Experts'/name,target)
    log=DATA/'MQL5/Logs'/time.strftime('%Y%m%d.log')
    study.save(HERE/'activation_log_offset.json',{'path':str(log),'offset':log.stat().st_size if log.exists() else 0})
    install_files();nav,tree=navigator()
    # The process restarted after installation, so the refreshed Navigator
    # should already contain the newly installed Expert. Refresh only if not.
    try:tree.get_item(['MetaTrader 5','Expert Advisors',EXPERT])
    except Exception:
        refresh(tree)
        tree.get_item(['MetaTrader 5','Expert Advisors',EXPERT])
    progress={}
    for symbol in ['EURUSD','GBPUSD','USDJPY']:
        progress[symbol]=attach(symbol,permissions[symbol])
        study.save(HERE/'activation_progress.json',progress)
    if win32gui.IsWindow(original_active):win32gui.SendMessage(MDI,win32con.WM_MDIACTIVATE,original_active,0)
    restore_navigator()
    result={'completed_UTC':study.stamp(),'PID':BEFORE['PID'],'before_account':before_account,'after_account':account(),
            'charts':progress,'manual_order_sent':False,'algo_button_toggled':False,
            'old_program_preserved':True,'source_program':EXPERT,'version':'1.04','real_money_accounts_blocked':True}
    study.save(HERE/'DEPLOYMENT.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
