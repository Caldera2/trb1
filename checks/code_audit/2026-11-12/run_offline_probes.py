"""Audit probes only: no MT5 connection and no production-file changes.

Extract selected production MQL function bodies verbatim and compile those
bodies as C++ with in-memory stand-ins for terminal APIs. This exercises the
identified control flow, not the MQL compiler, EX5 or actual broker behavior.
The equity probe calls the existing offline Python reviewer on temporary CSVs.
"""
from pathlib import Path
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def extract(source, name):
    match = re.search(r"^(?:void|bool|double|string|int)\s+" + re.escape(name) + r"\(", source, re.M)
    if not match:
        raise ValueError("Function not found: " + name)
    start = source.index("{", match.start())
    depth = 0
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[match.start():index + 1]
    raise ValueError("Unterminated function: " + name)


PREAMBLE = r'''
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <map>
#include <string>
using string = std::string;
using datetime = long long;
#define ulong unsigned long long
enum { ACCOUNT_EQUITY, POSITION_IDENTIFIER, POSITION_TIME, POSITION_COMMENT,
       POSITION_PRICE_OPEN, POSITION_VOLUME, POSITION_TYPE, POSITION_TYPE_BUY,
       ORDER_SL, HALT_UNKNOWN, HALT_DAILY_LOSS, HALT_CONSECUTIVE };
std::map<string,double> store;
bool fail_save=false,g_halt=false,g_dirty=false,g_history_ok=true;
int g_halt_cause=HALT_UNKNOWN,g_streak=0,InpMaxTrades=0;
double g_baseline=0,g_equity=0,g_entry=1.1006,g_volume=.10;
double InpMaxDailyLoss=2,InpPartialPercent=25;
datetime g_day=0;
string g_prefix="AUDIT.";
int _Digits=5,InpRetries=2,InpRetryDelayMs=0;
bool InpHardExit=true;
int InpBrokerUTCMinutes=120,InpBrokerDST=1,InpRangeMinutes=30,g_exit=-1;
int g_start[2]={480,570},g_end[2]={1020,960},g_cutoff[2]={720,720};
int requests=0;
struct ORB_Window { datetime day=0,start=0,range_end=0,cutoff=0,end=0,exit_time=9999999999LL; };
struct Session { bool ready=true; double high=1.101,low=1.099; ORB_Window w; };
Session g_sessions[4];
struct Record { ulong order=1; double vin=.10,vout=0; };
Record g_records[1];
bool GlobalVariableCheck(const string &key) { return store.count(key)>0; }
double GlobalVariableGet(const string &key) { return store[key]; }
datetime GlobalVariableSet(const string &key,double value) { if(fail_save) return 0; store[key]=value; return 1; }
void GlobalVariablesFlush() {}
datetime ORB_Midnight(datetime now) { return now/86400*86400; }
string ORB_DateKey(datetime value) { return std::to_string(value/86400); }
double AccountInfoDouble(int) { return g_equity; }
template<class... Args> string StringFormat(const string &format,Args...) { return format; }
void Log(int,const string &) {}
string PositionKey(ulong id,const string &field) { return "P"+std::to_string(id)+field; }
bool PositionSelectByTicket(ulong) { return true; }
bool ManagedSelected() { return true; }
double PositionGetDouble(int prop) { return prop==POSITION_PRICE_OPEN ? g_entry : prop==POSITION_VOLUME ? g_volume : 0; }
long long PositionGetInteger(int prop) { return prop==POSITION_IDENTIFIER ? 1 : prop==POSITION_TYPE ? POSITION_TYPE_BUY : 1794481200; }
string PositionGetString(int) { return "ORB|0|20261112"; }
int RecordIndex(ulong) { return 0; }
int SessionIndex(const string &,datetime) { return 0; }
double HistoryOrderGetDouble(ulong,int) { return 1.099; }
bool Enabled(int) { return true; }
int Zone(int) { return 0; }
datetime ORB_LocalNow(datetime t,int,int,int) { return t; }
bool ORB_MakeWindow(datetime,int,int,int,int,int,int,int,int,ORB_Window &) { return false; }
bool ORB_Range(const string &,datetime,datetime,double &,double &,int &,string &) { return false; }
string _Symbol="AUDIT";
string DoubleToString(double x,int) { return std::to_string(x); }
string IntegerToString(int x) { return std::to_string(x); }
int StringFind(const string &text,const string &part) { auto p=text.find(part); return p==string::npos ? -1 : static_cast<int>(p); }
enum { SYMBOL_VOLUME_MIN };
double SymbolInfoDouble(const string &,int) { return .01; }
double VolumeFloor(double x) { return std::floor(x/.01+1e-9)*.01; }
bool IsStopped() { return false; }
bool TradeDone() { return true; }
bool Uncertain() { return false; }
bool Retryable() { return false; }
void Sleep(int) {}
struct FakeTrade {
  bool Reduce(ulong,double volume) { requests++; g_volume=std::round((g_volume-volume)*100)/100; return true; }
  string ResultRetcodeDescription() { return "AUDIT"; }
} g_trade;
'''

DRIVER = r'''
int main() {
  std::cout << std::setprecision(12) << std::boolalpha;
  constexpr datetime today=1794481200;
  g_equity=0; DailyReset(today);
  double initial=g_baseline;
  g_equity=1000; DailyReset(today+60);
  std::cout << "{\"zero_equity_startup\":{\"initial_baseline\":" << initial
            << ",\"connected_equity\":" << g_equity << ",\"baseline_after_next_tick\":" << g_baseline
            << ",\"guard_has_positive_baseline\":" << (g_baseline>0) << "},";
  store.clear();fail_save=true;g_volume=.10;requests=0;
  for(int tick=0;tick<2;tick++)
    if(Saved(PositionKey(1,"P"))==0) PartialClose(1,1);
  std::cout << "\"failed_partial_state_write\":{\"close_requests\":" << requests
            << ",\"initial_volume\":0.1,\"remaining_volume\":" << g_volume
            << ",\"saved_partial_flag\":" << Saved(PositionKey(1,"P")) << "},";
  store.clear();fail_save=false;g_entry=1.1006;g_volume=.10;
  Save(PositionKey(1,"R"),.001);Save(PositionKey(1,"E"),today+3600);Save(PositionKey(1,"V"),.04);
  bool recovered=RecoverPosition(1);
  std::cout << "\"later_entry_fill\":{\"recovery_returned_success\":" << recovered
            << ",\"final_entry\":" << g_entry << ",\"original_SL\":1.099,\"actual_volume\":" << g_volume
            << ",\"cached_risk\":" << Saved(PositionKey(1,"R"))
            << ",\"correct_risk\":" << (g_entry-1.099)
            << ",\"cached_original_volume\":" << Saved(PositionKey(1,"V")) << "}}\n";
}
'''


def production_flow_probes():
    source_path = ROOT / "ORB_EA.mq5"
    source = source_path.read_text(encoding="utf-8-sig")
    functions = ["Key", "Saved", "Save", "ClearDisabledDailyHalt", "DailyReset", "RecoverPosition", "PartialClose"]
    pieces = {name: extract(source, name) for name in functions}
    compiler = shutil.which("g++")
    if not compiler:
        return {"error": "No offline C++ compiler available", "native_MQL_run": False}
    translation_unit = PREAMBLE + "\n" + "\n\n".join(pieces.values()) + DRIVER
    (HERE / "extracted_flow_probe.cpp").write_text(translation_unit, encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="orb_code_audit_") as folder:
        cpp, exe = Path(folder) / "probe.cpp", Path(folder) / "probe.exe"
        cpp.write_text(translation_unit, encoding="utf-8")
        built = subprocess.run([compiler, "-std=c++17", "-O0", "-static", str(cpp), "-o", str(exe)], capture_output=True, text=True, timeout=40)
        if built.returncode:
            raise RuntimeError(built.stderr)
        run = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10, check=True)
        result = json.loads(run.stdout)
    return {"source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
            "extracted_functions": functions,
            "function_body_hashes": {n: hashlib.sha256(t.encode()).hexdigest() for n,t in pieces.items()},
            "method": "Verbatim selected MQL function bodies compiled as C++ with in-memory API stand-ins",
            "limits": "No MQL compilation, EX5 execution, native MT5 API, live terminal access or broker requests", "results": result}


def equity_probe():
    spec = importlib.util.spec_from_file_location("equity_audit", ROOT / "checks/demo_package/tools/audit_equity.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = []
    for minute in range(1440):
        broker = dt.datetime(2026,11,1) + dt.timedelta(minutes=minute)
        utc = broker - dt.timedelta(hours=2)
        stamp = lambda value: value.strftime("%Y.%m.%d %H:%M:%S")
        values = [stamp(utc),stamp(broker),"1000","1000","0","0","1000","0","5636781","Headway-Demo","USD","1",stamp(broker)]
        data.append(dict(zip(module.HEADER,values)))
    data[700].update(equity="0",connected="0",drawdown_pct="100")
    with tempfile.TemporaryDirectory(prefix="orb_equity_audit_") as folder:
        path = Path(folder) / "samples.csv"
        with path.open("w",newline="",encoding="utf-8") as handle:
            writer=csv.DictWriter(handle,fieldnames=module.HEADER)
            writer.writeheader();writer.writerows(data)
        result = module.audit([path],5636781,"Headway-Demo","2026-11-01","2026-11-01")
    return {"scenario": "1439 connected rows at $1000 equity; one disconnected uninitialized row at zero",
            "actual_connected_equity_drawdown_pct":0, "result": result}


def main():
    result = {"production_control_flow":production_flow_probes(), "offline_equity_tool":equity_probe()}
    (HERE / "probe_results.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
