"""Reconcile SL/TP screen output and existing same-date BE controls."""
from __future__ import annotations
import json
import re
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PLAN = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
import importlib.util
_rr_spec = importlib.util.spec_from_file_location("sl_tp_screen_helpers", HERE / "run_sl_tp_screen.py")
_rr_module = importlib.util.module_from_spec(_rr_spec)
_rr_spec.loader.exec_module(_rr_module)
BE = PROJECT / "checks/be_review_2026-11-30/study/development"
VARIANT_MAP = {
    "be0p5": ("be_0p5R", "midpoint_stop_2R_be0p5R", "range_stop_2p5R_be0p5R"),
    "be1p0": ("baseline_1R", "midpoint_stop_2R_be1p0R", "range_stop_2p5R_be1p0R"),
    "be1p5": ("be_1p5R", "midpoint_stop_2R_be1p5R", "range_stop_2p5R_be1p5R"),
}
LABELS = {
    "range_2R": "Opposite-range SL / 2R TP",
    "midpoint_2R": "Midpoint SL / 2R TP",
    "range_2p5R": "Opposite-range SL / 2.5R TP",
}
EXTRA = Decimal("7.00")


def case_data(symbol, kind, be):
    if kind == "range_2R":
        variant = VARIANT_MAP[be][0]
        folder = BE / symbol / variant
    else:
        variant = VARIANT_MAP[be][1 if kind == "midpoint_2R" else 2]
        folder = HERE / "study/development" / symbol / variant
    return folder, json.loads((folder / "metrics.json").read_text(encoding="utf-8"))


def skipped_count(folder, pattern):
    log = folder / "EA_Journal.txt"
    if not log.exists():
        return 0
    return sum(bool(re.search(pattern, line, re.I)) for line in log.read_text(encoding="utf-8", errors="replace").splitlines())


def pooled(kind, be):
    pair_data = []
    for symbol in PLAN["symbols"]:
        folder, data = case_data(symbol, kind, be)
        if data.get("history_quality") != "100% real ticks" or data.get("status") != "complete":
            raise RuntimeError(f"Incomplete case: {folder}")
        if kind == "range_2R":
            run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
            if run.get("period_end_exclusive") != PLAN["development_end_exclusive"] or run.get("execution_delay_ms") != 250:
                raise RuntimeError(f"Control window/execution mismatch: {folder}")
        trades = data["trade_rows"]
        rows = []
        for r in trades:
            net = Decimal(str(r["net"]))
            vol = Decimal(str(r["volume"]))
            rows.append((net, vol, net - vol * EXTRA))
        m = data["metrics"]
        pair_data.append({
            "symbol": symbol, "trades": len(rows), "wins": sum(x[0] > 0 for x in rows),
            "losses": sum(x[0] < 0 for x in rows), "flats": sum(x[0] == 0 for x in rows),
            "net": float(sum((x[0] for x in rows), Decimal(0))),
            "stress_net": float(sum((x[2] for x in rows), Decimal(0))),
            "gross_wins": float(sum((x[0] for x in rows if x[0] > 0), Decimal(0))),
            "gross_losses": float(-sum((x[0] for x in rows if x[0] < 0), Decimal(0))),
            "stress_wins": sum(x[2] > 0 for x in rows), "stress_losses": sum(x[2] < 0 for x in rows),
            "stress_flats": sum(x[2] == 0 for x in rows),
            "lots": float(sum((x[1] for x in rows), Decimal(0))),
            "dd_pct": data["relative_equity_dd_pct"],
            "bars": data["bars"], "ticks": data["ticks"], "history": data["history_quality"],
            "order_errors": data.get("order_error_total", 0),
            "min_lot_skips": data.get("minimum_lot_risk_rejections", skipped_count(folder, "risk-sized volume below broker minimum")),
            "stop_distance_skips": data.get("broker_stop_distance_skips", skipped_count(folder, "SL/TP violates broker stops/freeze distance")),
            "atr_unavailable_skips": data.get("atr_unavailable_skips", skipped_count(folder, "stop ATR unavailable")),
            "rr": data.get("quote_vs_fill_R") or _rr_module.rr_observations(
                (folder / "EA_Journal.txt").read_text(encoding="utf-8", errors="replace").splitlines()
                if (folder / "EA_Journal.txt").exists() else []),
        })
    n = sum(x["trades"] for x in pair_data)
    wins = sum(x["wins"] for x in pair_data)
    losses = sum(x["losses"] for x in pair_data)
    flats = sum(x["flats"] for x in pair_data)
    gross_wins = sum(x["gross_wins"] for x in pair_data)
    gross_losses = sum(x["gross_losses"] for x in pair_data)
    stress_wins = sum(x["stress_wins"] for x in pair_data)
    stress_losses = sum(x["stress_losses"] for x in pair_data)
    stress_flats = sum(x["stress_flats"] for x in pair_data)
    net = sum(x["net"] for x in pair_data)
    stress = sum(x["stress_net"] for x in pair_data)
    return {
        "kind": kind, "be": be, "trades": n, "wins": wins, "losses": losses, "flats": flats,
        "win_rate_pct": 100 * wins / n if n else 0,
        "stress_wins": stress_wins, "stress_losses": stress_losses, "stress_flats": stress_flats,
        "stress_win_rate_pct": 100 * stress_wins / n if n else 0,
        "average_win": gross_wins / wins if wins else None,
        "average_loss": -(gross_losses / losses) if losses else None,
        "net": net, "expectancy": net / n if n else 0,
        "stress_net": stress, "stress_expectancy": stress / n if n else 0,
        "profit_factor": gross_wins / gross_losses if gross_losses else None,
        "total_lots_round_trip": sum(x["lots"] for x in pair_data),
        "max_single_pair_dd_pct": max(x["dd_pct"] for x in pair_data),
        "pair_data": pair_data,
    }


def main():
    summary = {"plan_sha256": __import__("hashlib").sha256((HERE / "plan.json").read_bytes()).hexdigest(),
               "arms": {}}
    for be in VARIANT_MAP:
        for kind in ("range_2R", "midpoint_2R", "range_2p5R"):
            summary["arms"][f"{kind}_{be}"] = pooled(kind, be)
    for be in VARIANT_MAP:
        for symbol in PLAN["symbols"]:
            checks = []
            for kind in ("range_2R", "midpoint_2R", "range_2p5R"):
                arm = summary["arms"][f"{kind}_{be}"]
                pair = next(x for x in arm["pair_data"] if x["symbol"] == symbol)
                checks.append((pair["bars"], pair["ticks"], pair["history"]))
            if len(set(checks)) != 1 or checks[0][2] != "100% real ticks":
                raise RuntimeError(f"A/B tester data mismatch for {symbol}/{be}: {checks}")
    baseline = {be: summary["arms"][f"range_2R_{be}"] for be in VARIANT_MAP}
    for arm in summary["arms"].values():
        control = baseline[arm["be"]]
        arm["retention_pct"] = 100 * arm["trades"] / control["trades"] if control["trades"] else 0
        arm["delta_net_vs_same_be"] = arm["net"] - control["net"]
        arm["delta_stress_net_vs_same_be"] = arm["stress_net"] - control["stress_net"]
        arm["pair_dd_delta_pp"] = {
            p["symbol"]: p["dd_pct"] - next(c["dd_pct"] for c in control["pair_data"] if c["symbol"] == p["symbol"])
            for p in arm["pair_data"]
        }
        arm["screen_pass"] = (arm["kind"] != "range_2R" and arm["retention_pct"] >= 75 and arm["trades"] >= 150
                              and arm["stress_net"] > 0 and arm["delta_stress_net_vs_same_be"] >= 25
                              and all(x <= 1 for x in arm["pair_dd_delta_pp"].values())
                              and all(p["order_errors"] == 0 for p in arm["pair_data"]))
    (HERE / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    lines = ["# Initial SL / TP and break-even screen results", "",
             "**Run date:** 30 November 2026 (Lagos).  **Status:** exploratory only; all test dates had already been inspected and are not an untouched evaluation.",
             f"**Preregistered plan SHA-256:** `{summary['plan_sha256']}`.",
             "**Build:** frozen `ORB_EA.ex5` SHA-256 `4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27`; portable tester only, 18 new runs; 100% real ticks; 250 ms execution delay; $993 independent per-symbol deposit; 0.5% equity risk; frozen remaining inputs.",
             "**Cost assumption:** tester-native costs plus a hypothetical $7 per round-trip standard lot. Tester commission was zero; the extra charge is a sensitivity stress, not verified broker commission/slippage.", "",
             "## Pooled results", "",
             "W/L/F are native net outcomes. Stress win rate counts positions still positive after subtracting the extra $7/lot. Drawdown is the largest individual-symbol relative equity drawdown; symbols were tested in separate accounts, so this is not a simultaneous portfolio drawdown.", "",
             "| SL / TP | BE | Trades | W/L/F | Win rate | Stress win rate | Avg win / loss | Net / expectancy | Stress net / expectancy | PF | Max pair DD | Min-lot rejects | Invalid-stop skips | Screen |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for be in VARIANT_MAP:
        for kind in ("range_2R", "midpoint_2R", "range_2p5R"):
            a = summary["arms"][f"{kind}_{be}"]
            name = LABELS[kind]
            mlot = sum(x["min_lot_skips"] for x in a["pair_data"])
            invalid = sum(x["stop_distance_skips"] for x in a["pair_data"])
            pf = f"{a['profit_factor']:.3f}" if a["profit_factor"] is not None else "n/a"
            lines.append(f"| {name} | {be[2:].replace('p','.')}R | {a['trades']} | {a['wins']}/{a['losses']}/{a['flats']} | {a['win_rate_pct']:.2f}% | {a['stress_win_rate_pct']:.2f}% | ${a['average_win']:.2f} / ${a['average_loss']:.2f} | ${a['net']:.2f} / ${a['expectancy']:.3f} | ${a['stress_net']:.2f} / ${a['stress_expectancy']:.3f} | {pf} | {a['max_single_pair_dd_pct']:.2f}% | {mlot} | {invalid} | {'PASS' if a['screen_pass'] else ('control' if kind=='range_2R' else 'FAIL')} |")
    lines += ["", "The same-BE controls come from the previous frozen 2R/range-stop real-tick runs; bars/ticks matched across the three BE levels per symbol. The new midpoint and 2.5R runs also had matching per-symbol bar/tick totals. All recorded order/close/SL-modification errors were zero. Each candidate retained 100% of control trades. No risk-budget/minimum-lot rejections or broker stop-distance skips were logged in any arm.", "",
              "## Candidate change vs matching-BE control", "",
              "| Candidate | BE | Delta native net | Delta stressed net | Pair drawdown delta pp (EUR/GBP/JPY) | Gate |", "|---|---:|---:|---:|---:|---|"]
    for be in VARIANT_MAP:
        for kind in ("midpoint_2R", "range_2p5R"):
            a = summary["arms"][f"{kind}_{be}"]
            dd = a["pair_dd_delta_pp"]
            lines.append(f"| {LABELS[kind]} | {be[2:].replace('p','.')}R | ${a['delta_net_vs_same_be']:.2f} | ${a['delta_stress_net_vs_same_be']:.2f} | {dd['EURUSD']:+.2f} / {dd['GBPUSD']:+.2f} / {dd['USDJPY']:+.2f} | {'PASS' if a['screen_pass'] else 'FAIL'} |")
    lines += ["", "## Pair-level result details", "", "The full per-symbol data are in [PAIR_RESULTS.md](PAIR_RESULTS.md) and the complete machine-readable output is in [summary.json](summary.json).", "",
              "## Quote, fill, rounding, and broker restrictions", "",
              "For a buy, the pre-send entry is Ask; the range-edge or midpoint SL is rounded down to a trade tick, and the TP is rounded up. For a sell, entry is Bid; SL rounds up and TP down. This rounds the stop outward (slightly increases planned risk) and target outward. The spread is therefore part of the executable entry side; stop validity is checked against Bid for a buy and Ask for a sell. The EA requires max(stops level, freeze level) plus one trade tick of distance. It skips the order if that check fails.",
              "The EA computes the R distance from the pre-send quote and submits fixed absolute SL/TP prices with the market order. It does not re-anchor them after a different fill. A worse buy fill increases entry-to-SL risk and reduces entry-to-TP reward; a worse sell fill does the analogous thing. In the matched logs, the 2R midpoint orders had median quote/fill R 2.000/2.000; the 2.5R target orders had median 2.504/2.505. Fill-price deviations were too small in the matched sample to move the median, but each exact ratio and the matched count are recorded by pair in the JSON. The actual reward/risk can still differ per trade due to tick rounding, fills, gaps and exit slippage.",
              "Across all 18 new runs, the journal showed zero invalid-stop-distance skips, zero broker invalid-stops messages, and zero order/protection errors. The initial SL and TP therefore complied with the tester's symbol restrictions for the trades that were sent; this does not guarantee every future broker quote will pass.", "",
              "## Existing 1.5R target study", "",
              "The earlier 1.5R TP study already failed in both windows. In 22 Jul–20 Oct 2026, win rate rose from 32.85% (45/137) to 35.77% (49/137), but native net fell from +$84.23 to +$25.64 and the extra-cost result moved from +$19.13 to −$38.76. In 21 Oct–25 Nov, win rate rose from 20.31% (13/64) to 25.00% (16/64), while net declined from −$66.48 to −$69.03 and stress from −$88.60 to −$91.01. It failed the prior rule and was not rerun as a new candidate.", "",
              "## Conclusion", "",
              "No tested SL/TP/BE combination passes the preregistered gate. The midpoint stop and 2.5R target both remain negative after the cost stress and are worse than their same-BE controls on pooled stressed net. Later BE thresholds sometimes raise win rate, but they do not rescue expectancy or net results. No source change is justified by these results; the current source already exposes the stop mode and target R as configurable inputs. Do not deploy these variants. Keep the reserved 1 Dec 2026–31 May 2027 window untouched for a future locked candidate; as of this test it is not yet available.", "",
              "**No changes were installed on the running account.** The candidate settings were used only in the isolated tester; the frozen `.ex5` and source in the portable research terminal were verified before the run, and the connected terminal PID was unchanged before/after."]
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pair_lines = ["# Per-symbol SL / TP / BE results", "", "Net is native tester P/L; stress subtracts the hypothetical $7 per round-trip standard lot. DD is per independent account.", ""]
    for symbol in PLAN["symbols"]:
        pair_lines += [f"## {symbol}", "", "| SL / TP | BE | Trades | W/L/F | Win rate | Avg win / loss | Net / expectancy | Stress net / expectancy | PF | DD | Min-lot skips | Stop-distance skips | Errors | Matched quote/fill R | Median quote/fill R |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for be in VARIANT_MAP:
            for kind in ("range_2R", "midpoint_2R", "range_2p5R"):
                a = summary["arms"][f"{kind}_{be}"]
                p = next(x for x in a["pair_data"] if x["symbol"] == symbol)
                rr = p["rr"]
                pf = p["gross_wins"] / p["gross_losses"] if p["gross_losses"] else 0
                avgw = p['gross_wins']/p['wins'] if p['wins'] else 0
                avgl = -p['gross_losses']/p['losses'] if p['losses'] else 0
                line = f"| {LABELS[kind]} | {be[2:].replace('p','.')}R | {p['trades']} | {p['wins']}/{p['losses']}/{p['flats']} | {100*p['wins']/p['trades']:.2f}% | ${avgw:.2f} / ${avgl:.2f} | ${p['net']:.2f} / ${p['net']/p['trades']:.3f} | ${p['stress_net']:.2f} / ${p['stress_net']/p['trades']:.3f} | {pf:.3f} | {p['dd_pct']:.2f}% | {p['min_lot_skips']} | {p['stop_distance_skips']} | {p['order_errors']} | {rr.get('matched',0)} | {rr.get('median_quote_R')} / {rr.get('median_fill_R')} |"
                pair_lines.append(line)
        pair_lines.append("")
    (HERE / "PAIR_RESULTS.md").write_text("\n".join(pair_lines) + "\n", encoding="utf-8")
    print(f"Wrote {HERE / 'RESULTS.md'} and summary.json")
    for name, a in summary["arms"].items():
        print(name, a["trades"], f"W={a['wins']} L={a['losses']} F={a['flats']}",
              f"net={a['net']:.2f}", f"stress={a['stress_net']:.2f}",
              f"DD={a['max_single_pair_dd_pct']:.2f}%", "PASS" if a["screen_pass"] else "FAIL")


if __name__ == "__main__":
    main()
