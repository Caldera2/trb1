"""Native MT5 input exports and the approved daily-limit input change."""
from pathlib import Path
from decimal import Decimal,InvalidOperation
import importlib.util,json,time,sys
import win32gui,win32con,pyautogui

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/"hold_losing_to_sl/2026-11-10"
spec=importlib.util.spec_from_file_location("previous_runtime_ui",OLD/"runtime_ui.py")
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
u.HERE=HERE
CHARTS={"EURUSD":68524,"GBPUSD":68532,"USDJPY":68540,"TEST":133832}

def activate(symbol):
    parent=CHARTS[symbol]
    assert win32gui.IsWindow(parent)
    if symbol!="TEST":assert win32gui.GetWindowText(parent)==symbol+",M5"
    u.MAIN.child_window(class_name="MDIClient").send_message(win32con.WM_MDIACTIVATE,parent,0)

def dialogs():
    return [d for d in u.APP.windows() if d.class_name()=="#32770" and d.is_visible() and d.is_enabled()]

def wait_dialog(title):
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        found=[d for d in dialogs() if d.window_text()==title]
        if len(found)==1:return u.APP.window(handle=found[0].handle)
        time.sleep(.15)
    raise RuntimeError([(d.handle,d.window_text()) for d in dialogs()])

def navigator():
    n=u.APP.window(title="Navigator",visible_only=False)
    win32gui.ShowWindow(n.handle,win32con.SW_SHOW)
    n.move_window(70,140,370,520,repaint=True)
    n.set_focus()
    return n,n.child_window(class_name="SysTreeView32").wrapper_object()

def script(name,refresh=False):
    activate("TEST")
    n,t=navigator()
    if refresh:
        t.get_item(["MetaTrader 5","Scripts"]).click_input(button="right")
        time.sleep(.2)
        menus=[]
        win32gui.EnumWindows(lambda h,_:menus.append(h) if win32gui.GetClassName(h)=="#32768" and win32gui.IsWindowVisible(h) else None,None)
        assert len(menus)==1
        rect=win32gui.GetWindowRect(menus[0]);pyautogui.click(rect[0]+65,rect[3]-17)
        time.sleep(.4)
    t=n.child_window(class_name="SysTreeView32").wrapper_object()
    node=t.get_item(["MetaTrader 5","Scripts",name]);node.ensure_visible();node.click_input(double=True)
    print("Launched "+name,flush=True)

def save(dialog,symbol,phase):
    target=HERE/f"{symbol}_{phase}.set"
    assert not target.exists(),target
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.set_focus();dialog.child_window(control_id=10324,class_name="Button").click_input()
    native=wait_dialog("Save As")
    native.set_focus()
    modern=u.Desktop(backend="uia").window(handle=native.handle)
    field=modern.child_window(auto_id="1001",control_type="Edit",title="File name:")
    field.iface_value.SetValue(str(target))
    assert field.get_value()==str(target)
    native.child_window(control_id=1,class_name="Button").click_input()
    native.wait_not("visible",timeout=15)
    deadline=time.monotonic()+15
    while not target.exists() and time.monotonic()<deadline:time.sleep(.1)
    assert target.exists(),target
    return target

def export(symbol,phase):
    assert not dialogs(),[(d.handle,d.window_text()) for d in dialogs()]
    activate(symbol)
    win32gui.PostMessage(u.MAIN.handle,win32con.WM_KEYDOWN,win32con.VK_F7,0)
    deadline=time.monotonic()+8
    found=[]
    while not found and time.monotonic()<deadline:
        time.sleep(.15);found=[d for d in dialogs() if f"({symbol},M5)" in d.window_text()]
    assert len(found)==1
    dialog=u.APP.window(handle=found[0].handle)
    path=save(dialog,symbol,phase)
    values=u.parameters(path)
    dialog.child_window(control_id=2,class_name="Button").click()
    print(json.dumps({"export":symbol,"phase":phase,"inputs":len(values),"risk":values["InpRiskPercent"],
                      "daily_limit":values["InpMaxDailyLoss"],"hold":values["InpHoldLosingToSL"]}),flush=True)
    return values

def preset(symbol):
    path=HERE/f"{symbol}_before.set"
    raw=path.read_bytes();assert raw.startswith(b"\xff\xfe")
    lines=raw.decode("utf-16").splitlines(True)
    replaced=0
    for i,line in enumerate(lines):
        if line.startswith("InpMaxDailyLoss="):
            suffix=line.split("||",1)
            lines[i]="InpMaxDailyLoss=0"+("||"+suffix[1] if len(suffix)>1 else "\r\n")
            replaced+=1
    assert replaced==1
    target=HERE/f"{symbol}_NO_DAILY.set";assert not target.exists()
    target.write_bytes("".join(lines).encode("utf-16"))
    return target

def apply(symbol):
    assert not dialogs(),[(d.handle,d.window_text()) for d in dialogs()]
    activate(symbol);n,t=navigator()
    node=t.get_item(["MetaTrader 5","Expert Advisors","ORB_EA"]);node.ensure_visible();node.click_input(double=True)
    confirm=wait_dialog("MetaTrader 5")
    assert f"chart '{symbol},M5'" in confirm.child_window(control_id=65535,class_name="Static").window_text()
    confirm.child_window(control_id=6,class_name="Button").click()
    wait_dialog(f"ORB_EA 1.02 ({symbol},M5)")
    finish_apply(symbol)

def finish_apply(symbol):
    dialog=u.APP.window(title=f"ORB_EA 1.02 ({symbol},M5)",class_name="#32770")
    existing=[d for d in dialogs() if d.window_text()=="Open"]
    if not existing:
        dialog.child_window(class_name="SysTabControl32").select("Inputs")
        dialog.set_focus();dialog.child_window(control_id=10322,class_name="Button").click_input()
    opened=wait_dialog("Open")
    opened.set_focus()
    opened.child_window(control_id=1148,class_name="Edit").set_edit_text(str(HERE/f"{symbol}_NO_DAILY.set"))
    opened.child_window(control_id=1,class_name="Button").click_input()
    opened.wait_not("visible",timeout=8)
    actual=u.parameters(save(dialog,symbol,"loaded_before_apply"))
    expected=u.parameters(HERE/f"{symbol}_NO_DAILY.set")
    assert actual.keys()==expected.keys() and len(actual)==77
    for key,value in expected.items():
        try:equal=Decimal(value)==Decimal(actual[key])
        except InvalidOperation:equal=value.lower()==actual[key].lower()
        assert equal,(symbol,key,value,actual[key])
    assert Decimal(actual["InpMaxDailyLoss"])==0 and Decimal(actual["InpRiskPercent"])==5
    dialog.child_window(class_name="SysTabControl32").select("Common")
    allow=dialog.child_window(control_id=10318,class_name="Button")
    if allow.get_check_state()!=1:allow.check()
    assert allow.get_check_state()==1
    dialog.set_focus();dialog.child_window(control_id=1,class_name="Button").click_input()
    dialog.wait_not("visible",timeout=8)
    print(json.dumps({"applied":symbol,"version":"1.02","daily_limit":0,"risk":5,"magic":actual["InpMagic"]}),flush=True)

if __name__=="__main__":
    action=sys.argv[1]
    if action=="script":script(sys.argv[2],len(sys.argv)>3)
    else:
        for symbol in sys.argv[2:]:
            if action=="apply":apply(symbol)
            elif action=="preset":print(preset(symbol),flush=True)
            else:export(symbol,action)
