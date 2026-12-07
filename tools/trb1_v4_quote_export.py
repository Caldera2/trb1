"""Verify and package preregistered native Headway Bid/Ask exports without MT5 access."""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "checks/orb_v4/protocol.json"
NATIVE_RECORD = np.dtype([("time_msc", "<i8"), ("bid", "<f8"), ("ask", "<f8")])
DAY_MS = 86_400_000
HOUR_MS = 3_600_000
BAR_MS = 300_000
HOLDOUT_START = date(2026, 12, 1)
BROKER_HOURS = ((0, 8), (8, 12), (12, 17), (17, 24))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, rows: list[dict]) -> None:
    data = json.dumps(rows, indent=2, allow_nan=False) + "\n"
    staging = path.with_suffix(".tmp")
    staging.write_text(data, encoding="utf-8")
    staging.replace(path)


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def day(source: str) -> date:
    return date.fromisoformat(source.replace(".", "-"))


def midnight_ms(source: date) -> int:
    return (source - date(1970, 1, 1)).days * DAY_MS


def weekdays(start: date, end: date) -> set[str]:
    return {(start + timedelta(days=index)).isoformat()
            for index in range((end - start).days)
            if (start + timedelta(days=index)).weekday() < 5}


def text_date(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).date().isoformat()


def observed_dates(stamps: np.ndarray) -> set[str]:
    return {text_date(int(value) * DAY_MS) for value in np.unique(stamps // DAY_MS)}


def quote_bounds(row: dict, window: dict, *, allow_subset: bool = False) -> tuple[int, int]:
    start, end = day(row["from"]), day(row["to_exclusive"])
    expected_start, expected_end = day(window["from"]), day(window["to"])
    if (start, end) != (expected_start, expected_end) and not (
            allow_subset and expected_start <= start < end <= expected_end):
        raise ValueError("Tape boundaries differ from the preregistration")
    if not start < end <= HOLDOUT_START:
        raise ValueError("Tape boundaries include holdout data")
    return midnight_ms(start), midnight_ms(end)


def verify_arrays(stamps, bid, ask, start: int, end: int) -> None:
    if stamps.ndim != 1 or stamps.dtype.kind not in "iu" or stamps.size == 0:
        raise ValueError("The tape does not contain a valid millisecond timeline")
    if stamps.shape != bid.shape or bid.shape != ask.shape:
        raise ValueError("Tape arrays disagree on length")
    if stamps[0] < start or stamps[-1] >= end or np.any(stamps[1:] < stamps[:-1]):
        raise ValueError("The tape is out of bounds or out of chronological order")
    if (np.any(bid <= 0) or np.any(ask < bid) or not np.all(np.isfinite(bid)) or
            not np.all(np.isfinite(ask))):
        raise ValueError("The tape contains invalid quotes")


def pack(window_name: str, meta: Path, output: Path, protocol: dict) -> None:
    period = protocol["periods"][window_name]
    target = output / window_name
    target.mkdir(parents=True, exist_ok=True)
    record = target / "coverage.json"
    coverage = {row["symbol"]: row for row in read_json(record)} if record.is_file() else {}
    prefix = meta.name.removesuffix("_meta.csv")
    if prefix == meta.name:
        raise ValueError("Native metadata must have an _meta.csv suffix")
    chunk_file = meta.parent / f"{prefix}_chunks.csv"
    with chunk_file.open(newline="", encoding="utf-8-sig") as stream:
        chunks = [item for item in csv.DictReader(stream) if item.get("mt5_error")]
    with meta.open(newline="", encoding="utf-8-sig") as stream:
        for raw in csv.DictReader(stream):
            if not raw.get("status"):
                continue
            symbol = raw["symbol"]
            if symbol not in protocol["symbols"]:
                raise ValueError(f"Unexpected symbol {symbol!r}")
            lower, upper = quote_bounds(raw, period)
            tick_count = int(raw["ticks"])
            relevant = [row for row in chunks if row["symbol"] == symbol]
            expected_days = weekdays(day(raw["from"]), day(raw["to_exclusive"]))
            summary = dict(window=window_name, symbol=symbol, **{"from": raw["from"]},
                           to_exclusive=raw["to_exclusive"], status=raw["status"],
                           source="Headway-Demo MT5 CopyTicksRange", server="Headway-Demo",
                           ticks=tick_count, point=float(raw["point"]), minimum_lot=float(raw["minimum_lot"]),
                           contract=float(raw["contract"]), price_currency=raw["price_currency"],
                           stop_points=int(raw["stop_points"]), missing_chunks=int(raw["missing_chunks"]),
                           nonzero_error_chunks=sum(int(chunk["mt5_error"]) != 0 for chunk in relevant),
                           probes=[item for item in relevant if item["kind"] == "probe"])
            if raw["status"] == "exported":
                source = meta.parent / f"{prefix}_{symbol}.bin"
                if source.stat().st_size != NATIVE_RECORD.itemsize * tick_count:
                    raise ValueError(f"Native record count disagrees with {source.name}")
                quotes = np.memmap(source, dtype=NATIVE_RECORD, mode="r")
                stamps, bid, ask = (quotes[name] for name in ("time_msc", "bid", "ask"))
                verify_arrays(stamps, bid, ask, lower, upper)
                dates_observed = observed_dates(stamps)
                file = target / f"{symbol}.npz"
                staged = file.with_suffix(".tmp.npz")
                np.savez(staged, time_msc=stamps, bid=bid, ask=ask)
                staged.replace(file)
                summary.update(sha256=digest(file), first_msc=int(stamps[0]), last_msc=int(stamps[-1]),
                               observed_weekdays=sorted(expected_days & dates_observed),
                               missing_weekdays=sorted(expected_days - dates_observed))
            else:
                summary.update(observed_weekdays=[], missing_weekdays=sorted(expected_days))
            coverage[symbol] = summary
            write_json(record, [coverage[key] for key in sorted(coverage)])
            print(f"{window_name} {symbol} {summary['status']} {tick_count:,} quotes", flush=True)


def write_csv(path: Path, rows: list[dict], fieldnames: tuple[str, ...]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def price_grid(time_ms: np.ndarray, price: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    first = ((int(time_ms[0]) + BAR_MS - 1) // BAR_MS) * BAR_MS
    grid = np.arange(first, int(time_ms[-1]) + 1, BAR_MS, dtype=np.int64)
    indices = np.searchsorted(time_ms, grid, side="right") - 1
    fresh = (indices >= 0) & ((grid - time_ms[indices]) <= BAR_MS)
    sampled = np.where(fresh, price[indices], np.nan)
    return grid, sampled


def describe_market(row: dict, tape: Path, period: dict) -> tuple[list[dict], tuple[np.ndarray, np.ndarray]]:
    lower, upper = quote_bounds(row, period, allow_subset=True)
    if ("Strategy Tester" in row.get("source", "") and
            row.get("tester_history_quality") != "100% real ticks"):
        raise ValueError(f"Missing verified native tick quality for {tape.name}")
    if not all(np.isfinite(row[field]) and row[field] > 0
               for field in ("point", "minimum_lot", "contract")):
        raise ValueError(f"Invalid broker contract specification for {tape.name}")
    if digest(tape) != row["sha256"]:
        raise ValueError(f"Hash mismatch on {tape.name}")
    with np.load(tape, allow_pickle=False) as data:
        stamps, bid, ask = (data[name] for name in ("time_msc", "bid", "ask"))
    verify_arrays(stamps, bid, ask, lower, upper)
    expected = weekdays(day(period["from"]), day(period["to"]))
    observed = observed_dates(stamps)
    row.update(first_msc=int(stamps[0]), last_msc=int(stamps[-1]), ticks=len(stamps),
               observed_weekdays=sorted(expected & observed), missing_weekdays=sorted(expected - observed))
    hours = stamps // HOUR_MS % 24
    mid = (bid + ask) * .5
    spread_points = (ask - bid) / row["point"]
    spread_bps = (ask - bid) / mid * 10_000
    grid, sample = price_grid(stamps, mid)
    moves = np.diff(np.log(sample)) * 10_000
    bar_hours = grid[1:] // HOUR_MS % 24
    result = []
    for start, stop in BROKER_HOURS:
        at_hour = (hours >= start) & (hours < stop)
        bars = moves[(bar_hours >= start) & (bar_hours < stop) & np.isfinite(moves)]
        points, bps = spread_points[at_hour], spread_bps[at_hour]
        if not points.size:
            continue
        median, p90 = np.percentile(points, (50, 90))
        result.append(dict(window=row["window"], symbol=row["symbol"],
                           broker_hours=f"{start:02d}:00–{stop:02d}:00",
                           quotes=int(points.size), median_spread_points=round(float(median), 6),
                           p90_spread_points=round(float(p90), 6), median_spread_bps=round(float(np.median(bps)), 6),
                           spread_cost_quote_currency_at_minimum_lot=round(float(
                               median * row["point"] * row["minimum_lot"] * row["contract"]), 6),
                           price_currency=row["price_currency"], samples_5m=int(bars.size),
                           sd_5m_mid_return_bps=float(np.std(bars, ddof=1)) if bars.size > 1 else ""))
    return result, (grid[1:], moves)


def pair_metals(window: str, gold, silver) -> list[dict]:
    grid, a, b = np.intersect1d(gold[0], silver[0], assume_unique=True, return_indices=True)
    first, second = gold[1][a], silver[1][b]
    hours = grid // HOUR_MS % 24
    results = []
    for start, stop in BROKER_HOURS:
        mask = (hours >= start) & (hours < stop) & np.isfinite(first) & np.isfinite(second)
        x, y = first[mask], second[mask]
        active = (x != 0) & (y != 0)
        corr = np.corrcoef(x, y)[0, 1] if x.size > 1 and np.std(x) > 0 and np.std(y) > 0 else None
        results.append(dict(window=window, broker_hours=f"{start:02d}:00–{stop:02d}:00",
                            paired_5m_returns=int(x.size), paired_nonzero_returns=int(active.sum()),
                            pearson_return_correlation=float(corr) if corr is not None else "",
                            opposite_sign_share=float(np.mean(np.sign(x[active]) != np.sign(y[active])))
                            if active.any() else ""))
    return results


def publish(output: Path, target: Path, protocol: dict, exploratory: Path | None,
            supplemental: list[tuple[str, Path]], probes: list[tuple[str, Path]]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    output_rows, market, smt = [], [], []
    for period_name, period in protocol["periods"].items():
        directory = exploratory if period_name == "exploratory_march" else output / period_name
        path = directory / "coverage.json" if directory else None
        source_rows = {row["symbol"]: (row, directory) for row in read_json(path)} if path and path.is_file() else {}
        for identifier, tape_dir in supplemental:
            path = tape_dir / "coverage.json"
            if identifier == period_name and path.is_file():
                for row in read_json(path):
                    if row.get("sha256"):
                        source_rows[row["symbol"]] = row, tape_dir
        series = {}
        for symbol in protocol["symbols"]:
            row_data, tape_dir = source_rows.get(symbol, ({}, None))
            row = dict(row_data)
            if not row:
                row = {"symbol": symbol, "from": period["from"], "to_exclusive": period["to"],
                       "status": "no_verified_tape"}
            row["window"] = period_name
            if row.get("sha256") and tape_dir:
                row.setdefault("status", "verified_frozen_tape")
                stats, series[symbol] = describe_market(row, tape_dir / f"{symbol}.npz", period)
                market.extend(stats)
            output_rows.append(row)
        if "XAUUSD" in series and "XAGUSD" in series:
            smt.extend(pair_metals(period_name, series["XAUUSD"], series["XAGUSD"]))
    write_json(target / "quote_coverage.json", output_rows)
    write_csv(target / "market_conditions.csv", market, (
        "window", "symbol", "broker_hours", "quotes", "median_spread_points", "p90_spread_points",
        "median_spread_bps", "spread_cost_quote_currency_at_minimum_lot", "price_currency", "samples_5m",
        "sd_5m_mid_return_bps"))
    write_csv(target / "metal_peer_conditions.csv", smt, (
        "window", "broker_hours", "paired_5m_returns", "paired_nonzero_returns",
        "pearson_return_correlation", "opposite_sign_share"))
    diagnostic = []
    for period, path in probes:
        window = protocol["periods"][period]
        with path.open(newline="", encoding="utf-8-sig") as source:
            for row in csv.DictReader(source):
                if row.get("kind") != "probe":
                    continue
                lower = int(row["from_msc"])
                upper = int(row["through_msc"])
                if not midnight_ms(day(window["from"])) <= lower <= upper < midnight_ms(day(window["to"])):
                    raise ValueError("Probe is outside the preregistered period")
                start = datetime.fromtimestamp(lower / 1000, tz=timezone.utc).isoformat()
                finish = datetime.fromtimestamp(upper / 1000, tz=timezone.utc).isoformat()
                diagnostic.append(dict(window=period, symbol=row["symbol"], from_clock=start,
                                       through_clock=finish, returned_ticks=int(row["ticks"]),
                                       mt5_error=int(row["mt5_error"])))
    write_csv(target / "archive_probes.csv", diagnostic, (
        "window", "symbol", "from_clock", "through_clock", "returned_ticks", "mt5_error"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--native", metavar=("WINDOW", "META_CSV"), nargs=2, action="append", default=[])
    parser.add_argument("--publish", type=Path)
    parser.add_argument("--exploratory", type=Path)
    parser.add_argument("--include-tape", metavar=("WINDOW", "TAPE_DIR"), nargs=2, action="append", default=[])
    parser.add_argument("--probe-log", metavar=("WINDOW", "CHUNK_CSV"), nargs=2, action="append", default=[])
    args = parser.parse_args()
    protocol = read_json(PROTOCOL)
    for window, meta in args.native:
        pack(window, Path(meta), args.output, protocol)
    if args.publish:
        publish(args.output, args.publish, protocol, args.exploratory,
                [(window, Path(path)) for window, path in args.include_tape],
                [(window, Path(path)) for window, path in args.probe_log])


if __name__ == "__main__":
    main()
