"""Record observed activation evidence; read-only toward the running terminal."""
from pathlib import Path
import csv,datetime as dt,hashlib,json,re,shutil
from decimal import Decimal
import MetaTrader5 as mt5

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DATA=Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dump(path,value):path.write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")

def main():
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe")
    account=mt5.account_info();terminal=mt5.terminal_info()
    assert account.login==5636781 and account.server=="Headway-Demo" and account.trade_mode==0
    snapshot={"captured_UTC":dt.datetime.now(dt.timezone.utc).isoformat(),"account":{
              key:getattr(account,key) for key in ("login","server","currency","balance","equity","trade_mode","margin_mode")},
              "connected":terminal.connected,"algo_trading":terminal.trade_allowed,"version":mt5.version(),
              "positions":[p._asdict() for p in (mt5.positions_get() or [])],
              "orders":[o._asdict() for o in (mt5.orders_get() or [])]}
    mt5.shutdown()
    assert snapshot["connected"] and snapshot["algo_trading"] and not snapshot["positions"] and not snapshot["orders"]
    dump(HERE/"account_after.json",snapshot)
    manifest=json.loads((BASE/"build_manifest.json").read_text(encoding="utf-8"))
    for name,item in manifest["files"].items():
        assert sha(item["installed_path"])==item["sha256"] and sha(item["workspace_path"])==item["sha256"]
    for name,item in manifest["equity_logger"]["files"].items():
        installed=DATA/"MQL5/Experts"/name
        assert sha(installed)==item["sha256"]
        item["installed_path"]=str(installed)
    logs=(DATA/"MQL5/Logs/20261024.log").read_text(encoding="utf-16")
    relevant=[line for line in logs.splitlines() if "ORB [" in line or "EQUITY_LOGGER " in line]
    for symbol,magic in zip(("EURUSD","GBPUSD","USDJPY"),range(26021201,26021204)):
        symbol_lines=[line for line in relevant if f"ORB [{symbol} / {magic}]" in line]
        assert sum("Initialized: explicit broker offset 120 minutes, ORB_DST_EU" in line for line in symbol_lines)==1
        assert sum("Broker day 20261024 equity baseline 994.04" in line for line in symbol_lines)==1
        assert not any("DIAG L4" in line or "INIT_FAILED" in line for line in symbol_lines)
        params=json.loads((HERE/f"{symbol}_input_verification.json").read_text())
        assert params["all_76_match"] and params["allow_algo"] and params["magic"]==str(magic)
    assert any("restored_peak=994.04000000" in line for line in relevant)
    assert not any("EQUITY_LOGGER ERROR" in line for line in relevant)
    (HERE/"initialization_lines.txt").write_text("\n".join(relevant)+"\n",encoding="utf-8")
    shutil.copy2(DATA/"MQL5/Logs/20261024.log",HERE/"Experts_20261024.log")
    shutil.copy2(DATA/"MQL5/Files/equity_log_2026-10.csv",HERE/"equity_log_2026-10_snapshot.csv")
    shutil.copy2(DATA/"MQL5/Files/ORB_Activation_Prepared.csv",HERE/"charts_prepared.csv")
    with (HERE/"equity_log_2026-10_snapshot.csv").open(encoding="utf-8",newline="") as handle:
        samples=list(csv.DictReader(handle))
    times=[dt.datetime.strptime(row["utc_time"],"%Y.%m.%d %H:%M:%S") for row in samples]
    gaps=[int((b-a).total_seconds()) for a,b in zip(times,times[1:])]
    assert len(samples)>=2 and len(set(time.replace(second=0) for time in times))==len(times)
    assert all(Decimal(row["running_peak"])==Decimal("994.04") for row in samples)
    assert all(Decimal(row["drawdown_pct"])==0 for row in samples)
    logger_result={"samples":len(samples),"first_UTC":str(times[0]),"last_UTC":str(times[-1]),
                   "interval_seconds":gaps,"maximum_gap_seconds":max(gaps),"duplicate_minutes":0,
                   "native_reload":"PASS; deinit reason 1 then restored_peak=994.04 and ready",
                   "Windows_terminal_restart":"NOT EXERCISED","cross_month_rotation":"NOT EXERCISED",
                   "observed_peak_USD":"994.04","observed_drawdown_pct":"0"}
    dump(HERE/"logger_runtime.json",logger_result)
    with (HERE/"charts_after.csv").open(encoding="utf-8-sig",newline="") as handle:
        charts=list(csv.DictReader(handle))
    active=[r for r in charts if r["expert"]]
    assert sorted((r["symbol"],r["expert"]) for r in active)==[
        ("EURUSD","ORB_EA"),("GBPUSD","ORB_EA"),("USDCAD","Equity_Logger"),("USDJPY","ORB_EA")]
    assert all(row["period"]=="5" for row in active)
    commission={"checked_date":"2026-10-24","account":5636781,"server":"Headway-Demo","account_type":"Standard",
                "portal_evidence":"portal_account_type.png","portal_path":"https://hw.online/user/dashboard",
                "published_schedule":"No commission","commission_USD_per_lot_per_side":0,
                "schedule_source":"https://hw.online/accounts/standard/","actual_first_ORB_deal_costs":"NOT EXERCISED; no trades",
                "P5_decision":"Retain current all-in loss <=115% of logged budget. No split/threshold amendment made. Reconcile first actual entry/exit commission, fee and swap before 2 November."}
    assert (HERE/"portal_account_type.png").exists()
    dump(HERE/"commission_schedule.json",commission)
    with (BASE/"logs/PRE_START_DAY_ZERO_2026-10-24.csv").open("w",newline="",encoding="utf-8") as handle:
        fields="broker_date broker_time phase symbol magic case status position_id action evidence_ref experts_line notes".split()
        writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader()
        for symbol,magic in zip(("EURUSD","GBPUSD","USDJPY"),range(26021201,26021204)):
            lines=[line for line in relevant if f"ORB [{symbol} / {magic}]" in line]
            writer.writerow({"broker_date":"2026-10-24","phase":"PRE_START","symbol":symbol,"magic":magic,
                "case":"day_zero_attachment","status":"PASS","action":"Native dialog loaded/saved all 76 inputs before OK; Allow Algo Trading checked",
                "evidence_ref":f"activation_2026-10-24/{symbol}_input_verification.json; initialization_lines.txt",
                "experts_line":" | ".join(lines),"notes":"Log header uses Lagos PC time; broker date from EA baseline. Actual trade ownership/SL/TP/SIZING still unexercised."})
        writer.writerow({"broker_date":"2026-10-24","broker_time":"2026.10.24 21:06:47","phase":"PRE_START","symbol":"USDCAD",
            "case":"equity_logger_attachment_and_reload","status":"PASS","action":"Minute timer and peak recovery verified on native reattachment",
            "evidence_ref":"activation_2026-10-24/logger_runtime.json; initialization_lines.txt",
            "notes":"No Windows/terminal restart; no account trade operation; raw month filename equity_log_2026-10.csv"})
    with (BASE/"logs/COMMISSION_CHECK.csv").open(encoding="utf-8",newline="") as handle:
        reader=csv.DictReader(handle);cost_fields=reader.fieldnames;cost_rows=list(reader)
    cost_rows.append({"broker_date":"2026-10-24","symbol":"FOREX_BASKET","schedule_per_lot_per_side":"0 USD",
                      "verified_demo_schedule":"Portal account type Standard; official Standard schedule no commission; actual first deal pending",
                      "evidence_ref":"activation_2026-10-24/commission_schedule.json","decision_date":"2026-10-24",
                      "P5_decision":"Retain original all-in 115% rule; confirm actual deal costs before official start"})
    with (BASE/"logs/COMMISSION_CHECK.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=cost_fields);writer.writeheader();writer.writerows(cost_rows)
    logger=manifest["equity_logger"]
    logger.update(installed=True,attached=True,runtime_verified=True,restart_recovery_verified_live=True,
                  restart_scope="Native logger reattachment only; no Windows/terminal restart",activation_date="2026-10-24")
    dump(BASE/"equity_logger/build_manifest.json",logger)
    manifest["activation_2026_10_24"]={"status":"PASS","chart_programs":active,"all_228_loaded_inputs_verified":True,
           "algo_trading":True,"commission_account_type":"Standard","commission_schedule_per_lot_per_side_USD":0,
           "actual_deal_costs":"Pending first closed ORB trade","no_positions_or_orders":True,
           "logger_runtime_evidence":"activation_2026-10-24/logger_runtime.json","ORB_and_presets_unchanged":True}
    dump(BASE/"build_manifest.json",manifest)
    summary=json.loads((BASE/"completion.json").read_text())
    summary.update(status="WEEKEND DEMO ATTACHMENT VERIFIED; MONDAY CHECKS PENDING",chart_attached=True,EA_started=True,
                   approved_terminal_chart_inputs_loaded=True,orders_sent_by_setup_tools=False,source_changed=False,
                   installed_ORB_binary_changed=False,equity_logger=logger,activation=manifest["activation_2026_10_24"],
                   P5="Unchanged all-in 115%; Standard schedule zero commission, actual first deal costs pending")
    dump(BASE/"completion.json",summary)
    report=f"""# Weekend activation — 24 October 2026

**PASS: three ORB instances and one equity logger attached on the demo.** EURUSD, GBPUSD and USDJPY are M5, final magics **26021201 / 26021202 / 26021203**. Each native dialog's saved input file matched all 76 intended values before OK, with Allow Algo Trading checked. Logger is on **USDCAD M5**. Global Algo Trading remains on.

The native audit found no existing EA before setup and exactly these four afterwards, with no other EA on any chart. Existing historical charts were retained. Source and all frozen presets/binaries were rechecked unchanged. No manual test order was placed; account remains **$994.04**, no positions/pending orders. [Account snapshot](account_after.json), [chart audit](charts_after.csv), [exact initialization lines](initialization_lines.txt).

| Symbol | Baseline line, Lagos PC time | Successful initialization, Lagos PC time |
| --- | --- | --- |
| EURUSD / 26021201 | 18:57:30.819 — broker day 20261024, equity 994.04 | 18:57:31.173 — explicit broker offset 120 minutes, ORB_DST_EU |
| GBPUSD / 26021202 | 19:00:11.189 — broker day 20261024, equity 994.04 | 19:00:11.508 — explicit broker offset 120 minutes, ORB_DST_EU |
| USDJPY / 26021203 | 19:01:11.522 — broker day 20261024, equity 994.04 | 19:01:11.626 — explicit broker offset 120 minutes, ORB_DST_EU |

The 120 minutes is the configured **standard** offset; EU summer adjustment still applies on 24 October. No production init failure was logged. Market was closed for the forex basket; last bars/quotes were Friday. Each fresh M1 chart loaded 7,200 bars and scrolled back before returning to M5. [Prepared history](charts_prepared.csv).

**Equity logger:** installed hash `622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384`, unchanged. File is the documented monthly **`MQL5/Files/equity_log_2026-10.csv`**, not an additional unbounded equity_log.csv. {len(samples)} snapshots saved for this report; normal intervals 60 seconds. A native logger-only reload printed `restored_peak=994.04000000`, resumed appending, and produced no duplicate UTC minute or logger error. [Runtime check](logger_runtime.json), [CSV snapshot](equity_log_2026-10_snapshot.csv). The complete later CSV continues in MT5; this copy is a snapshot. Windows restart and cross-month rotation remain NOT EXERCISED. ORB restart cases a/b/e/f/g and guards c/d were not claimed by this logger test.

**Commission schedule confirmed:** the signed-in portal identifies **5636781 / Demo / MT5 / Standard** ([portal evidence](portal_account_type.png)). Headway's [official Standard schedule](https://hw.online/accounts/standard/) states no commission, i.e. zero per lot per side. First actual closed ORB trade commission/fees/swap remain pending. **Decision dated 24 October: retain the current all-in P5 <=115% rule; no split or numerical threshold change.** Reconcile both entry and exit costs after the first close; unexpected costs need review before official entries. [Record](commission_schedule.json).

**Pending Monday 26 October:** EURUSD ORB_Range_Check at about **07:30 Lagos / 08:30 server** after the EU rollback, compare [08:00,08:30) with chart, save actual SIZING/SL/TP/magic for each first natural trade, then daily export and cost check. No Monday range result, SIZING line or trade mechanics PASS is fabricated here. Official counting remains **2 November**. Weekend evidence is in [day-zero pre-start log](../logs/PRE_START_DAY_ZERO_2026-10-24.csv); the natural-restart case sheet remains separate.

Technical collection notes: an auxiliary chart-preparation guard initially stopped before changing charts due to an empty-name comparison; its helper was corrected to use the checked string getter and length test, then prepared the four empty charts. No ORB condition/input/code changed. Native UI collection required retries; accepted input exports and production initialization logs above establish final state.
"""
    (HERE/"WEEKEND_SETUP.md").write_text(report,encoding="utf-8")
    print(json.dumps({"status":"PASS","samples":len(samples),"max_gap_seconds":max(gaps),"commission_schedule_USD":0,
                      "three_ORB_instances_initialized":True,"logger_reload_peak_preserved":True}))

if __name__=="__main__":main()
