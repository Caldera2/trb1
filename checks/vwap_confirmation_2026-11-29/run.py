"""Preregistered VWAP confirmation A/B test in the portable MT5 research terminal."""
from __future__ import annotations
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "checks" / "ablation"))
import run_ablation as mt5
sys.path.insert(0, str(PROJECT / "checks" / "risk_study"))
from analyze import parsed_report, number
sys.path.insert(0, str(PROJECT / "checks" / "direction_filter_2026-11-29"))
import run as helpers

FROZEN = "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27"
FROZEN_SOURCE = "1a9d3e0b6f9fe0e120b357cd4e158c604b5d3688150daa4b9ea3761762912837"
PLAN_PATH = HERE / "plan.json"
EXTRA_COST = Decimal("7.00")
DEPOSIT = Decimal("993")
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
PERIODS = {
    "full": ("2025.01.06", "2025.07.01"),
    "half1": ("2025.01.06", "2025.04.01"),
    "half2": ("2025.04.01", "2025.07.01"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False, default=str) + "\n", encoding="utf-8")


def plan_hash() -> str:
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    if plan["build_sha256"] != FROZEN:
        raise RuntimeError("Preregistered frozen build hash mismatch")
    return digest(PLAN_PATH)


def make_set(symbol: str, variant: str, folder: Path):
    src = mt5.FROZEN_PRESETS / f"ORB_{symbol}_DEMO.set"
    raw, values = mt5.read_set(src)
    if len(values) != 76 or values.get("InpVWAPFilter") != "false":
        raise RuntimeError(f"Unexpected frozen preset for {symbol}: input count/VWAP setting mismatch")
    enabled = "false" if variant == "control" else "true"
    text = mt5.set_value(raw, "InpVWAPFilter", enabled)
    values["InpVWAPFilter"] = enabled
    folder.mkdir(parents=True, exist_ok=True)
    preset = folder / f"{symbol}_{variant}.set"
    preset.write_bytes(text.encode("utf-16"))
    if mt5.file_inputs(preset) != values:
        raise RuntimeError(f"Preset round-trip failed: {preset}")
    shutil.copy2(preset, mt5.TERMINAL / "MQL5/Profiles/Tester" / preset.name)
    return preset, values


def collect_logs(folder: Path, offsets: dict[str, int]) -> str:
    log_dir = folder / "native_logs"
    log_dir.mkdir(exist_ok=True)
    parts = []
    for path in mt5.native_log_files():
        offset = offsets.get(str(path), 0)
        if path.stat().st_size <= offset:
            continue
        raw = path.read_bytes()[offset:]
        content = raw.decode("utf-16-le", errors="replace").lstrip("\ufeff")
        local_name = "__".join(path.relative_to(mt5.TERMINAL).parts)
        (log_dir / f"{local_name}.txt").write_text(content, encoding="utf-8")
        parts.append(content)
    collected = "\n".join(parts)
    (folder / "EA_Journal.txt").write_text(
        "\n".join(x for x in collected.splitlines() if "ORB_EA" in x) + "\n", encoding="utf-8")
    return collected


def run_case(window: str, symbol: str, variant: str, expected_live_pids: list[int]):
    period = PERIODS[window]
    folder = HERE / "study" / window / symbol / variant
    metrics_path, report_path = folder / "metrics.json", folder / "report.htm"
    registered_hash = plan_hash()
    if metrics_path.exists():
        old = json.loads(metrics_path.read_text(encoding="utf-8"))
        if old.get("plan_sha256") == registered_hash and old.get("status") == "complete":
            return old
        if old.get("status") == "history_download_interrupted":
            original_folder = folder
            for attempt in (2, 3, 4):
                retry = original_folder / f"retry{attempt}"
                retry_metrics = retry / "metrics.json"
                if not retry.exists():
                    folder = retry
                    break
                if not retry_metrics.exists():
                    raise RuntimeError(f"Incomplete retry folder exists; preserving it: {retry}")
                prior = json.loads(retry_metrics.read_text(encoding="utf-8"))
                if prior.get("status") == "complete" and prior.get("plan_sha256") == registered_hash:
                    return prior
                if prior.get("status") != "history_download_interrupted":
                    raise RuntimeError(f"Retry exists with status {prior.get('status')}; preserving it: {retry}")
            else:
                raise RuntimeError(f"All authorized retries are exhausted: {original_folder}")
            metrics_path, report_path = folder / "metrics.json", folder / "report.htm"
            if metrics_path.exists():
                raise RuntimeError(f"Retry already exists; preserving it: {folder}")
        else:
            raise RuntimeError(f"Refusing to reuse mismatched/incomplete case: {folder}")
    if folder.exists() and any(folder.iterdir()):
        raise RuntimeError(f"Refusing to overwrite partial case: {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", FROZEN)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.mq5", FROZEN_SOURCE)
    if mt5.is_research_process_running():
        raise RuntimeError("Portable research terminal is already running")
    mt5.guard_window()
    if shutil.disk_usage(HERE).free < 2 * 1024**3:
        raise RuntimeError("Research paused below 2 GiB free")
    before = [p["pid"] for p in mt5.live_terminal_snapshot()]
    if before != expected_live_pids:
        raise RuntimeError(f"Connected terminal process state changed: expected {expected_live_pids}, found {before}")

    preset, expected_inputs = make_set(symbol, variant, folder)
    cfg = mt5.config_text(symbol, "ORB_EA", preset.name, report_path)
    replacements = {"FromDate": period[0], "ToDate": period[1], "Deposit": str(DEPOSIT), "ExecutionMode": "250"}
    for key, value in replacements.items():
        cfg, n = re.subn(rf"(?m)^{key}=.*$", f"{key}={value}", cfg)
        if n != 1:
            raise RuntimeError(f"Could not set exactly one {key} in tester config")
    cfg_path = folder / "tester.ini"
    cfg_path.write_text(cfg, encoding="ascii")
    offsets = {str(p): p.stat().st_size for p in mt5.native_log_files()}
    save(folder / "run.json", {"started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                "period_end_exclusive": list(period), "plan_sha256": registered_hash,
                                "build_sha256": FROZEN, "live_terminal_pids_before": before,
                                "execution_delay_ms": 250, "variant": variant})
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    command = [str(mt5.EXE), "/portable", "/skipupdate", f"/config:{cfg_path}"]
    print(f"START {window} {symbol} {variant} {period[0]}..{period[1]}", flush=True)
    with subprocess.Popen(command, cwd=mt5.TERMINAL, startupinfo=startup) as proc:
        try:
            proc.wait(timeout=3600)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
    mt5.close_idle_research_terminal()
    log_text = collect_logs(folder, offsets)
    after = [p["pid"] for p in mt5.live_terminal_snapshot()]
    if after != before:
        raise RuntimeError(f"Connected terminal PID changed during research: {before} -> {after}")

    completed = bool(re.search(
        rf"testing of Experts[\\/]?ORB_EA\.ex5 from {re.escape(period[0])} 00:00 to {re.escape(period[1])} 00:00",
        log_text, re.I)) and bool(re.search(rf"{re.escape(symbol)},M5:.*?Test passed in", log_text, re.I))
    if not completed or not report_path.exists():
        interrupted = any(x in log_text.lower() for x in (
            "preliminary downloading of history ticks canceled", "no history data, stop testing"))
        status = "history_download_interrupted" if interrupted else "tester_failed_or_incomplete"
        save(metrics_path, {"status": status, "strategy_metrics_not_scored": True,
                            "plan_sha256": registered_hash, "build_sha256": FROZEN,
                            "relevant_logs": [x for x in log_text.splitlines() if any(y in x.lower() for y in (
                                "history ticks", "history data", "ticks downloaded", "test passed", "no history"))]})
        raise RuntimeError(f"Native tester did not complete; no strategy results scored: {status}")

    fields, orders, deals = parsed_report(report_path)
    if fields.get("History Quality") != "100% real ticks":
        save(metrics_path, {"status": "inconclusive_history_quality", "history_quality": fields.get("History Quality"),
                            "strategy_metrics_not_scored": True, "plan_sha256": registered_hash,
                            "report_sha256": digest(report_path)})
        raise RuntimeError(f"History Quality gate failed: {fields.get('History Quality')}")
    first_day = period[0]
    last_day = (dt.datetime.strptime(period[1], "%Y.%m.%d") - dt.timedelta(days=1)).strftime("%Y.%m.%d")
    tick_starts = re.findall(rf"{re.escape(symbol)}: ticks data begins from (\d{{4}}\.\d{{2}}\.\d{{2}})", log_text, re.I)
    sync_spans = re.findall(rf"{re.escape(symbol)}: history ticks synchronized from (\d{{4}}\.\d{{2}}\.\d{{2}}) to (\d{{4}}\.\d{{2}}\.\d{{2}})", log_text, re.I)
    if not tick_starts or min(tick_starts) > first_day or not any(a <= first_day and b >= last_day for a,b in sync_spans):
        save(metrics_path, {"status": "inconclusive_tick_coverage", "history_quality": fields.get("History Quality"),
                            "ticks_data_begins_from": tick_starts, "synchronized_spans": sync_spans,
                            "required_period": list(period), "strategy_metrics_not_scored": True,
                            "plan_sha256": registered_hash, "report_sha256": digest(report_path)})
        raise RuntimeError(f"Native journal does not prove full tick coverage: {folder}")
    native_inputs = fields.get("_native_inputs", {})
    if set(native_inputs) != set(expected_inputs) or any(not mt5.same(native_inputs.get(k), v) for k,v in expected_inputs.items()):
        raise RuntimeError(f"Native tester inputs mismatch: {folder}")
    if fields.get("Expert") != "ORB_EA" or fields.get("Symbol") != symbol or "M5" not in fields.get("Period", ""):
        raise RuntimeError(f"Native report identity mismatch: {folder}")
    if any(d not in fields.get("Period", "") for d in period) or number(fields.get("Initial Deposit", "0")) != float(DEPOSIT):
        raise RuntimeError(f"Native report period/deposit mismatch: {folder}")

    rows = helpers.trade_rows(deals)
    metrics = helpers.summarize_trades(rows)
    if len(rows) != int(number(fields.get("Total Trades", "0"))) or abs(metrics["net"]-number(fields.get("Total Net Profit", "0"))) > 0.02:
        raise RuntimeError(f"Deal list does not reconcile to native report: {folder}")
    bars, ticks = int(number(fields["Bars"])), int(number(fields["Ticks"]))
    dd_match = re.search(r"([\d.]+)%", fields.get("Equity Drawdown Relative", "0%"))
    journal = (folder / "EA_Journal.txt").read_text(encoding="utf-8").splitlines()
    native_text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in (folder / "native_logs").glob("*.txt"))
    patterns = {
        "entry_retcode_rejections": re.compile(r"Entry attempt\s+\d+\s+retcode=", re.I),
        "close_failures": re.compile(r"Close failed:", re.I),
        "partial_close_failures": re.compile(r"Partial close failed:", re.I),
        "sl_modification_skipped_or_rejected": re.compile(r"SL modification skipped/rejected:", re.I),
    }
    errors = {key: sum(bool(p.search(line)) for line in journal) for key,p in patterns.items()}
    errors["explicit_invalid_stops"] = len(re.findall(r"invalid stops?", native_text, re.I))
    errors["vwap_m1_coverage_failures"] = sum(bool(re.search(r"VWAP M1 coverage (?:incomplete|gap)", line, re.I)) for line in journal)
    result = {"status":"complete", "study":HERE.name, "window":window, "symbol":symbol, "variant":variant,
              "expert":"ORB_EA", "report":str(report_path), "report_sha256":digest(report_path),
              "preset_sha256":digest(preset), "history_quality":fields["History Quality"], "bars":bars, "ticks":ticks,
              "relative_equity_dd_pct":float(dd_match.group(1)) if dd_match else None,
              "ticks_data_begins_from":min(tick_starts), "history_ticks_synchronized_spans":sync_spans,
              "order_error_events":errors, "order_error_total":sum(errors.values()),
              "plan_sha256":registered_hash, "build_sha256":FROZEN, "metrics":metrics, "trade_rows":rows,
              "retry_of_interrupted_attempt":str((HERE/"study"/window/symbol/variant) if folder.name in ("retry2","retry3","retry4") else "")}
    save(metrics_path, result)
    with (folder / "trades.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["entry_time","side","volume","entry_price","exit_time","exit_price","net"])
        writer.writeheader(); writer.writerows(rows)
    print(f"DONE {window} {symbol} {variant}: trades={metrics['trades']} wins={metrics['wins_after_extra_cost']} aftercost_winrate={metrics['win_rate_after_extra_cost_pct']:.2f}% net={metrics['net_after_extra_cost']:.2f} bars={bars}", flush=True)
    return result


def pool(results):
    trades=sum(x["metrics"]["trades"] for x in results)
    wins=sum(x["metrics"]["wins_after_extra_cost"] for x in results)
    return {"trades":trades, "wins_after_cost":wins,
            "win_rate_after_cost_pct":round(100*wins/trades,4) if trades else 0.0,
            "net_after_cost":round(sum(x["metrics"]["net_after_extra_cost"] for x in results),2)}


def evaluate(pair_rows, window):
    control=[a for a,_ in pair_rows]
    candidate=[b for _,b in pair_rows]
    cpool, vpool=pool(control), pool(candidate)
    retention=round(100*vpool["trades"]/cpool["trades"],2) if cpool["trades"] else 0.0
    by_pair={}
    for a,b in pair_rows:
        by_pair[a["symbol"]]={
            "control_trades":a["metrics"]["trades"], "candidate_trades":b["metrics"]["trades"],
            "control_win_rate_after_cost_pct":a["metrics"]["win_rate_after_extra_cost_pct"],
            "candidate_win_rate_after_cost_pct":b["metrics"]["win_rate_after_extra_cost_pct"],
            "win_rate_delta_pp":round(b["metrics"]["win_rate_after_extra_cost_pct"]-a["metrics"]["win_rate_after_extra_cost_pct"],4),
            "control_net_after_cost":a["metrics"]["net_after_extra_cost"],
            "candidate_net_after_cost":b["metrics"]["net_after_extra_cost"],
            "drawdown_delta_pp":round(b["relative_equity_dd_pct"]-a["relative_equity_dd_pct"],4),
            "order_error_delta":{k:b["order_error_events"].get(k,0)-a["order_error_events"].get(k,0)
                                 for k in a["order_error_events"].keys()|b["order_error_events"].keys()},
            "same_history":a["history_quality"]==b["history_quality"]=="100% real ticks" and a["bars"]==b["bars"] and a["ticks"]==b["ticks"],
        }
    return {"control":cpool, "candidate":vpool, "candidate_trade_retention_pct":retention,
            "win_rate_delta_pp":round(vpool["win_rate_after_cost_pct"]-cpool["win_rate_after_cost_pct"],4),
            "net_delta_after_cost":round(vpool["net_after_cost"]-cpool["net_after_cost"],2), "pairs":by_pair}


def main():
    ph=plan_hash()
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", FROZEN)
    mt5.verify(mt5.TERMINAL / "MQL5/Experts/ORB_EA.mq5", FROZEN_SOURCE)
    live=mt5.live_terminal_snapshot()
    if len(live)!=1:
        raise RuntimeError(f"Expected one connected MT5 terminal PID, observed {live}")
    expected_live_pids=[live[0]["pid"]]
    results={}
    pair_results={w:{s:[] for s in SYMBOLS} for w in PERIODS}
    for symbol in SYMBOLS:
        for window in ("full","half1","half2"):
            a=run_case(window,symbol,"control",expected_live_pids)
            b=run_case(window,symbol,"candidate",expected_live_pids)
            pair_results[window][symbol]=[a,b]
            results[window]=evaluate([(pair_results[window][x][0],pair_results[window][x][1])
                                      for x in SYMBOLS if pair_results[window][x]],window)
            save(HERE/"progress.json",{"plan_sha256":ph,"state":"running","completed_case":f"{window}/{symbol}/candidate","partial_results":results})

    evaluated={w:evaluate([(pair_results[w][s][0],pair_results[w][s][1]) for s in SYMBOLS],w) for w in PERIODS}
    full=evaluated["full"]
    pair_win_deltas=[v["win_rate_delta_pp"] for v in full["pairs"].values()]
    minimum_bars_full=min(min(pair_results["full"][s][0]["bars"],pair_results["full"][s][1]["bars"]) for s in SYMBOLS)
    minimum_bars_halves=min(min(pair_results[w][s][0]["bars"],pair_results[w][s][1]["bars"]) for w in ("half1","half2") for s in SYMBOLS)
    criteria={
        "full_control_sample_at_least_150":full["control"]["trades"]>=150,
        "retention_at_least_75pct_each_window":all(evaluated[w]["candidate_trade_retention_pct"]>=75 for w in PERIODS),
        "full_cost_adjusted_win_rate_gain_at_least_3pp":full["win_rate_delta_pp"]>=3,
        "half_cost_adjusted_win_rate_not_lower":all(evaluated[w]["win_rate_delta_pp"]>=0 for w in ("half1","half2")),
        "at_least_two_pairs_improve_full_period":sum(x>0 for x in pair_win_deltas)>=2,
        "no_pair_full_win_rate_decline_over_2pp":all(x>=-2 for x in pair_win_deltas),
        "full_cost_adjusted_net_positive_and_25_higher":full["candidate"]["net_after_cost"]>0 and full["net_delta_after_cost"]>=25,
        "half_cost_adjusted_net_not_lower":all(evaluated[w]["net_delta_after_cost"]>=0 for w in ("half1","half2")),
        "no_pair_drawdown_increase_full_or_halves":all(evaluated[w]["pairs"][s]["drawdown_delta_pp"]<=0 for w in PERIODS for s in SYMBOLS),
        "no_order_error_increase_full_or_halves":all(delta<=0 for w in PERIODS for s in SYMBOLS for delta in evaluated[w]["pairs"][s]["order_error_delta"].values()),
        "all_pairs_matched_100pct_tick_history":all(evaluated[w]["pairs"][s]["same_history"] for w in PERIODS for s in SYMBOLS),
        "minimum_full_bars_3000":minimum_bars_full>=3000,
        "minimum_half_bars_1200":minimum_bars_halves>=1200,
    }
    passed=all(criteria.values())
    summary={"study_id":HERE.name,"plan_sha256":ph,"status":"PASS" if passed else "FAIL",
             "criteria":criteria,"windows":evaluated,"pass":passed,
             "build_sha256":FROZEN,"deployment":"not deployed; research backtest only"}
    save(HERE/"summary.json",summary)
    print(json.dumps({"status":summary["status"],"criteria":criteria},indent=2),flush=True)


if __name__=="__main__":
    main()
