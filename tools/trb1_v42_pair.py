"""Pair approved prospective Headway Shadow routing exposures by broker date."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass, replace
from datetime import date, datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
from statistics import fmean

from trb1_v4_stats import Settings, holm_adjust, mean_interval, sign_flip_p
from trb1_v42_sample_plan import (
    DAY_MSC, EPOCH_DAY, REQUIRED_DAYS_PER_BLOCK, REQUIRED_PAIRS_PER_BLOCK,
    REQUIRED_POOLED_PAIRS, ROOT, SYMBOLS,
)


PROSPECTIVE_START = date(2027, 9, 1)
REGISTERED_BOUNDS = ((PROSPECTIVE_START, date(2027, 12, 1)),
                     (date(2027, 12, 1), date(2028, 3, 1)))
MODELS = ("FVG", "OTE", "BPR", "SilverBullet")
ARMS = ("original", "independent")
CELL_COUNT = len(SYMBOLS) * len(MODELS)
BAR_SECONDS = 300
BAR_MSC = BAR_SECONDS * 1000
ROUTING_REASONS = {"opening_range_wait", "opening_range_unavailable", "entry_deadline"}


@dataclass(frozen=True)
class Block:
    label: str
    start: date
    end: date

    def contains(self, day):
        return self.start <= day < self.end


def read_rows(paths):
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as file:
            yield from csv.DictReader(file, strict=True)


def broker_day(stamp_msc):
    return date.fromordinal(EPOCH_DAY + stamp_msc // DAY_MSC)


def approved_blocks(plan):
    if (plan.get("basis") != "prospective_shadow" or plan.get("provider") != "Headway-Demo"
            or plan.get("approved") is not True):
        raise ValueError("A separately approved prospective Headway-Demo plan is required.")
    blocks = [Block(r["id"], date.fromisoformat(r["from"]), date.fromisoformat(r["until"]))
              for r in plan["blocks"]]
    if (len(blocks) != 2 or not all(x.label for x in blocks)
            or blocks[0].label == blocks[1].label
            or not PROSPECTIVE_START <= blocks[0].start < blocks[0].end <= blocks[1].start < blocks[1].end):
        raise ValueError("Provide two disjoint chronological prospective blocks from September 1, 2027 onward.")
    return blocks


def registered_blocks(plan, today):
    blocks = approved_blocks(plan)
    if tuple((block.start, block.end) for block in blocks) != REGISTERED_BOUNDS:
        raise ValueError("The approved plan must use the two registered prospective intervals.")
    if today < blocks[-1].end:
        raise ValueError("Prospective outcomes remain sealed until both registered blocks close.")
    return blocks


def cell_side(row):
    symbol, strategy, side = row["symbol"], row["strategy"], int(row["direction"])
    if symbol not in SYMBOLS or side not in (-1, 1):
        raise ValueError("Unexpected monitored instrument or direction.")
    return symbol, strategy, side


def parse_bool(text):
    value = text.strip().lower()
    if value in ("true", "1"):
        return True
    if value in ("false", "0"):
        return False
    raise ValueError("Expected a monitor boolean field.")


def require_block(day, blocks):
    if not any(block.contains(day) for block in blocks):
        raise ValueError(f"Monitor row outside the approved prospective blocks: {day}")


def exposure_scans(rows, blocks):
    # Each arm may log both configured sessions on one bar. The denominator
    # counts that bar and direction once, while retaining all missing sessions.
    scans = defaultdict(list)
    for row in rows:
        symbol, strategy, side = cell_side(row)
        if strategy not in MODELS:
            raise ValueError("Unknown architecture exposure strategy.")
        bar, decision = int(row["bar"]), int(row["decision"])
        if bar % BAR_SECONDS or not bar <= decision < bar + BAR_SECONDS:
            raise ValueError("Exposure timestamp does not identify its M5 scan.")
        require_block(broker_day(bar * 1000), blocks)
        session = int(row["nominal_session"])
        if session not in range(5):
            raise ValueError("Unknown architecture exposure session.")
        scheduled, available = parse_bool(row["scheduled"]), parse_bool(row["available"])
        reason = row["reason"]
        scans[symbol, strategy, bar, side].append((session, scheduled, available, reason))
    return scans


def report_valid(scan, arm):
    return all(not scheduled or available or
               (reason in ROUTING_REASONS and (arm == "original" or reason == "entry_deadline"))
               for _, scheduled, available, reason in scan)


def has_session_exposure(scan, session):
    return any(nominal == session and scheduled and available
               for nominal, scheduled, available, _ in scan)


def has_signal_exposure(scan, strategy, arm, session):
    if strategy == "SilverBullet" and arm == "original":
        # The frozen signal records its ORB slot's A/B ID. The paired scheduled
        # denominator instead keys Silver Bullet to its one active NY window.
        silver_windows = {nominal for nominal, scheduled, available, _ in scan
                          if nominal in (2, 3, 4) and scheduled and available}
        return session in (0, 1) and len(silver_windows) == 1
    return has_session_exposure(scan, session)


def eligible_formations(rows, blocks, scans, arm):
    first_eligible = {}
    for row in rows:
        symbol, strategy, side = cell_side(row)
        if row["arm"] != arm:
            raise ValueError(f"Signal assigned to the incorrect arm: {row['arm']}")
        stamp = int(row["decision_msc"])
        require_block(broker_day(stamp), blocks)
        if strategy not in MODELS or row["native_reason"] != "shadow_eligible":
            continue
        bar = (stamp // BAR_MSC) * BAR_SECONDS
        scan = (symbol, strategy, bar, side)
        session, origin, formed = (int(row[key]) for key in ("session", "origin", "formation_closed"))
        if (not 0 < origin < bar or broker_day(origin * 1000) < date(2027, 6, 1)
                or (formed and not origin < formed <= bar) or (arm == "independent" and formed == 0)):
            raise ValueError("An eligible signal lacks causal formation timing.")
        if not has_signal_exposure(scans.get(scan, ()), strategy, arm, session):
            raise ValueError("An eligible signal lacks available scheduled exposure in its own arm.")
        reference, stop = (Decimal(row[name]) for name in ("reference", "structural_stop"))
        setup = int(row["setup"])
        if setup <= 0 or not all(x.is_finite() and x > 0 for x in (reference, stop)):
            raise ValueError("Malformed formation identity or geometric provenance.")
        key = (symbol, strategy, side, setup, origin, formed, reference, stop)
        if key not in first_eligible or bar < first_eligible[key]:
            first_eligible[key] = bar
    return Counter((identity[0], identity[1], broker_day(bar * 1000))
                   for identity, bar in first_eligible.items())


def analyze(blocks, exposure, signals, settings):
    scans = {arm: exposure_scans(exposure[arm], blocks) for arm in ARMS}
    eligible = {arm: eligible_formations(signals[arm], blocks, scans[arm], arm) for arm in ARMS}
    exposure_union = set(scans["original"]) | set(scans["independent"])
    daily = defaultdict(Counter)
    for key in sorted(exposure_union):
        observations = {arm: scans[arm].get(key, []) for arm in ARMS}
        if not any(scheduled for rows in observations.values() for _, scheduled, _, _ in rows):
            continue
        symbol, strategy, bar, _ = key
        day = (symbol, strategy, broker_day(bar * 1000))
        daily[day]["union_scheduled_scans"] += 1
        if not all(observations.values()):
            daily[day]["unpaired_scans"] += 1
        elif not all(report_valid(rows, arm) for arm, rows in observations.items()):
            daily[day]["scans_with_unavailable_data"] += 1

    cells, per_day = [], []
    for symbol in SYMBOLS:
        for strategy in MODELS:
            observed = {day: stats for (s, m, day), stats in daily.items() if (s, m) == (symbol, strategy)}
            paired = {day: stats["union_scheduled_scans"] for day, stats in observed.items()
                      if not stats["unpaired_scans"] and not stats["scans_with_unavailable_data"]}
            by_block = [{day: scans for day, scans in paired.items() if block.contains(day)} for block in blocks]
            enough = all(len(days) >= REQUIRED_DAYS_PER_BLOCK for days in by_block)
            row = dict(symbol=symbol, strategy=strategy, first_block=blocks[0].label,
                       second_block=blocks[1].label, first_block_valid_days=len(by_block[0]),
                       second_block_valid_days=len(by_block[1]), required_days_per_block=REQUIRED_DAYS_PER_BLOCK,
                       days_with_unpaired_scans=sum(stats["unpaired_scans"] > 0 for stats in observed.values()),
                       days_with_unavailable_data=sum(stats["scans_with_unavailable_data"] > 0
                                                      for stats in observed.values()),
                       status="eligibility_estimated" if enough else "insufficient_paired_dates",
                       mean_daily_original_rate="", mean_daily_independent_rate="", mean_daily_delta="",
                       clustered_95_lower="", clustered_95_upper="", one_sided_p="", holm_p="",
                       required_replay_pairs_per_block=REQUIRED_PAIRS_PER_BLOCK,
                       required_replay_pairs_total=REQUIRED_POOLED_PAIRS,
                       observed_nonoverlapping_replay_pairs="unmeasured")
            if enough:
                rates, differences = defaultdict(list), []
                for day, denominator in sorted(paired.items()):
                    counts = {arm: eligible[arm][symbol, strategy, day] for arm in ARMS}
                    original, independent = (counts[arm] / denominator for arm in ARMS)
                    delta = independent - original
                    rates["original"].append(original)
                    rates["independent"].append(independent)
                    differences.append((day.isoformat(), delta))
                    block = next(x.label for x in blocks if x.contains(day))
                    per_day.append(dict(symbol=symbol, strategy=strategy, block=block, broker_date=day,
                                        scheduled_directional_scans=denominator, original_eligible=counts["original"],
                                        independent_eligible=counts["independent"], original_rate=original,
                                        independent_rate=independent, independent_minus_original=delta))
                key = (symbol, strategy, "v42_prospective_routing")
                lower, upper = mean_interval(differences, settings, key)
                row.update(mean_daily_original_rate=fmean(rates["original"]),
                           mean_daily_independent_rate=fmean(rates["independent"]),
                           mean_daily_delta=fmean(x[1] for x in differences), clustered_95_lower=lower,
                           clustered_95_upper=upper, one_sided_p=sign_flip_p(differences, settings, key))
            cells.append(row)
    adjusted = holm_adjust([r["one_sided_p"] if r["one_sided_p"] != "" else 1.0 for r in cells])
    for row, p in zip(cells, adjusted):
        if row["status"] == "eligibility_estimated":
            row["holm_p"] = p
    return cells, per_day


def csv_write(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    for arm in ARMS:
        for kind in ("exposure", "signals"):
            parser.add_argument(f"--{arm}-{kind}", nargs="+", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.approved_plan.read_text(encoding="utf-8-sig"))
    blocks = registered_blocks(plan, datetime.now(timezone.utc).date())
    frozen = json.loads((ROOT / "checks/orb_v4/protocol.json").read_text(encoding="utf-8"))
    settings = replace(Settings.from_protocol(frozen), min_interval_dates=REQUIRED_DAYS_PER_BLOCK,
                       family_size=CELL_COUNT)
    cells, days = analyze(blocks, {arm: read_rows(getattr(args, arm + "_exposure")) for arm in ARMS},
                          {arm: read_rows(getattr(args, arm + "_signals")) for arm in ARMS}, settings)
    args.output.mkdir(parents=True, exist_ok=False)
    csv_write(args.output / "paired_eligibility.csv", cells[0].keys(), cells)
    csv_write(args.output / "paired_eligibility_daily.csv",
              ("symbol", "strategy", "block", "broker_date", "scheduled_directional_scans", "original_eligible",
               "independent_eligible", "original_rate", "independent_rate", "independent_minus_original"), days)


if __name__ == "__main__":
    main()
