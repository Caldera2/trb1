"""Verify local V4.1 evidence and publish manifests and provider diagnostics."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil

import numpy as np

from trb1_v41_funnel import read, write
from trb1_v41_history import HOLDOUT, TAPE, digest

BASE = "83859acf79a2ed78dba0dd2297f091ddfb73ad04"
HOLDOUT_MSC = int(HOLDOUT.timestamp()) * 1000


def manifest(folder):
    return json.loads((folder / "manifest.json").read_text(encoding="utf-8"))


def check_native(row):
    assert row["orders"] == row["executions"] == 0
    assert row["history_quality"] == "100% real ticks"


def verify_quotes(capture, row):
    tape = capture / "quotes" / (row["symbol"] + ".npz")
    assert digest(tape) == row["sha256"]
    with np.load(tape) as values:
        time = values["time_msc"]
        bid, ask = values["bid"], values["ask"]
        assert len(time) == len(bid) == len(ask) == row["ticks"] > 0
        assert time[0] == row["first_msc"] <= row["last_msc"] == time[-1] < HOLDOUT_MSC
        assert np.all(time[1:] >= time[:-1]) and np.all((0 < bid) & (bid <= ask) & np.isfinite(ask))
    return tape


def fixture_result(capture, target, arm, models):
    row, = manifest(capture)
    check_native(row)
    source = capture / "fixtures.csv"
    assert digest(source) == row["fixtures_sha256"]
    checks = read(source)
    assert len(checks) == 118
    for check in checks:
        assert check["arm"] == arm
        assert check["status"] == "pass" and check["observed"] == check["expected"]
    positives = {(check["test"], check["direction"]) for check in checks if check["expected"] == "1"}
    for model in models:
        sides = ("1",) if model == "MMBM" else ("-1",) if model == "MMSM" else ("-1", "1")
        assert all((model, side) in positives for side in sides)
    shutil.copyfile(source, target / f"fixtures_{arm}.csv")
    return row | {"assertions": len(checks), "arm": arm}


def align_spreads(native_page, archive, alternate):
    # Headway files encode broker wall time. The frozen February preset uses UTC+02.
    offset = int(timedelta(hours=2).total_seconds()) * 1000
    rows = []
    for native in manifest(native_page):
        symbol = native["symbol"]
        other = alternate.get(symbol)
        if native["status"] != "verified" or not other:
            continue
        source = verify_quotes(native_page, native)
        with np.load(source) as data:
            time = data["time_msc"] - offset
            spread = data["ask"] - data["bid"]
        alternative = np.memmap(archive / other["tape"], dtype=TAPE, mode="r")
        first, last = max(time[0], alternative[0]["time_msc"]), min(time[-1], alternative[-1]["time_msc"])
        ref = spread[np.searchsorted(time, first):np.searchsorted(time, last, side="right")]
        stamps = alternative["time_msc"]
        selection = alternative[np.searchsorted(stamps, first):np.searchsorted(stamps, last, side="right")]
        cmp = selection["ask"] - selection["bid"]
        if len(ref) and len(cmp):
            start, finish = [datetime.fromtimestamp(int(bound) / 1000, timezone.utc).isoformat()
                             for bound in (first, last)]
            rows.append(dict(symbol=symbol, from_utc=start, through_utc=finish, point_unit=native["point"],
                             headway_quotes=len(ref), histdata_quotes=len(cmp),
                             headway_median_points=round(float(np.median(ref))/native["point"], 3),
                             headway_p90_points=round(float(np.quantile(ref, .90))/native["point"], 3),
                             histdata_median_in_same_units=round(float(np.median(cmp))/native["point"], 3),
                             histdata_p90_in_same_units=round(float(np.quantile(cmp, .90))/native["point"], 3)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", nargs="+", type=Path, required=True)
    parser.add_argument("--frozen", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--funnel", nargs="+", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads((args.output.parent / "orb_v4/protocol.json").read_text(encoding="utf-8"))
    models = protocol["experiments"][:21]
    target = args.output
    target.mkdir(parents=True, exist_ok=True)
    fixture_cases = [fixture_result(folder, target, arm, models)
                     for folder, arm in ((args.frozen, "frozen"), (args.candidate, "sweep_candidate"))]
    native = []
    for folder in args.native:
        for row in manifest(folder):
            if row["status"] == "verified":
                check_native(row)
                verify_quotes(folder, row)
            native.append({"local_capture": folder.name, **row})
    alternative = {}
    alternate_manifests = sorted((*target.glob("histdata_*.json"), *target.glob("exness_*.json")))
    for path in alternate_manifests:
        for row in json.loads(path.read_text(encoding="utf-8")):
            if row["status"] not in {"verified", "verified_prefix"}:
                continue
            prefix = row["status"] == "verified_prefix"
            source_field = "prefix_file" if prefix else "package"
            sha_field = "prefix_sha256" if prefix else "package_sha256"
            tape = args.archive / row["tape"]
            raw = args.archive / row[source_field]
            assert tape.stat().st_size == row["ticks"] * TAPE.itemsize
            assert digest(tape) == row["normalized_sha256"] and digest(raw) == row[sha_field]
            if prefix:
                assert row["request_range_start"] == 0
                assert raw.stat().st_size == row["request_range_end_inclusive"] + 1
                assert row["complete_market_days_claimed"] == 0 and row["full_zip_crc_verified"] is False
            quote = np.memmap(tape, dtype=TAPE, mode="r")
            time, bid, ask = (quote[field] for field in ("time_msc", "bid", "ask"))
            assert len(time) == row["ticks"] and row["first_utc_msc"] == time[0]
            assert int(time[-1]) == row["last_utc_msc"] < HOLDOUT_MSC
            assert np.all(time[1:] >= time[:-1]) and np.all((0 < bid) & (bid <= ask) & np.isfinite(ask))
            if row["source_month"] == "2026-02" and row["provider"] == "HistData":
                alternative[row["symbol"]] = row
    spread = align_spreads(args.native[0], args.archive, alternative)
    if spread:
        write(target / "provider_spreads.csv", spread)
    funnel_records = [{"local_capture": folder.name, **row} for folder in args.funnel for row in manifest(folder)]
    probe = []
    features = ("usable_session_bars", "time_window_bars", "pre_emission_formations", "emitted_proposals",
                "liquidity_or_stop", "spread_points", "spread_to_stop", "spread_to_reward", "shadow_eligible")
    for case in funnel_records:
        counts = case.pop("counts", {})
        if case["status"] == "complete":
            check_native(case)
        for model in models:
            counts_for_model = counts.get(model)
            row = dict(symbol=case["symbol"], detector=model, start=case["start"],
                       end_exclusive=case["end_exclusive"], status=case["status"])
            for field in features:
                row[field] = counts_for_model.get(field, 0) if counts_for_model is not None else ""
            probe.append(row)
    write(target / "formation_probe.csv", probe)
    payload = dict(base=BASE, holdout_untouched=True, native_history_cases=native,
                   alternate_history_manifests=[p.name for p in alternate_manifests],
                   fixture_cases=fixture_cases, formation_probe_cases=funnel_records)
    (target / "manifest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
