"""Apply the EMA-filter-off demo input change and preserve native readbacks."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
import importlib.util, json, sys, time
import win32gui, win32con

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "unlimited_entries/2026-11-11/runtime_ui.py"
spec = importlib.util.spec_from_file_location("unlimited_ui", PREVIOUS)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
r.HERE = HERE
r.r.HERE = HERE
r.r.u.HERE = HERE
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")

def same(a, b):
    try:
        return Decimal(a) == Decimal(b)
    except InvalidOperation:
        return a.lower() == b.lower()

def export(symbol, phase):
    saved = HERE / f"{symbol}_{phase}.set"
    if saved.exists():
        values = r.r.u.parameters(saved)
        assert len(values) == 77
        print(json.dumps({"export": symbol, "phase": phase, "risk": values["InpRiskPercent"],
                          "ema_filter": values["InpEMAFilter"], "magic": values["InpMagic"]}), flush=True)
        return values
    found = [d for d in r.r.dialogs() if f"({symbol},M5)" in d.window_text()]
    if not found:
        assert not r.r.dialogs(), [(d.handle, d.window_text()) for d in r.r.dialogs()]
        r.r.activate(symbol)
        r.r.u.MAIN.set_focus()
        win32gui.PostMessage(r.r.u.MAIN.handle, win32con.WM_KEYDOWN, win32con.VK_F7, 0)
        win32gui.PostMessage(r.r.u.MAIN.handle, win32con.WM_KEYUP, win32con.VK_F7, 0)
        deadline = time.monotonic() + 8
        while not found and time.monotonic() < deadline:
            time.sleep(0.15)
            found = [d for d in r.r.dialogs() if f"({symbol},M5)" in d.window_text()]
    assert len(found) == 1, [(d.handle, d.window_text()) for d in r.r.dialogs()]
    dialog = r.r.u.APP.window(handle=found[0].handle)
    path = r.r.save(dialog, symbol, phase)
    values = r.r.u.parameters(path)
    dialog.child_window(control_id=2, class_name="Button").click_input()
    dialog.wait_not("visible", timeout=8)
    assert len(values) == 77
    print(json.dumps({"export": symbol, "phase": phase, "risk": values["InpRiskPercent"],
                      "ema_filter": values["InpEMAFilter"], "magic": values["InpMagic"]}), flush=True)
    return values

def make_preset(symbol):
    source = HERE / f"{symbol}_before.set"
    raw = source.read_bytes()
    assert raw.startswith(b"\xff\xfe")
    lines = raw.decode("utf-16").splitlines(True)
    changed = 0
    for i, line in enumerate(lines):
        if line.startswith("InpEMAFilter="):
            tail = line.split("||", 1)
            lines[i] = "InpEMAFilter=false" + ("||" + tail[1] if len(tail) > 1 else "\r\n")
            changed += 1
    assert changed == 1
    target = HERE / f"{symbol}_EMA_OFF.set"
    assert not target.exists()
    target.write_bytes("".join(lines).encode("utf-16"))
    return target

def apply(symbol):
    assert not r.r.dialogs(), [(d.handle, d.window_text()) for d in r.r.dialogs()]
    r.r.activate(symbol)
    r.r.u.MAIN.set_focus()
    win32gui.PostMessage(r.r.u.MAIN.handle, win32con.WM_KEYDOWN, win32con.VK_F7, 0)
    win32gui.PostMessage(r.r.u.MAIN.handle, win32con.WM_KEYUP, win32con.VK_F7, 0)
    deadline = time.monotonic() + 8
    found = []
    while not found and time.monotonic() < deadline:
        time.sleep(0.15)
        found = [d for d in r.r.dialogs() if f"({symbol},M5)" in d.window_text()]
    assert len(found) == 1, [(d.handle, d.window_text()) for d in found]
    dialog = r.r.u.APP.window(handle=found[0].handle)
    assert dialog.window_text().startswith("ORB_EA 1.03 ")
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.set_focus()
    dialog.child_window(control_id=10322, class_name="Button").click_input()
    opened = r.r.wait_dialog("Open")
    opened.set_focus()
    opened.child_window(control_id=1148, class_name="Edit").set_edit_text(str(HERE / f"{symbol}_EMA_OFF.set"))
    opened.child_window(control_id=1, class_name="Button").click_input()
    opened.wait_not("visible", timeout=10)
    actual = r.r.u.parameters(r.r.save(dialog, symbol, "loaded_before_apply"))
    expected = r.r.u.parameters(HERE / f"{symbol}_EMA_OFF.set")
    assert actual.keys() == expected.keys() and len(actual) == 77
    diffs = [(k, expected[k], actual[k]) for k in expected if not same(expected[k], actual[k])]
    assert not diffs, (symbol, diffs)
    assert actual["InpEMAFilter"].lower() == "false"
    assert actual["InpSpreadFilter"].lower() == "true"
    assert Decimal(actual["InpRiskPercent"]) == Decimal("0.45")
    assert Decimal(actual["InpMaxDailyLoss"]) == 0 and int(actual["InpMaxTrades"]) == 0
    assert actual["InpHoldLosingToSL"].lower() == "true"
    dialog.child_window(class_name="SysTabControl32").select("Common")
    permission = dialog.child_window(control_id=10318, class_name="Button")
    if permission.get_check_state() != 1:
        permission.check()
    assert permission.get_check_state() == 1
    dialog.set_focus()
    dialog.child_window(control_id=1, class_name="Button").click()
    dialog.wait_not("visible", timeout=10)
    print(json.dumps({"applied": symbol, "ema_filter": False, "spread_filter": True,
                      "risk_percent": actual["InpRiskPercent"], "magic": actual["InpMagic"]}), flush=True)

if __name__ == "__main__":
    action = sys.argv[1]
    if action == "export":
        for symbol in SYMBOLS:
            export(symbol, sys.argv[2])
    elif action == "preset":
        for symbol in SYMBOLS:
            print(make_preset(symbol), flush=True)
    elif action == "apply":
        for symbol in SYMBOLS:
            apply(symbol)
    else:
        raise SystemExit("action must be export, preset or apply")
