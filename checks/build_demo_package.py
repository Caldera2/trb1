"""Prepare the authorized offline package. Never writes to the MT5 data directory."""
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "checks/demo_package"
VERIFIED = ROOT / "checks/logging_build/attempt_2"
BUILD = "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27"
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
FIELDS = "date symbol magic session position_id side signal_price intended_entry_quote entry_time entry SL TP lots intended_risk_USD native_loss_at_SL_USD exit_time exit_price exit_reason entry_slippage exit_slippage net_profit_USD BE_count skip_reasons evidence_status evidence_ref".split()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2)+"\n", encoding="utf-8")


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.strip()+"\n", encoding="utf-8")


def csv_write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def csv_read(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def preset(path):
    return dict(line.split("=", 1) for line in path.read_text(encoding="utf-16").splitlines() if line and not line.startswith(";"))


def main():
    recorded = json.loads((VERIFIED/"build_manifest.json").read_text())
    current = {}
    # Check first. An unexpected mismatch stops before package mutations.
    for name, item in recorded["files"].items():
        installed, local = Path(item["installed_path"]), ROOT/name
        if sha(installed) != item["sha256"] or sha(local) != item["sha256"]:
            raise SystemExit(f"STOP: {name} differs from verified build; recommendation: investigate; nothing repaired")
        stat = installed.stat()
        current[name] = {"installed_path": str(installed), "workspace_path": str(local),
                         "sha256": sha(installed), "bytes": stat.st_size,
                         "mtime_UTC": dt.datetime.fromtimestamp(stat.st_mtime, dt.timezone.utc).isoformat()}
    assert current["ORB_EA.ex5"]["sha256"] == BUILD and current["ORB_EA.ex5"]["bytes"] == 140802
    validated = {s: preset(VERIFIED/s/f"basket_{s}.set") for s in SYMBOLS}
    assert all(len(p) == 76 for p in validated.values())
    assert all({k:v for k,v in p.items() if k != "InpMagic"} ==
               {k:v for k,v in validated["EURUSD"].items() if k != "InpMagic"} for p in validated.values())
    # Independently compare source defaults. Only magic and verbosity are approved overrides.
    source = (ROOT/"ORB_EA.mq5").read_text(encoding="utf-8-sig")
    constants = {"PERIOD_M5":"5", "PERIOD_H1":"16385", "BUFFER_POINTS":"0", "ORB_DST_EU":"1",
                 "ORB_SERVER":"0", "ORB_NEW_YORK":"3", "STOP_RANGE":"0", "TARGET_R":"0",
                 "TRAIL_OFF":"0", "SIZE_EQUITY":"0"}
    defaults = {name: constants.get(value, value.strip('"')) for name,value in
                re.findall(r"^input\s+\w+\s+(Inp\w+)\s*=\s*([^;]+);", source, re.M)}
    assert len(defaults) == 76
    for symbol, values in validated.items():
        differences = []
        for key, value in values.items():
            other = defaults[key]
            try:
                equal = Decimal(value) == Decimal(other)
            except Exception:
                equal = value == other
            if not equal:
                differences.append(key)
        assert set(differences) == {"InpMagic", "InpVerbosity"}, (symbol, differences)
    # Preserve the retired preflight intact. No recursive move or delete.
    archive = (DEST/"history/aa42_preflight").resolve()
    assert archive.is_relative_to(ROOT.resolve())
    archive.mkdir(parents=True, exist_ok=True)
    if not (archive/"README.md").exists():
        for path in list(DEST.iterdir()):
            if path.is_file():
                target = archive/path.name
                assert target.resolve().is_relative_to(archive)
                shutil.copy2(path, target)
                assert sha(path) == sha(target)
                # Individual, checked file move is unnecessary: current generated names overwrite below.
        write(archive/"ARCHIVE_NOTICE.md", "Retired aa42 preflight. Historical findings only; do not execute audit_frozen_build.py against the new build. Current package is two directories above.")
    dump(DEST/"build_before.json", current)
    dump(DEST/"build_manifest.json", {"prepared_UTC":dt.datetime.now(dt.timezone.utc).isoformat(),
                                    "build_sha256":BUILD, "files":current, "MT5_build":6230, "MetaEditor_build":6230,
                                    "baseline_trades":137, "restart_checks":122, "restart_failures":0,
                                    "source_evidence":"../logging_build/attempt_2/build_manifest.json"})
    diffs = []
    for number, symbol in enumerate(SYMBOLS, 26021201):
        original = VERIFIED/symbol/f"basket_{symbol}.set"
        data = original.read_bytes()
        before = validated[symbol]["InpMagic"]
        after = str(number)
        replacement = data.replace(f"InpMagic={before}".encode("utf-16-le"), f"InpMagic={after}".encode("utf-16-le"))
        out = DEST/"settings"/f"ORB_{symbol}_DEMO.set"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(replacement)
        resulting = preset(out)
        changed = [key for key in resulting if resulting[key] != validated[symbol][key]]
        assert changed == ["InpMagic"] and len(resulting) == 76
        for key, value in resulting.items():
            diffs.append({"symbol":symbol, "input":key, "validated":validated[symbol][key],
                          "demo":value, "status":"CHANGED_MAGIC_ONLY" if key in changed else "IDENTICAL"})
        dump(out.with_suffix(".json"), {"symbol":symbol, "magic":number, "inputs":76, "sha256":sha(out),
                                       "validated_set_sha256":sha(original), "only_difference":"InpMagic"})
    csv_write(DEST/"SETTINGS_DIFF.csv", ["symbol","input","validated","demo","status"], diffs)
    write(DEST/"SETTINGS_DIFF.md", """
# Frozen settings comparison

All **76 inputs per symbol** were compared with the actual accepted attempt-2 tester preset: **228 comparisons, 225 identical values, 3 approved magic changes**.

| Preset | Validated magic | Final demo magic | Other differences |
| --- | --- | --- | --- |
| settings/ORB_EURUSD_DEMO.set | 26021101 | 26021201 | None |
| settings/ORB_GBPUSD_DEMO.set | 26021102 | 26021202 | None |
| settings/ORB_USDJPY_DEMO.set | 26021103 | 26021203 | None |

MT5 has one InpMagic value per preset. These are three variants of the same frozen configuration. Load the matching symbol file. UTF-16 BOM and every other original byte are preserved.

Independent source-default comparison: all values match source defaults except the approved identity and verbosity overrides. Source defaults are magic 26021001 and verbosity 1; validated/demo verbosity is **2**. No source defaults were edited.

Sizing=0 (equity risk), RiskPercent=0.5; M5 closed candles; Session A SERVER 08:00–08:30, cutoff 12:00, end 17:00; BrokerUTCMinutes=120 standard with EU DST=1; empty ExitTime falls back to 17:00. EMA/spread/weekday filters remain on; spread maximum remains 40 points. Stops use the opposite range boundary; TP is 2R; BE is 1R; partial/trailing are off.

[Every input comparison](SETTINGS_DIFF.csv). The presets were created in this package only; no terminal input or chart was changed.
""")
    evidence = DEST/"evidence"
    for name in ("build_manifest.json", "completion.json", "regression_results.json", "harness_results.json",
                 "fixture_comparison.json", "static_diff_review.json", "NOT_VERIFIED.md", "fixture_log_lines.txt"):
        (evidence).mkdir(parents=True, exist_ok=True)
        shutil.copy2(VERIFIED/name, evidence/name)
    shutil.copy2(ROOT/"checks/restart/MANUAL_DEMO_TEST.md", DEST/"MANUAL_DEMO_TEST_REFERENCE.md")
    shutil.copy2(ROOT/"checks/restart/namespace.py", DEST/"tools/namespace.py")
    # Normalize saved reference tables; no trade is recalculated or sent.
    rows = []
    start, end = dt.date(2026,7,22), dt.date(2026,10,20)
    days = [start+dt.timedelta(days=i) for i in range((end-start).days+1)]
    baseline_dir = DEST/"baseline"
    for symbol in SYMBOLS:
        folder = baseline_dir/symbol
        folder.mkdir(parents=True, exist_ok=True)
        for name in ("orders.csv", "deals.csv", "EA_Journal.txt", "verification.json", f"basket_{symbol}.set"):
            shutil.copy2(VERIFIED/symbol/name, folder/name)
        audits = csv_read(ROOT/f"checks/restart/{symbol}/trade_audit.csv")
        orders = {r["Order"]:r for r in csv_read(folder/"orders.csv")}
        deals = [r for r in csv_read(folder/"deals.csv") if r["Symbol"] == symbol]
        entries = [r for r in deals if r["Direction"] == "in"]
        assert len(entries) == len(audits)
        journal = (folder/"EA_Journal.txt").read_text(encoding="utf-8-sig")
        sizing = {}
        for line in journal.splitlines():
            m = re.search(r"^(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}).*SIZING budget=([\d.]+) final_volume=([\d.]+) native_SL_loss=([\d.]+) entry=([\d.]+) SL=([\d.]+)",line)
            if m:
                sizing[m[1]] = m.groups()[1:]
        skipped = {}
        for line in journal.splitlines():
            if "BLOCK " in line or "DIAG " in line or "SKIP " in line:
                key = line[:10].replace(".","-")
                reason = line.split("] ",1)[-1]
                # Preserve the full exact line in the companion journal; summarize repeats here.
                skipped.setdefault(key, Counter())[reason] += 1
        traded_days = set()
        for audit, opening in zip(audits, entries):
            assert audit["entry_time"] == opening["Time"] and Decimal(audit["lots"]) == Decimal(opening["Volume"])
            assert Decimal(audit["entry"]) == Decimal(opening["Price"])
            closing = [d for d in deals if d["Order"] == audit["exit_order"] and d["Direction"] == "out"]
            assert len(closing) == 1
            closing = closing[0]
            assert closing["Time"] == audit["exit_time"] and Decimal(closing["Price"]) == Decimal(audit["exit_fill"])
            budget, volume, native_loss, intended, sl = sizing[opening["Time"]]
            assert Decimal(volume) == Decimal(opening["Volume"]) and Decimal(sl) == Decimal(orders[opening["Order"]]["S / L"])
            assert Decimal(native_loss) <= Decimal(budget)
            direction = Decimal(1) if opening["Type"] == "buy" else Decimal(-1)
            exit_ref = None
            if closing["Comment"].lower().startswith(("sl ","tp ")):
                exit_ref = Decimal(closing["Comment"].split()[1])
            date = audit["date"]
            traded_days.add(date)
            row = {field:"" for field in FIELDS}
            row.update(date=date, symbol=symbol, magic=validated[symbol]["InpMagic"], session="0",
                       side=opening["Type"].upper(), intended_entry_quote=intended, entry_time=opening["Time"].replace(".","-",2),
                       entry=opening["Price"], SL=orders[opening["Order"]]["S / L"], TP=orders[opening["Order"]]["T / P"],
                       lots=opening["Volume"], intended_risk_USD=budget, native_loss_at_SL_USD=native_loss,
                       exit_time=closing["Time"].replace(".","-",2), exit_price=closing["Price"], exit_reason=audit["exit_reason"],
                       entry_slippage=str(direction*(Decimal(opening["Price"])-Decimal(intended))),
                       exit_slippage=str(direction*(exit_ref-Decimal(closing["Price"]))) if exit_ref is not None else "",
                       net_profit_USD=audit["net_profit_USD"], BE_count=audit["BE_change_count"],
                       skip_reasons=json.dumps(skipped.get(date, {}), sort_keys=True),
                       evidence_status="VERIFIED_NATIVE_TABLES;SIGNAL_CLOSE_NOT_RECORDED;MARKET_EXIT_SLIPPAGE_UNAVAILABLE_IF_BLANK",
                       evidence_ref=f"baseline/{symbol}/deals.csv order={opening['Order']}; EA_Journal.txt; prior restart audit cross-matched")
            rows.append(row)
        for day in days:
            if str(day) not in traded_days:
                row = {field:"" for field in FIELDS}
                row.update(date=str(day),symbol=symbol,magic=validated[symbol]["InpMagic"],session="0",side="NONE",
                           skip_reasons=json.dumps(skipped.get(str(day),{}), sort_keys=True),
                           evidence_status="TESTER_NO_TRADE",evidence_ref=f"baseline/{symbol}/deals.csv and EA_Journal.txt; complete historical run")
                rows.append(row)
    rows.sort(key=lambda r:(r["date"],r["symbol"],r["entry_time"]))
    assert sum(r["side"] != "NONE" for r in rows) == 137
    csv_write(baseline_dir/"trades.csv",FIELDS,rows)
    dump(baseline_dir/"metadata.json", {"build_sha256":BUILD,"from":str(start),"through":str(end),
          "symbols":list(SYMBOLS),"broker_dates_verified":True,"all_76_inputs_verified":True,
          "complete_days":[f"{day}:{s}" for day in days for s in SYMBOLS],
          "deposit_USD":993,"commission_assumption":"zero in saved tester deals",
          "magics":{s:validated[s]["InpMagic"] for s in SYMBOLS},
          "note":"Baseline only: never use for November dates. Prior restart audit annotations are cross-matched to current native entries/exits; sizing values are taken from current binary logs."})
    csv_write(DEST/"templates/daily_trades.csv",FIELDS,[])
    dump(DEST/"templates/fresh_tester_metadata.json", {"build_sha256":BUILD,"from":"2026-11-02","through":"2026-11-02",
          "symbols":list(SYMBOLS),"broker_dates_verified":False,"all_76_inputs_verified":False,"complete_days":[],
          "note":"TEMPLATE: populate only after fresh same-date real-tick runs, native report and journal verification; never simply relabel the July baseline."})
    log_fields="broker_date broker_time phase symbol magic case status position_id action evidence_ref experts_line notes".split()
    restart_rows=[]
    for symbol, magic in zip(SYMBOLS, range(26021201,26021204)):
        for case in ("a_reattach_open","a_terminal_restart_open","b_closed_before_cutoff","e_mid_range","f_open_after_cutoff","g_after_BE","c_daily_guard","d_streak_halt"):
            restart_rows.append(dict(broker_date="",broker_time="",phase="PRE_START",symbol=symbol,magic=magic,case=case,
                                     status="NOT EXERCISED LIVE" if case.startswith(("c_","d_")) else "NOT EXERCISED",
                                     position_id="",action="",evidence_ref="",experts_line="",notes="Tester-verified only; do not force live" if case.startswith(("c_","d_")) else "Await natural condition; record actual time and log"))
    csv_write(DEST/"logs/PRE_START_2026-10-26_to_2026-11-01.csv",log_fields,restart_rows)
    csv_write(DEST/"logs/OFFICIAL_from_2026-11-02.csv",log_fields,[])
    csv_write(DEST/"logs/DAILY_MECHANICS_REVIEW.csv", "broker_date phase symbol check_id status observed expected broker_time position_id evidence_ref reviewer".split(), [])
    csv_write(DEST/"logs/EQUITY_OBSERVATIONS.csv", "broker_date broker_time phase equity_USD running_peak_USD drawdown_pct evidence_ref observation_gap notes".split(), [])
    dump(DEST/"build_after.json", {name:{**item,"sha256":sha(item["installed_path"])} for name,item in current.items()})
    print(json.dumps({"status":"prepared", "inputs_compared":len(diffs),"trades":137,"files_frozen":len(current)}))


if __name__ == "__main__":
    main()
