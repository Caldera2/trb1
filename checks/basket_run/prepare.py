"""Freeze inputs/build and collect read-only Headway symbol metadata."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import time
import MetaTrader5 as mt5

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent
EXE = r"C:\Program Files\MetaTrader 5\terminal64.exe"
SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD", "ETHUSD", "SOLUSD"]

def main():
    assert not (ROOT/"environment_before.json").exists(), "Use a new dated output folder; do not overwrite a completed basket"
    assert mt5.initialize(path=EXE, timeout=10000), mt5.last_error()
    terminal = mt5.terminal_info()._asdict()
    data = Path(terminal["data_path"])
    account = mt5.account_info()._asdict()
    assert account["trade_mode"] == mt5.ACCOUNT_TRADE_MODE_DEMO
    assert not mt5.positions_get() and not mt5.orders_get(), "Do not restart a terminal managing exposure"
    original = json.loads((PROJECT / "checks/eurusd/final_build_manifest.json").read_text())
    folders = {"ORB_EA.mq5": "Experts", "ORB_EA.ex5": "Experts", "ORB_Common.mqh": "Include",
               "ORB_Range_Check.mq5": "Scripts", "ORB_Range_Check.ex5": "Scripts"}
    manifest = {}
    for name, folder in folders.items():
        path = data / "MQL5" / folder / name
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        assert sha == original[name] == hashlib.sha256((PROJECT/name).read_bytes()).hexdigest(), name
        stat = path.stat()
        manifest[name] = {"path": str(path), "size": stat.st_size, "modified_UTC": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                          "sha256": sha, "matches_validated_build_and_current_source": True}
    preset = (PROJECT/"checks/eurusd/EURUSD_risk_default_verbose.set").read_text(encoding="utf-16")
    assert len(preset.splitlines()) == 76
    selected = {}
    for symbol in SYMBOLS:
        selected[symbol] = mt5.symbol_select(symbol, True) if mt5.symbol_info(symbol) else False
    time.sleep(2)
    specs = {}
    for i, symbol in enumerate(SYMBOLS, 1):
        folder = ROOT/symbol
        folder.mkdir(exist_ok=True)
        spec = mt5.symbol_info(symbol)
        specs[symbol] = spec._asdict() if spec else None
        (folder/"symbol_specification.json").write_text(json.dumps({"symbol": symbol, "selected_in_Market_Watch": selected[symbol], "specification": specs[symbol]}, indent=2))
        name = f"basket_{symbol}.set"
        text = preset.replace("InpMagic=26021001", f"InpMagic={26021100+i}")
        (folder/name).write_text(text, encoding="utf-16")
        (data/"MQL5/Profiles/Tester"/name).write_text(text, encoding="utf-16")
        config = f"""[Tester]
Expert=ORB_EA.ex5
ExpertParameters={name}
Symbol={symbol}
Period=M5
Model=4
ExecutionMode=0
Optimization=0
FromDate=2026.07.22
ToDate=2026.10.21
ForwardMode=0
Deposit=993
Currency=USD
Leverage=1:1000
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Report={folder/symbol}
ReplaceReport=0
ShutdownTerminal=1
"""
        (folder/f"tester_{symbol}.ini").write_text(config, encoding="utf-16")
    record = {"captured_UTC": datetime.now(timezone.utc).isoformat(), "terminal": terminal,
              "account_before": {k: account[k] for k in ("login","server","balance","equity","currency","leverage","trade_mode")},
              "open_positions": 0, "pending_orders": 0, "build_manifest": manifest, "symbols": specs,
              "scope": "Run-only prompt takes precedence: production source, defaults and installed binary frozen; optional portfolio guards reviewed, not implemented.",
              "date_semantics": "Broker wall-clock labels; ToDate 2026.10.21 excludes Oct21 and includes all Oct20."}
    (ROOT/"environment_before.json").write_text(json.dumps(record, indent=2))
    mt5.shutdown()
    batch = '@echo off\r\ncd /d "%~dp0"\r\n'
    for symbol in SYMBOLS:
        batch += f'python run_control.py run {symbol}\r\nif errorlevel 1 exit /b 1\r\n'
    (ROOT/"run_all.bat").write_text(batch)
    print(json.dumps({s: {k: specs[s][k] for k in ("visible","trade_mode","digits","point","trade_contract_size","bid","ask")} if specs[s] else None for s in SYMBOLS}, indent=2))

if __name__ == "__main__":
    main()
