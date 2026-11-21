"""Read-only terminal snapshot and integrity checks for the completed Prompt 3 artifacts."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import unquote
import csv
import hashlib
import json
import re
import zipfile
import psutil
import MetaTrader5 as mt5

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
EXE = r"C:\Program Files\MetaTrader 5\terminal64.exe"

def read_json(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))

def digest(data):
    return hashlib.sha256(data).hexdigest()

manifest = read_json("build_manifest.json")
before = read_json("before.json")
processes = [p for p in psutil.process_iter(["name", "exe"])
             if p.info["name"] == "terminal64.exe" and p.info["exe"].lower() == EXE.lower()]
assert len(processes) == 1, "Expected the existing intended terminal only"
assert mt5.initialize(path=EXE, timeout=10000), mt5.last_error()
try:
    account = mt5.account_info()
    terminal = mt5.terminal_info()
    positions, orders = mt5.positions_get(), mt5.orders_get()
    assert account and terminal and positions is not None and orders is not None, mt5.last_error()
    assert account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
    assert account.login == before["account"]["login"] and account.server == before["account"]["server"]
    snapshot = {
        "verified_UTC": datetime.now(timezone.utc).isoformat(),
        "method": "Read-only MT5 Python account/terminal queries; no order_send calls",
        "account": {"login": account.login, "server": account.server,
                    "balance": account.balance, "equity": account.equity,
                    "positions": len(positions), "orders": len(orders)},
        "terminal_build": mt5.version(),
        "terminal_PID": processes[0].pid,
        "data_path": terminal.data_path,
        "demo_chart_activated_by_task": False,
        "real_process_restart_performed_by_task": False,
    }
    assert snapshot["account"] == before["account"], "Account changed since the task snapshot"
finally:
    mt5.shutdown()  # Disconnects the Python IPC client; leaves MT5 running.
(HERE / "account_after.json").write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

for name, info in manifest["files"].items():
    workspace, installed = Path(info["workspace_path"]), Path(info["installed_path"])
    assert workspace.read_bytes() == installed.read_bytes(), name
    assert workspace.stat().st_size == info["bytes"], name
    assert digest(workspace.read_bytes()) == info["sha256"], name
    if name.endswith((".mq5", ".mqh")):
        assert info["sha256"] == before["files"][name]["sha256"], name
        assert info["content_unchanged"], name
assert manifest["EA_compiler_result"] == "0 errors, 0 warnings"
assert manifest["all_76_input_definitions_unchanged"]

harness = read_json("harness_results.json")
audit = read_json("harness_trade_audit.json")
assert harness["checks"] == 122 and harness["failures"] == 0
assert len(harness["scenario_flags"]) == 14 and all(harness["scenario_flags"].values())
assert not harness["real_terminal_restart"] and not harness["real_demo_orders_sent"]
assert audit["native_harness_trades"] == audit["natural_strategy_trades"] + audit["explicit_tester_fixture_trades"] == 50
assert audit["all_openings_have_SL_TP"] and audit["no_duplicate_natural_session_entries"]
assert audit["all_successful_BE_modifications_at_most_once_at_entry"]
assert audit["after_cutoff_restart_17_00_exit"]["Time"] == "2026.09.01 17:00:00"
assert audit["after_cutoff_restart_17_00_exit"]["Comment"] == "ORB|TIMEEXIT"

regression = read_json("regression_results.json")
assert {r["symbol"]: r["current_trades"] for r in regression} == {"EURUSD": 47, "GBPUSD": 49, "USDJPY": 41}
for result in regression:
    assert result["previous_trades"] == result["current_trades"]
    assert all(result[key] for key in ("orders_identical", "deals_identical", "all_audit_rows_identical", "blocks_unchanged", "all_76_inputs_match"))
    assert result["mechanics_status"] == "PASS"
with (HERE / "all_137_trade_comparison.csv").open(newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 137 and all(r["all_trade_fields_unchanged"] == "True" for r in rows)
assert all(float(r["native_risk_budget_ratio"]) <= 1 for r in rows)
with (HERE / "cases_a_to_g.csv").open(newline="", encoding="utf-8-sig") as f:
    cases = list(csv.DictReader(f))
assert [r["case"] for r in cases] == list("abcdefg")

restored = read_json("tester_restored.json")
assert restored["symbol"] == "EURUSD" and restored["tester_button"] == "Start" and not restored["test_started"]
assert restored["InpSizing"] == 0 and restored["InpRiskPercent"] == .5 and restored["InpMagic"] == 26021101

package_path = HERE / "ORB_restart_package.zip"
with zipfile.ZipFile(package_path) as package:
    assert package.testzip() is None
    packaged_manifest = json.loads(package.read("build_manifest.json"))
    assert packaged_manifest == manifest
    for name, info in manifest["files"].items():
        section = "Include" if name.endswith(".mqh") else "Scripts" if name.startswith("ORB_Range") else "Experts"
        member = f"MQL5/{section}/{name}"
        assert digest(package.read(member)) == info["sha256"], member

local_links = 0
for document in [PROJECT / "README.md", *HERE.glob("*.md")]:
    content = document.read_text(encoding="utf-8")
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
        if target.startswith(("http://", "https://", "#")):
            continue
        path = unquote(target.split("#")[0].strip("<>"))
        assert (document.parent / path).exists(), f"Broken link in {document.name}: {target}"
        local_links += 1

completion = {
    "completed_UTC": datetime.now(timezone.utc).isoformat(),
    "task": "Prompt 3 restart and recovery safety",
    "status": "Complete within documented tester/manual scope",
    "production_source_changed": False, "strategy_and_defaults_changed": False,
    "harness_checks": 122, "harness_failures": 0, "case_count": 7,
    "fresh_production_regressions": 3, "exactly_unchanged_trades": 137,
    "compiler_result": manifest["EA_compiler_result"],
    "installed_binary": manifest["files"]["ORB_EA.ex5"],
    "package": str(package_path), "package_sha256": digest(package_path.read_bytes()),
    "zip_integrity": "PASS", "all_six_packaged_MQL_files_match_manifest": True,
    "local_document_links_checked": local_links,
    "actual_demo_account_unchanged": True, "tester_restored_to_EURUSD_idle": True,
    "real_process_restart_verified": False, "manual_demo_cases_verified": False,
    "demo_forward_activated": False, "prompt_4_started": False,
    "limitations": "NOT_VERIFIED.md", "manual_script": "MANUAL_DEMO_TEST.md",
}
(HERE / "completion.json").write_text(json.dumps(completion, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: completion[key] for key in (
    "status", "harness_checks", "harness_failures", "exactly_unchanged_trades",
    "compiler_result", "zip_integrity", "local_document_links_checked",
    "actual_demo_account_unchanged", "tester_restored_to_EURUSD_idle")}, indent=2))
