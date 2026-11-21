"""Read live ORB EA input dialogs and save evidence copies; never apply settings."""
from pathlib import Path
import json, time
import win32gui, win32con
from pywinauto import Application, Desktop

OUT = Path(__file__).resolve().parent
EXPECTED = {
    "USDJPY": "USDJPY,H1",
    "GBPUSD": "GBPUSD,M5",
    "EURUSD": "EURUSD,M5",
}

def windows():
    found = []
    def cb(h, _):
        if win32gui.GetClassName(h) == "MetaQuotes::MetaTrader::5.00" and win32gui.GetWindowText(h).startswith("5636781 - Headway-Demo"):
            found.append(h)
    win32gui.EnumWindows(cb, None)
    assert len(found) == 1, found
    main = found[0]
    mdi = []
    def child(h, _):
        if win32gui.GetClassName(h) == "MDIClient": mdi.append(h)
    win32gui.EnumChildWindows(main, child, None)
    assert len(mdi) == 1
    charts = []
    def each(h, _):
        if win32gui.GetParent(h) == mdi[0]: charts.append((h, win32gui.GetWindowText(h)))
    win32gui.EnumChildWindows(mdi[0], each, None)
    return main, mdi[0], charts

def get_dialog(app, symbol):
    end = time.monotonic() + 8
    while time.monotonic() < end:
        matches = [d for d in app.windows() if d.class_name() == "#32770" and d.is_visible() and f"({symbol}," in d.window_text()]
        if matches: return matches
        time.sleep(0.12)
    return []

def save_inputs(dialog, symbol):
    target = OUT / f"live_{symbol}_inputs_2026-11-12.set"
    assert not target.exists(), target
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.set_focus()
    dialog.child_window(control_id=10324, class_name="Button").click_input()
    save_native = app.window(title="Save As", class_name="#32770")
    save_native.wait("visible", timeout=8)
    modern = Desktop(backend="uia").window(handle=save_native.handle)
    field = modern.child_window(auto_id="1001", control_type="Edit", title="File name:")
    field.iface_value.SetValue(str(target))
    assert field.get_value() == str(target)
    save_native.child_window(control_id=1, class_name="Button").click_input()
    save_native.wait_not("visible", timeout=8)
    end = time.monotonic() + 8
    while not target.exists() and time.monotonic() < end: time.sleep(0.1)
    assert target.exists(), target
    raw = target.read_bytes()
    assert raw.startswith((b"\xff\xfe", b"\xfe\xff"))
    text = raw.decode("utf-16")
    values = {line.split("=", 1)[0]: line.split("=", 1)[1].split("||", 1)[0]
              for line in text.splitlines() if line.startswith("Inp") and "=" in line}
    assert len(values) == 77, (symbol, len(values))
    return target, values

if __name__ == "__main__":
    main, mdi, charts = windows()
    assert not [d for d in Application(backend="win32").connect(handle=main).windows()
                if d.class_name() == "#32770" and d.is_visible()], "Unexpected existing dialog"
    app = Application(backend="win32").connect(handle=main)
    results = {}
    for symbol, title in EXPECTED.items():
        candidates = [h for h, name in charts if name == title]
        assert candidates, (symbol, title)
        hwnd = candidates[0]
        win32gui.SendMessage(mdi, win32con.WM_MDIACTIVATE, hwnd, 0)
        app.window(handle=main).set_focus()
        win32gui.PostMessage(main, win32con.WM_KEYDOWN, win32con.VK_F7, 0)
        win32gui.PostMessage(main, win32con.WM_KEYUP, win32con.VK_F7, 0)
        found = get_dialog(app, symbol)
        assert len(found) == 1, (symbol, [(d.handle, d.window_text()) for d in found])
        assert found[0].window_text().startswith("ORB_EA 1.03 "), found[0].window_text()
        dialog = app.window(handle=found[0].handle)
        target, values = save_inputs(dialog, symbol)
        dialog.set_focus()
        dialog.child_window(control_id=2, class_name="Button").click_input()
        dialog.wait_not("visible", timeout=8)
        results[symbol] = {"chart": title, "file": str(target), "input_count": len(values),
                           "magic": values["InpMagic"], "risk": values["InpRiskPercent"],
                           "ema_filter": values["InpEMAFilter"], "daily_limit": values["InpMaxDailyLoss"],
                           "entry_cap": values["InpMaxTrades"], "signal_tf": values["InpSignalTF"],
                           "hold_to_sl": values.get("InpHoldLosingToSL")}
    (OUT / "live_inputs_summary.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
