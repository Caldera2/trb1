"""Run the installed diagnostic from Navigator; save actual Experts output."""
from pathlib import Path
from pywinauto import Application
import json
import time
import pyautogui

ROOT = Path(__file__).resolve().parent
LOG = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Logs\20261021.log")
app = Application(backend="win32").connect(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
main = app.window(class_name="MetaQuotes::MetaTrader::5.00")
main.set_focus()
nav = app.window(title="Navigator")
if not nav.exists() or not nav.is_visible():
    main.type_keys("^n")
    time.sleep(.4)
tree = nav.child_window(class_name="SysTreeView32").wrapper_object()
offset = LOG.stat().st_size
(ROOT / "ranges/experts_offset.txt").write_text(str(offset))


def edit(dialog, listing, row, text):
    listing.get_item(row, 1).click_input(double=True)
    controls = [c for c in dialog.descendants(class_name="Edit") if c.is_visible()]
    assert len(controls) == 1
    controls[0].set_edit_text(text)
    listing.get_item(4 if row != 4 else 5, 0).click_input()


for case in json.loads((ROOT / "ranges/reference.json").read_text()):
    tree.get_item(["MetaTrader 5", "Scripts", "ORB_Range_Check"]).click_input(double=True)
    dialog = app.window(title_re=r"ORB_Range_Check 1\.00.*", class_name="#32770")
    dialog.wait("visible", timeout=5)
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    listing = dialog.child_window(control_id=10316, class_name="SysListView32").wrapper_object()
    edit(dialog, listing, 0, "EURUSD")
    listing.get_item(1, 1).click_input(double=True)
    year, month, day = map(int, case["date"].split("-"))
    dialog.child_window(control_id=104, class_name="SysDateTimePick32").set_time(
        year=year, month=month, day=day, hour=0, minute=0, second=0)
    listing.get_item(2, 1).click_input(double=True)
    next(c for c in dialog.descendants(class_name="ComboBox") if c.is_visible()).select(case["zone"])
    edit(dialog, listing, 3, case["local_start"])
    edit(dialog, listing, 4, "30")
    edit(dialog, listing, 5, "120")
    listing.get_item(6, 1).click_input(double=True)
    next(c for c in dialog.descendants(class_name="ComboBox") if c.is_visible()).select("ORB_DST_EU")
    listing.get_item(4, 0).click_input()
    dialog.child_window(control_id=1, class_name="Button").click_input()
    time.sleep(6 if case.get("missing_M1_minutes") else .6)
    print("Ran", case["date"], case["zone"], case["local_start"], flush=True)

text = LOG.read_bytes()[offset:].decode("utf-16-le").replace("\r\n", "\n")
(ROOT / "ranges/diagnostic_experts.log").write_text(text, encoding="utf-8")
main.set_focus()
for tab in main.descendants(class_name="SysTabControl32"):
    if tab.is_visible() and "Experts" in tab.texts():
        tab.select("Experts")
pyautogui.screenshot().save(str(ROOT / "ranges/diagnostic_experts.png"))
print("Captured actual diagnostic Experts output.", flush=True)
