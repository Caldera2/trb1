"""Preserve a failed native preload without closing MT5 or exporting stale results."""
from datetime import datetime,timezone
from pathlib import Path
import csv
import json
import shutil
import sys
import run_control as c
from audit_symbol import export

symbol=sys.argv[1];attempt=int(sys.argv[2]);excluded="--exclude" in sys.argv
folder=c.ROOT/symbol
app,main=c.connect()
assert main.child_window(control_id=16790,class_name="Button").window_text()=="Start"
next(t for t in main.descendants(class_name='SysTabControl32') if t.is_visible() and 'Settings' in t.texts()).select('Journal')
texts=c.logs(folder)
full="\n".join(texts.values())
assert "Test passed" not in full
assert any(s in full.lower() for s in ("no history data","history stopped due to timeout","history ticks canceled")), "Read the native Journal; no known history failure in saved logs"
dest=folder/f"attempt_{attempt}_history_failure"
dest.mkdir(exist_ok=False)
for key,value in texts.items():(dest/f"{key}.log").write_text(value,encoding="utf-8")
for name in ("run_offsets.json","launch.json",f"tester_{symbol}_used.ini",f"basket_{symbol}.set"):
    shutil.copy2(folder/name,dest/name)
main.capture_as_image().save(str(dest/"native_Journal.png"))
record={"symbol":symbol,"attempt":attempt,"collected_UTC":datetime.now(timezone.utc).isoformat(),"completed_backtest":False,
    "EA_initialized":f"\tORB_EA ({symbol},M5)\t" in full,"status":"HISTORY_PRELOAD_FAILED",
    "reason_lines":[line for line in full.splitlines() if any(s in line.lower() for s in ("timeout","canceled","cancelled","no history","stop testing"))]}
assert not record["EA_initialized"],"EA ran: investigate separately rather than classifying as preload-only"
(dest/"attempt_failure.json").write_text(json.dumps(record,indent=2))
(dest/"README.md").write_text("History preparation failed before EA initialization. No completed native HTML/Orders/Deals result exists. The Backtest tab may retain the prior successful symbol and was deliberately not exported. This folder contains the actual attempted config/preset and complete available native log segment.\n")
if excluded:
    reason="Native history preparation did not provide usable real-tick data after the recorded attempts; the EA never initialized. This is a data-collection exclusion for this validation attempt, not proof that the broker has no historical data."
    for name in ("orders.csv","deals.csv"):
        with (c.ROOT/"EURUSD"/name).open() as file:header=next(csv.reader(file))
        export(folder/name,[],header)
    export(folder/"trade_audit.csv",[],["symbol","entry_time","exit_time","actual_initial_SL_risk_USD"])
    export(folder/"sample_trades.csv",[],["symbol","entry_time","exit_time"])
    for key,value in texts.items():(folder/f"{key}.log").write_text(value,encoding="utf-8")
    (folder/"EA_Journal.txt").write_text("No EA print lines: native history preparation failed before initialization. See attempted native tester logs.\n")
    summary={"symbol":symbol,"excluded":True,"exclusion_reason":reason,"completed_backtest":False,"trades":0,
        "mechanics_status":"EXCLUDED: real-tick history unavailable in this attempt","report_fields":{},
        "block_counts":{"EMA":0,"spread":0,"minimum_lot":0,"weekday":0,"other_filter":0},"lot_distribution":{},"execution_issues":[],"latest_failure":record}
    (folder/"audit_results.json").write_text(json.dumps(summary,indent=2))
    (folder/"EXCLUDED.md").write_text(reason+"\n\nNo native HTML report exists. CSV files contain headers only; these are not zero-trade strategy results. The exact symbol remains in the fixed basket and was not replaced. Current broker trade mode is also CLOSEONLY. See each attempt folder for timestamped native warnings.\n")
print(json.dumps(record,indent=2),flush=True)
