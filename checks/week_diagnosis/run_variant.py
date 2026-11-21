"""Operate only MT5 Strategy Tester controls; leave EA source/defaults intact."""
from pathlib import Path
from pywinauto import Application
import argparse
import json
import time
import pyautogui


ROOT = Path(__file__).resolve().parent
DATA = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
AGENT_LOG = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Tester\D0E8209F77C8CF37AD8BF550E51FF075\Agent-127.0.0.1-3000\logs\20261021.log")
TESTER_LOG = DATA / "Tester/logs/20261021.log"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "capture", "restore"])
    parser.add_argument("variant")
    args = parser.parse_args()
    app = Application(backend="win32").connect(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
    window = app.window(class_name="MetaQuotes::MetaTrader::5.00")
    try:
        window.set_focus()
    except Exception:
        pyautogui.press("alt")
        window.set_focus()
    button = window.child_window(control_id=16790, class_name="Button")
    assert button.window_text() == "Start", "A tester run is still active"
    tab = next(tab for tab in window.descendants(class_name="SysTabControl32")
               if tab.is_visible() and "Settings" in tab.texts())

    if args.action in ("start", "restore"):
        tab.select("Settings")
        for control, day in [(10550, 12), (10551, 17)]:
            window.child_window(control_id=control, class_name="SysDateTimePick32").set_time(
                year=2026, month=10, day=day, hour=0, minute=0, second=0)
        window.child_window(control_id=10490, class_name="Button").uncheck_by_click()
        tab.select("Inputs")
        time.sleep(.5)
        pyautogui.press("escape", presses=2, interval=.1)
        pyautogui.click(750, 400, button="right")
        time.sleep(.35)
        pyautogui.click(805, 418)
        dialog = app.window(title="Open", class_name="#32770")
        dialog.wait("visible", timeout=5)
        dialog.child_window(control_id=1148, class_name="Edit").set_edit_text(str(ROOT / (args.variant + ".set")))
        dialog.child_window(control_id=1, class_name="Button").click_input()
        time.sleep(.3)
        if args.action == "restore":
            tab.select("Settings")
            window.child_window(control_id=10490, class_name="Button").check_by_click()
            tab.select("Journal")
            print("Restored baseline tester inputs with verbosity 2 and visual mode on; no new run started")
            return
        offsets = {"agent": AGENT_LOG.stat().st_size, "tester": TESTER_LOG.stat().st_size}
        (ROOT / (args.variant + ".offsets.json")).write_text(json.dumps(offsets))
        button.click_input()
        print("Started", args.variant, "12–16 October inclusive, nonvisual real ticks")
        return

    offsets = json.loads((ROOT / (args.variant + ".offsets.json")).read_text())
    for key, path in [("agent", AGENT_LOG), ("tester", TESTER_LOG)]:
        text = path.read_bytes()[offsets[key]:].decode("utf-16-le").replace("\r\n", "\n")
        assert "Test passed" in text, f"No successful completion in {key} journal"
        (ROOT / (args.variant + "_" + key + ".log")).write_text(text, encoding="utf-8")
    tab.select("Backtest")
    pyautogui.press("escape", presses=2, interval=.1)
    pyautogui.click(650, 350, button="right")
    time.sleep(.15)
    pyautogui.moveTo(774, 565, duration=.15)
    time.sleep(.5)
    pyautogui.click(949, 595)
    dialog = app.window(title_re="Save.*", class_name="#32770")
    dialog.wait("visible", timeout=5)
    target = ROOT / (args.variant + ".htm")
    dialog.child_window(control_id=1001, class_name="Edit").set_edit_text(str(target))
    dialog.child_window(control_id=1, class_name="Button").click_input()
    deadline = time.monotonic() + 5
    while not target.exists() and time.monotonic() < deadline:
        time.sleep(.2)
    assert target.exists(), "Native report export missing"
    print("Captured journals and native report for", args.variant)


if __name__ == "__main__":
    main()
