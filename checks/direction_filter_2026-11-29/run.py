"""Preregistered GBPUSD short-filter study; research terminal only."""
from __future__ import annotations
import csv
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "checks" / "ablation"))
import run_ablation as mt5
sys.path.insert(0, str(PROJECT / "checks" / "risk_study"))
from analyze import parsed_report, number

PLAN_PATH = HERE / "plan.json"
FROZEN = "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27"
FROZEN_SOURCE = "1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837"
CANDIDATE_EX5 = "5039bc5f6984514c3bb903b3439c87cf253c929e2efa0266b2aca02bf5883dbd"
CANDIDATE_SOURCE = "565cff5deddd0bccfdeaeb8533f9fe82389809e52f1a002c852adefd07c8070d"
PRE_GATE_CLARIFICATION_PLAN = "c26db4806cc8a416557d96b44ec70a26c405dcdfa745eb907077b4a6b39d7073"
EXTRA_COST = Decimal("7.00")
DEPOSIT = Decimal("993")
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
DELAY_MS = 250
PERIODS = {
    "full": ("2026.01.05", "2026.07.01"),
    "half1": ("2026.01.05", "2026.04.01"),
    "half2": ("2026.04.01", "2026.07.01"),
    "parity": ("2026.07.22", "2026.10.21"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_plan():
    plan_bytes = PLAN_PATH.read_bytes()
    plan = json.loads(plan_bytes.decode("utf-8-sig"))
    if plan["control_build_sha256"] != FROZEN or plan["candidate_build_ex5_sha256"] != CANDIDATE_EX5:
        raise RuntimeError("Registered build hashes do not match this runner.")
    return plan, hashlib.sha256(plan_bytes).hexdigest()


def save(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exact deal volumes are Decimal values; persist them as decimal strings.
    path.write_text(json.dumps(value, indent=2, allow_nan=False, default=str) + "\n", encoding="utf-8")


def make_set(symbol: str, variant: str, folder: Path):
    source = mt5.FROZEN_PRESETS / f"ORB_{symbol}_DEMO.set"
    raw, values = mt5.read_set(source)
    required = {
        "InpBufferPoints": "10", "InpBufferMode": "0", "InpTargetR": "2.0",
        "InpRiskPercent": "0.5", "InpEMAFilter": "true", "InpTouchEntry": "false",
    }
    if len(values) != 76 or any(not mt5.same(values.get(k), v) for k, v in required.items()):
        raise RuntimeError(f"Frozen inputs mismatch for {symbol}.")
    if variant in ("research_false", "research_true"):
        val = "true" if variant == "research_true" else "false"
        raw = raw.rstrip("\r\n") + f"\r\nInpResearchBlockGBPUSDShorts={val}\r\n"
        values["InpResearchBlockGBPUSDShorts"] = val
    folder.mkdir(parents=True, exist_ok=True)
    preset_path = folder / f"{symbol}_{variant}.set"
    preset_path.write_bytes(raw.encode("utf-16"))
    if mt5.file_inputs(preset_path) != values:
        raise RuntimeError(f"Preset round-trip failed: {preset_path}")
    shutil.copyfile(preset_path, mt5.TERMINAL / "MQL5/Profiles/Tester" / preset_path.name)
    return preset_path, values


def config_for(symbol: str, expert: str, preset_name: str, report: Path, period: tuple[str, str]):
    text = mt5.config_text(symbol, expert, preset_name, report)
    replacements = {
        "FromDate": period[0], "ToDate": period[1], "Deposit": str(DEPOSIT),
        "ExecutionMode": str(DELAY_MS),
    }
    for key, value in replacements.items():
        pattern = rf"(?m)^{key}=.*$"
        text, n = re.subn(pattern, f"{key}={value}", text)
        if n != 1:
            raise RuntimeError(f"Could not set exactly one {key} in tester config.")
    return text


def trade_rows(deals):
    rows, entry = [], None
    for deal in deals:
        if deal.get("Direction") == "in":
            if entry is not None:
                raise RuntimeError("Overlapping/partial entry in single-symbol report.")
            entry = {
                "entry_time": deal["Time"], "side": deal["Type"].upper(),
                "volume": Decimal(deal["Volume"]), "entry_price": deal["Price"],
                "entry_comment": deal.get("Comment", ""),
                "cash": Decimal(deal["Commission"] or "0") + Decimal(deal["Swap"] or "0"),
            }
        elif deal.get("Direction") == "out" and entry is not None:
            volume = Decimal(deal["Volume"])
            if volume != entry["volume"]:
                raise RuntimeError("Partial/mismatched exit; manual reconciliation required.")
            net = entry["cash"] + Decimal(deal["Profit"] or "0") + Decimal(deal["Commission"] or "0") + Decimal(deal["Swap"] or "0")
            row = dict(entry)
            row.update(exit_time=deal["Time"], exit_price=deal["Price"], exit_comment=deal.get("Comment", ""), net=float(net))
            rows.append(row)
            entry = None
    if entry is not None:
        raise RuntimeError("Unclosed position in tester report.")
    return rows


def normalized_deals(deals):
    keys = ("Time", "Symbol", "Type", "Direction", "Volume", "Price", "Commission", "Swap", "Profit", "Comment")
    return [tuple(row.get(k, "") for k in keys) for row in deals if row.get("Direction") in ("in", "out")]


def normalized_orders(orders):
    keys = ("Open Time", "Symbol", "Type", "Volume", "S / L", "T / P", "State", "Comment")
    return [tuple(row.get(k, "") for k in keys) for row in orders]


def summarize_trades(rows):
    nets = [Decimal(str(r["net"])) for r in rows]
    stressed_nets = [net - r["volume"] * EXTRA_COST for net, r in zip(nets, rows)]
    winners = [n for n in nets if n > 0]
    losers = [n for n in nets if n < 0]
    stressed_winners = [n for n in stressed_nets if n > 0]
    lots = sum((r["volume"] for r in rows), Decimal(0))
    net = sum(nets, Decimal(0))
    return {
        "trades": len(rows), "wins": len(winners), "losses": len(losers),
        "flat": len(rows) - len(winners) - len(losers),
        "win_rate_pct": round(len(winners) / len(rows) * 100, 4) if rows else 0.0,
        "wins_after_extra_cost": len(stressed_winners),
        "win_rate_after_extra_cost_pct": round(len(stressed_winners) / len(rows) * 100, 4) if rows else 0.0,
        "net": round(float(net), 2),
        "net_after_extra_cost": round(float(net - lots * EXTRA_COST), 2),
        "extra_cost_stress": round(float(lots * EXTRA_COST), 2),
        "gross_wins": round(float(sum(winners, Decimal(0))), 2),
        "gross_losses": round(float(-sum(losers, Decimal(0))), 2),
        "profit_factor": round(float(sum(winners, Decimal(0)) / -sum(losers, Decimal(0))), 4) if losers else None,
        "average_win": round(float(sum(winners, Decimal(0)) / len(winners)), 2) if winners else None,
        "average_loss": round(float(sum(losers, Decimal(0)) / len(losers)), 2) if losers else None,
        "lots_round_trip": float(lots),
    }


def run_case(label: str, window: str, symbol: str, variant: str, expert: str, period: tuple[str, str]):
    folder = HERE / label / window / symbol / variant
    metrics_path, report_path = folder / "metrics.json", folder / "report.htm"
    if metrics_path.exists() and report_path.exists():
        old = json.loads(metrics_path.read_text(encoding="utf-8"))
        _, plan_hash = read_plan()
        plan_compatible = old.get("plan_sha256") == plan_hash or (
            label == "parity" and old.get("plan_sha256") == PRE_GATE_CLARIFICATION_PLAN)
        if plan_compatible and old.get("candidate_ex5_sha256") == CANDIDATE_EX5:
            if old.get("status") != "complete":
                raise RuntimeError(f"Existing case is incomplete; preserve it and do not silently reuse: {folder}")
            return old
        raise RuntimeError(f"Existing case belongs to a different plan/build: {folder}")
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", FROZEN)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.mq5", FROZEN_SOURCE)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA_FilterResearch.mq5", CANDIDATE_SOURCE)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA_FilterResearch.ex5", CANDIDATE_EX5)
    saved_run_path = folder / "run.json"
    recover_saved_run = (not metrics_path.exists() and report_path.exists() and saved_run_path.exists()
                         and (folder / "native_logs").is_dir())
    if recover_saved_run:
        run_info = json.loads(saved_run_path.read_text(encoding="utf-8"))
        if (run_info.get("plan_sha256") != read_plan()[1]
                or run_info.get("candidate_ex5_sha256") != CANDIDATE_EX5
                or run_info.get("history_range_end_exclusive") != list(period)):
            raise RuntimeError(f"Saved tester run belongs to a different plan/build/period: {folder}")
        preset_path = folder / f"{symbol}_{variant}.set"
        expected = mt5.file_inputs(preset_path)
        log_text = "\n".join(p.read_text(encoding="utf-8", errors="replace")
                              for p in (folder / "native_logs").glob("*.txt"))
        live_before = run_info.get("live_terminal_pids_before", [])
        live_after = [p["pid"] for p in mt5.live_terminal_snapshot()]
        print(f"RECOVER saved tester report {label} {window} {symbol} {variant}", flush=True)
    else:
        if mt5.is_research_process_running():
            raise RuntimeError("Portable research terminal already running; refusing a second test.")
        mt5.guard_window()
        if shutil.disk_usage(HERE).free < 2 * 1024**3:
            raise RuntimeError("Research stopped below 2 GiB free; no cleanup performed.")
        live_before = [p["pid"] for p in mt5.live_terminal_snapshot()]
        preset_path, expected = make_set(symbol, variant, folder)
        cfg_path = folder / "tester.ini"
        cfg_path.write_text(config_for(symbol, expert, preset_path.name, report_path, period), encoding="ascii")
        offsets = {str(p): p.stat().st_size for p in mt5.native_log_files()}
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        cmd = [str(mt5.EXE), "/portable", "/skipupdate", f"/config:{cfg_path}"]
        print(f"START {label} {window} {symbol} {variant} delay={DELAY_MS}ms", flush=True)
        with subprocess.Popen(cmd, cwd=mt5.TERMINAL, startupinfo=startup) as proc:
            try:
                # Bounded ceiling for slow real-tick history downloads; does not change test parameters.
                proc.wait(timeout=3600)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill(); proc.wait(timeout=10)
        mt5.close_idle_research_terminal()
        log_text = mt5.collect_case_logs(folder, offsets)
        live_after = [p["pid"] for p in mt5.live_terminal_snapshot()]
    test_signature = re.compile(
        rf"testing of Experts[\\/]?{re.escape(expert)}\.ex5 from "
        rf"{re.escape(period[0])} 00:00 to {re.escape(period[1])} 00:00",
        re.I,
    )
    completed_test = re.compile(rf"{re.escape(symbol)},M5:.*?Test passed in", re.I)
    passed = bool(test_signature.search(log_text) and completed_test.search(log_text))
    if not recover_saved_run:
        run_info = {
            "return_code": proc.returncode, "passed": passed,
            "control_frozen_sha256": FROZEN, "candidate_ex5_sha256": CANDIDATE_EX5,
            "live_terminal_pids_before": live_before, "live_terminal_pids_after": live_after,
            "plan_sha256": read_plan()[1], "execution_mode_ms": DELAY_MS,
            "history_range_end_exclusive": list(period),
        }
    save(folder / "run.json", run_info)
    if not passed or not report_path.exists():
        interrupted = any(token in log_text.lower() for token in (
            "preliminary downloading of history ticks canceled", "no history data, stop testing"))
        status = "history_download_interrupted" if interrupted else "tester_failed_or_incomplete"
        save(metrics_path, {
            "status": status, "strategy_metrics_not_scored": True,
            "tester_success_signature": passed,
            "report_sha256": digest(report_path) if report_path.exists() else None,
            "plan_sha256": read_plan()[1], "candidate_ex5_sha256": CANDIDATE_EX5,
            "diagnostic_log_lines": [line for line in log_text.splitlines() if any(
                token in line.lower() for token in ("history ticks", "history data", "ticks downloaded", "test passed", "no history"))],
        })
        raise RuntimeError(f"Native tester did not complete the locked test ({status}); no strategy metrics scored: {folder}")
    if live_after != live_before:
        raise RuntimeError("Live terminal PID changed during research run.")
    fields, orders, deals = parsed_report(report_path)
    history = str(fields.get("History Quality", "unknown")).strip()
    if history != "100% real ticks":
        save(folder / "metrics.json", {"status": "inconclusive_history", "history_quality": history,
                                         "report_sha256": digest(report_path),
                                         "plan_sha256": read_plan()[1], "candidate_ex5_sha256": CANDIDATE_EX5,
                                         "native_tester_passed": passed,
                                         "history_quality_interpretation": "one-minute price-data quality; tick coverage is separately logged",
                                         "strategy_metrics_not_scored": True})
        raise RuntimeError(f"One-minute history quality did not meet 100% gate ({history}): {folder}")
    tick_starts = [d for d in re.findall(
        rf"{re.escape(symbol)}: ticks data begins from (\d{{4}}\.\d{{2}}\.\d{{2}})", log_text, re.I)]
    sync_spans = re.findall(
        rf"{re.escape(symbol)}: history ticks synchronized from (\d{{4}}\.\d{{2}}\.\d{{2}}) to (\d{{4}}\.\d{{2}}\.\d{{2}})",
        log_text, re.I)
    first_day, last_day = period[0], (dt.datetime.strptime(period[1], "%Y.%m.%d") - dt.timedelta(days=1)).strftime("%Y.%m.%d")
    covered_spans = [(a,b) for a,b in sync_spans if a <= first_day and b >= last_day]
    if not tick_starts or min(tick_starts) > first_day or not covered_spans:
        save(folder / "metrics.json", {"status": "inconclusive_tick_coverage", "history_quality": history,
                                         "ticks_data_begins_from": tick_starts,
                                         "history_ticks_synchronized_spans": sync_spans,
                                         "required_period": period,
                                         "report_sha256": digest(report_path), "plan_sha256": read_plan()[1],
                                         "candidate_ex5_sha256": CANDIDATE_EX5,
                                         "strategy_metrics_not_scored": True})
        raise RuntimeError(f"Native journal does not confirm tick coverage for the locked period: {folder}")
    native_inputs = fields.get("_native_inputs", {})
    if set(native_inputs) != set(expected) or any(not mt5.same(native_inputs.get(k), v) for k, v in expected.items()):
        raise RuntimeError(f"Native tester inputs differ from the registered preset: {folder}")
    expected_expert = expert
    if fields.get("Expert") != expected_expert or fields.get("Symbol") != symbol or "M5" not in fields.get("Period", ""):
        raise RuntimeError(f"Report identity mismatch: {folder}")
    if any(d not in fields.get("Period", "") for d in period):
        raise RuntimeError(f"Report date period mismatch: {folder}")
    if number(fields["Initial Deposit"]) != float(DEPOSIT):
        raise RuntimeError(f"Wrong tester deposit: {folder}")
    rows = trade_rows(deals)
    if len(rows) != int(number(fields["Total Trades"])):
        raise RuntimeError(f"Deal/trade count does not reconcile: {folder}")
    pooled = summarize_trades(rows)
    if abs(pooled["net"] - number(fields["Total Net Profit"])) > 0.02:
        raise RuntimeError(f"Deal P&L does not reconcile to native report: {folder}")
    dd_text = fields.get("Equity Drawdown Relative", "0%")
    dd_match = re.search(r"([\d.]+)%", dd_text)
    dd = float(dd_match.group(1)) if dd_match else None
    journal_lines = (folder / "EA_Journal.txt").read_text(encoding="utf-8").splitlines()
    blocked = sum(1 for line in journal_lines
                  if "RESEARCH FILTER blocked GBPUSD SHORT" in line)
    error_patterns = {
        "entry_retcode_rejections": re.compile(r"Entry attempt\s+\d+\s+retcode=", re.I),
        "close_failures": re.compile(r"Close failed:", re.I),
        "partial_close_failures": re.compile(r"Partial close failed:", re.I),
        "sl_modification_skipped_or_rejected": re.compile(r"SL modification skipped/rejected:", re.I),
    }
    order_errors = {name: sum(bool(pattern.search(line)) for line in journal_lines)
                    for name, pattern in error_patterns.items()}
    native_text = "\n".join(path.read_text(encoding="utf-8", errors="replace")
                              for path in (folder / "native_logs").glob("*.txt"))
    order_errors["explicit_invalid_stops"] = len(re.findall(r"invalid stops?", native_text, re.I))
    if variant == "research_true" and symbol == "GBPUSD" and blocked < 0:
        raise RuntimeError("Unexpected filter counter.")
    result = {
        "status": "complete", "study": label, "window": window, "symbol": symbol,
        "variant": variant, "expert": expert, "report": str(report_path),
        "report_sha256": digest(report_path), "preset_sha256": digest(preset_path),
        "history_quality": fields["History Quality"], "bars": int(number(fields["Bars"])),
        "ticks": int(number(fields["Ticks"])), "relative_equity_dd_pct": dd,
        "ticks_data_begins_from": min(tick_starts),
        "history_ticks_synchronized_spans": sync_spans,
        "blocked_short_signals": blocked, "plan_sha256": read_plan()[1],
        "order_error_events": order_errors,
        "order_error_total": sum(order_errors.values()),
        "candidate_ex5_sha256": CANDIDATE_EX5, "metrics": pooled,
        "trade_rows": rows,
    }
    save(metrics_path, result)
    with (folder / "trades.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["entry_time","side","volume","entry_price","exit_time","exit_price","net"])
        writer.writeheader(); writer.writerows(rows)
    print(f"DONE {label} {window} {symbol} {variant}: trades={pooled['trades']} wins={pooled['wins']} net={pooled['net']:.2f} after_cost={pooled['net_after_extra_cost']:.2f} bars={result['bars']}", flush=True)
    return result


def compare_parity(control, candidate):
    a = parsed_report(Path(control["report"]))
    b = parsed_report(Path(candidate["report"]))
    return {
        "control": "frozen ORB_EA.ex5",
        "candidate_false": "ORB_EA_FilterResearch.ex5 / research flag false",
        "symbol": control["symbol"],
        "same_deals": normalized_deals(a[2]) == normalized_deals(b[2]),
        "same_orders": normalized_orders(a[1]) == normalized_orders(b[1]),
        "same_bars": control["bars"] == candidate["bars"],
        "same_ticks": control["ticks"] == candidate["ticks"],
        "same_history_quality": control["history_quality"] == candidate["history_quality"],
        "no_increase_in_order_errors": all(
            candidate["order_error_events"].get(name, 0) <= control["order_error_events"].get(name, 0)
            for name in control["order_error_events"].keys() | candidate["order_error_events"].keys()),
        "control_order_errors": control["order_error_events"],
        "candidate_order_errors": candidate["order_error_events"],
        "control_net": control["metrics"]["net"],
        "candidate_net": candidate["metrics"]["net"],
    }


def pool(rows):
    trades = sum(r["metrics"]["trades"] for r in rows)
    wins = sum(r["metrics"]["wins"] for r in rows)
    stressed_wins = sum(r["metrics"]["wins_after_extra_cost"] for r in rows)
    return {
        "trades": trades, "wins": wins,
        "win_rate_pct": round(100 * wins / trades, 4) if trades else 0.0,
        "wins_after_extra_cost": stressed_wins,
        "win_rate_after_extra_cost_pct": round(100 * stressed_wins / trades, 4) if trades else 0.0,
        "net": round(sum(r["metrics"]["net"] for r in rows), 2),
        "net_after_extra_cost": round(sum(r["metrics"]["net_after_extra_cost"] for r in rows), 2),
        "gross_wins": round(sum(r["metrics"]["gross_wins"] for r in rows), 2),
        "gross_losses": round(sum(r["metrics"]["gross_losses"] for r in rows), 2),
        "profit_factor": round(sum(r["metrics"]["gross_wins"] for r in rows) / sum(r["metrics"]["gross_losses"] for r in rows), 4)
            if sum(r["metrics"]["gross_losses"] for r in rows) else None,
    }


def evaluate_window(pair_rows):
    control = pool([a for a, _ in pair_rows])
    candidate = pool([b for _, b in pair_rows])
    matched = {a["symbol"]: a["history_quality"] == b["history_quality"] == "100% real ticks"
              and a["bars"] == b["bars"] and a["ticks"] == b["ticks"] for a,b in pair_rows}
    dd_delta = {a["symbol"]: round(b["relative_equity_dd_pct"]-a["relative_equity_dd_pct"],2) for a,b in pair_rows}
    error_delta = {a["symbol"]: {name: b["order_error_events"].get(name, 0) - a["order_error_events"].get(name, 0)
                                  for name in (a["order_error_events"].keys() | b["order_error_events"].keys())}
                   for a, b in pair_rows}
    return {
        "control": control, "candidate": candidate, "matched_history": matched,
        "drawdown_change_percentage_points": dd_delta,
        "order_error_change_by_pair": error_delta,
        "candidate_trade_retention_pct": round(100*candidate["trades"]/control["trades"],2) if control["trades"] else 0.0,
        "checks": {
            "all_pairs_have_matched_100pct_real_ticks": all(matched.values()),
            "higher_cost_adjusted_win_rate_by_at_least_3pp": candidate["win_rate_after_extra_cost_pct"]-control["win_rate_after_extra_cost_pct"] >= 3.0,
            "positive_after_cost_and_at_least_25_higher": candidate["net_after_extra_cost"] > 0 and candidate["net_after_extra_cost"]-control["net_after_extra_cost"] >= 25.0,
            "no_pair_drawdown_increase": all(x <= 0 for x in dd_delta.values()),
            "retains_at_least_75pct_trades": candidate["trades"]*4 >= control["trades"]*3,
            "no_increase_in_order_errors": all(delta <= 0 for pair in error_delta.values() for delta in pair.values()),
        },
    }


def main():
    plan, plan_hash = read_plan()
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", FROZEN)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.mq5", FROZEN_SOURCE)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA_FilterResearch.mq5", CANDIDATE_SOURCE)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA_FilterResearch.ex5", CANDIDATE_EX5)
    baseline, variant = {}, {}
    all_results = {"parity": {}, "full": {}, "half1": {}, "half2": {}}
    for symbol in SYMBOLS:
        frozen = run_case("parity", "parity", symbol, "frozen", "ORB_EA", PERIODS["parity"])
        research_false = run_case("parity", "parity", symbol, "research_false", "ORB_EA_FilterResearch", PERIODS["parity"])
        parity = compare_parity(frozen, research_false)
        all_results["parity"][symbol] = parity
        save(HERE / "progress.json", {"plan_sha256": plan_hash, "status": "parity", "results": all_results})
        if not (parity["same_deals"] and parity["same_orders"] and parity["same_bars"] and parity["same_ticks"] and parity["same_history_quality"]):
            save(HERE / "summary.json", {"plan_sha256": plan_hash, "status": "STOP_PARITY_MISMATCH", "results": all_results, "pass": False})
            raise RuntimeError(f"Research build false setting did not reproduce frozen behavior for {symbol}.")
    for window in ("full", "half1", "half2"):
        pair_rows=[]
        period=PERIODS[window]
        for symbol in SYMBOLS:
            control=run_case("study",window,symbol,"research_false","ORB_EA_FilterResearch",period)
            candidate=run_case("study",window,symbol,"research_true","ORB_EA_FilterResearch",period)
            pair_rows.append((control,candidate))
        all_results[window]=evaluate_window(pair_rows)
        save(HERE / "progress.json", {"plan_sha256":plan_hash,"status":"running","results":all_results})
    full=all_results["full"]
    controls=full["control"]["trades"]
    top_checks={
        "minimum_sample_150_control_trades": controls>=150,
        "full_window_pass": all(full["checks"].values()),
        "subperiod_cost_adjusted_win_rate_not_lower": all(all_results[w]["candidate"]["win_rate_after_extra_cost_pct"]>=all_results[w]["control"]["win_rate_after_extra_cost_pct"] for w in ("half1","half2")),
        "subperiod_after_cost_not_lower": all(all_results[w]["candidate"]["net_after_extra_cost"]>=all_results[w]["control"]["net_after_extra_cost"] for w in ("half1","half2")),
        "subperiod_no_pair_drawdown_increase": all(all(x<=0 for x in all_results[w]["drawdown_change_percentage_points"].values()) for w in ("half1","half2")),
        "subperiod_no_increase_in_order_errors": all(all(delta<=0 for pair in all_results[w]["order_error_change_by_pair"].values() for delta in pair.values()) for w in ("half1","half2")),
    }
    parity_ok=all(x["same_deals"] and x["same_orders"] and x["same_bars"] and x["same_ticks"] and x["same_history_quality"] and x["no_increase_in_order_errors"] for x in all_results["parity"].values())
    top_checks["control_variant_parity"] = parity_ok
    passed=all(top_checks.values())
    save(HERE / "summary.json", {"plan_sha256":plan_hash,"status":"PASS" if passed else "FAIL","pass_criteria":top_checks,"results":all_results,"pass":passed,"deployment_state":"not deployed; backtest only"})
    print(json.dumps({"plan_sha256":plan_hash,"status":"PASS" if passed else "FAIL","pass_criteria":top_checks},indent=2),flush=True)

if __name__=="__main__":
    main()
