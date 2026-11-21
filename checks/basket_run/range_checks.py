"""Run the unchanged installed diagnostic and compare with each symbol's M1/M5 history."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import argparse
import json
import re
import time
import csv

ROOT=Path(__file__).resolve().parent
SYMBOLS=["EURUSD","GBPUSD","USDJPY","BTCUSD","ETHUSD","SOLUSD"]
LOG=Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Logs\20261021.log")
CASES=[(d,"ORB_SERVER","08:00","08:00") for d in ("2026-07-22","2026-08-20","2026-09-15","2026-10-20","2026-03-06","2026-03-09")]
CASES += [("2026-03-06","ORB_NEW_YORK","09:30","16:30"),("2026-03-09","ORB_NEW_YORK","09:30","15:30")]

def diagnostic_log():
    offset=int((ROOT/'diagnostic_experts_offset.txt').read_text())
    return '\n'.join(path.read_bytes()[offset if path==LOG else 0:].decode('utf-16-le').lstrip('\ufeff')
        for path in sorted(LOG.parent.glob('*.log')) if path.name>=LOG.name).replace('\r\n','\n')

def reference(symbols=SYMBOLS):
    import MetaTrader5 as m
    assert m.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe",timeout=10000),m.last_error()
    for symbol in symbols:
        folder=ROOT/symbol/"ranges"
        folder.mkdir(exist_ok=True)
        refs=[]
        for day,zone,local,server in CASES:
            start=datetime.fromisoformat(day+"T"+server).replace(tzinfo=timezone.utc)
            end=start+timedelta(minutes=30)
            case={"symbol":symbol,"date":day,"zone":zone,"local_start":local,"server_start":server,"server_end":end.strftime("%H:%M")}
            for tf,name in [(m.TIMEFRAME_M1,"M1"),(m.TIMEFRAME_M5,"M5")]:
                bars=m.copy_rates_range(symbol,tf,start,end-timedelta(seconds=1))
                rows=[] if bars is None else [{k:(int(b[k]) if k in ("time","tick_volume","spread","real_volume") else float(b[k])) for k in bars.dtype.names} for b in bars]
                with (folder/f"{day}_{zone}_{name}.csv").open("w",newline="") as file:
                    w=csv.DictWriter(file,fieldnames=["time","open","high","low","close","tick_volume","spread","real_volume"])
                    w.writeheader();w.writerows(rows)
                case[name]={"bars":len(rows),"high":max((b["high"] for b in rows),default=None),"low":min((b["low"] for b in rows),default=None)}
                if name=="M1":case["missing_M1_minutes"]=[(start+timedelta(minutes=i)).strftime("%H:%M") for i in range(30) if int((start+timedelta(minutes=i)).timestamp()) not in {b["time"] for b in rows}]
            refs.append(case)
        (folder/"reference.json").write_text(json.dumps(refs,indent=2))
        print(symbol,"range reference collected",flush=True)
    m.shutdown()

def edit(dialog,listing,row,value):
    listing.get_item(row,1).click_input(double=True)
    ctrls=[c for c in dialog.descendants(class_name="Edit") if c.is_visible()]
    assert len(ctrls)==1
    ctrls[0].set_edit_text(value)
    listing.get_item(4 if row!=4 else 5,0).click_input()

def run(symbols=SYMBOLS,while_downloading=False):
    from pywinauto import Application
    import pyautogui
    app=Application(backend="win32").connect(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
    main=app.window(class_name="MetaQuotes::MetaTrader::5.00")
    main.restore();main.maximize();main.set_focus()
    assert while_downloading or main.child_window(control_id=16790,class_name="Button").window_text()=="Start"
    nav=app.window(title="Navigator")
    if not nav.exists() or not nav.is_visible():main.type_keys("^n");time.sleep(.4)
    tree=nav.child_window(class_name="SysTreeView32").wrapper_object()
    offset_path=ROOT/"diagnostic_experts_offset.txt"
    if not offset_path.exists():offset_path.write_text(str(LOG.stat().st_size))
    offset=int(offset_path.read_text())
    for symbol in symbols:
        for case in json.loads((ROOT/symbol/"ranges/reference.json").read_text()):
            tree.get_item(["MetaTrader 5","Scripts","ORB_Range_Check"]).click_input(double=True)
            dialog=app.window(title_re=r"ORB_Range_Check 1\.00.*",class_name="#32770")
            dialog.wait("visible",timeout=5)
            dialog.child_window(class_name="SysTabControl32").select("Inputs")
            listing=dialog.child_window(control_id=10316,class_name="SysListView32").wrapper_object()
            edit(dialog,listing,0,symbol)
            listing.get_item(1,1).click_input(double=True)
            y,mo,d=map(int,case["date"].split("-"))
            dialog.child_window(control_id=104,class_name="SysDateTimePick32").set_time(year=y,month=mo,day=d,hour=0,minute=0,second=0)
            listing.get_item(2,1).click_input(double=True)
            next(c for c in dialog.descendants(class_name="ComboBox") if c.is_visible()).select(case["zone"])
            edit(dialog,listing,3,case["local_start"])
            edit(dialog,listing,4,"30")
            edit(dialog,listing,5,"120")
            listing.get_item(6,1).click_input(double=True)
            next(c for c in dialog.descendants(class_name="ComboBox") if c.is_visible()).select("ORB_DST_EU")
            listing.get_item(4,0).click_input()
            dialog.child_window(control_id=1,class_name="Button").click_input()
            time.sleep(6 if case["missing_M1_minutes"] else .6)
            print("Actual diagnostic:",symbol,case["date"],case["zone"],flush=True)
    time.sleep(2)
    (ROOT/"diagnostic_experts.log").write_text(diagnostic_log(),encoding="utf-8")
    pyautogui.screenshot().save(str(ROOT/"diagnostic_screen.png"))

def verify(symbols=SYMBOLS):
    text=diagnostic_log()
    (ROOT/"diagnostic_experts.log").write_text(text,encoding="utf-8")
    pattern=r"ORB (\w+) local date=(\d{8}) zone=(\w+) broker-standard=120 DST=ORB_DST_EU server \[([^,]+), ([^)]+)\) bars=(-?\d+)"
    found=list(re.finditer(pattern,text))
    all_results=[]
    for symbol in symbols:
        results=[]
        for ref in json.loads((ROOT/symbol/"ranges/reference.json").read_text()):
            match=next((x for x in reversed(found) if x[1]==symbol and x[2]==ref["date"].replace("-","") and x[3]==ref["zone"]),None)
            assert match,("missing diagnostic output",ref)
            nxt=next((x.start() for x in found if x.start()>match.start()),len(text))
            block=text[match.start():nxt]
            assert match[4]==ref["date"].replace("-",".")+" "+ref["server_start"]
            assert int(match[6])==ref["M1"]["bars"] or (int(match[6])<0 and ref["M1"]["bars"]==0)
            values=re.search(r"HIGH=([\d.]+) LOW=([\d.]+)",block)
            complete=not ref["missing_M1_minutes"] and ref["M1"]["high"] is not None and ref["M1"]["high"]>ref["M1"]["low"]>0
            if complete:
                assert values,(ref,block)
                assert abs(float(values[1])-ref["M1"]["high"])<1e-8 and abs(float(values[2])-ref["M1"]["low"])<1e-8
                assert ref["M1"]["high"]==ref["M5"]["high"] and ref["M1"]["low"]==ref["M5"]["low"]
            else:assert "ORB diagnostic FAILED:" in block
            results.append({**ref,"diagnostic_status":"MATCH" if complete else "EXPECTED DATA REJECTION","printed_high":float(values[1]) if values else None,"printed_low":float(values[2]) if values else None})
        (ROOT/symbol/"ranges/verified.json").write_text(json.dumps(results,indent=2))
        blocks=[text[x.start():found[i+1].start() if i+1<len(found) else len(text)] for i,x in enumerate(found) if x[1]==symbol]
        (ROOT/symbol/"ranges/diagnostic_experts.log").write_text("\n".join(blocks),encoding="utf-8")
        all_results+=results
        print(symbol,"diagnostics verified:",len(results),flush=True)
    (ROOT/"range_results.json").write_text(json.dumps(all_results,indent=2))

if __name__=="__main__":
    action=argparse.ArgumentParser();action.add_argument("action",choices=["reference","run","verify"])
    action.add_argument("--symbols",nargs="+",choices=SYMBOLS,default=SYMBOLS)
    action.add_argument("--while-downloading",action="store_true")
    args=action.parse_args()
    if args.action=="reference":reference(args.symbols)
    elif args.action=="run":run(args.symbols,args.while_downloading)
    else:verify(args.symbols)
