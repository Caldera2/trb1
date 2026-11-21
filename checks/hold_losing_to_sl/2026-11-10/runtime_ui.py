"""Native input readback/export; never calls a trading API."""
from pathlib import Path
from decimal import Decimal,InvalidOperation
import json,re,sys,time
import win32gui,win32con
from pywinauto import Application,Desktop

HERE=Path(__file__).resolve().parent
APP=Application(backend="win32").connect(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
MAIN=APP.window(class_name="MetaQuotes::MetaTrader::5.00")
assert MAIN.window_text().startswith("5636781 - Headway-Demo: Demo Account")

def parameters(path):
    raw=Path(path).read_bytes()
    text=raw.decode("utf-16" if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
    return {k:v.split("||")[0] for line in text.splitlines() if line.startswith("Inp") and "=" in line
            for k,v in [line.split("=",1)]}

def finish_save(symbol,phase):
    target=HERE/f"{symbol}_{phase}.set"
    assert not target.exists(),target
    native_save=APP.window(title="Save As",class_name="#32770")
    native_save.wait("visible",timeout=5)
    native_save.set_focus()
    save=Desktop(backend="uia").window(handle=native_save.handle)
    save.wait("visible",timeout=5)
    save.child_window(auto_id="1001",control_type="Edit",title="File name:").iface_value.SetValue(str(target))
    native_save.child_window(control_id=1,class_name="Button").click()
    deadline=time.monotonic()+5
    while not target.exists() and time.monotonic()<deadline:time.sleep(.1)
    assert target.exists(),target
    return target

def export(symbol,phase):
    text=(HERE/"unit_result_and_live_before.txt").read_text()
    match=re.search(rf"CHART .*?symbol={symbol} period=5 expert=ORB_EA window=(\d+)",text)
    assert match,symbol
    parent=win32gui.GetParent(int(match[1]))
    assert win32gui.GetWindowText(parent)==symbol+",M5"
    MAIN.set_focus()
    MAIN.child_window(class_name="MDIClient").send_message(win32con.WM_MDIACTIVATE,parent,0)
    win32gui.PostMessage(MAIN.handle,win32con.WM_KEYDOWN,win32con.VK_F7,0)
    deadline=time.monotonic()+5
    dialogs=[]
    while not dialogs and time.monotonic()<deadline:
        time.sleep(.15)
        dialogs=[d for d in APP.windows() if d.class_name()=="#32770" and d.is_visible() and d.is_enabled() and "ORB_EA" in d.window_text()]
    assert len(dialogs)==1,[(d.handle,d.window_text()) for d in dialogs]
    dialog=APP.window(handle=dialogs[0].handle)
    assert f"({symbol},M5)" in dialog.window_text()
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.set_focus()
    dialog.child_window(control_id=10324,class_name="Button").click_input()
    path=finish_save(symbol,phase)
    dialog.child_window(control_id=2,class_name="Button").click()
    values=parameters(path)
    print(json.dumps({"symbol":symbol,"phase":phase,"dialog":dialogs[0].window_text(),"inputs":len(values),
                      "magic":values["InpMagic"],"risk":values["InpRiskPercent"],
                      "hold":values.get("InpHoldLosingToSL")}),flush=True)
    return values

def finish_apply(symbol,dialog_handle):
    dialog=APP.window(handle=dialog_handle)
    assert dialog.window_text()==f"ORB_EA 1.01 ({symbol},M5)"
    before=parameters(HERE/f"{symbol}_before.set")
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    opened=[d for d in APP.windows() if d.window_text()=="Open" and d.is_visible()]
    if not opened:
        dialog.child_window(control_id=10322,class_name="Button").click()
    opened=APP.window(title="Open",class_name="#32770")
    opened.wait("visible",timeout=5)
    opened.child_window(control_id=1148,class_name="Edit").set_edit_text(str(HERE/f"{symbol}_before.set"))
    opened.child_window(control_id=1,class_name="Button").click()
    opened.wait_not("visible",timeout=5)
    dialog.set_focus()
    dialog.child_window(control_id=10324,class_name="Button").click_input()
    actual=parameters(finish_save(symbol,"loaded_before_apply"))
    differences=[]
    for key,value in before.items():
        try:equal=Decimal(value)==Decimal(actual[key])
        except InvalidOperation:equal=value.lower()==actual[key].lower()
        if not equal:differences.append([key,value,actual.get(key)])
    assert not differences,differences
    assert len(actual)==77 and set(actual)-set(before)=={"InpHoldLosingToSL"}
    assert actual["InpHoldLosingToSL"]=="true",actual
    dialog.child_window(class_name="SysTabControl32").select("Common")
    permission=dialog.child_window(control_id=10318,class_name="Button")
    if permission.get_check_state()!=1:permission.check()
    assert permission.get_check_state()==1
    dialog.child_window(control_id=1,class_name="Button").click()
    dialog.wait_not("visible",timeout=5)
    print(json.dumps({"applied":symbol,"version":"1.01","all_76_existing_inputs_match":True,
                      "new_hold_input":actual["InpHoldLosingToSL"],"risk":actual["InpRiskPercent"],
                      "magic":actual["InpMagic"]}),flush=True)

def apply(symbol):
    text=(HERE/"unit_result_and_live_before.txt").read_text()
    match=re.search(rf"CHART .*?symbol={symbol} period=5 expert=ORB_EA window=(\d+)",text)
    parent=win32gui.GetParent(int(match[1]))
    MAIN.child_window(class_name="MDIClient").send_message(win32con.WM_MDIACTIVATE,parent,0)
    nav=APP.window(title="Navigator",visible_only=False)
    tree=nav.child_window(class_name="SysTreeView32").wrapper_object()
    node=tree.get_item(["MetaTrader 5","Expert Advisors","ORB_EA"])
    node.ensure_visible();nav.set_focus();node.click_input(double=True)
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        dialogs=[d for d in APP.windows() if d.class_name()=="#32770" and d.is_visible() and d.is_enabled()]
        if dialogs:break
        time.sleep(.1)
    assert len(dialogs)==1,[(d.handle,d.window_text()) for d in dialogs]
    confirm=APP.window(handle=dialogs[0].handle)
    assert confirm.window_text()=="MetaTrader 5"
    assert f"chart '{symbol},M5'" in confirm.child_window(control_id=65535,class_name="Static").window_text()
    confirm.child_window(control_id=6,class_name="Button").click()
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        dialogs=[d for d in APP.windows() if d.class_name()=="#32770" and d.is_visible() and d.is_enabled() and d.window_text()==f"ORB_EA 1.01 ({symbol},M5)"]
        if dialogs:break
        time.sleep(.1)
    assert len(dialogs)==1
    finish_apply(symbol,dialogs[0].handle)

if __name__=="__main__":
    for symbol in sys.argv[2:]:
        if sys.argv[1]=="apply":apply(symbol)
        else:export(symbol,sys.argv[1])
