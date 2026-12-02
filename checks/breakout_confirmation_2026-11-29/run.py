"""Compare one stronger breakout buffer with the frozen ORB presets."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET_STUDY = HERE.parent / "target_study_2026-11-29"
sys.path.insert(0, str(TARGET_STUDY))
from run import mt5, number, parsed_report, trade_totals  # shared MT5 and report helpers
from summarize import pool


WINDOWS = {
    "recent": ("2026.10.21", "2026.11.26"),
    "earlier": ("2026.07.22", "2026.10.21"),
    "holdout": ("2026.07.01", "2026.07.21"),
}
VARIANTS = {"control_10pt": "10", "candidate_20pt": "20"}
CONTROL, CANDIDATE = VARIANTS
FROZEN = "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27"
DEPOSIT = 993
ADDED_ROUND_TRIP_COST = Decimal("7.00")
MIN_HOLDOUT_M5_BARS = 3000  # 14 weekdays, allowing normal session and holiday differences.
MIN_FREE_BYTES = 7 * 1024**3 // 4  # Reuse the populated tester; do not clone its cache.
PLAN = {
    "binary_sha256": FROZEN,
    "edit": "InpBufferPoints 10 to 20; points buffer and closed M5 crossing already enabled. Retain the fixed 2R target.",
    "hypothesis": "Requiring a close farther beyond the range may avoid weak breakouts without sacrificing net returns.",
    "windows_end_exclusive": WINDOWS,
    "holdout": "July 1 to July 20 was outside the saved ORB performance studies found. Candidate fixed before any study results.",
    "symbols": mt5.SYMBOLS,
    "deposit_usd_per_independent_test": DEPOSIT,
    "tester_model": "M5, real ticks, no added execution delay, 1:1000",
    "hypothetical_extra_cost_usd_per_standard_lot_round_trip": str(ADDED_ROUND_TRIP_COST),
    "criteria_each_window": [
        "Matching tick and bar counts by pair, 100% real ticks, and at least 3000 M5 bars per holdout pair.",
        "Higher pooled net-positive-trade rate and higher summed net P&L.",
        "Candidate's summed P&L remains positive after added costs.",
        "Candidate's native relative equity drawdown is no higher on any pair.",
        "Keep at least 75% of control trades in each window.",
    ],
}


def register():
    path = HERE / "plan.json"
    payload = json.dumps(PLAN, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != payload:
        raise RuntimeError("Registered plan differs from the saved copy.")
    if not path.exists():
        path.write_text(payload, encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def launch(window, symbol, variant, folder, preset, expected):
    mt5.guard_window()
    if mt5.is_research_process_running():
        raise RuntimeError("The research terminal is already running.")
    if shutil.disk_usage(HERE).free < MIN_FREE_BYTES:
        raise RuntimeError("Free disk space is below 1.75 GiB.")
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", FROZEN)
    live = [p["pid"] for p in mt5.live_terminal_snapshot()]
    folder.mkdir(parents=True, exist_ok=True)
    preset_name = f"breakout_{window}_{symbol}_{variant}.set"
    set_path = folder / preset_name
    set_path.write_bytes(mt5.set_value(preset, "InpBufferPoints", VARIANTS[variant]).encode("utf-16"))
    if mt5.file_inputs(set_path) != expected:
        raise RuntimeError(f"Preset differs from registered case: {set_path}")
    shutil.copyfile(set_path, mt5.TERMINAL / "MQL5/Profiles/Tester" / preset_name)
    config = folder / "tester.ini"
    cfg = mt5.config_text(symbol, "ORB_EA", preset_name, folder / "report.htm")
    for key, value in zip(("FromDate", "ToDate", "Deposit"), (*WINDOWS[window], DEPOSIT)):
        cfg = re.sub(rf"(?m)^{key}=.*$", f"{key}={value}", cfg)
    config.write_text(cfg, encoding="ascii")
    offsets = {str(f): f.stat().st_size for f in mt5.native_log_files()}
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    command = [str(mt5.EXE), "/portable", "/skipupdate", f"/config:{config}"]
    print("START", window, symbol, variant, flush=True)
    with subprocess.Popen(command, cwd=mt5.TERMINAL, startupinfo=startup) as proc:
        try:
            proc.wait(timeout=145)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=10)
    mt5.close_idle_research_terminal()
    logs = mt5.collect_case_logs(folder, offsets)
    mt5.save(folder / "run.json", {
        "return_code": proc.returncode, "passed": "test passed" in logs.lower(),
        "installed_tester_binary_sha256": FROZEN,
        "live_terminal_pid_before": live,
        "live_terminal_pid_after": [p["pid"] for p in mt5.live_terminal_snapshot()],
    })


def case(window, symbol, variant, *, new_run=False):
    preset, expected = mt5.read_set(mt5.FROZEN_PRESETS / f"ORB_{symbol}_DEMO.set")
    required = {
        "InpBufferPoints": "10", "InpBufferMode": "0", "InpTouchEntry": "false",
        "InpTargetMode": "0", "InpTargetR": "2.0", "InpRiskPercent": "0.5", "InpEMAFilter": "true",
    }
    if len(expected) != 76 or any(not mt5.same(expected.get(k), v) for k, v in required.items()):
        raise RuntimeError(f"Frozen preset mismatch for {symbol}.")
    expected["InpBufferPoints"] = VARIANTS[variant]
    folder = HERE / window / symbol / variant
    report = folder / "report.htm"
    reused = variant == CONTROL and window != "holdout" and not new_run and not report.exists()
    source = TARGET_STUDY / window / symbol / "control_2R" if reused else folder
    report = source / "report.htm"
    if not report.exists() and not reused:
        launch(window, symbol, variant, source, preset, expected)
    run = json.loads((source / "run.json").read_text(encoding="utf-8"))
    if not report.exists() or not run["passed"] or run["installed_tester_binary_sha256"] != FROZEN:
        raise RuntimeError(f"No verified native result: {source}")
    fields, _, deals = parsed_report(report)
    actual = fields["_native_inputs"]
    if (set(actual) != set(expected) or any(not mt5.same(actual[k], v) for k, v in expected.items())
            or fields["Expert"] != "ORB_EA" or fields["Symbol"] != symbol
            or fields["Period"] != f"M5 ({WINDOWS[window][0]} - {WINDOWS[window][1]})"
            or number(fields["Initial Deposit"]) != DEPOSIT):
        raise RuntimeError(f"Native report differs from registered case: {report}")
    outcomes, lots = trade_totals(deals)
    net = sum(outcomes, Decimal(0))
    if len(outcomes) != int(number(fields["Total Trades"])) or abs(float(net) - number(fields["Total Net Profit"])) > 0.005:
        raise RuntimeError(f"Native report P&L does not reconcile: {report}")
    result = {
        "symbol": symbol, "variant": variant, "window": window,
        "report": str(report), "report_sha256": hashlib.sha256(report.read_bytes()).hexdigest(),
        "reused_control": reused, "history_quality": fields["History Quality"],
        "bars": int(number(fields["Bars"])), "ticks": int(number(fields["Ticks"])),
        "trades": len(outcomes), "wins": sum(x > 0 for x in outcomes),
        "losses": sum(x < 0 for x in outcomes), "net": float(net),
        "gross_wins": float(sum(x for x in outcomes if x > 0)),
        "gross_losses": float(-sum(x for x in outcomes if x < 0)),
        "relative_equity_dd_pct": float(fields["Equity Drawdown Relative"].split("%", 1)[0]),
        "net_after_extra_cost": float(net - lots * ADDED_ROUND_TRIP_COST),
    }
    mt5.save(folder / "metrics.json", result)
    print("DONE", window, symbol, variant, result["trades"], result["wins"], result["net"],
          f"bars={result['bars']}", "reused" if reused else "", flush=True)
    return result


def comparable(a, b):
    return (a["history_quality"] == b["history_quality"] == "100% real ticks"
            and a["bars"] == b["bars"] and a["ticks"] == b["ticks"])


def summarize(window, pairs):
    control = pool([a for a, _ in pairs])
    candidate = pool([b for _, b in pairs])
    coverage = {a["symbol"]: comparable(a, b) for a, b in pairs}
    dd = {a["symbol"]: round(b["relative_equity_dd_pct"] - a["relative_equity_dd_pct"], 2) for a, b in pairs}
    checks = {
        "comparable_data": all(coverage.values()) and (
            window != "holdout" or min(a["bars"] for a, _ in pairs) >= MIN_HOLDOUT_M5_BARS
        ),
        "higher_win_rate": control["trades"] > 0 and candidate["trades"] > 0
            and candidate["wins"] * control["trades"] > control["wins"] * candidate["trades"],
        "higher_net": candidate["net_usd"] > control["net_usd"],
        "positive_after_cost": candidate["net_after_extra_cost_usd"] > 0,
        "no_drawdown_increase": all(change <= 0 for change in dd.values()),
        "retains_75_percent_of_trades": candidate["trades"] * 4 >= control["trades"] * 3,
    }
    return {"control": control, "candidate": candidate, "comparability": coverage,
            "drawdown_change_pp": dd, "checks": checks, "pass": all(checks.values())}


def main():
    plan_hash = register()
    windows = {}
    for window in WINDOWS:
        pairs = []
        for symbol in mt5.SYMBOLS:
            a, b = [case(window, symbol, variant) for variant in VARIANTS]
            if not comparable(a, b) and a["reused_control"]:
                a = case(window, symbol, CONTROL, new_run=True)
            pairs.append((a, b))
        windows[window] = summarize(window, pairs)
        mt5.save(HERE / "summary.json", {
            "plan_sha256": plan_hash, "windows": windows,
            "pass": set(windows) == set(WINDOWS) and all(x["pass"] for x in windows.values()),
        })


if __name__ == "__main__":
    main()
