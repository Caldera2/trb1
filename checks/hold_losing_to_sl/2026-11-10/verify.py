"""Read source, native input exports, compiled files and deployment evidence."""
from pathlib import Path
from decimal import Decimal,InvalidOperation
import datetime,difflib,hashlib,json,re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")

def text(path):
    raw=path.read_bytes()
    return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else "utf-8-sig")
def params(path):
    return {k:v.split("||")[0] for line in text(path).splitlines() if line.startswith("Inp") and "=" in line
            for k,v in [line.split("=",1)]}
def digest(path):
    return {"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}

before=text(HERE/"before/ORB_EA.mq5")
after=text(ROOT/"ORB_EA.mq5")
old_inputs=re.findall(r"^input (?!group).*",before,re.M)
new_inputs=re.findall(r"^input (?!group).*",after,re.M)
assert len(old_inputs)==76 and len(new_inputs)==77
assert [x for x in new_inputs if "InpHoldLosingToSL" not in x]==old_inputs
(HERE/"source.diff").write_text("".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
    fromfile="before/ORB_EA.mq5",tofile="ORB_EA.mq5")),encoding="utf-8")

reviews=[]
for symbol,magic in (("EURUSD",26021201),("GBPUSD",26021202),("USDJPY",26021203)):
    old=params(HERE/f"{symbol}_before.set")
    current=params(HERE/f"{symbol}_after_reloaded.set")
    assert len(old)==76 and len(current)==77
    differences=[]
    for key,value in old.items():
        try:equal=Decimal(value)==Decimal(current[key])
        except InvalidOperation:equal=value.lower()==current[key].lower()
        if not equal:differences.append([key,value,current.get(key)])
    assert not differences,(symbol,differences)
    assert set(current)-set(old)=={"InpHoldLosingToSL"}
    assert current["InpHoldLosingToSL"]=="true" and Decimal(current["InpRiskPercent"])==5
    assert int(current["InpMagic"])==magic
    reviews.append({"symbol":symbol,"magic":magic,"risk_percent":5,"original_inputs_identical":76,
                    "hold_losing_to_sl":True,"readback_file":f"{symbol}_after_reloaded.set"})

assert "checks=32 failures=0 native_order_requests=0" in text(HERE/"unit_result_and_live_before.txt")
runtime=text(HERE/"runtime_after.txt")
assert "demo=true connected=1 balance=972.91 equity=972.91 positions=0 orders=0" in runtime
assert runtime.count("baseline=992.28 halt_present=true halt=1 cause_present=true cause=1")==3
assert runtime.count("expert=ORB_EA")==3 and runtime.count("expert=Equity_Logger")==1
for log in ("ORB_EA.compile.log","installed_ORB_EA.compile.log","ORB_Hold_Losing_Test.compile.log"):
    assert "Result: 0 errors, 0 warnings," in text(HERE/log),log

files=[]
for name in ("ORB_EA.mq5","ORB_EA.ex5"):
    local=digest(ROOT/name); installed=digest(DATA/"MQL5/Experts"/name)
    assert local["sha256"]==installed["sha256"]
    files.extend((local,installed))
for name in ("ORB_Common.mqh","ORB_Sizing.mqh"):
    local=digest(ROOT/name); saved=digest(HERE/"before"/name); installed=digest(DATA/"MQL5/Include"/name)
    assert local["sha256"]==saved["sha256"]==installed["sha256"]
    files.extend((local,installed))
logger=digest(DATA/"MQL5/Experts/Equity_Logger.ex5")
assert logger["sha256"]=="622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384"
files.append(logger)
journal=text(DATA/"MQL5/Logs/20261110.log")
initializations=[line for line in journal.splitlines() if "Protected losing positions held through EA exits: true" in line]
for magic in (26021201,26021202,26021203):assert any(f"/ {magic}]" in line for line in initializations)
(HERE/"initialization_lines.txt").write_text("\n".join(initializations)+"\n",encoding="utf-8")
(HERE/"unit_test_lines.txt").write_text("\n".join(line for line in journal.splitlines() if "HOLD_TEST_" in line)+"\n",encoding="utf-8")
manifest={"captured_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"version":"1.01",
          "installed_binary_sha256":files[3]["sha256"],
          "previous_binary_sha256":digest(HERE/"before/ORB_EA.ex5")["sha256"],"files":files,
          "runtime_inputs":reviews,"existing_input_comparisons":228,"existing_input_changes":0,
          "new_input":"InpHoldLosingToSL=true","unit_checks":32,"unit_failures":0,
          "demo_execution_requests_during_tests":0,"today_halt_preserved":True,
          "historical_137_trade_regression":"belongs to old build; not rerun or claimed for this intentional exit-policy change"}
(HERE/"build_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"verified":True,"runtime_charts":3,"old_inputs_identical":228,"new_hold":True,
                  "binary_sha256":files[3]["sha256"],"checks":32,"failures":0}))
