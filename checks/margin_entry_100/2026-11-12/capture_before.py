"""Export the three currently loaded EA inputs using Cancel, without reinitializing."""
from pathlib import Path
import importlib.util
import json
import sys
import win32gui
import win32con
import win32process
from pywinauto import Application

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
source = PROJECT / "checks/demo_package/logs/config_drift/state_now/capture_inputs.py"
spec = importlib.util.spec_from_file_location("read_input_dialogs", source)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.OUT = HERE / "before"
m.OUT.mkdir(parents=True, exist_ok=True)
main, mdi, charts = m.windows()
pid = win32process.GetWindowThreadProcessId(main)[1]
m.app = Application(backend="win32").connect(handle=main)
assert not [d for d in m.app.windows() if d.class_name()=="#32770" and d.is_visible()], "Unexpected existing dialog"
results = {}
for symbol, title in m.EXPECTED.items():
    candidates = [h for h,name in charts if name==title]
    assert candidates, (symbol,candidates)
    win32gui.SendMessage(mdi, win32con.WM_MDIACTIVATE, candidates[0], 0)
    m.app.window(handle=main).set_focus()
    win32gui.PostMessage(main, win32con.WM_KEYDOWN, win32con.VK_F7, 0)
    win32gui.PostMessage(main, win32con.WM_KEYUP, win32con.VK_F7, 0)
    found = m.get_dialog(m.app,symbol)
    assert len(found)==1 and found[0].window_text().startswith("ORB_EA 1.03 ")
    dialog = m.app.window(handle=found[0].handle)
    saved,values = m.save_inputs(dialog,symbol)
    dialog.child_window(control_id=2,class_name="Button").click_input()
    dialog.wait_not("visible",timeout=8)
    assert values['InpMagic']=={'EURUSD':'26021201','GBPUSD':'26021202','USDJPY':'26021203'}[symbol]
    results[symbol]={"chart":title,"hwnd":candidates[0],"file":str(saved),"values":values}
(HERE / "before_inputs.json").write_text(json.dumps({"PID":pid,"charts":results},indent=2)+"\n",encoding="utf-8")
print(json.dumps({s:{k:r['values'][k] for k in ['InpMagic','InpSizing','InpRiskPercent','InpEMAFilter','InpMaxDailyLoss','InpMaxTrades','InpHoldLosingToSL']} for s,r in results.items()},indent=2))
