"""Apply and verify the approved per-trade risk budget on the three demo charts."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
import importlib.util, json, sys, time
import win32gui, win32con

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "daily_limit_disabled/2026-11-11/runtime_ui.py"
spec = importlib.util.spec_from_file_location("previous_daily_ui", PREVIOUS)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)
r.HERE = HERE
r.u.HERE = HERE

SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
RISK = Decimal("0.45")

def same(a, b):
    try:
        return Decimal(a) == Decimal(b)
    except InvalidOperation:
        return a.lower() == b.lower()

def make_preset(symbol):
    source = HERE / f"{symbol}_before.set"
    raw = source.read_bytes()
    assert raw.startswith(b"\xff\xfe"), source
    lines = raw.decode("utf-16").splitlines(True)
    changed = 0
    for i, line in enumerate(lines):
        if line.startswith("InpRiskPercent="):
            tail = line.split("||", 1)
            lines[i] = f"InpRiskPercent={RISK}" + ("||" + tail[1] if len(tail) > 1 else "\r\n")
            changed += 1
    assert changed == 1
    target = HERE / f"{symbol}_FIVE_DOLLAR_045.set"
    assert not target.exists(), target
    target.write_bytes("".join(lines).encode("utf-16"))
    return target

def export(symbol, phase):
    values = r.export(symbol, phase)
    assert len(values) == 77, (symbol, len(values))
    return values

def apply(symbol):
    assert not r.dialogs(), [(d.handle, d.window_text()) for d in r.dialogs()]
    r.activate(symbol)
    r.u.MAIN.set_focus()
    win32gui.PostMessage(r.u.MAIN.handle, win32con.WM_KEYDOWN, win32con.VK_F7, 0)
    deadline = time.monotonic() + 8
    found = []
    while not found and time.monotonic() < deadline:
        time.sleep(0.15)
        found = [d for d in r.dialogs() if f"({symbol},M5)" in d.window_text()]
    assert len(found) == 1, [(d.handle, d.window_text()) for d in found]
    dialog = r.u.APP.window(handle=found[0].handle)
    assert dialog.window_text().startswith("ORB_EA 1.03 ")
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.set_focus()
    dialog.child_window(control_id=10322, class_name="Button").click_input()
    opened = r.wait_dialog("Open")
    opened.set_focus()
    opened.child_window(control_id=1148, class_name="Edit").set_edit_text(str(HERE / f"{symbol}_FIVE_DOLLAR_045.set"))
    opened.child_window(control_id=1, class_name="Button").click_input()
    opened.wait_not("visible", timeout=10)

    actual = r.u.parameters(r.save(dialog, symbol, "loaded_before_apply"))
    expected = r.u.parameters(HERE / f"{symbol}_FIVE_DOLLAR_045.set")
    assert actual.keys() == expected.keys() and len(actual) == 77
    diffs = [(k, expected[k], actual[k]) for k in expected if not same(expected[k], actual[k])]
    assert not diffs, (symbol, diffs)
    assert Decimal(actual["InpRiskPercent"]) == RISK
    assert int(actual["InpMagic"]) in (26021201, 26021202, 26021203)
    assert int(actual["InpMaxTrades"]) == 0 and Decimal(actual["InpMaxDailyLoss"]) == 0
    assert actual["InpHoldLosingToSL"].lower() == "true"

    dialog.child_window(class_name="SysTabControl32").select("Common")
    permission = dialog.child_window(control_id=10318, class_name="Button")
    if permission.get_check_state() != 1:
        permission.check()
    assert permission.get_check_state() == 1
    dialog.set_focus()
    dialog.child_window(control_id=1, class_name="Button").click()
    dialog.wait_not("visible", timeout=10)
    print(json.dumps({"applied": symbol, "risk_percent": str(RISK), "magic": actual["InpMagic"],
                      "daily_limit": actual["InpMaxDailyLoss"], "max_trades": actual["InpMaxTrades"]}), flush=True)

if __name__ == "__main__":
    action = sys.argv[1]
    if action == "export":
        for sym in SYMBOLS:
            export(sym, sys.argv[2])
    elif action == "preset":
        for sym in SYMBOLS:
            print(make_preset(sym), flush=True)
    elif action == "apply":
        for sym in SYMBOLS:
            apply(sym)
    else:
        raise SystemExit("action must be export, preset or apply")
