from pathlib import Path
from decimal import Decimal,InvalidOperation
import datetime,difflib,hashlib,json,re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
def read(path):
    raw=path.read_bytes();return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
def params(path):
    return {k:v.split("||")[0] for line in read(path).splitlines() if line.startswith("Inp") and "=" in line for k,v in [line.split("=",1)]}
def same(a,b):
    try:return Decimal(a)==Decimal(b)
    except InvalidOperation:return a.lower()==b.lower()
def info(path):
    return {"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}
old=read(HERE/"before/ORB_EA.mq5");new=read(ROOT/"ORB_EA.mq5")
(HERE/"source.diff").write_text("".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="before/ORB_EA.mq5",tofile="ORB_EA.mq5")),encoding="utf-8")
old_inputs=re.findall(r"^input (?!group).*",old,re.M);new_inputs=re.findall(r"^input (?!group).*",new,re.M)
assert len(old_inputs)==len(new_inputs)==77
assert [x for x in old_inputs if "InpMaxTrades=" not in x]==[x for x in new_inputs if "InpMaxTrades=" not in x]
review=[]
for symbol,magic in (("EURUSD",26021201),("GBPUSD",26021202),("USDJPY",26021203)):
    before=params(HERE/f"{symbol}_before.set");after=params(HERE/f"{symbol}_after.set")
    assert len(before)==len(after)==77 and before.keys()==after.keys()
    changes=[{"input":k,"before":before[k],"after":after[k]} for k in before if not same(before[k],after[k])]
    assert len(changes)==1 and changes[0]["input"]=="InpMaxTrades",(symbol,changes)
    assert int(before["InpMaxTrades"])==1 and int(after["InpMaxTrades"])==0
    assert Decimal(after["InpRiskPercent"])==5 and Decimal(after["InpMaxDailyLoss"])==0
    assert int(after["InpMagic"])==magic and after["InpHoldLosingToSL"]=="true"
    assert int(after["InpMaxConsecutiveLosses"])==3
    review.append({"symbol":symbol,"magic":magic,"changes":changes,"unchanged_inputs":76,
                   "risk_percent":5,"daily_equity_limit":0,"hold_losing_to_sl":True,"consecutive_loss_limit":3})
for name in ("ORB_EA.mq5","ORB_EA.ex5"):
    assert info(ROOT/name)["sha256"]==info(DATA/"MQL5/Experts"/name)["sha256"]
for name in ("ORB_EA.compile.log","ORB_Unlimited_Test.compile.log"):
    assert "Result: 0 errors, 0 warnings," in read(HERE/name)
result=read(DATA/"MQL5/Files/ORB_Unlimited_Test.txt")
assert "checks=22 failures=0 native_order_requests=0" in result
(HERE/"unit_result.txt").write_text(result,encoding="utf-8")
before=read(HERE/"before_runtime.txt");after=read(HERE/"after_runtime.txt")
assert "balance=925.51 equity=925.51 positions=0 orders=0" in before
assert "balance=925.51 equity=925.51 positions=0 orders=0" in after
assert after.count("halt_present=true halt=0 cause_present=true cause=0")==3
assert after.count("expert=ORB_EA")==3 and after.count("expert=Equity_Logger")==1
journal=read(DATA/"MQL5/Logs/20261111.log")
(HERE/"test_lines.txt").write_text("\n".join(line for line in journal.splitlines() if "ORB_Unlimited_Test" in line)+"\n",encoding="utf-8")
(HERE/"initialization_lines.txt").write_text("\n".join(line for line in journal.splitlines()
    if any(f"/ {m}]" in line for m in (26021201,26021202,26021203)) and
       ("Session entry count:" in line or "Initialized:" in line or "Daily equity loss limit:" in line))+"\n",encoding="utf-8")
manifest={"captured_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"version":"1.03",
          "installed_binary":info(DATA/"MQL5/Experts/ORB_EA.ex5"),"installed_source":info(DATA/"MQL5/Experts/ORB_EA.mq5"),
          "previous_binary":info(HERE/"before/ORB_EA.ex5"),"input_review":review,"input_comparisons":231,
          "changed_inputs":3,"unchanged_inputs":228,"unit_checks":22,"unit_failures":0,
          "unit_native_order_requests":0,"one_position_per_symbol":True,"fresh_signal_per_bar":True,
          "uncertain_order_session_latch":"U plus session tag; preserved independently of unlimited count",
          "legacy_unconfirmed_reservations":"blocked until history reconciles",
          "historical_profitability_regression":"not run for intentional strategy change"}
(HERE/"build_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"verified":True,"version":"1.03","unlimited_runtime_pairs":3,"risk_percent":5,
                  "unit_checks":22,"unit_failures":0,"binary_sha256":manifest["installed_binary"]["sha256"]}))
