"""Record the authorized equity utility and pre-start document amendment; no MT5 writes."""
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
BASE=ROOT/"checks/demo_package"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")


def main():
    folder=BASE/"equity_logger"
    source=(folder/"Equity_Logger.mq5").read_text(encoding="utf-8")
    compile_log=(folder/"Equity_Logger.compile.log").read_text(encoding="utf-16")
    assert "Result: 0 errors, 0 warnings," in compile_log
    assert "#include" not in source and "#import" not in source and not re.search(r"^input\s",source,re.M)
    # Closed allowlist: every native call is a read, utility-file operation, timer or pure helper.
    stripped=re.sub(r'//[^\n]*|"(?:\\.|[^"\\])*"', ' ',source)
    defined=set(re.findall(r"^(?:bool|void|int|string)\s+(\w+)\s*\(",stripped,re.M))
    calls=set(re.findall(r"\b([A-Za-z_]\w*)\s*\(",stripped))-defined-{"if","while","for","return"}
    allowed={"AccountInfoInteger","AccountInfoString","AccountInfoDouble","PositionsTotal","TerminalInfoInteger",
             "TerminalInfoString","MQLInfoInteger","TimeGMT","TimeCurrent","TimeTradeServer","TimeToString",
             "TimeToStruct","StringToTime","StringLen","StringFind","StringGetCharacter","StringToDouble",
             "StringSubstr","StringToInteger","StringSplit","StringFormat","StringToCharArray","DoubleToString",
             "MathIsValidNumber","MathFloor","MathAbs","MathMax","FileFlush","FileClose","FileSeek",
             "FileReadString","FileIsEnding","FileFindFirst","FileOpen","FileFindNext","FileFindClose","FileSize",
             "FileWriteString","GetLastError","ResetLastError","Print","EventSetTimer","EventKillTimer"}
    assert not calls-allowed, f"Unexpected call: {calls-allowed}"
    audit={"native_calls":sorted(calls),"native_call_allowlist_passed":True,"includes":0,"imports":0,"inputs":0,
           "execution_calls":0,"chart_control_calls":0,"account_state_writes":0,
           "scope":"Static native-call audit plus native compile. No runtime or restart attachment performed."}
    dump(folder/"source_audit.json",audit)
    logger_files={}
    for name in ("Equity_Logger.mq5","Equity_Logger.ex5"):
        path=folder/name
        stat=path.stat()
        logger_files[name]={"package_path":"equity_logger/"+name,"sha256":sha(path),"bytes":stat.st_size,
                            "mtime_UTC":dt.datetime.fromtimestamp(stat.st_mtime,dt.timezone.utc).isoformat()}
    logger={"files":logger_files,"MT5_MetaEditor_build":6230,"compile_result":"0 errors, 0 warnings",
            "sampling_interval_seconds":60,"monthly_output":"MQL5/Files/equity_log_YYYY-MM.csv (UTC month)",
            "installed":False,"attached":False,"runtime_verified":False,"restart_recovery_verified_live":False,
            "native_call_allowlist_passed":True,"offline_equity_audit_checks":8,"offline_equity_audit_failures":0}
    dump(folder/"build_manifest.json",logger)
    manifest=json.loads((BASE/"build_manifest.json").read_text(encoding="utf-8"))
    after={}
    for name,item in manifest["files"].items():
        installed=Path(item["installed_path"])
        assert sha(installed)==item["sha256"] and sha(Path(item["workspace_path"]))==item["sha256"]
        assert installed.stat().st_size==item["bytes"]
        after[name]={**item,"verified_after_equity_amendment_UTC":dt.datetime.now(dt.timezone.utc).isoformat()}
    dump(BASE/"build_after.json",after)
    manifest["equity_logger"]=logger
    manifest["amendment_date"]="2026-10-22"
    manifest["ORB_frozen_inventory_unchanged"]=True
    dump(BASE/"build_manifest.json",manifest)
    table="\n".join(f"| `{name}` | {item['bytes']:,} | `{item['sha256']}` |" for name,item in logger_files.items())
    text=(BASE/"MANIFEST.md").read_text(encoding="utf-8").replace("No source, source defaults, terminal inputs or installed binary were modified for this package.",
          "No ORB source, source defaults, preset bytes, terminal trading inputs or installed ORB binary were modified for this package.")
    assert "## Equity monitoring amendment" not in text
    text+="\n\n## Equity monitoring amendment — 22 October 2026\n\n"+\
          "Separate read-only **Equity_Logger**, compiled by MetaEditor **6230**, **0 errors / 0 warnings**. **Not installed, attached or run.** No execution, chart-control or account-state-write calls; no includes/imports/inputs. [Source audit](equity_logger/source_audit.json), [logger manifest](equity_logger/build_manifest.json), [compile log](equity_logger/Equity_Logger.compile.log), [usage and limits](equity_logger/README.md).\n\n"+\
          "| Utility file | Bytes | SHA-256 |\n| --- | ---: | --- |\n"+table+"\n\n"+\
          "Monthly output is `MQL5/Files/equity_log_YYYY-MM.csv`, UTC-month rotation, 60-second timer, restored account/server/currency peak across retained files. It records balance/equity/margin, position count, peak/DD, connection state and quote age context. It never enforces a trading halt. **Eight offline equity-audit checks passed**; actual native timer/file/restart operation remains NOT EXERCISED under the instruction not to attach the logger.\n\n"+\
          "[Dated amendments](AMENDMENTS.md): P11 permits an evidenced quiet day to PASS. P5's all-in 115% limit remains unchanged until the commission facts and any dated pre-official decision. The first natural closed position is still required to verify costs.\n\n"+\
          "The connected terminal returned **7,200 M1 bars for each pair** on 22 October via read-only history requests. This caches several days without claiming a future range check or chart scroll occurred. [Preload record](verification/M1_preload.json). Sleep timeout was observed as Never on both mains and battery; no power setting was changed. ORB attachment remains for the requested **24–25 October weekend**, so no new final-magic init or SIZING line is claimed. All original six frozen file hashes and preset bytes were rechecked unchanged.\n"
    (BASE/"MANIFEST.md").write_text(text,encoding="utf-8")
    readme=(BASE/"README.md").read_text(encoding="utf-8")
    readme+="\n**22 October amendment:** independent [equity logger](equity_logger/README.md), compiled 0 errors/0 warnings and left unattached; eight offline equity-audit checks passed. [AMENDMENTS.md](AMENDMENTS.md) records the P11 quiet-day correction and pending commission/P5 decision. ORB and presets remain frozen. Several days of M1 history are cached for all three pairs; weekend attachment and first live init/SIZING evidence remain pending.\n"
    (BASE/"README.md").write_text(readme,encoding="utf-8")
    with (BASE/"logs/COMMISSION_CHECK.csv").open("w",newline="",encoding="utf-8") as handle:
        csv.writer(handle).writerow("broker_date symbol position_id lots budget_USD price_profit_USD entry_commission_USD exit_commission_USD swap_USD fees_USD separate_cost_USD all_in_profit_USD price_loss_budget_ratio all_in_loss_budget_ratio schedule_per_lot_per_side verified_demo_schedule evidence_ref decision_date P5_decision P5b_threshold P5b_response".split())
    shutil.copy2(ROOT/"checks/equity_logger/M1_preload.json",BASE/"verification/M1_preload.json")
    result=json.loads((BASE/"verification/results.json").read_text())
    result.update(equity_audit_checks=8,equity_audit_failures=0,logger_native_compile="0 errors, 0 warnings",
                  logger_read_only_source_audit="PASS",logger_runtime="NOT EXERCISED; not attached")
    dump(BASE/"verification/results.json",result)
    completion=json.loads((BASE/"completion.json").read_text())
    completion.update(amended_UTC=dt.datetime.now(dt.timezone.utc).isoformat(),equity_logger=logger,
                      P11="Amended: evidenced active init + daily range + no crossing + connection -> PASS",
                      P5="All-in 115% remains effective; commission facts and dated pre-official decision pending",
                      M1_history_preloaded_bars_per_pair=7200,chart_attachment="Pending requested 24-25 October weekend")
    dump(BASE/"completion.json",completion)
    missing=[]
    for path in list(BASE.glob("*.md"))+[folder/"README.md"]:
        for target in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf-8")):
            if target.startswith(("https://","http://","#")):
                continue
            if not (path.parent/target.split("#")[0]).exists():
                missing.append(f"{path.name}: {target}")
    assert not missing,missing
    print(json.dumps({"logger":logger,"frozen_ORB_files_unchanged":True,"links":"PASS"}))


if __name__=="__main__":
    main()
