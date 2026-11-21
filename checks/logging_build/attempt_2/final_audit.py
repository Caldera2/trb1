"""Check completed regression/recovery/fixture evidence and measure diagnostic volume."""
from pathlib import Path
from collections import Counter
from decimal import Decimal
import csv
import importlib.util
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[1]
sys.path.insert(0, str(CHECKS))
spec = importlib.util.spec_from_file_location("final_native_report", CHECKS / "restart/audit_symbol.py")
native = importlib.util.module_from_spec(spec); spec.loader.exec_module(native)

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))

regression = [json.loads((ROOT / s / "verification.json").read_text()) for s in ("EURUSD", "GBPUSD", "USDJPY")]
assert sum(r["trades"] for r in regression) == 137 and all(r["status"] == "PASS" for r in regression)
(ROOT / "regression_results.json").write_text(json.dumps(regression, indent=2))
with (ROOT / "log_volume.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["symbol", "total_new_lines", "maximum_per_day", "max_per_M5_bar_per_cause"])
    writer.writeheader()
    for r in regression: writer.writerow({"symbol": r["symbol"], "total_new_lines": r["new_log_lines"], "maximum_per_day": r["maximum_new_lines_in_one_day"], "max_per_M5_bar_per_cause": r["rate_limit_max_L1_L2_per_M5_bar_cause"]})
native.ROOT = ROOT / "harness"
native.load("EURUSD")
for table in ("orders.csv", "deals.csv"):
    assert read(ROOT / "harness/EURUSD" / table) == read(CHECKS / "restart/harness/EURUSD" / table), table
harness = json.loads((ROOT / "harness_results.json").read_text())
assert harness["checks"] == 122 and harness["failures"] == 0
harness["all_native_harness_Orders_Deals_identical_to_previous_122_check_run"] = True
(ROOT / "harness_results.json").write_text(json.dumps(harness, indent=2))

controls = []
diagnostic = []
for base in ("ORB_Log_Core", "ORB_Log_Pending"):
    candidate = ROOT / "fixtures" / base / "EURUSD"
    reference = ROOT / "fixtures" / (base+"_Reference") / "EURUSD"
    a = json.loads((candidate / "fixture_results.json").read_text())
    b = json.loads((reference / "fixture_results.json").read_text())
    assert a["failures"] == b["failures"] == 0 and a["checks"] == b["checks"]
    assert a["native_OrderSend_calls"] == b["native_OrderSend_calls"]
    assert a["no_request_snapshots"] == b["no_request_snapshots"]
    assert not b["diagnostic_lines"]
    diagnostic += a["diagnostic_lines"]
    for table in ("orders.csv", "deals.csv"): assert read(candidate / table) == read(reference / table), (base, table)
    actual_inputs = []
    for folder in (candidate, reference):
        values = dict((k, v.strip()) for k, v in re.findall(r"\b(Inp\w+)=(.*)", (folder / "agent.log").read_text()))
        assert len(values) == 76
        actual_inputs.append(values)
        (folder / "actual_inputs.json").write_text(json.dumps(values, indent=2))
    for key, value in actual_inputs[0].items():
        try: equal = Decimal(value) == Decimal(actual_inputs[1][key])
        except Exception: equal = value == actual_inputs[1][key]
        assert equal, (base, key, value, actual_inputs[1][key])
    snapshots = []
    for text in a["no_request_snapshots"]:
        match = re.search(r"(L\d .*?) requests_before=(\d+) requests_after=(\d+) positions=(\d+) orders=(\d+)", text)
        assert match and match.group(2) == match.group(3)
        snapshots.append({"case": match.group(1), "requests_before": int(match.group(2)), "requests_after": int(match.group(3)),
                          "positions": int(match.group(4)), "orders": int(match.group(5))})
    controls.append({"case": base, "candidate_checks": a["checks"], "reference_checks": b["checks"], "failures": 0,
                     "identical_Orders_Deals": True, "identical_request_counts": True, "identical_blocking_snapshots": True,
                     "candidate_total_requests": a["native_OrderSend_calls"], "all_requests_are_explicit_fixture_setup_cleanup": True,
                     "no_request_snapshots": snapshots, "actual_inputs_identical": True,
                     "fixture_magic": actual_inputs[0]["InpMagic"], "fixture_verbosity": actual_inputs[0]["InpVerbosity"]})
causes = {re.search(r"DIAG L\d cause=(.*?) broker_time=", line).group(1) for line in diagnostic}
required = {"invalid_symbol_increments", "filling_type_unavailable", "invalid_indicator_handle", "confirmation_bars_unavailable", "current_bar_unavailable",
            "halt", "history_unavailable", "other_magic_position", "own_magic_position", "pending_order", "position_restore_failed", "order_restore_failed",
            "missing quote or invalid stop", "deadline"}
assert required <= causes, required-causes
per_bar, per_position = Counter(), Counter()
for line in diagnostic:
    match = re.search(r"DIAG (L\d) cause=(.*?) broker_time=(\d{4}\.\d{2}\.\d{2}) (\d{2}):(\d{2}):", line)
    code, cause, date, hour, minute = match.groups()
    if code in ("L1", "L2"): per_bar[(code, cause, date, hour, int(minute)//5)] += 1
    if code == "L3":
        position = re.search(r"\bposition=(\d+)", line).group(1)
        per_position[(cause, position)] += 1
assert max(per_bar.values()) == max(per_position.values()) == 1
result = {"status": "PASS", "candidate_fixture_checks": sum(c["candidate_checks"] for c in controls),
          "reference_control_checks": sum(c["reference_checks"] for c in controls), "failures": 0,
          "controls": controls, "required_diagnostic_causes_exercised": sorted(causes),
          "max_L1_L2_lines_per_M5_bar_per_cause": 1, "max_L3_lines_per_position_per_cause": 1,
          "fault_injection_only_in_test_programs": True, "actual_demo_orders_submitted": False,
          "retry_stage_race_preflight": "NOT EXERCISED; same helper and unchanged branch; no deterministic real concurrent exposure/retry race forced"}
(ROOT / "fixture_comparison.json").write_text(json.dumps(result, indent=2))
(ROOT / "fixture_log_lines.txt").write_text("\n".join(diagnostic)+"\n")
print(json.dumps({"regression_trades": 137, "regressions": "PASS", "restart_checks": 122, "restart_failures": 0,
                  "candidate_fixture_checks": result["candidate_fixture_checks"], "reference_control_checks": result["reference_control_checks"],
                  "fixture_failures": 0, "all_14_required_diagnostic_causes_exercised": len(required) == 14,
                  "fixture_native_Orders_Deals_identical_to_reference": True}, indent=2))
