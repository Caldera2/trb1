"""Isolated native tester fixtures; no chart activation or account order APIs."""
from pathlib import Path
import importlib.util
import json
import re
import shutil
import sys
import time
from decimal import Decimal

ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[1]
sys.path.insert(0, str(CHECKS / "basket_run"))
sys.path.insert(0, str(CHECKS / "restart"))
sys.path.insert(0, str(CHECKS))
import run_control as c
import run_checks
run_checks.ROOT = ROOT

def prepare():
    expert_dir = c.DATA / "MQL5/Experts"
    names = ["ORB_Log_Core", "ORB_Log_Core_Reference", "ORB_Log_Pending", "ORB_Log_Pending_Reference"]
    for name in names:
        source = ROOT / "tests" / f"{name}.ex5"
        assert source.exists()
        shutil.copy2(source, expert_dir / source.name)
        folder = ROOT / "fixtures" / name / "EURUSD"
        folder.mkdir(parents=True, exist_ok=False)
        shutil.copy2(ROOT / "EURUSD/basket_EURUSD.set", folder / "basket_EURUSD.set")
        config = (ROOT / "EURUSD/tester_EURUSD.ini").read_text(encoding="utf-16")
        config = config.replace("Expert=ORB_EA.ex5", f"Expert={name}.ex5")
        config = config.replace("FromDate=2026.07.22", "FromDate=2026.10.14").replace("ToDate=2026.10.21", "ToDate=2026.10.15")
        config = config.replace(str(ROOT / "EURUSD/EURUSD"), str(folder / "EURUSD"))
        (folder / "tester_EURUSD.ini").write_text(config, encoding="utf-16")

def run(name):
    c.ROOT = ROOT / "fixtures" / name
    folder = c.ROOT / "EURUSD"
    app, main = c.connect()
    tabs = next(t for t in main.descendants(class_name="SysTabControl32") if t.is_visible() and "Settings" in t.texts())
    tabs.select("Settings")
    box = main.child_window(control_id=10485, class_name="ComboBox")
    if box.window_text() != name+".ex5":
        box.click_input(); time.sleep(.3)
        tree = app.window(class_name="SysTreeView32").wrapper_object()
        item = tree.get_item([name+".ex5"])
        item.ensure_visible(); item.select(); tree.type_keys("{ENTER}"); time.sleep(.3)
    assert box.window_text() == name+".ex5"
    driver = (ROOT / "ui_production.py").read_text(encoding="utf-8").replace('=="ORB_EA.ex5"', f'=="{name}.ex5"')
    sys.argv = ["ui_fixture.py", "EURUSD"]
    boundary = driver.index("offsets={key:")
    scope = {"__name__": "__main__"}
    exec(compile(driver[:boundary], "ui_fixture.py", "exec"), scope)
    expected = dict(line.split("=", 1) for line in (folder / "basket_EURUSD.set").read_text(encoding="utf-16").splitlines() if "=" in line)
    import pyautogui
    for attempt in range(2):
        tabs.select("Inputs"); time.sleep(.5)
        listing = main.child_window(control_id=10494, class_name="SysListView32")
        rect = listing.rectangle(); x, y = rect.left+720, rect.top+75
        listing.click_input(button="right", coords=(720,75)); time.sleep(.3)
        pyautogui.click(x+55,y+47)
        dialog = app.window(title_re="Save.*", class_name="#32770"); dialog.wait("visible", timeout=5)
        saved = folder / f"native_inputs_before_start_{attempt}.set"
        edits = dialog.descendants(class_name="Edit")
        edits[0].set_edit_text(str(saved))
        dialog.child_window(control_id=1, class_name="Button").click_input(); time.sleep(.5)
        raw = saved.read_bytes()
        text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        actual = dict(line.split("=",1) for line in text.splitlines() if line.startswith("Inp") and "=" in line)
        actual = {key: value.split("||")[0] for key, value in actual.items()}
        differences = {}
        for key,value in expected.items():
            try: same = Decimal(actual.get(key,"")) == Decimal(value)
            except Exception: same = actual.get(key) == value
            if not same: differences[key] = [actual.get(key), value]
        if not differences: break
        if attempt: raise RuntimeError("Before-start native inputs do not match: "+str(differences))
        listing.click_input(button="right", coords=(720,75)); time.sleep(.3)
        pyautogui.click(x+55,y+18)
        dialog = app.window(title="Open", class_name="#32770"); dialog.wait("visible", timeout=5)
        dialog.child_window(control_id=1148,class_name="Edit").set_edit_text(str(folder / "basket_EURUSD.set"))
        dialog.child_window(control_id=1,class_name="Button").click_input(); time.sleep(1)
    tabs.select("Settings"); time.sleep(.3)
    exec(compile(driver[boundary:], "ui_fixture.py", "exec"), scope)
    end = time.monotonic()+180
    while time.monotonic() < end:
        logs = c.logs(folder)
        if "Test passed" in logs["agent"]: break
        time.sleep(1)
    else: raise RuntimeError("Fixture tester did not finish")
    for kind, content in logs.items(): (folder / f"{kind}.log").write_text(content, encoding="utf-8")
    marker = f"\t{name} (EURUSD,M5)\t"
    ea = "\n".join(line.split(marker,1)[1] for line in logs["agent"].splitlines() if marker in line)
    (folder / "EA_Journal.txt").write_text(ea+"\n", encoding="utf-8")
    match = re.search(r"LOG_FIXTURE_RESULT checks=(\d+) failures=(\d+) requests=(\d+)", ea)
    assert match and match.group(2) == "0" and "LOG_FIXTURE_FAIL" not in ea, ea[-10000:]
    # Report collection is a read-only UI action. Retry only the export menu if needed.
    time.sleep(1)
    for attempt in range(2):
        try:
            if not (folder / "EURUSD.htm").exists(): c.export_native(folder, "EURUSD")
            break
        except Exception:
            if attempt: raise
            import pyautogui
            pyautogui.press("esc", presses=2, interval=.1)
            time.sleep(2)
    spec = importlib.util.spec_from_file_location("fixture_report", CHECKS / "restart/audit_symbol.py")
    audit = importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
    audit.ROOT = c.ROOT
    fields, tables = audit.load("EURUSD")
    result = {"program": name, "checks": int(match.group(1)), "failures": 0, "native_OrderSend_calls": int(match.group(3)),
              "diagnostic_lines": [line for line in ea.splitlines() if "DIAG L" in line],
              "no_request_snapshots": [line for line in ea.splitlines() if "LOG_FIXTURE_SNAPSHOT" in line],
              "history_quality": fields["History Quality"], "native_orders": len(tables["Orders"]), "native_deals": len(tables["Deals"])}
    (folder / "fixture_results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2), flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "prepare": prepare()
    else: run(sys.argv[1])
