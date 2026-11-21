"""Restore the explicitly approved frozen ORB demo configuration."""
from pathlib import Path
from decimal import Decimal, InvalidOperation
import json, re, sys, time
import win32gui, win32con, win32process
from pywinauto import Application, Desktop

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "checks/risk_study"))
import study

BEFORE = json.loads((OUT / "before.json").read_text(encoding="utf-8"))
LIVE_EXPERTS = study.LIVE / "MQL5/Experts"
VERIFIED = ROOT / "checks/logging_build/attempt_2/verified_build"
SETTINGS = ROOT / "checks/demo_package/settings"
PRESETS = {
    "EURUSD": SETTINGS / "ORB_EURUSD_DEMO.set",
    "GBPUSD": SETTINGS / "ORB_GBPUSD_DEMO.set",
    "USDJPY": SETTINGS / "ORB_USDJPY_DEMO.set",
}
CHARTS = {
    "EURUSD": {"title": "EURUSD,M5", "hwnd": 132174, "magic": "26021201"},
    "GBPUSD": {"title": "GBPUSD,M5", "hwnd": 197712, "magic": "26021202"},
    "USDJPY": {"title": "USDJPY,M5", "hwnd": 132146, "magic": "26021203"},
}
EXPECTED_HASHES = {
    "ORB_EA.ex5": ("4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27", 140802),
    "ORB_EA.mq5": ("1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837", 59769),
}


def parse_set(path):
    raw = path.read_bytes()
    if not raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise RuntimeError(f"Unexpected .set encoding: {path}")
    return {
        line.split("=", 1)[0]: line.split("=", 1)[1].split("||", 1)[0]
        for line in raw.decode("utf-16").splitlines()
        if line.startswith("Inp") and "=" in line
    }


def numeric_equal(a, b):
    try:
        return Decimal(a) == Decimal(b)
    except (InvalidOperation, TypeError):
        return a == b


def assert_values(actual, expected, label):
    diffs = {
        k: (expected.get(k), actual.get(k))
        for k in expected.keys() | actual.keys()
        if not numeric_equal(expected.get(k), actual.get(k))
    }
    if diffs:
        raise RuntimeError(f"Input mismatch {label}: {diffs}")


def account():
    import MetaTrader5 as mt5
    if not mt5.initialize(path=str(study.PLATFORM / "terminal64.exe"), timeout=7000):
        raise RuntimeError(f"MT5 readback unavailable: {mt5.last_error()}")
    try:
        a, t = mt5.account_info(), mt5.terminal_info()
        p, o = mt5.positions_get(), mt5.orders_get()
        if a is None or t is None or p is None or o is None:
            raise RuntimeError("Account state unavailable")
        if (a.login != 5636781 or a.server != "Headway-Demo" or a.trade_mode != 0 or
                a.currency != "USD" or not t.connected):
            raise RuntimeError("Wrong or disconnected demo account")
        if p or o:
            raise RuntimeError("Account is no longer flat")
        return {
            "login": a.login, "server": a.server, "equity": a.equity,
            "balance": a.balance, "connected": t.connected,
            "algo_allowed": t.trade_allowed, "positions": len(p), "orders": len(o),
        }
    finally:
        mt5.shutdown()


def dialogs():
    return [APP.window(handle=d.handle) for d in APP.windows()
            if d.class_name() == "#32770" and d.is_visible() and d.is_enabled()]


def wait_dialog(title=None, symbol=None, timeout=12):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        found = [d for d in dialogs()
                 if (title is None or d.window_text() == title)
                 and (symbol is None or f"({symbol}," in d.window_text())]
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            raise RuntimeError(f"Ambiguous dialog: {[(d.handle, d.window_text()) for d in found]}")
        time.sleep(0.12)
    raise RuntimeError(f"Expected dialog missing: {[(d.handle, d.window_text()) for d in dialogs()]}")


def activate(symbol):
    c = CHARTS[symbol]
    if not win32gui.IsWindow(c["hwnd"]) or win32gui.GetWindowText(c["hwnd"]) != c["title"]:
        raise RuntimeError(f"Target chart changed: {symbol}")
    win32gui.SendMessage(MDI, win32con.WM_MDIACTIVATE, c["hwnd"], 0)
    MAIN.set_focus()


def native_values(dialog, path):
    if path.exists():
        raise RuntimeError(f"Will not overwrite input evidence: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    dialog.child_window(class_name="SysTabControl32").select("Inputs")
    dialog.set_focus()
    dialog.child_window(control_id=10324, class_name="Button").click_input()
    save = wait_dialog(title="Save As")
    file_dialog = Desktop(backend="uia").window(handle=save.handle)
    field = file_dialog.child_window(auto_id="1001", control_type="Edit", title="File name:")
    field.iface_value.SetValue(str(path.resolve()))
    if field.get_value() != str(path.resolve()):
        raise RuntimeError("Could not set input export path")
    save.child_window(control_id=1, class_name="Button").click_input()
    save.wait_not("visible", timeout=10)
    end = time.monotonic() + 10
    while not path.exists() and time.monotonic() < end:
        time.sleep(0.1)
    if not path.exists():
        raise RuntimeError(f"Missing native input export: {path}")
    return parse_set(path)


def show_navigator():
    frames = []
    def top(hwnd, _):
        if (win32process.GetWindowThreadProcessId(hwnd)[1] == BEFORE["terminal_pid"] and
                win32gui.GetWindowText(hwnd) == "Navigator" and
                "MiniFrame" in win32gui.GetClassName(hwnd)):
            frames.append(hwnd)
    win32gui.EnumWindows(top, None)
    if len(frames) != 1:
        raise RuntimeError(f"Expected one Navigator frame: {frames}")
    frame = frames[0]
    children = []
    win32gui.EnumChildWindows(frame, lambda h, a: a.append(h), children)
    trees = [h for h in children if win32gui.GetClassName(h) == "SysTreeView32"]
    bars = [h for h in children if "ControlBar" in win32gui.GetClassName(h)]
    if len(trees) != 1 or len(bars) != 1:
        raise RuntimeError("Navigator tree/control bar not unique")
    handles = (frame, bars[0], trees[0])
    visible = tuple(bool(win32gui.IsWindowVisible(h)) for h in handles)
    for h in handles:
        if not win32gui.IsWindowVisible(h):
            win32gui.ShowWindow(h, win32con.SW_SHOW)
    for h in handles:
        win32gui.UpdateWindow(h)
    if not win32gui.IsWindowVisible(trees[0]):
        raise RuntimeError("Navigator tree remained hidden")
    return APP.window(handle=frame), APP.window(handle=trees[0]).wrapper_object(), handles, visible


def restore_navigator(handles, visible):
    for h, was_visible in zip(handles, visible):
        if win32gui.IsWindow(h):
            win32gui.ShowWindow(h, win32con.SW_SHOW if was_visible else win32con.SW_HIDE)


def attach(symbol, tree, expected, permission):
    account_state = account()
    if account_state["algo_allowed"]:
        raise RuntimeError("Algo Trading became enabled during restoration")
    activate(symbol)
    node = tree.get_item(["MetaTrader 5", "Expert Advisors", "ORB_EA"])
    node.ensure_visible()
    node.click_input(double=True)
    end = time.monotonic() + 12
    d = None
    while time.monotonic() < end:
        candidates = dialogs()
        confirms = [x for x in candidates if x.window_text() == "MetaTrader 5"]
        properties = [x for x in candidates
                      if x.window_text().startswith(f"ORB_EA 1.00 ({CHARTS[symbol]['title']}")]
        if len(confirms) > 1 or len(properties) > 1:
            raise RuntimeError("Ambiguous attach dialog")
        if confirms:
            confirm = confirms[0]
            message = confirm.child_window(control_id=65535, class_name="Static").window_text()
            if CHARTS[symbol]["title"] not in message:
                raise RuntimeError(f"Wrong target chart confirmation: {message}")
            confirm.child_window(control_id=6, class_name="Button").click_input()
            d = wait_dialog(symbol=symbol)
            break
        if properties:
            # Some terminal builds open the EA properties immediately without
            # a separate attach confirmation prompt.
            d = properties[0]
            break
        time.sleep(0.12)
    if d is None:
        raise RuntimeError("Neither attach confirmation nor EA properties dialog appeared")
    if not d.window_text().startswith(f"ORB_EA 1.00 ({CHARTS[symbol]['title']}"):
        d.child_window(control_id=2, class_name="Button").click_input()
        raise RuntimeError(f"Frozen binary version not loaded: {d.window_text()}")

    d.child_window(class_name="SysTabControl32").select("Inputs")
    d.child_window(control_id=10322, class_name="Button").click_input()
    opened = wait_dialog(title="Open")
    opened.child_window(control_id=1148, class_name="Edit").set_edit_text(str(PRESETS[symbol].resolve()))
    opened.child_window(control_id=1, class_name="Button").click_input()
    opened.wait_not("visible", timeout=10)

    loaded = native_values(d, OUT / "settings" / f"{symbol}_loaded_before_apply.set")
    if len(loaded) != 76:
        raise RuntimeError(f"Expected exactly 76 preset inputs for {symbol}; got {len(loaded)}")
    assert_values(loaded, expected, symbol + " pre-apply")
    if loaded.get("InpMagic") != CHARTS[symbol]["magic"]:
        raise RuntimeError(f"Wrong magic for {symbol}")

    d.child_window(class_name="SysTabControl32").select("Common")
    common = d.child_window(control_id=10318, class_name="Button")
    if common.get_check_state() != permission:
        if permission:
            common.check()
        else:
            common.uncheck()
    if common.get_check_state() != permission:
        raise RuntimeError(f"Chart Algo permission did not preserve for {symbol}")
    d.child_window(control_id=1, class_name="Button").click_input()
    d.wait_not("visible", timeout=10)
    time.sleep(0.5)

    activate(symbol)
    win32gui.PostMessage(MAIN.handle, win32con.WM_KEYDOWN, win32con.VK_F7, 0)
    win32gui.PostMessage(MAIN.handle, win32con.WM_KEYUP, win32con.VK_F7, 0)
    verify = wait_dialog(symbol=symbol)
    if not verify.window_text().startswith(f"ORB_EA 1.00 ({CHARTS[symbol]['title']}"):
        raise RuntimeError(f"Wrong EA after apply: {verify.window_text()}")
    after = native_values(verify, OUT / "settings" / f"{symbol}_after.set")
    if len(after) != 76:
        raise RuntimeError(f"Expected exactly 76 applied inputs for {symbol}; got {len(after)}")
    assert_values(after, expected, symbol + " after apply")
    verify.child_window(control_id=2, class_name="Button").click_input()
    verify.wait_not("visible", timeout=10)
    return {
        "chart": CHARTS[symbol]["title"], "magic": after["InpMagic"],
        "input_count": len(after), "preset_match": True,
        "ema_filter": after["InpEMAFilter"], "risk_percent": after["InpRiskPercent"],
        "daily_limit": after["InpMaxDailyLoss"], "entry_cap": after["InpMaxTrades"],
        "streak_halt": after["InpMaxConsecutiveLosses"], "signal_tf": after["InpSignalTF"],
        "start_server": after["InpStartA"], "broker_offset": after["InpBrokerUTCMinutes"],
        "broker_dst": after["InpBrokerDST"], "verbosity": after["InpVerbosity"],
        "chart_algo_permission": bool(permission),
    }


def main():
    global APP, MAIN, MDI
    if any(d.is_visible() for d in Desktop(backend="win32").windows() if d.class_name() == "#32770"):
        raise RuntimeError("Unexpected open dialog")
    state = account()
    if state["algo_allowed"]:
        raise RuntimeError("Algo Trading must remain off until step 7 is verified")
    if state["positions"] or state["orders"]:
        raise RuntimeError("Account is not flat")
    if study.digest(LIVE_EXPERTS / "ORB_EA.ex5") != EXPECTED_HASHES["ORB_EA.ex5"][0]:
        raise RuntimeError("Frozen executable hash mismatch")
    if study.digest(LIVE_EXPERTS / "ORB_EA.mq5") != EXPECTED_HASHES["ORB_EA.mq5"][0]:
        raise RuntimeError("Frozen source hash mismatch")
    for name, (sha, size) in EXPECTED_HASHES.items():
        source = VERIFIED / name
        if source.stat().st_size != size or study.digest(source) != sha:
            raise RuntimeError("Verified source package changed: " + name)
    for symbol, preset in PRESETS.items():
        expected = parse_set(preset)
        if len(expected) != 76:
            raise RuntimeError(f"Preset count mismatch for {symbol}: {len(expected)}")
        if expected["InpMagic"] != CHARTS[symbol]["magic"]:
            raise RuntimeError(f"Preset magic mismatch for {symbol}")

    pid = BEFORE["terminal_pid"]
    APP = Application(backend="win32").connect(process=pid)
    MAIN = APP.window(class_name="MetaQuotes::MetaTrader::5.00")
    if not MAIN.window_text().startswith("5636781 - Headway-Demo"):
        raise RuntimeError("Wrong terminal")
    if win32process.GetWindowThreadProcessId(MAIN.handle)[1] != pid:
        raise RuntimeError("Terminal PID changed")
    MDI = MAIN.child_window(class_name="MDIClient").handle
    original_active = win32gui.SendMessage(MDI, win32con.WM_MDIGETACTIVE, 0, 0)
    expected_by_symbol = {s: parse_set(p) for s, p in PRESETS.items()}

    for symbol, chart in CHARTS.items():
        if not win32gui.IsWindow(chart["hwnd"]) or win32gui.GetWindowText(chart["hwnd"]) != chart["title"]:
            raise RuntimeError(f"Chart timeframe/handle mismatch: {symbol}")
    # USDJPY was explicitly changed from H1 to M5 before this script.
    nav, tree, nav_handles, nav_visible = show_navigator()
    try:
        try:
            tree.get_item(["MetaTrader 5", "Expert Advisors", "ORB_EA"])
        except Exception as exc:
            raise RuntimeError("Frozen EA node unavailable in Navigator; no attach attempted") from exc
        progress = {}
        for symbol in ("EURUSD", "GBPUSD", "USDJPY"):
            permission = bool(BEFORE["charts"][symbol]["allow_algo_trading"])
            progress[symbol] = attach(symbol, tree, expected_by_symbol[symbol], permission)
            (OUT / "attach_progress.json").write_text(json.dumps(progress, indent=2) + "\n", encoding="utf-8")
    finally:
        restore_navigator(nav_handles, nav_visible)
        if win32gui.IsWindow(original_active):
            win32gui.SendMessage(MDI, win32con.WM_MDIACTIVATE, original_active, 0)
    result = {
        "completed_utc": study.stamp(), "terminal_pid": pid,
        "algo_trading_remains_off": True, "account_after_attach": account(),
        "charts": progress, "orders_sent": False,
        "frozen_ex5_sha256": study.digest(LIVE_EXPERTS / "ORB_EA.ex5"),
        "frozen_mq5_sha256": study.digest(LIVE_EXPERTS / "ORB_EA.mq5"),
    }
    (OUT / "attach_verified.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
