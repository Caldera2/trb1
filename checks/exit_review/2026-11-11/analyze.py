from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal
import csv,json
HERE=Path(__file__).resolve().parent
with (HERE/"native_deals.tsv").open(encoding="utf-16",newline="") as file:
    rows=list(csv.DictReader(file,delimiter="\t"))
owned={r["position"] for r in rows if r["entry"]=="DEAL_ENTRY_IN" and r["magic"] in ("26021201","26021202","26021203")}
groups=defaultdict(list)
for row in rows:
    if row["position"] in owned:groups[row["position"]].append(row)
positions=[]
for identifier,deals in groups.items():
    entries=[r for r in deals if r["entry"]=="DEAL_ENTRY_IN"]
    closes=[r for r in deals if r["entry"] in ("DEAL_ENTRY_OUT","DEAL_ENTRY_OUT_BY")]
    if not entries or not closes:continue
    entry=entries[0];last=closes[-1]
    net=sum(Decimal(row[key]) for row in deals for key in ("profit","commission","swap","fee"))
    positions.append({"position":identifier,"symbol":entry["symbol"],"side":entry["side"],"entry":entry["price"],
       "initial_SL":entry["order_SL"],"initial_TP":entry["order_TP"],"exit":last["price"],"closed_broker_time":last["broker_time"],
       "exit_deal":last["deal"],"reason":last["reason"],"comment":last["comment"],"net":str(net)})
tps=[r for r in positions if r["reason"]=="DEAL_REASON_TP"]
negative_tps=[r for r in tps if Decimal(r["net"])<0]
today=[r for r in positions if r["closed_broker_time"].startswith("2026.11.11")]
result={"account":5636781,"export_from_broker_date":"2026.10.24","reviewed_magics":[26021201,26021202,26021203],
        "closed_positions":len(positions),"closing_reasons":dict(Counter(r["reason"] for r in positions)),
        "tp_positions":tps,"negative_net_tp_positions":negative_tps,"today":today,
        "positions":positions,"net_includes":"all exported entry and exit profit, commission, swap and fee cash flows"}
(HERE/"findings.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"closed_positions":len(positions),"confirmed_tp_positions":len(tps),"negative_net_tp_positions":len(negative_tps),"today":today}))
