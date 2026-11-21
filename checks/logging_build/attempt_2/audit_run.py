"""Verify exact native trade tables and log volume before the next required run."""
from pathlib import Path
from collections import Counter
from decimal import Decimal
import csv
import hashlib
import importlib.util
import json
import re
import sys

ROOT = Path(__file__).resolve().parent
CHECKS = ROOT.parents[1]
sys.path.insert(0, str(CHECKS))
spec = importlib.util.spec_from_file_location("native_audit", CHECKS / "restart/audit_symbol.py")
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)

def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def run(symbol):
    folder = ROOT / symbol
    baseline = CHECKS / "restart" / symbol
    native.ROOT = ROOT
    fields, tables = native.load(symbol)
    comparisons = {}
    for table in ("Orders", "Deals"):
        path = folder / (table.lower()+".csv")
        old_path = baseline / path.name
        old, new = load(old_path), load(path)
        differences = [{"row": i, "old": a, "new": b} for i, (a, b) in enumerate(zip(old, new), 2) if a != b]
        comparisons[table] = {"rows_old": len(old), "rows_new": len(new), "all_fields_identical": old == new,
                              "differences": differences, "old_sha256": hashlib.sha256(old_path.read_bytes()).hexdigest(),
                              "new_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (folder / "table_comparison.json").write_text(json.dumps(comparisons, indent=2))
    assert all(r["all_fields_identical"] for r in comparisons.values()), f"{symbol}: trade table mismatch; STOP"
    agent = (folder / "agent.log").read_text(encoding="utf-8-sig")
    assert "Test passed" in agent
    marker = f"\tORB_EA ({symbol},M5)\t"
    ea = "\n".join(line.split(marker, 1)[1] for line in agent.splitlines() if marker in line)
    (folder / "EA_Journal.txt").write_text(ea+"\n", encoding="utf-8")
    assert not re.search(r"Entry attempt .*retcode=|Close failed:|position_restore_failed|order_restore_failed", ea)
    preset = dict(line.split("=", 1) for line in (folder / f"basket_{symbol}.set").read_text(encoding="utf-16").splitlines() if "=" in line)
    actual = dict((k, v.strip()) for k, v in re.findall(r"\b(Inp\w+)=(.*)", agent))
    assert len(preset) == 76
    for key, value in preset.items():
        try: equal = Decimal(actual[key]) == Decimal(value)
        except Exception: equal = actual.get(key) == value
        assert equal, (key, actual.get(key), value)
    assert fields["History Quality"] == "100% real ticks"
    assert fields["Initial Deposit"] == "993.00" and fields["Symbol"] == symbol
    baseline_log = (baseline / "EA_Journal.txt").read_text(encoding="utf-8-sig")
    for pattern in (r"SIZING budget=.*", r"Accepted .*", r"Close: .*", r"SL improved to .*", r"BLOCK .*"):
        assert re.findall(pattern, baseline_log) == re.findall(pattern, ea), (symbol, pattern)
    expected = {"EURUSD": (47, Decimal("50.15")), "GBPUSD": (49, Decimal("-27.16")), "USDJPY": (41, Decimal("61.24"))}
    entries = [d for d in tables["Deals"] if d["Direction"] == "in"]
    money = lambda v: Decimal(v.replace(" ", ""))
    net = sum((money(d["Profit"])+money(d["Swap"])+money(d["Commission"]) for d in tables["Deals"] if d["Symbol"] == symbol), Decimal(0))
    assert (len(entries), net) == expected[symbol]
    diagnostic = [line for line in ea.splitlines() if "DIAG L" in line]
    assert diagnostic, "No new logs: verify the new installed binary was actually loaded"
    daily = Counter(line[:10] for line in diagnostic)
    causes = Counter(re.search(r"DIAG (L\d) cause=(.*?) broker_time=", line).groups() for line in diagnostic)
    bar_keys = Counter()
    for line in diagnostic:
        match = re.search(r"DIAG (L[12]) cause=(.*?) broker_time=(\d{4}\.\d{2}\.\d{2}) (\d{2}):(\d{2}):", line)
        if match:
            code, cause, date, hour, minute = match.groups()
            bar_keys[(code, cause, date, hour, int(minute)//5)] += 1
    assert max(bar_keys.values(), default=0) == 1
    assert max(daily.values(), default=0) < 1000, "Log volume too high; stop and report"
    result = {"symbol": symbol, "trades": len(entries), "net_USD": str(net), "Orders_identical": True,
              "Deals_identical": True, "all_76_inputs_match": True, "history_quality": fields["History Quality"],
              "original_sizing_accept_close_BE_filter_logs_unchanged": True,
              "new_log_lines": len(diagnostic), "maximum_new_lines_in_one_day": max(daily.values(), default=0),
              "daily_new_log_counts": dict(sorted(daily.items())),
              "new_log_causes": {f"{code}:{cause}": n for (code, cause), n in causes.items()},
              "rate_limit_max_L1_L2_per_M5_bar_cause": max(bar_keys.values(), default=0), "status": "PASS"}
    (folder / "verification.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k not in ("daily_new_log_counts",)}, indent=2))

if __name__ == "__main__": run(sys.argv[1])
