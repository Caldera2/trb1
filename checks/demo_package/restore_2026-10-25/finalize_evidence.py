"""Record the approved restoration; reads MT5 files without changing its programs."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import csv
import hashlib
import json
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
WORK = BASE.parent.parent
DATA = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
NOW = datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def replace_intro(path, paragraph):
    text = path.read_text(encoding="utf-8")
    first, rest = text.split("\n\n", 1)
    _, body = rest.split("\n\n", 1)
    path.write_text(first + "\n\n" + paragraph + "\n\n" + body, encoding="utf-8")


verification = subprocess.run([sys.executable, str(BASE / "tools/verify_frozen_files.py")],
                              check=True, capture_output=True, text=True)
frozen = json.loads(verification.stdout)
write_json(HERE / "frozen_verification.json", frozen)
manifest = json.loads((BASE / "build_manifest.json").read_text(encoding="utf-8"))
logger_checks = []
for name, item in manifest["equity_logger"]["files"].items():
    installed = Path(item["installed_path"])
    raw = installed.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == item["sha256"] and len(raw) == item["bytes"]
    assert (BASE / item["package_path"]).read_bytes() == raw
    logger_checks.append({"file": name, "installed_path": str(installed),
                          "sha256": digest, "bytes": len(raw), "unchanged": True})
write_json(HERE / "logger_hash_verification.json", logger_checks)

log = (DATA / "MQL5/Logs/20261025.log").read_text(encoding="utf-16")
lines = [line for line in log.splitlines() if any(token in line for token in
         ("26021201", "26021202", "26021203", "Equity_Logger", "ACTIVATION_AUDIT"))]
(HERE / "initialization_lines.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
for magic in (26021201, 26021202, 26021203):
    assert any(str(magic) in l and "equity baseline 994.04" in l for l in lines)
    assert any(str(magic) in l and "Initialized: explicit broker offset 120 minutes, ORB_DST_EU" in l for l in lines)
assert any("EQUITY_LOGGER ready" in l for l in lines)
assert any("restored_peak=994.04000000" in l for l in lines)

shutil.copy2(DATA / "MQL5/Files/equity_log_2026-10.csv", HERE / "equity_log_after.csv")
rows = list(csv.DictReader((HERE / "equity_log_after.csv").open(encoding="utf-8-sig", newline="")))
parse = lambda s: datetime.strptime(s, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
old = [r for r in rows if r["utc_time"].startswith("2026.10.24")]
fresh = [r for r in rows if r["utc_time"].startswith("2026.10.25")]
assert len(fresh) >= 2
assert all((parse(b["utc_time"]) - parse(a["utc_time"])).total_seconds() == 60
           for a, b in zip(fresh, fresh[1:]))
assert all(r["account"] == "5636781" and r["connected"] == "1"
           and float(r["running_peak"]) == 994.04 for r in fresh)
gap = (parse(fresh[0]["utc_time"]) - parse(old[-1]["utc_time"])).total_seconds()
runtime = {"observed_UTC": NOW, "last_previous_sample_UTC": old[-1]["utc_time"],
           "first_restored_sample_UTC": fresh[0]["utc_time"],
           "last_verified_sample_UTC": fresh[-1]["utc_time"],
           "consecutive_restored_samples": len(fresh), "interval_seconds": 60,
           "restored_peak_USD": 994.04, "gap_seconds": int(gap),
           "gap_status": "INVESTIGATE / missing evidence retained",
           "cause_of_prior_detachment": "Not established",
           "weekend_quote_note": "Last quote is stale across clock rollback; connected=1 does not prove fresh forex quotes. Monday clock/range check remains pending."}
write_json(HERE / "logger_runtime.json", runtime)

profile = json.loads((HERE / "profile_verification.json").read_text())
account = json.loads((HERE / "account_after.json").read_text())
live = list(csv.DictReader((HERE / "charts_after.csv").open(encoding="utf-8-sig", newline="")))
instances = [r for r in live if r["expert"]]
assert len(instances) == 4 and account["terminal"]["trade_allowed"]
assert not account["positions"] and not account["orders"]
result = {"observed_UTC": NOW, "status": "FOUR FROZEN INSTANCES RESTORED AND VERIFIED",
          "authorization": "User: Verify and restore frozen instances",
          "instances": instances, "all_228_loaded_inputs_verified": True,
          "frozen_ORB_files_verified": 6, "logger_unchanged": True,
          "algo_trading": True, "positions": 0, "orders": 0,
          "saved_profile": profile["profile_name"], "profile_chart_count": 31,
          "profile_inputs_verified": 228, "MT5_restarted_by_restoration": False,
          "MT5_PID": 14720, "source_binary_preset_changes": False,
          "logger_runtime": "restore_2026-10-25/logger_runtime.json",
          "gap_remains_missing_evidence": True,
          "actual_terminal_restart": "NOT EXERCISED",
          "natural_trade_restart_cases": "NOT EXERCISED; no open trades during restoration",
          "Monday_range_and_first_trade_checks": "PENDING"}
write_json(HERE / "completion.json", result)

report = f"""# Frozen-instance restoration — 25 October 2026

**Restored and verified:** EURUSD M5 / 26021201, GBPUSD M5 / 26021202, USDJPY M5 / 26021203, and Equity_Logger on USDCAD M5. The user explicitly authorized “Verify and restore frozen instances” after the read-only readiness investigation.

The native before-audit found **31 charts and no attached experts**. The after-audit finds **exactly four experts**, with the other 27 charts retained. Each ORB preset was loaded in its native dialog, exported before acceptance and compared across all 76 values. Allow Algo Trading was checked for each; global Algo Trading remains enabled. [Before](charts_before.csv), [after](charts_after.csv), [EURUSD](EURUSD_input_verification.json), [GBPUSD](GBPUSD_input_verification.json), [USDJPY](USDJPY_input_verification.json).

All six frozen ORB files and the three original UTF-16 presets are unchanged; the separate logger source and binary also match their frozen hashes. EA: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; logger: `622e7f2ef08c697277b665a6932688e5b66f55b3c99e420e3148be40929d4384`. No compilation, strategy change, test order or Strategy Tester run was performed. [Frozen verification](frozen_verification.json), [logger hashes](logger_hash_verification.json).

## Runtime evidence

All three new initialization lines state explicit broker offset **120 minutes / ORB_DST_EU** and broker-day equity baseline **$994.04**. The logger printed init, restored peak **994.04000000**, and ready. Exact native lines, including the PC's Lagos timestamps, are retained in [initialization_lines.txt](initialization_lines.txt).

The logger resumed at **{fresh[0]['utc_time']} UTC / 02:44:53 Lagos**, preserving its **$994.04** running peak. **{len(fresh)} consecutive fresh samples** were verified at exact 60-second spacing through **{fresh[-1]['utc_time']} UTC**. [Runtime analysis](logger_runtime.json), [raw CSV snapshot](equity_log_after.csv). These are weekend account samples; the stale last-quote timestamp across the clock rollback does not establish fresh forex quotes. Monday's post-change range/clock check remains pending.

The last previous row was **{old[-1]['utc_time']} UTC / 24 Oct 19:37:30 Lagos**. The interval to the first restored row is **{timedelta(seconds=gap)}**. It remains a recording gap and earns no PASS. The cause of the earlier loss of attachments is not established; saving a profile does not prove that cause. No historical row was filled in or removed.

The read-only account check confirms **5636781 / Headway-Demo / demo / USD**, **$994.04** balance/equity, connected, **zero positions and zero pending orders**. [Account snapshot](account_after.json).

## Saved recovery profile

The native File → Profiles → Save As action saved and selected **`{profile['profile_name']}`**. The native status bar and checked Profiles menu confirm it is active. All **31 chart files** are on disk, including exactly the expected four expert bindings, enabled expert mode, and **228 matching ORB inputs**. The previous Default files were backed up before saving. [Profile verification](profile_verification.json), [native menu screenshot](profile_menu_verified.png), `profile_before_Default/`, `profile_saved_ORB_Forward_Frozen_20261025/`.

To recover manually if needed, select File → Profiles → `{profile['profile_name']}`, then verify Algo Trading, the three final magics, fresh initialization lines and minute samples. Do not load Default expecting the restored bindings. A saved profile and active selection are verified; the next process start's automatic profile selection is not. The existing Startup shortcut still launches MT5 after Windows sign-in and was not modified here.

The same MT5 process **14720** remained running; there was **no terminal or Windows restart**. This restoration does not count as any natural-trade restart case, mid-range recovery, guard/streak recovery, BE, protection, exit or SIZING test. No positions were open.

Monday **26 October**, after **08:30 server / 07:30 Lagos**, perform the EURUSD range-versus-chart check. Record the first natural SIZING and protection checks and actual closed-deal costs when available. Pre-start evidence remains separate from official counting on **2 November**. No source/input retuning or pass/fail threshold amendment was made.
"""
(HERE / "RESTORATION.md").write_text(report, encoding="utf-8")

with (BASE / "logs/PRE_START_RESTORE_2026-10-25.csv").open("w", encoding="utf-8", newline="") as handle:
    fields = ["observed_UTC", "phase", "symbol", "magic", "case", "status", "evidence_ref", "notes"]
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    for symbol, magic in (("EURUSD", 26021201), ("GBPUSD", 26021202), ("USDJPY", 26021203)):
        writer.writerow(dict(observed_UTC=NOW, phase="PRE_START", symbol=symbol, magic=magic,
                             case="approved_frozen_attachment_restoration", status="PASS",
                             evidence_ref=f"restore_2026-10-25/{symbol}_input_verification.json; initialization_lines.txt",
                             notes="76 inputs match; baseline/init present. No trade/restart mechanics PASS claimed."))
    writer.writerow(dict(observed_UTC=NOW, phase="PRE_START", symbol="USDCAD",
                         case="logger_reattachment_and_minute_samples", status="PASS",
                         evidence_ref="restore_2026-10-25/logger_runtime.json",
                         notes=f"{len(fresh)} samples at 60 seconds; peak 994.04 restored. No terminal restart."))
    writer.writerow(dict(observed_UTC=NOW, phase="PRE_START", symbol="ACCOUNT",
                         case="prior_recording_gap", status="INVESTIGATE",
                         evidence_ref="restore_2026-10-25/logger_runtime.json",
                         notes=f"{int(gap)} seconds between recorded rows; cause unknown; no backfill or PASS."))
    writer.writerow(dict(observed_UTC=NOW, phase="PRE_START", symbol="ALL",
                         case="saved_native_profile", status="PASS",
                         evidence_ref="restore_2026-10-25/profile_verification.json; profile_menu_verified.png",
                         notes="31 charts, four expected experts, 228 input comparisons. Actual process restart NOT EXERCISED."))

for filename in ("build_manifest.json", "completion.json"):
    path = BASE / filename
    value = json.loads(path.read_text(encoding="utf-8"))
    value["restoration_2026_10_25"] = result
    if filename == "completion.json":
        value["status"] = result["status"] + "; MONDAY CHECKS PENDING"
        value["chart_attachment"] = "Four frozen instances restored 25 October; native saved profile verified"
        value["commission_schedule"] = "Standard schedule zero; actual first closed ORB trade costs pending"
    write_json(path, value)

replace_intro(BASE / "MANIFEST.md", "**Current status — Sunday 25 October 2026:** the four frozen instances were restored with explicit user authorization after a later terminal start was found without attached experts. All 228 loaded and saved-profile ORB inputs match the approved presets; both frozen binary hashes are unchanged. The logger resumed minute sampling and restored its $994.04 peak. The prior recording gap remains missing evidence. Native profile `ORB_Forward_Frozen_20261025` is saved and active; actual process restart remains unexercised. [Restoration report](restore_2026-10-25/RESTORATION.md), [exact initialization lines](restore_2026-10-25/initialization_lines.txt). The 26 October range and first natural-trade checks remain pending. Earlier dated snapshots below preserve preparation and Saturday evidence.")
replace_intro(BASE / "README.md", "**Restored and verified, Sunday 25 October 2026.** EURUSD, GBPUSD and USDJPY ORB instances plus the USDCAD equity logger are active with the exact frozen settings. The named profile `ORB_Forward_Frozen_20261025` is saved and selected. [Restoration report](restore_2026-10-25/RESTORATION.md) records the before/after audit, 228 input matches, fresh minute samples and the prior gap. No build or preset changed; actual terminal restart and Monday's range/first-trade checks remain pending. Reference EA SHA-256: `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`.")

pc = WORK / "checks/pc_readiness"
pc_result_path = pc / "changes_2026-10-25/completion.json"
pc_result = json.loads(pc_result_path.read_text(encoding="utf-8"))
pc_result["status"] = "APPROVED PC CHANGES VERIFIED; FOUR FROZEN INSTANCES RESTORED"
pc_result["approval_for_terminal_restoration"] = "User approved: Verify and restore frozen instances"
pc_result["terminal_restoration_report"] = "../../demo_package/restore_2026-10-25/RESTORATION.md"
pc_result["remaining"] = [r for r in pc_result["remaining"] if not r.startswith("Terminal equity samples stale")]
pc_result["remaining"].extend(["Historical weekend recording gap retained as missing evidence", "Monday range/first-trade checks and actual restart cases remain pending"])
write_json(pc_result_path, pc_result)
(pc / "CURRENT_STATUS.md").write_text("# Approved changes and restoration — 25 October 2026\n\nThe approved PC settings are verified. With separate explicit authorization, all four frozen MT5 instances were restored and a native recovery profile saved. Fresh minute samples and all 228 ORB inputs were verified. The prior recording gap remains missing evidence; Monday and actual-restart checks remain pending.\n\n[PC changes and remaining checks](changes_2026-10-25/CHANGES.md). [Restoration evidence](../demo_package/restore_2026-10-25/RESTORATION.md).\n", encoding="utf-8")
changes_path = pc / "changes_2026-10-25/CHANGES.md"
changes = changes_path.read_text(encoding="utf-8")
changes = changes.replace("**PC settings applied and verified. Separate terminal readiness issue requires review:** the equity CSV is stale, and there are no new ORB/logger initialization lines after a later terminal start. No terminal repair, chart reattachment, EA/input change or MT5 restart was performed as part of these PC changes.", "**PC settings applied and verified.** The separate stale-recorder issue was subsequently addressed under the user's explicit “Verify and restore frozen instances” authorization. All four frozen instances and fresh minute samples are now verified; see the restoration update below. No strategy source, binary or preset changed, and MT5 was not restarted.")
changes += "\n## Restoration update — separate explicit authorization\n\nThe user approved “Verify and restore frozen instances.” Native inspection confirmed 31 charts with no experts; the three ORB instances and USDCAD logger were restored with their exact approved settings. All 228 loaded and saved-profile inputs matched; six ORB hashes and both logger files are unchanged. The logger resumed 60-second samples with its $994.04 peak. The active native profile is `ORB_Forward_Frozen_20261025`. PID 14720 remained running; no terminal/Windows restart occurred. The historic recording gap remains missing evidence, and its cause is unknown. The earlier investigation above is preserved as the before-state.\n\n[Restoration report and evidence](../../demo_package/restore_2026-10-25/RESTORATION.md). Monday range/first-trade checks and actual-restart mechanics are still pending. Storage, adapter and phone checks listed above are unchanged.\n"
changes_path.write_text(changes, encoding="utf-8")
print(json.dumps({"status": result["status"], "fresh_samples": len(fresh), "gap_seconds": int(gap), "frozen": frozen["status"]}))
