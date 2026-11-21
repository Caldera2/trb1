"""Sequential native MT5 /config launches and journal/report collection. No trading API calls."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import re
import subprocess
import sys
import time
import psutil

ROOT = Path(__file__).resolve().parent
EXE = r"C:\Program Files\MetaTrader 5\terminal64.exe"
DATA = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
AGENT = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Tester\D0E8209F77C8CF37AD8BF550E51FF075\Agent-127.0.0.1-3000\logs")

def process():
    return next((p for p in psutil.process_iter(["name"]) if p.info["name"] == "terminal64.exe"), None)

def connect():
    from pywinauto import Application
    import pyautogui
    app = Application(backend="win32").connect(path=EXE)
    main = app.window(class_name="MetaQuotes::MetaTrader::5.00")
    try:
        main.set_focus()
    except Exception:
        pyautogui.press("alt")
        main.set_focus()
    return app, main

def paths():
    today = datetime.now().strftime("%Y%m%d") + ".log"
    return {"agent": AGENT/today, "tester": DATA/"Tester/logs"/today}

def logs(folder):
    offset = json.loads((folder/"run_offsets.json").read_text())
    result={}
    for key,value in offset.items():
        first=Path(value["path"])
        parts=[]
        for path in sorted(first.parent.glob("*.log")):
            if path.name<first.name:continue
            raw=path.read_bytes()[value["offset"] if path==first else 0:]
            parts.append(raw.decode("utf-16-le",errors="replace").lstrip("\ufeff").replace("\r\n","\n"))
        result[key]="\n".join(parts)
    return result

def start(symbol, keep=True, recovery=False, history_retry=False):
    folder = ROOT/symbol
    assert not (folder/"run_offsets.json").exists() or (recovery and (folder/"cli_shutdown_attempt/run_offsets.json").exists()) or (history_retry and (folder/"attempt_1_preload_timeout/run_offsets.json").exists()), "Refuse to overwrite previous run"
    import MetaTrader5 as mt5
    assert mt5.initialize(path=EXE, timeout=10000), mt5.last_error()
    assert mt5.account_info().trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
    assert not mt5.positions_get() and not mt5.orders_get()
    mt5.shutdown()
    if process():
        app, main = connect()
        button = main.child_window(control_id=16790, class_name="Button")
        assert not button.exists() or button.window_text() != "Stop", "Tester is busy"
        proc = process()
        main.close()
        proc.wait(timeout=15)
    config = folder/f"tester_{symbol}.ini"
    if keep:
        config = folder/f"tester_{symbol}_used.ini"
        config.write_text((folder/f"tester_{symbol}.ini").read_text(encoding="utf-16").replace("ShutdownTerminal=1", "ShutdownTerminal=0"), encoding="utf-16")
    offsets = {key: {"path": str(path), "offset": path.stat().st_size if path.exists() else 0} for key, path in paths().items()}
    (folder/"run_offsets.json").write_text(json.dumps(offsets, indent=2))
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    proc = subprocess.Popen([EXE, f"/config:{config}"], startupinfo=startup)
    (folder/"launch.json").write_text(json.dumps({"command": [EXE,f"/config:{config}"], "pid": proc.pid,
        "started_UTC": datetime.now(timezone.utc).isoformat(), "shutdown_terminal": not keep}, indent=2))
    print(f"Launched {symbol}, PID {proc.pid}, installed EA, nonvisual real ticks", flush=True)

def status(symbol):
    folder = ROOT/symbol
    text = logs(folder)
    for key, value in text.items():
        print(key, "completed:", "Test passed" in value, "characters:", len(value))
        print("\n".join(value.splitlines()[-5:]))
    print("Terminal running:", bool(process()), "Native report:", (folder/f"{symbol}.htm").exists())
    if process():
        from pywinauto import Application
        app=Application(backend="win32").connect(path=EXE)
        main=app.window(class_name="MetaQuotes::MetaTrader::5.00")
        print("Native tester button:",main.child_window(control_id=16790,class_name="Button").window_text())

def export_native(folder, symbol):
    import pyautogui
    app, main = connect()
    main.restore()
    main.maximize()
    main.set_focus()
    tabs = next(t for t in main.descendants(class_name="SysTabControl32") if t.is_visible() and "Settings" in t.texts())
    tabs.select("Settings")
    time.sleep(.3)
    top = main.child_window(control_id=10485, class_name="ComboBox").rectangle().top
    if top > 250:
        pyautogui.moveTo(950, top-13)
        pyautogui.dragTo(950, 180, duration=.5)
        time.sleep(.3)
        top = main.child_window(control_id=10485, class_name="ComboBox").rectangle().top
    tabs.select("Backtest")
    time.sleep(.3)
    pyautogui.press("escape", presses=2, interval=.1)
    x, y = 650, top+80
    pyautogui.click(x, y, button="right")
    time.sleep(.25)
    pyautogui.moveTo(x+124, y+215, duration=.15)
    time.sleep(.5)
    pyautogui.click(x+299, y+245)
    dialog = app.window(title_re="Save.*", class_name="#32770")
    dialog.wait("visible", timeout=5)
    target = folder/f"{symbol}.htm"
    assert not target.exists()
    dialog.child_window(control_id=1001, class_name="Edit").set_edit_text(str(target))
    dialog.child_window(control_id=1, class_name="Button").click_input()
    end = time.monotonic()+8
    while not target.exists() and time.monotonic()<end:
        time.sleep(.2)
    assert target.exists(), "Missing native report"
    pyautogui.screenshot().save(str(folder/"native_result_screen.png"))

def capture(symbol):
    folder = ROOT/symbol
    text = logs(folder)
    assert "Test passed" in text["agent"], "Run has not completed successfully"
    for key, value in text.items():
        (folder/f"{key}.log").write_text(value, encoding="utf-8")
    (folder/"EA_Journal.txt").write_text("\n".join(line for line in text["agent"].splitlines() if f"\tORB_EA ({symbol},M5)\t" in line)+"\n", encoding="utf-8")
    target = folder/f"{symbol}.htm"
    if not target.exists():
        if not process():
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0
            subprocess.Popen([EXE], startupinfo=startup)
            time.sleep(5)
        export_native(folder, symbol)
        if not (folder/"report_collection.txt").exists():
            launch=json.loads((folder/'launch.json').read_text())
            (folder/"report_collection.txt").write_text(f"Completed tester run via {launch.get('method','CLI /config launch')}. ShutdownTerminal=0 retained results for native Backtest HTML export. See launch.json for actual launch method. No source change.\n")
    print("Captured", symbol, "native report and full journals", flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["start","status","capture","run"])
    p.add_argument("symbol")
    p.add_argument("--keep", action="store_true")
    p.add_argument("--recover-report", action="store_true")
    a = p.parse_args()
    if a.action == "start": start(a.symbol, True, a.recover_report)
    elif a.action == "status": status(a.symbol)
    elif a.action == "capture": capture(a.symbol)
    else:
        start(a.symbol, True, a.recover_report)
        deadline = time.monotonic()+7200
        while time.monotonic()<deadline:
            if "Test passed" in logs(ROOT/a.symbol)["agent"]:
                time.sleep(2)
                capture(a.symbol)
                return
            time.sleep(2)
        raise RuntimeError("Run timeout; preserve logs and inspect manually")

if __name__ == "__main__": main()
