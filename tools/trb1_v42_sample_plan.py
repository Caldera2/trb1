"""Verify pre-holdout native tape provenance and write the twenty-cell coverage gate."""

import argparse
import csv
from collections import defaultdict
from datetime import date, datetime, timezone
import json
from pathlib import Path

import numpy as np

from trb1_v41_history import SYMBOLS, digest
from trb1_v41_exness_prefix import atomic_write

ROOT = Path(__file__).resolve().parents[1]
BROKER_BOUND = date(2026, 12, 1)
BROKER_BOUND_MSC = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp()) * 1000
DAY_MSC = 86_400_000
EPOCH_DAY = date(1970, 1, 1).toordinal()
MODELS = ("FVG", "OTE", "BPR", "Silver Bullet")
REQUIRED_DAYS_PER_BLOCK = 10
REQUIRED_BLOCKS = 2
REQUIRED_PAIRS_PER_BLOCK = 20
REQUIRED_POOLED_PAIRS = 60
V4_FOLDERS = {
    "development": "v4qrem/quotes_development",
    "exploratory_march": "v33native_tape",
    "eval_may": "v4qfx/quotes_eval_may",
    "eval_nov": "v4qrem/quotes_eval_nov",
}


def parse_date(value):
    return date.fromisoformat(value.replace(".", "-"))


def rows(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def v4_folder(row):
    if row["window"] == "eval_nov" and row["symbol"] in ("XAUUSD", "XAGUSD"):
        return "v4metretry/quotes_eval_nov"
    return V4_FOLDERS[row["window"]]


def validate_tape(path, row):
    if row["last_msc"] >= BROKER_BOUND_MSC:
        raise ValueError("A native manifest extends into the reserved holdout.")
    if digest(path) != row["sha256"]:
        raise ValueError(f"Native tape hash mismatch: {path.name}")
    with np.load(path, allow_pickle=False) as tape:
        clock = tape["time_msc"]
        bid = tape["bid"]
        ask = tape["ask"]
        if (not len(clock) == len(bid) == len(ask) == row["ticks"] > 0
                or int(clock[0]) != row["first_msc"] or int(clock[-1]) != row["last_msc"]
                or np.any(clock[1:] < clock[:-1]) or np.any(~np.isfinite(bid))
                or np.any(~np.isfinite(ask)) or np.any(bid <= 0) or np.any(ask < bid)):
            raise ValueError(f"Native quote contents disagree with manifest: {path.name}")
        days = {date.fromordinal(EPOCH_DAY + int(d)) for d in np.unique(clock // DAY_MSC)}
    weekdays = {d for d in days if d.weekday() < 5}
    expected = {parse_date(d) for d in row["observed_weekdays"]}
    if weekdays != expected:
        raise ValueError(f"Native weekday coverage disagrees with manifest: {path.name}")
    return weekdays


def collect_native(validation, extra):
    dates = defaultdict(set)
    provenance = []
    v4_manifest = ROOT / "checks/orb_v4/quote_coverage.json"
    prior = rows(v4_manifest)
    v4_ranges = {(parse_date(r["from"]), parse_date(r["to_exclusive"])) for r in prior}
    v41_cases = rows(ROOT / "checks/orb_v41/manifest.json")["native_history_cases"]

    def add(row, path, source_manifest):
        weekdays = validate_tape(path, row)
        dates[row["symbol"]].update(weekdays)
        provenance.append(dict(provider="Headway-Demo", symbol=row["symbol"], ticks=row["ticks"],
                               first_broker_msc=row["first_msc"], last_broker_msc=row["last_msc"],
                               broker_weekdays=[d.isoformat() for d in sorted(weekdays)],
                               tape=str(path.relative_to(validation).as_posix()), tape_sha256=row["sha256"],
                               source_manifest=source_manifest))

    for row in prior:
        if row["status"] in {"exported", "verified_frozen_tape"}:
            add(row, validation / v4_folder(row) / f'{row["symbol"]}.npz', "checks/orb_v4/quote_coverage.json")
    for row in v41_cases:
        if row["status"] == "verified":
            add(row, validation / row["local_capture"] / "quotes" / f'{row["symbol"]}.npz',
                "checks/orb_v41/manifest.json")
    for folder in extra:
        manifest = folder / "manifest.json"
        for row in rows(manifest):
            if row["kind"] == "history" and row["status"] == "verified":
                add(row, folder / "quotes" / f'{row["symbol"]}.npz',
                    (folder.relative_to(validation) / "manifest.json").as_posix())
    result = []
    for symbol in SYMBOLS:
        previously_unscored = {d for d in dates[symbol]
                               if not any(start <= d < end for start, end in v4_ranges)}
        missing_days = max(0, REQUIRED_DAYS_PER_BLOCK * REQUIRED_BLOCKS - len(previously_unscored))
        for model in MODELS:
            result.append(dict(
                symbol=symbol, detector=model, all_native_weekdays_with_quotes=len(dates[symbol]),
                previously_unscored_quote_weekdays_upper_bound=len(previously_unscored),
                unscored_dates=" ".join(d.isoformat() for d in sorted(previously_unscored)),
                minimum_additional_native_dates=missing_days,
                required_chronological_blocks=REQUIRED_BLOCKS,
                required_valid_exposure_days_per_block=REQUIRED_DAYS_PER_BLOCK,
                paired_nonoverlapping_observations="unmeasured",
                required_pairs_per_block_for_entry_edge=REQUIRED_PAIRS_PER_BLOCK,
                required_pairs_pooled_for_entry_edge=REQUIRED_POOLED_PAIRS,
                historical_comparison="deferred"))
    return result, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation", type=Path, default=ROOT / ".validation")
    parser.add_argument("--extra-native-capture", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, default=ROOT / "checks/orb_v42")
    args = parser.parse_args()
    records, provenance = collect_native(args.validation.resolve(), [p.resolve() for p in args.extra_native_capture])
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "architecture_sample_gate.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    atomic_write(args.output / "native_quote_hashes.json", (json.dumps(provenance, indent=2) + "\n").encode("utf-8"))
    print(f"Verified {len(provenance)} native tapes and wrote {len(records)} architecture enrollment records.")


if __name__ == "__main__":
    main()
