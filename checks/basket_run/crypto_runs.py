"""Bounded retry for native history preload failures; never export a stale Backtest."""
from pathlib import Path
from datetime import datetime,timezone
import json
import shutil
import time
import run_control as control
from audit_symbol import audit,export

def idle():
    from pywinauto import Application
    if not control.process():return True
    app=Application(backend="win32").connect(path=control.EXE)
    main=app.window(class_name="MetaQuotes::MetaTrader::5.00")
    return main.child_window(control_id=16790,class_name="Button").window_text()=="Start"

def archive_failure(symbol,attempt):
    folder=control.ROOT/symbol
    dest=folder/f"attempt_{attempt}_preload_timeout"
    dest.mkdir(exist_ok=False)
    app,main=control.connect()
    assert idle(),"Do not stop an active tester"
    main.capture_as_image().save(str(dest/"tester_Journal.png"))
    import MetaTrader5 as m
    assert m.initialize(path=control.EXE,timeout=10000),m.last_error()
    assert not m.positions_get() and not m.orders_get(),"Do not close a terminal managing exposure"
    m.shutdown()
    proc=control.process()
    main.close();proc.wait(timeout=15)
    text=control.logs(folder)
    for key,value in text.items():(dest/f"{key}.log").write_text(value,encoding="utf-8")
    for filename in ("run_offsets.json","launch.json",f"tester_{symbol}_used.ini",f"basket_{symbol}.set"):
        shutil.copy2(folder/filename,dest/filename)
    full="\n".join(text.values())
    data_failure=any(s in full.lower() for s in ("no history data","history stopped due to timeout","history data not found"))
    record={"symbol":symbol,"attempt":attempt,"collected_UTC":datetime.now(timezone.utc).isoformat(),
        "status":"HISTORY_PRELOAD_FAILED" if data_failure else "UNEXPECTED_TEST_FAILURE",
        "EA_initialized":f"ORB [{symbol} /" in full,"native_report_exists":False,
        "reason_lines":[line for line in full.splitlines() if any(s in line.lower() for s in ("timeout","no history","stop testing","failed","error"))]}
    (dest/"attempt_failure.json").write_text(json.dumps(record,indent=2))
    (dest/"README.md").write_text("The native history preload failed before a completed test. No HTML/Orders/Deals result exists for this attempt. The Backtest tab still displayed the previous successful symbol, so it was not exported. Closing the idle terminal flushed the native tester log. No EA/source/input change was made.\n")
    print(symbol,"failed attempt",attempt,json.dumps(record),flush=True)
    assert data_failure,"Unexpected tester failure: stop and inspect; do not change EA"
    return record

def wait_result(symbol):
    started=time.monotonic();notice=0;idle_since=None
    while time.monotonic()-started<7200:
        data=control.logs(control.ROOT/symbol)
        if "Test passed" in data["agent"]:return True
        elapsed=time.monotonic()-started
        if elapsed>30 and idle():
            idle_since=idle_since or time.monotonic()
            if time.monotonic()-idle_since>8:return False
        else:idle_since=None
        if elapsed>notice+45:
            notice=elapsed
            print(symbol,"native test pending",round(elapsed),"seconds",flush=True)
        time.sleep(3)
    raise RuntimeError("Native test timed out; preserve active state")

def exclude(symbol,record):
    folder=control.ROOT/symbol
    # These are empty evidence containers, not a zero-trade successful backtest.
    from audit_symbol import load
    import csv
    for name in ("orders.csv","deals.csv"):
        with (control.ROOT/"EURUSD"/name).open() as file:header=next(csv.reader(file))
        export(folder/name,[],header)
    export(folder/"trade_audit.csv",[],["symbol","entry_time","exit_time","actual_initial_SL_risk_USD"])
    export(folder/"sample_trades.csv",[],["symbol","entry_time","exit_time"])
    (folder/"EA_Journal.txt").write_text("EA did not initialize in the failed preload attempts. See attempt folders for native tester logs.\n")
    for key in ("agent","tester"):
        (folder/f"{key}.log").write_text((folder/"attempt_2_preload_timeout"/f"{key}.log").read_text(),encoding="utf-8")
    summary={"symbol":symbol,"excluded":True,"exclusion_reason":"Two native M1-history preload attempts timed out before the EA could run; usable real-tick coverage could not be verified. This does not prove the broker has no history.",
        "trades":0,"completed_backtest":False,"mechanics_status":"EXCLUDED: history unavailable in this attempt","report_fields":{},"block_counts":{"EMA":0,"spread":0,"minimum_lot":0,"weekday":0,"other_filter":0},
        "lot_distribution":{},"execution_issues":[],"range_diagnostics":"NOT RUN: history unavailable","latest_failure":record}
    (folder/"audit_results.json").write_text(json.dumps(summary,indent=2))
    (folder/"EXCLUDED.md").write_text(summary["exclusion_reason"]+"\n\nNo native HTML report or simulated trade data exists. CSV files contain headers only. This is not a zero-trade strategy result. The exact symbol remains on the fixed basket list; no replacement was used.\n")
    print("EXCLUDED",symbol,flush=True)

for symbol in ["BTCUSD","ETHUSD","SOLUSD"]:
    if symbol!="BTCUSD":control.start(symbol,keep=True)
    success=wait_result(symbol)
    if not success:
        archive_failure(symbol,1)
        control.start(symbol,keep=True,history_retry=True)
        success=wait_result(symbol)
    if not success:
        record=archive_failure(symbol,2)
        exclude(symbol,record)
        continue
    time.sleep(1)
    control.capture(symbol)
    audit(symbol)
    print("AUDIT COMPLETE",symbol,flush=True)
