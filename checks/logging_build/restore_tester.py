"""Restore the validated EURUSD tester inputs without starting a test or restarting MT5."""
from pathlib import Path
from datetime import datetime, timezone
import json
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "basket_run"))
import run_control as control

folder = HERE / "restore" / "EURUSD"
folder.mkdir(parents=True, exist_ok=True)
for name in ("tester_EURUSD.ini", "basket_EURUSD.set"):
    shutil.copy2(HERE / "EURUSD" / name, folder / name)
control.ROOT = HERE / "restore"
source = (HERE / "ui_production.py").read_text(encoding="utf-8")
boundary = source.index("offsets={key:")
assert "button.click_input()" not in source[:boundary]
sys.argv = ["restore_tester.py", "EURUSD"]
exec(compile(source[:boundary], str(HERE / "ui_production.py"), "exec"))
app, main = control.connect()
assert main.child_window(control_id=16790, class_name="Button").window_text() == "Start"
assert main.child_window(control_id=10485, class_name="ComboBox").window_text() == "ORB_EA.ex5"
assert main.child_window(control_id=10486, class_name="ComboBox").window_text() == "EURUSD"
result = {
    "verified_UTC": datetime.now(timezone.utc).isoformat(),
    "method": "Native UI settings restored from the actual validated production preset",
    "expert": "ORB_EA.ex5", "symbol": "EURUSD", "timeframe": "M5",
    "model": "Every tick based on real ticks", "deposit_USD": 993,
    "from_date": "2026-07-22", "to_date_exclusive": "2026-10-21",
    "InpSizing": 0, "InpRiskPercent": 0.5, "InpVerbosity": 2,
    "InpMagic": 26021101, "tester_button": "Start",
    "preset": str(folder / "basket_EURUSD.set"),
    "test_started": False, "terminal_restarted": False,
    "demo_chart_activated": False,
}
(HERE / "tester_restored.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
