"""Restore the validated EURUSD tester preset without clicking Start."""
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal
import json
import shutil
import sys
import time
ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[1]
sys.path.insert(0, str(CHECKS / "basket_run"))
import run_control as c
app, main = c.connect()
assert main.child_window(control_id=16790, class_name="Button").window_text() == "Start"
tabs = next(t for t in main.descendants(class_name="SysTabControl32") if t.is_visible() and "Settings" in t.texts())
tabs.select("Settings")
box = main.child_window(control_id=10485, class_name="ComboBox")
if box.window_text() != "ORB_EA.ex5":
    box.click_input(); time.sleep(.3)
    tree = app.window(class_name="SysTreeView32").wrapper_object()
    item = tree.get_item(["ORB_EA.ex5"]); item.ensure_visible(); item.select(); tree.type_keys("{ENTER}"); time.sleep(.5)
c.ROOT = ROOT / "restore"
folder = c.ROOT / "EURUSD"; folder.mkdir(parents=True, exist_ok=False)
for name in ("tester_EURUSD.ini", "basket_EURUSD.set"): shutil.copy2(ROOT / "EURUSD" / name, folder / name)
sys.argv = ["restore_idle.py", "EURUSD"]
driver = (ROOT / "ui_production.py").read_text()
boundary = driver.index("offsets={key:")
assert "button.click_input()" not in driver[:boundary]
scope = {"__name__": "__main__"}
exec(compile(driver[:boundary], "restore_idle", "exec"), scope)
expected = dict(line.split("=",1) for line in (folder / "basket_EURUSD.set").read_text(encoding="utf-16").splitlines() if "=" in line)
import pyautogui
tabs.select("Inputs"); time.sleep(.5)
listing = main.child_window(control_id=10494, class_name="SysListView32")
rect = listing.rectangle(); x, y = rect.left+720, rect.top+75
listing.click_input(button="right", coords=(720,75)); time.sleep(.3); pyautogui.click(x+55,y+47)
dialog = app.window(title_re="Save.*", class_name="#32770"); dialog.wait("visible", timeout=5)
saved = folder / "native_inputs_restored.set"
dialog.descendants(class_name="Edit")[0].set_edit_text(str(saved))
dialog.child_window(control_id=1,class_name="Button").click_input(); time.sleep(.5)
actual = dict(line.split("=",1) for line in saved.read_text(encoding="utf-16").splitlines() if line.startswith("Inp") and "=" in line)
actual = {key: value.split("||")[0] for key, value in actual.items()}
assert len(actual) == 76
for key,value in expected.items():
    try: equal = Decimal(actual[key]) == Decimal(value)
    except Exception: equal = actual.get(key) == value
    assert equal, (key,actual.get(key),value)
tabs.select("Settings"); time.sleep(.2)
assert box.window_text() == "ORB_EA.ex5"
assert main.child_window(control_id=10486,class_name="ComboBox").window_text() == "EURUSD"
assert main.child_window(control_id=16790,class_name="Button").window_text() == "Start"
result = {"UTC": datetime.now(timezone.utc).isoformat(), "expert": "ORB_EA.ex5", "symbol": "EURUSD", "timeframe": "M5",
          "model": "Every tick based on real ticks", "deposit_USD": 993, "from": "2026-07-22", "to_exclusive": "2026-10-21",
          "all_76_restored_native_inputs_match": True, "InpMagic": 26021101, "InpSizing": 0, "InpRiskPercent": 0.5,
          "InpVerbosity": 2, "tester_button": "Start", "test_started": False, "live_chart_activated": False}
(ROOT / "tester_restored.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
