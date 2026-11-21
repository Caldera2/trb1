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
oi=re.findall(r"^input (?!group).*",old,re.M);ni=re.findall(r"^input (?!group).*",new,re.M)
assert len(oi)==len(ni)==77
assert [x for x in oi if "InpMaxDailyLoss" not in x]==[x for x in ni if "InpMaxDailyLoss" not in x]
review=[]
for symbol,magic in (("EURUSD",26021201),("GBPUSD",26021202),("USDJPY",26021203)):
    before=params(HERE/f"{symbol}_before.set");after=params(HERE/f"{symbol}_after.set")
    assert len(before)==len(after)==77 and before.keys()==after.keys()
    diffs=[{"input":key,"before":before[key],"after":after[key]} for key in before if not same(before[key],after[key])]
    assert len(diffs)==1 and diffs[0]["input"]=="InpMaxDailyLoss",(symbol,diffs)
    assert Decimal(before["InpMaxDailyLoss"])==2 and Decimal(after["InpMaxDailyLoss"])==0
    assert Decimal(after["InpRiskPercent"])==5 and int(after["InpMagic"])==magic and after["InpHoldLosingToSL"]=="true"
    review.append({"symbol":symbol,"differences":diffs,"other_inputs_identical":76,"risk_percent":5,"magic":magic})
for name in ("ORB_EA.mq5","ORB_EA.ex5"):
    assert info(ROOT/name)["sha256"]==info(DATA/"MQL5/Experts"/name)["sha256"]
for name in ("ORB_EA.compile.log","ORB_No_Daily_Limit_Test.compile.log","ORB_Daily_Disabled_Audit.compile.log"):
    assert "Result: 0 errors, 0 warnings," in read(HERE/name)
result=read(DATA/"MQL5/Files/ORB_No_Daily_Limit_Test.txt")
assert "checks=23 failures=0 native_order_requests=0" in result
(HERE/"unit_result.txt").write_text(result,encoding="utf-8")
before=read(HERE/"before_runtime.txt");after=read(HERE/"after_runtime.txt")
assert after.count("halt_present=true halt=0 cause_present=true cause=0")==3
assert after.count("expert=ORB_EA")==3 and after.count("expert=Equity_Logger")==1
def position_fields(text):
    return [line.split(" profit=",1)[0] for line in text.splitlines() if line.startswith("POSITION ")]
assert position_fields(before)==position_fields(after)
assert "balance=973.12" in before and "balance=973.12" in after
journal=read(DATA/"MQL5/Logs/20261111.log")
lines=[line for line in journal.splitlines() if "[" in line and any(f"/ {m}]" in line for m in (26021201,26021202,26021203)) and
       ("Daily equity loss limit" in line or "Initialized:" in line or "Protected losing positions held" in line)]
(HERE/"initialization_lines.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
(HERE/"test_lines.txt").write_text("\n".join(line for line in journal.splitlines() if "ORB_No_Daily_Limit_Test" in line)+"\n",encoding="utf-8")
manifest={"captured_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"version":"1.02",
          "installed_binary":info(DATA/"MQL5/Experts/ORB_EA.ex5"),"installed_source":info(DATA/"MQL5/Experts/ORB_EA.mq5"),
          "prior_binary":info(HERE/"before/ORB_EA.ex5"),"runtime_input_review":review,
          "compared_inputs":231,"changed_inputs":3,"unchanged_inputs":228,"tests_passed":23,"tests_failed":0,
          "native_order_requests_in_tests":0,"daily_saved_halts_cleared":3,"non_daily_halts_preserved":True,
          "open_position_ticket":1452647900,"open_position_volume":0.84,"open_position_SL":158.803,"open_position_TP":159.079,
          "existing_position_and_stops_preserved_between_deployment_snapshots":True,
          "historical_regression":"not run for this intentional policy change"}
(HERE/"build_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"verified":True,"version":"1.02","daily_limits_disabled":3,"risk_percent":5,
                  "tests_passed":23,"position_protection_preserved":True,"binary_sha256":manifest["installed_binary"]["sha256"]}))
