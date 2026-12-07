"""Decompose frozen V4 evidence without recomputing trades or reading any quote tape."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "checks/orb_v4"
OUT = ROOT / "checks/orb_v41"
CONTROLS = ("Random", "ORB", "Trend")
PRIORITY = ("FVG", "OTE", "SilverBullet", "Breaker", "MMBM", "MMSM", "BPR", "VolumeImbalance")

QUALITY = {
    "news": "native_context_rejections", "low_volatility": "native_context_rejections",
    "regime_treatment": "native_context_rejections", "quality": "native_context_rejections",
    "killzone": "native_context_rejections", "H1_bias": "native_context_rejections",
    "M1_confirmation": "native_context_rejections", "legacy_risk_filter": "native_context_rejections",
    "liquidity_or_stop": "native_liquidity_or_stop_rejections", "broker_stops": "native_stop_geometry_rejections",
    "limit_distance": "native_stop_geometry_rejections", "limit_distance_atr": "native_entry_rejections",
    "trigger_invalidated": "native_entry_rejections", "late_quote": "native_entry_rejections",
    "spread_points": "native_spread_rejections", "spread_to_stop": "native_spread_rejections",
    "spread_to_reward": "native_spread_rejections", "duplicate_setup": "native_duplicate_rejections",
    "shadow_eligible": "eligible_shadow",
}
REPLAY = {
    "spread_limit": "replay_spread_rejections", "pending_spread_canceled": "replay_spread_rejections",
    "minimum_lot_over_budget": "replay_minimum_lot_rejections", "filled": "hypothetical_fills",
}


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def key(row):
    return tuple(row[field] for field in ("period", "symbol", "experiment"))


def evidence(root):
    source = root / "results"
    aggregates = defaultdict(Counter)
    signatures = defaultdict(set)
    detail = Counter()
    for row in read(source / "native_scan_coverage.csv"):
        aggregates[key(row)][row["stage"]] += int(row["count"])
    for row in read(source / "opportunity_dataset.csv"):
        if row["source"] != "native_shadow":
            continue
        native_key = key(row)
        counts = aggregates[native_key]
        counts["emitted_proposals"] += 1
        signatures[native_key].add((row["session"], row["session_start_msc"], row["setup"], row["direction"]))
        disposition, replay = row["disposition"], row["replay_status"]
        assert row["mode"] == "Shadow"
        counts[QUALITY.get(disposition, "other_native_rejections")] += 1
        if disposition == "shadow_eligible" and replay not in REPLAY:
            counts["other_replay_rejections"] += 1
        if replay in REPLAY:
            counts[REPLAY[replay]] += 1
        detail[(*native_key, "native", disposition)] += 1
        detail[(*native_key, "replay", replay)] += 1
    return aggregates, signatures, detail


def build_funnel(root):
    protocol = json.loads((root / "protocol.json").read_text(encoding="utf-8"))
    source = root / "results"
    aggregates, signatures, detail = evidence(root)
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    coverage = {(r["period"], r["symbol"]): r["status"] for r in manifest["cases"]}
    performance = {key(r): r for r in read(source / "performance.csv")}
    exclusions = {(*key(r), r["control"]): r for r in read(source / "exclusions.csv")}
    rows = []
    for period in protocol["periods"]:
        for symbol in protocol["symbols"]:
            for model in protocol["experiments"][:21]:
                group = period, symbol, model
                counts = aggregates[group]
                available = coverage.get((period, symbol)) == "analyzed"
                item = dict(period=period, symbol=symbol, experiment=model,
                            coverage="analyzed" if available else "unavailable",
                            market_evaluations=counts["usable_session_bars"],
                            time_window_evaluations=counts["time_window_bars"],
                            observed_distinct_formations_lower_bound=len(signatures[group]),
                            pre_emission_formations="", emitted_proposals=counts["emitted_proposals"])
                for label in dict.fromkeys(QUALITY.values()):
                    item[label] = counts[label]
                item["other_native_rejections"] = counts["other_native_rejections"]
                item["market_context_unavailable_bars_symbol"] = aggregates[
                    (period, symbol, "ORB")]["unavailable_context_bars"]
                for label in (*dict.fromkeys(REPLAY.values()), "other_replay_rejections"):
                    item[label] = counts[label]
                item["nonoverlapping_observations"] = int(performance[group]["independent_fills"])
                for name in CONTROLS:
                    row = exclusions[(*group, name)]
                    prefix = name.lower()
                    for stage in ("missing_control", "stratum_mismatch", "reused_control",
                                  "overlapping_control", "matched"):
                        item[f"{prefix}_{stage}"] = int(row[stage])
                    assert sum(int(row[stage]) for stage in ("missing_control", "stratum_mismatch", "reused_control",
                                                            "overlapping_control", "matched")) == item["nonoverlapping_observations"]
                assert sum(item[label] for label in set(QUALITY.values())) + item[
                    "other_native_rejections"] == item["emitted_proposals"]
                assert sum(item[label] for label in set(REPLAY.values())) + item[
                    "other_replay_rejections"] == item["eligible_shadow"]
                rows.append(item)
    status = [dict(period=period, symbol=symbol, experiment=model, stage=stage, observed_status=state, count=count)
              for (period, symbol, model, stage, state), count in sorted(detail.items())]
    return rows, status


def shortfalls(root):
    policy = json.loads((root / "protocol.json").read_text(encoding="utf-8"))
    stats = policy["statistics"]
    may, november = policy["evaluation_periods"]
    comparisons = {(r["experiment"], r["symbol"], r["control"], r["period"]): r
                   for r in read(root / "results/comparisons.csv")}
    results = []
    for model in policy["experiments"]:
        for symbol in policy["symbols"]:
            for control in policy["controls"]:
                identity = model, symbol, control
                item = dict(experiment=model, symbol=symbol, control=control)
                block_deficit = 0
                date_deficit = 0
                for period in (may, november):
                    row = comparisons[(*identity, period)]
                    matches, dates = int(row["matches"]), int(row["broker_dates"])
                    needed_matches = max(0, stats["min_period_matches"] - matches)
                    needed_dates = max(0, stats["min_period_dates"] - dates)
                    block_deficit += max(needed_matches, needed_dates)
                    date_deficit += needed_dates
                    item.update({f"{period}_matches": matches, f"{period}_broker_dates": dates,
                                 f"{period}_match_shortfall": needed_matches, f"{period}_date_shortfall": needed_dates})
                pooled = comparisons[(*identity, "evaluation_pooled")]
                matches = int(pooled["matches"])
                pooled_missing = max(0, stats["min_total_matches"] - matches)
                item.update(pooled_matches=matches, pooled_match_shortfall=pooled_missing,
                            min_additional_nonoverlapping_matches=max(pooled_missing, block_deficit),
                            min_additional_distinct_dates=date_deficit,
                            reached_sample_gate=pooled["primary_test"] == "True")
                assert item["reached_sample_gate"] == (item["min_additional_nonoverlapping_matches"] == 0)
                results.append(item)
    assert len(results) == stats["family_size"]
    return results


def priority_report(rows):
    lines = ["# Priority detector conversion", "", "Counts aggregate the two frozen evaluation windows and the five instruments.",
             "A scan is one model, session, bar and direction. Geometry includes the combined native liquidity/stop rejection.",
             "", "| Detector | Window scans | Distinct observed setups | Proposals | Geometry | Native spread | Shadow | Fills | Independent |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for model in PRIORITY:
        subset = [r for r in rows if r["period"].startswith("eval_") and r["experiment"] == model]
        totals = [sum(r[k] for r in subset) for k in ("time_window_evaluations",
                  "observed_distinct_formations_lower_bound", "emitted_proposals",
                  "native_liquidity_or_stop_rejections", "native_spread_rejections", "eligible_shadow",
                  "hypothetical_fills", "nonoverlapping_observations")]
        totals[3] += sum(r["native_stop_geometry_rejections"] for r in subset)
        lines.append("| " + " | ".join([model, *(f"{n:,}" for n in totals)]) + " |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    funnel, detail = build_funnel(FROZEN)
    write(args.output / "detector_funnel.csv", funnel)
    write(args.output / "rejection_detail.csv", detail)
    write(args.output / "sample_shortfall.csv", shortfalls(FROZEN))
    (args.output / "PRIORITY_CONVERSION.md").write_text(priority_report(funnel), encoding="utf-8")


if __name__ == "__main__":
    main()
