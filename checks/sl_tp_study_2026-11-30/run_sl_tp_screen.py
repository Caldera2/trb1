"""Run the preregistered SL/TP x break-even screen in the portable MT5 tester."""
from __future__ import annotations
import datetime as dt
import hashlib
import importlib.util
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PLAN = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
spec = importlib.util.spec_from_file_location(
    "sl_tp_test_engine", PROJECT / "checks/vwap_confirmation_2026-11-29/run.py")
engine = importlib.util.module_from_spec(spec)
spec.loader.exec_module(engine)
engine.HERE = HERE
engine.PLAN_PATH = HERE / "plan.json"
engine.PERIODS = {"development": tuple(PLAN["development_end_exclusive"])}
engine.SYMBOLS = tuple(PLAN["symbols"])
engine.EXTRA_COST = Decimal(str(PLAN["additional_hypothetical_usd_per_round_trip_lot"]))

VARIANTS = {}
for stop_variant, values in PLAN["alternatives"].items():
    for be in PLAN["break_even_levels_R"]:
        be_label = be.replace(".", "p") + "R"
        VARIANTS[f"{stop_variant}_be{be_label}"] = {
            **values, "InpBreakEven": "true", "InpBreakEvenR": be
        }


def make_set(symbol: str, variant: str, folder: Path):
    raw, values = engine.mt5.read_set(
        engine.mt5.FROZEN_PRESETS / f"ORB_{symbol}_DEMO.set")
    required = {
        "InpStopMode": "0", "InpTargetMode": "0", "InpTargetR": "2.0",
        "InpBreakEven": "true", "InpBreakEvenR": "1.0", "InpRiskPercent": "0.5",
        "InpEMAFilter": "true", "InpTouchEntry": "false", "InpMaxTrades": "1",
        "InpMaxDailyLoss": "2.0", "InpRangeFilter": "false",
    }
    if len(values) != 76 or any(not engine.mt5.same(values.get(k), v) for k, v in required.items()):
        raise RuntimeError(f"Frozen input mismatch for {symbol}: {values}")
    for key, value in VARIANTS[variant].items():
        raw = engine.mt5.set_value(raw, key, value)
        values[key] = value
    folder.mkdir(parents=True, exist_ok=True)
    preset = folder / f"{symbol}_{variant}.set"
    preset.write_bytes(raw.encode("utf-16"))
    if engine.mt5.file_inputs(preset) != values:
        raise RuntimeError(f"Preset round-trip failed: {preset}")
    import shutil
    shutil.copy2(preset, engine.mt5.TERMINAL / "MQL5/Profiles/Tester" / preset.name)
    return preset, values


engine.make_set = make_set


def scan_journal(folder: Path):
    path = folder / "EA_Journal.txt"
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    minimum = sum("risk-sized volume below broker minimum" in line for line in lines)
    invalid_distance = sum("SL/TP violates broker stops/freeze distance" in line for line in lines)
    atr_unavailable = sum("stop ATR unavailable" in line for line in lines)
    return lines, {"minimum_lot_risk_rejections": minimum,
                   "broker_stop_distance_skips": invalid_distance,
                   "atr_unavailable_skips": atr_unavailable}


def rr_observations(lines):
    sizing, opened = [], []
    for line in lines:
        tm = re.search(r"\b(20\d\d\.\d\d\.\d\d \d\d:\d\d:\d\d)\b", line)
        if not tm:
            continue
        m = re.search(r"SIZING .*?final_volume=([0-9.]+).*?entry=([0-9.]+) SL=([0-9.]+)", line)
        if m:
            sizing.append({"time": tm.group(1), "volume": m.group(1), "quote": float(m.group(2)), "sl": float(m.group(3))})
        m = re.search(r"ORB (?:EURUSD|GBPUSD|USDJPY) OPEN (LONG|SHORT) entry=([0-9.]+) fill=([0-9.]+) SL=([0-9.]+) TP=([0-9.]+) lots=([0-9.]+)", line)
        if m:
            opened.append({"time": tm.group(1), "side": m.group(1), "entry_logged": float(m.group(2)),
                           "fill": float(m.group(3)), "sl": float(m.group(4)),
                           "tp": float(m.group(5)), "volume": m.group(6)})
    observations = []
    for op in opened:
        date = op["time"].split()[0]
        candidates = [x for x in sizing if x["time"].split()[0] == date and x["volume"] == op["volume"]
                     and abs(x["sl"] - op["sl"]) < 1e-8]
        if not candidates:
            continue
        q = min(candidates, key=lambda x: abs((dt.datetime.strptime(x["time"], "%Y.%m.%d %H:%M:%S") -
                                               dt.datetime.strptime(op["time"], "%Y.%m.%d %H:%M:%S")).total_seconds()))
        if op["side"] == "LONG":
            quote_r = (op["tp"] - q["quote"]) / (q["quote"] - op["sl"])
            actual_r = (op["tp"] - op["fill"]) / (op["fill"] - op["sl"])
            signed_slippage = op["fill"] - q["quote"]
        else:
            quote_r = (q["quote"] - op["tp"]) / (op["sl"] - q["quote"])
            actual_r = (op["fill"] - op["tp"]) / (op["sl"] - op["fill"])
            signed_slippage = q["quote"] - op["fill"]
        if actual_r > 0 and quote_r > 0:
            observations.append({"date": date, "side": op["side"], "quote_R": quote_r,
                                 "fill_R": actual_r, "adverse_entry_slippage_price": signed_slippage})
    if not observations:
        return {"matched": 0, "median_quote_R": None, "median_fill_R": None,
                "fill_R_below_quote_R_pct": None}
    def median(values):
        vals = sorted(values)
        n = len(vals)
        return vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
    return {"matched": len(observations),
            "median_quote_R": round(median([x["quote_R"] for x in observations]), 5),
            "median_fill_R": round(median([x["fill_R"] for x in observations]), 5),
            "fill_R_below_quote_R_pct": round(100 * sum(x["fill_R"] < x["quote_R"] for x in observations) / len(observations), 2),
            "observations": observations}


def main():
    ph = engine.plan_hash()
    engine.mt5.verify(engine.mt5.TERMINAL / "MQL5/Experts/ORB_EA.ex5", PLAN["build_sha256"])
    engine.mt5.verify(engine.mt5.TERMINAL / "MQL5/Experts/ORB_EA.mq5", PLAN["source_sha256"])
    live = engine.mt5.live_terminal_snapshot()
    if len(live) != 1:
        raise RuntimeError(f"Expected one live terminal process, found {live}")
    live_pids = [live[0]["pid"]]
    results = {}
    for symbol in engine.SYMBOLS:
        results[symbol] = {}
        for variant in VARIANTS:
            result = engine.run_case("development", symbol, variant, live_pids)
            case_folder = Path(result["report"]).parent
            lines, skips = scan_journal(case_folder)
            result.update(skips)
            result["quote_vs_fill_R"] = rr_observations(lines)
            engine.save(case_folder / "metrics.json", result)
            results[symbol][variant] = result
            engine.save(HERE / "progress.json", {"plan_sha256": ph, "completed": f"{symbol}/{variant}", "results": results})
    after = engine.mt5.live_terminal_snapshot()
    if [p["pid"] for p in after] != live_pids:
        raise RuntimeError(f"Live terminal changed during research: {live_pids} -> {after}")
    engine.save(HERE / "screen_results.json", {"plan_sha256": ph, "status": "complete_exploratory_not_holdout",
                                                  "live_terminal_pids_before_after": {"before": live_pids, "after": [p["pid"] for p in after]},
                                                  "results": results})
    print("ALL CASES COMPLETE", len(engine.SYMBOLS) * len(VARIANTS), flush=True)


if __name__ == "__main__":
    main()
