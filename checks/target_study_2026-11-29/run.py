"""Compare fixed ORB targets in the existing portable MT5 tester."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKS = HERE.parent
sys.path[:0] = [str(CHECKS / "ablation"), str(CHECKS / "risk_study")]
import run_ablation as mt5
from analyze import parsed_report, number

TARGETS = {"control_2R": "2.0", "candidate_1p5R": "1.5"}
WINDOWS = {"recent": ("2026.10.21", "2026.11.26"), "earlier": ("2026.07.22", "2026.10.21")}
DEPOSIT = 993
COST_PER_ROUND_TRIP_LOT = Decimal("7.00")
PLAN = {
    "binary_sha256": mt5.EXPECTED["ORB_EA.ex5"],
    "symbols": mt5.SYMBOLS,
    "windows_end_exclusive": WINDOWS,
    "input": "InpTargetR",
    "targets": TARGETS,
    "deposit_usd_per_symbol": DEPOSIT,
    "tester": "M5, real ticks, zero added execution delay, 1:1000",
    "hypothetical_incremental_cost_usd_per_round_trip_lot": str(COST_PER_ROUND_TRIP_LOT),
    "scope": "One candidate, two previously studied windows; screening only.",
    "pass_rule": (
        "Require matching history quality, bars and ticks for each A/B pair. In each window, "
        "the candidate must increase the pooled net-positive-trade rate and net P&L, finish "
        "positive after the extra cost stress, and avoid increasing the native relative equity "
        "drawdown percentage on any pair."
    ),
}


def register():
    path = HERE / "plan.json"
    data = json.dumps(PLAN, indent=2) + "\n"
    if not path.exists():
        path.write_text(data, encoding="utf-8")
    elif path.read_text(encoding="utf-8") != data:
        raise RuntimeError("The registered study has changed.")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def launch(window, symbol, variant, preset, expected, folder, report):
    mt5.guard_window()
    if mt5.is_research_process_running() or shutil.disk_usage(HERE).free < mt5.DISK_FLOOR:
        raise RuntimeError("Portable tester in use or less than 2 GiB free.")
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", PLAN["binary_sha256"])
    live_before = mt5.live_terminal_snapshot()
    folder.mkdir(parents=True, exist_ok=True)
    preset_name = f"target_{window}_{symbol}_{variant}.set"
    case_preset = folder / preset_name
    case_preset.write_bytes(mt5.set_value(preset, "InpTargetR", expected["InpTargetR"]).encode("utf-16"))
    if mt5.file_inputs(case_preset) != expected:
        raise RuntimeError(f"Unexpected input change: {case_preset}")
    shutil.copyfile(case_preset, mt5.TERMINAL / "MQL5/Profiles/Tester" / preset_name)
    config = folder / "tester.ini"
    cfg = mt5.config_text(symbol, "ORB_EA", preset_name, report)
    for key, value in zip(("FromDate", "ToDate", "Deposit"), (*WINDOWS[window], DEPOSIT)):
        cfg = re.sub(rf"(?m)^{key}=.*$", f"{key}={value}", cfg)
    config.write_text(cfg, encoding="ascii")
    offsets = {str(log): log.stat().st_size for log in mt5.native_log_files()}
    print("START", window, symbol, variant, flush=True)
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    command = [str(mt5.EXE), "/portable", "/skipupdate", f"/config:{config}"]
    with subprocess.Popen(command, cwd=mt5.TERMINAL, startupinfo=startup) as proc:
        try:
            proc.wait(timeout=100)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=10)
    mt5.close_idle_research_terminal()
    logs = mt5.collect_case_logs(folder, offsets)
    mt5.save(folder / "run.json", {
        "return_code": proc.returncode,
        "passed": "test passed" in logs.lower(),
        "installed_tester_binary_sha256": PLAN["binary_sha256"],
        "live_terminal_pid_before": [p["pid"] for p in live_before],
        "live_terminal_pid_after": [p["pid"] for p in mt5.live_terminal_snapshot()],
    })


def trade_totals(deals):
    outcomes = []
    lots = Decimal(0)
    entry = None
    for deal in deals:
        direction = deal["Direction"]
        if direction not in ("in", "out"):
            continue
        cash = sum(Decimal(deal[k].replace(" ", "").replace(",", "")) for k in ("Profit", "Commission", "Swap"))
        volume = Decimal(deal["Volume"])
        if direction == "in" and entry is None:
            entry = (volume, cash)
        elif direction == "out" and entry is not None and entry[0] == volume:
            outcomes.append(entry[1] + cash)
            lots += volume
            entry = None
        else:
            raise RuntimeError("Tester reported unmatched deals or partial fills.")
    if entry is not None:
        raise RuntimeError("Tester reported an unclosed trade.")
    return outcomes, lots


def run_case(window, symbol, variant, target):
    folder = HERE / window / symbol / variant
    report = folder / "report.htm"
    preset, expected = mt5.read_set(mt5.FROZEN_PRESETS / f"ORB_{symbol}_DEMO.set")
    if len(expected) != 76 or any(expected[k] != v for k, v in {
        "InpTargetR": "2.0", "InpTargetMode": "0", "InpRiskPercent": "0.5", "InpEMAFilter": "true",
    }.items()):
        raise RuntimeError(f"Unexpected reference preset for {symbol}.")
    expected["InpTargetR"] = target
    if not report.exists():
        launch(window, symbol, variant, preset, expected, folder, report)
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    if not report.exists() or not run["passed"]:
        raise RuntimeError(f"Incomplete native tester run: {folder}")
    fields, _, deals = parsed_report(report)
    actual = fields["_native_inputs"]
    if set(actual) != set(expected) or any(not mt5.same(actual[k], v) for k, v in expected.items()):
        raise RuntimeError(f"Report inputs do not match the case: {folder}")
    if (number(fields["Initial Deposit"]) != DEPOSIT or fields["Symbol"] != symbol
            or not fields["Period"].startswith("M5")
            or not all(date in fields["Period"] for date in WINDOWS[window])
            or "real ticks" not in fields["History Quality"]):
        raise RuntimeError(f"Report identity or history quality mismatch: {folder}")
    outcomes, lots = trade_totals(deals)
    net = sum(outcomes, Decimal(0))
    if len(outcomes) != int(number(fields["Total Trades"])) or abs(float(net) - number(fields["Total Net Profit"])) > 0.005:
        raise RuntimeError(f"Native trade P&L does not reconcile: {folder}")
    result = {
        "window": window, "symbol": symbol, "variant": variant,
        "history_quality": fields["History Quality"],
        "bars": int(number(fields["Bars"])), "ticks": int(number(fields["Ticks"])),
        "trades": len(outcomes), "wins": sum(x > 0 for x in outcomes),
        "losses": sum(x < 0 for x in outcomes), "net": float(net),
        "gross_wins": float(sum(x for x in outcomes if x > 0)),
        "gross_losses": float(-sum(x for x in outcomes if x < 0)),
        "profit_factor": number(fields["Profit Factor"]),
        "relative_equity_dd_pct": float(fields["Equity Drawdown Relative"].split("%", 1)[0]),
        "net_after_extra_cost": float(net - lots * COST_PER_ROUND_TRIP_LOT),
    }
    mt5.save(folder / "metrics.json", result)
    print("DONE", window, symbol, variant, result["trades"], result["wins"], result["net"], flush=True)
    return result


def main():
    plan_hash = register()
    results = []
    for window in WINDOWS:
        for symbol in mt5.SYMBOLS:
            for variant, target in TARGETS.items():
                results.append(run_case(window, symbol, variant, target))
                mt5.save(HERE / "progress.json", {"plan_sha256": plan_hash, "cases": results})


if __name__ == "__main__":
    main()
