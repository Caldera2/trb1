"""Native UI helpers for authorized attachment; no order API or strategy changes."""
from pathlib import Path
import csv,json,time
import win32gui,win32con
from pywinauto import Application
from decimal import Decimal,InvalidOperation

HERE=Path(__file__).resolve().parent
DATA=Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")

def connect():
    app=Application(backend="win32").connect(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
    main=app.window(class_name="MetaQuotes::MetaTrader::5.00")
    assert main.window_text().startswith("5636781 - Headway-Demo: Demo Account")
    main.restore();main.maximize();main.set_focus()
    return app,main

def select_chart(symbol):
    app,main=connect()
    with (DATA/"MQL5/Files/ORB_Activation_Prepared.csv").open(encoding="utf-8-sig") as handle:
        row=next(r for r in csv.DictReader(handle) if r["symbol"]==symbol)
    child=int(row["window_handle"])
    parent=win32gui.GetParent(child)
    assert win32gui.GetWindowText(parent)==symbol+",M5", win32gui.GetWindowText(parent)
    main.child_window(class_name="MDIClient").send_message(win32con.WM_MDIACTIVATE,parent,0)
    main.set_focus()
    time.sleep(.25)
    assert main.window_text().endswith("["+symbol+",M5]")
    return app,main,row

def show_program(symbol,program):
    app,main,row=select_chart(symbol)
    nav=app.window(title="Navigator")
    nav.set_focus()
    tree=nav.child_window(class_name="SysTreeView32").wrapper_object()
    node=tree.get_item(["MetaTrader 5","Expert Advisors",program])
    node.ensure_visible();node.click_input(double=True)
    time.sleep(.3)
    dialogs=[w for w in app.windows() if w.class_name()=="#32770"]
    assert len(dialogs)==1,[(w.handle,w.window_text()) for w in dialogs]
    dialog=dialogs[0]
    assert program in dialog.window_text() and symbol+",M5" in dialog.window_text()
    return app,main,dialog,row

def parameters(path):
    raw=Path(path).read_bytes()
    text=raw.decode("utf-16" if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
    return {line.split("=",1)[0]:line.split("=",1)[1].split("||",1)[0]
            for line in text.splitlines() if line.startswith("Inp") and "=" in line}

def load_and_verify(symbol):
    import pyautogui
    app,main=connect()
    dialog=app.window(title=f"ORB_EA 1.00 ({symbol},M5)",class_name="#32770")
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.child_window(control_id=10322,class_name="Button").click()
    opened=app.window(title="Open",class_name="#32770");opened.wait("visible",timeout=5)
    preset=(HERE.parent/"settings"/f"ORB_{symbol}_DEMO.set").resolve()
    opened.child_window(control_id=1148,class_name="Edit").set_edit_text(str(preset))
    opened.child_window(control_id=1,class_name="Button").click()
    dialog.child_window(control_id=10324,class_name="Button").click()
    saved=app.window(title="Save As",class_name="#32770");saved.wait("visible",timeout=5)
    actual=HERE/f"{symbol}_loaded_before_OK.set"
    assert not actual.exists(),"Do not overwrite native input evidence"
    saved.child_window(control_id=1001,class_name="Edit").set_edit_text(str(actual))
    saved.child_window(control_id=1,class_name="Button").click()
    return verify_export(symbol)

def verify_export(symbol):
    import pyautogui
    app,main=connect()
    dialog=app.window(title=f"ORB_EA 1.00 ({symbol},M5)",class_name="#32770")
    preset=(HERE.parent/"settings"/f"ORB_{symbol}_DEMO.set").resolve()
    actual=HERE/f"{symbol}_loaded_before_OK.set"
    before,after=parameters(preset),parameters(actual)
    assert len(before)==len(after)==76 and before.keys()==after.keys()
    differences=[]
    for key,value in before.items():
        try: equal=Decimal(value)==Decimal(after[key])
        except InvalidOperation: equal=value.lower()==after[key].lower()
        if not equal:differences.append([key,value,after[key]])
    assert not differences,differences
    dialog.child_window(class_name="SysTabControl32").select("Common")
    permission=dialog.child_window(control_id=10318,class_name="Button")
    if permission.get_check_state()!=1:permission.check_by_click()
    assert permission.get_check_state()==1
    pyautogui.screenshot().save(str(HERE/f"{symbol}_allow_algo.png"))
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    pyautogui.screenshot().save(str(HERE/f"{symbol}_inputs_before_OK.png"))
    result={"symbol":symbol,"native_dialog":dialog.window_text(),"all_76_match":True,
            "magic":after["InpMagic"],"sizing":after["InpSizing"],"risk":after["InpRiskPercent"],
            "verbosity":after["InpVerbosity"],"allow_algo":True,"native_input_export":str(actual)}
    (HERE/f"{symbol}_input_verification.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
    return dialog

if __name__=="__main__":
    import sys
    app,main,dialog,row=show_program(sys.argv[1],sys.argv[2])
    print(dialog.window_text())
    print("\n".join(f"{c.control_id()}|{c.class_name()}|{c.window_text()}" for c in dialog.descendants()))
