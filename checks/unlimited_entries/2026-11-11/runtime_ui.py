"""Apply the approved unlimited entry count using native MT5 dialogs."""
from pathlib import Path
from decimal import Decimal,InvalidOperation
import importlib.util,json,sys
HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parents[1]/"daily_limit_disabled/2026-11-11/runtime_ui.py"
spec=importlib.util.spec_from_file_location("previous_daily_ui",PREVIOUS)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
r.HERE=HERE;r.u.HERE=HERE

def preset(symbol):
    raw=(HERE/f"{symbol}_before.set").read_bytes();assert raw.startswith(b"\xff\xfe")
    lines=raw.decode("utf-16").splitlines(True);changed=0
    for i,line in enumerate(lines):
        if line.startswith("InpMaxTrades="):
            suffix=line.split("||",1)
            lines[i]="InpMaxTrades=0"+("||"+suffix[1] if len(suffix)>1 else "\r\n");changed+=1
    assert changed==1
    target=HERE/f"{symbol}_UNLIMITED.set";assert not target.exists()
    target.write_bytes("".join(lines).encode("utf-16"));print(str(target),flush=True)

def finish_apply(symbol):
    dialog=r.u.APP.window(title=f"ORB_EA 1.03 ({symbol},M5)",class_name="#32770")
    if not any(d.window_text()=="Open" for d in r.dialogs()):
        dialog.child_window(class_name="SysTabControl32").select("Inputs")
        dialog.set_focus();dialog.child_window(control_id=10322,class_name="Button").click_input()
    opened=r.wait_dialog("Open");opened.set_focus()
    opened.child_window(control_id=1148,class_name="Edit").set_edit_text(str(HERE/f"{symbol}_UNLIMITED.set"))
    opened.child_window(control_id=1,class_name="Button").click_input();opened.wait_not("visible",timeout=10)
    actual=r.u.parameters(r.save(dialog,symbol,"loaded_before_apply"))
    expected=r.u.parameters(HERE/f"{symbol}_UNLIMITED.set")
    assert len(actual)==77 and actual.keys()==expected.keys()
    for key,value in expected.items():
        try:equal=Decimal(value)==Decimal(actual[key])
        except InvalidOperation:equal=value.lower()==actual[key].lower()
        assert equal,(symbol,key,value,actual[key])
    assert int(actual["InpMaxTrades"])==0 and Decimal(actual["InpMaxDailyLoss"])==0
    assert Decimal(actual["InpRiskPercent"])==5 and actual["InpHoldLosingToSL"]=="true"
    dialog.child_window(class_name="SysTabControl32").select("Common")
    permission=dialog.child_window(control_id=10318,class_name="Button")
    if permission.get_check_state()!=1:permission.check()
    assert permission.get_check_state()==1
    dialog.set_focus();dialog.child_window(control_id=1,class_name="Button").click_input();dialog.wait_not("visible",timeout=10)
    print(json.dumps({"applied":symbol,"version":"1.03","max_trades":0,"risk":5,"daily_limit":0,"magic":actual["InpMagic"]}),flush=True)

def apply(symbol):
    assert not r.dialogs()
    r.activate(symbol);n,t=r.navigator()
    node=t.get_item(["MetaTrader 5","Expert Advisors","ORB_EA"]);node.ensure_visible();node.click_input(double=True)
    confirm=r.wait_dialog("MetaTrader 5")
    assert f"chart '{symbol},M5'" in confirm.child_window(control_id=65535,class_name="Static").window_text()
    confirm.child_window(control_id=6,class_name="Button").click()
    r.wait_dialog(f"ORB_EA 1.03 ({symbol},M5)");finish_apply(symbol)

if __name__=="__main__":
    action=sys.argv[1]
    if action=="script":r.script(sys.argv[2],len(sys.argv)>3)
    else:
        for symbol in sys.argv[2:]:
            if action=="apply":apply(symbol)
            elif action=="preset":preset(symbol)
            else:r.export(symbol,action)
