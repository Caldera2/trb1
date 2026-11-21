"""Offline forex-only overlap checkpoint; final basket analysis uses quote-aligned times."""
from pathlib import Path
import csv
import json
from collections import defaultdict

root=Path(__file__).resolve().parent
events=[]
for symbol in ["EURUSD","GBPUSD","USDJPY"]:
    for row in csv.DictReader((root/symbol/"trade_audit.csv").open()):
        row["symbol"]=symbol
        events.extend([(row["entry_time"],1,row),(row["exit_time"],0,row)])
active={};days=set();peak={"risk_USD":0}
for tm,kind,r in sorted(events,key=lambda x:(x[0],x[1],x[2]["symbol"])):
    key=r["symbol"]+":"+r["entry_order"]
    if kind:active[key]=r
    else:active.pop(key)
    risk=sum(float(x["actual_initial_SL_risk_USD"]) for x in active.values())
    if len(active)>=2:days.add(tm[:10])
    if risk>peak["risk_USD"]:peak={"risk_USD":risk,"percent_of_993":risk/993*100,"broker_time":tm,"symbols":[x["symbol"] for x in active.values()]}
result={"scope":"FOREX ONLY, preliminary, native second-resolution times; final combined report includes all requested symbols and quote matching.","trades":len(events)//2,"concurrent_dates":sorted(days),"peak_original_SL_risk":peak}
(root/"preliminary_forex_exposure.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
