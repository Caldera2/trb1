"""Reconcile the frozen V4 native geometry/spread rejections without replaying outcomes."""

import argparse
from collections import Counter
import csv
from decimal import Decimal
from hashlib import file_digest
import json
from pathlib import Path

from trb1_v41_funnel import write

ROOT = Path(__file__).resolve().parents[1]
V4 = ROOT / "checks/orb_v4"
WINDOWS = {"eval_may", "eval_nov"}
SPREAD = {"spread_to_stop", "spread_to_reward", "spread_points"}
GEOMETRY = "liquidity_or_stop"
HOLDOUT = 1796083200000  # Frozen broker wall clock, 2026-12-01 00:00.


def digest(path):
    with path.open("rb") as data:
        return file_digest(data, "sha256").hexdigest()


def raw_journals(roots, cases):
    hashes = {case["journal_sha256"] for case in cases}
    sources = {}
    for root in roots:
        for path in sorted(root.glob("*/journal.csv")):
            checksum = digest(path)
            if checksum in hashes:
                sources[checksum] = path
    if missing := hashes - sources.keys():
        raise ValueError(f"Missing {len(missing)} frozen journal hashes. Supply their capture roots.")
    return sources


def signed_geometry(row):
    side = int(row["direction"])
    entry, stop, target, boundary, bid, ask = (Decimal(row[key]) for key in (
        "planned_entry", "stop", "eligibility_target", "structural_stop", "decision_bid", "decision_ask"))
    risk, reward = side * (entry - stop), side * (target - entry)
    invalidated = side * ((bid if side == 1 else ask) - boundary) <= 0
    return risk, reward, invalidated, ask - bid


def run(roots, output):
    evidence = json.loads((V4 / "results/manifest.json").read_text(encoding="utf-8"))
    cases = [row for row in evidence["cases"] if row["period"] in WINDOWS and row["status"] == "analyzed"]
    sources = raw_journals(roots, cases)
    counts = Counter()
    first_gate = Counter()
    details = []
    all_signals = 0
    for case in cases:
        prefix = case["period"], case["symbol"]
        source = sources[case["journal_sha256"]]
        with source.open(newline="", encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream, delimiter=";"):
                if row["event"] != "signal":
                    continue
                all_signals += 1
                if row["symbol"] != case["symbol"] or row["qualification"] != "Shadow":
                    raise ValueError("Frozen journal lost symbol or Shadow integrity.")
                if int(row["decision_msc"]) >= HOLDOUT:
                    raise ValueError("Frozen journal crosses the reserved boundary.")
                status = row["status"]
                first_gate[status] += 1
                if status != GEOMETRY and status not in SPREAD:
                    continue
                risk, reward, invalidated, spread = signed_geometry(row)
                if status == GEOMETRY:
                    if risk <= 0:
                        outcome = "nonpositive_risk"
                    elif reward <= 0:
                        outcome = "nonpositive_clipped_or_projected_reward"
                    else:
                        outcome = "insufficient_final_reward"
                    projection = "unavailable_in_frozen_native_journal"
                else:
                    outcome, projection = status, "not_needed_for_first_spread_gate"
                labels = (*prefix, row["strategy"], status, outcome, invalidated)
                counts[labels] += 1
                details.append(dict(period=prefix[0], symbol=prefix[1], detector=row["strategy"],
                                    decision_msc=row["decision_msc"], setup=row["setup"], side=row["direction"],
                                    first_native_gate=status, audited_reason=outcome, structural_breached_at_quote=invalidated,
                                    initial_risk_price=risk, final_reward_price=reward, spread_price=spread,
                                    native_spread_to_risk=row["spread_to_risk"],
                                    native_spread_to_reward=row["spread_to_reward"], projection=projection))
    if all_signals != 4173 or first_gate[GEOMETRY] != 3008 or sum(first_gate[k] for k in SPREAD) != 822:
        raise ValueError(f"Frozen counts failed reconciliation: {all_signals} signals, {first_gate!r}.")
    output.mkdir(parents=True, exist_ok=True)
    write(output / "frozen_rejection_detail.csv", details)
    summaries = [dict(period=period, symbol=symbol, detector=detector, first_native_gate=gate,
                      audited_reason=reason, structural_breached_at_quote=invalidated, count=count)
                 for (period,symbol,detector,gate,reason,invalidated), count in sorted(counts.items())]
    write(output / "frozen_rejection_summary.csv", summaries)
    book = dict(frozen_v4_manifest_sha256=digest(V4 / "results/manifest.json"),
                frozen_journals=[dict(period=case["period"], symbol=case["symbol"], sha256=case["journal_sha256"])
                                 for case in cases], first_native_gate=dict(sorted(first_gate.items())),
                structural_crossing_is_an_observation=True,
                recorded_target_is_final=True, recorded_projected_target=False)
    (output / "frozen_rejection_manifest.json").write_text(json.dumps(book, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {all_signals} frozen emissions, {first_gate[GEOMETRY]} geometry and "
          f"{sum(first_gate[k] for k in SPREAD)} spread rejections.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "checks/orb_v42")
    args = parser.parse_args()
    run(args.capture, args.output)


if __name__ == "__main__":
    main()
