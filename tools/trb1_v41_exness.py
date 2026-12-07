"""Verify provider-separated Exness Raw Spread metal Bid/Ask data from public ZIPs."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from io import TextIOWrapper
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen
import zipfile

import numpy as np

from trb1_v41_history import HOLDOUT, RECORD, TAPE, digest

BASE = "https://ticks.ex2archive.com/ticks"
REGULAR_HEADERS = {"Accept-Encoding": "identity", "User-Agent": "TRB1 historical quote verification"}
CHUNK = 2 * (1 << 20)


def archive_for(folder, url, name):
    path = folder / (name + ".zip")
    if path.is_file():
        return path

    def fetch(start, end, expected_total=None, revision=None):
        headers = REGULAR_HEADERS | {"Range": f"bytes={start}-{end}"}
        if revision:
            headers["If-Range"] = revision
        with urlopen(Request(url, headers=headers), timeout=25) as response:
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", ""))
            if response.status != 206 or match is None:
                raise ValueError("Provider did not return a ranged ZIP response.")
            actual_start, actual_end, total = (int(x) for x in match.groups())
            if (actual_start, actual_end) != (start, min(end, total - 1)) or (
                    expected_total is not None and total != expected_total):
                raise ValueError("Provider range boundaries or archive length changed.")
            tag = response.headers.get("ETag")
            if revision and revision != tag:
                raise ValueError("Provider changed the source revision during acquisition.")
            data = response.read(actual_end - actual_start + 1)
            if len(data) != actual_end - actual_start + 1:
                raise ValueError("Truncated ranged response.")
            return data, total, tag

    first, size, revision = fetch(0, 131_071)
    if not first.startswith(b"PK\x03\x04"):
        raise ValueError("Provider range data did not start with its ZIP signature.")
    ranges = [(start, min(start + CHUNK, size) - 1) for start in range(len(first), size, CHUNK)]
    staged = path.with_suffix(".partial")
    with staged.open("wb") as stream:
        stream.write(first)
        with ThreadPoolExecutor(5) as pool:
            for data, _, _ in pool.map(lambda span: fetch(*span, size, revision), ranges):
                stream.write(data)
    if staged.stat().st_size != size or not zipfile.is_zipfile(staged):
        raise ValueError("Combined provider archive was incomplete.")
    staged.replace(path)
    return path


def qualify(path, name, symbol, start, end):
    tape = path.with_suffix(".q24")
    staged = tape.with_suffix(".qpartial")
    previous, first, discarded, count = -1, -1, 0, 0
    dates = Counter()
    with zipfile.ZipFile(path) as package, package.open(name + ".csv") as source, staged.open("wb") as output:
        rows = csv.DictReader(TextIOWrapper(source, encoding="utf-8-sig", newline=""))
        if rows.fieldnames != ["Exness", "Symbol", "Timestamp", "Bid", "Ask"]:
            raise ValueError("Unexpected provider quote schema.")
        buffer = bytearray()
        for row in rows:
            stamp = datetime.fromisoformat(row["Timestamp"])
            if row["Symbol"] != symbol + "_Raw_Spread" or not start <= stamp < end or not stamp.tzinfo:
                raise ValueError("Unexpected symbol or date in completed archive.")
            ms = int(stamp.timestamp())*1000 + stamp.microsecond//1000
            if ms < previous:
                raise ValueError("Provider archive is not ordered.")
            previous = ms
            bid, ask = float(row["Bid"]), float(row["Ask"])
            if not (0 < bid <= ask < float("inf")):
                discarded += 1
                continue
            if count == 0:
                first = ms
            count += 1
            dates[stamp.date().isoformat()] += 1
            buffer.extend(RECORD.pack(ms, bid, ask))
            if len(buffer) >= 1 << 20:
                output.write(buffer)
                buffer.clear()
        output.write(buffer)
    if not count or discarded > count // 1000:
        raise ValueError("Empty archive or more than 0.1% invalid bid/ask records.")
    staged.replace(tape)
    quotes = np.memmap(tape, dtype=TAPE, mode="r")
    spread = np.quantile(quotes["ask"] - quotes["bid"], [0.5, 0.9])
    return dict(package=path.name, tape=tape.name, package_sha256=digest(path),
                normalized_sha256=digest(tape), ticks=count, first_utc_msc=first,
                last_utc_msc=int(quotes[-1]["time_msc"]), utc_date_tick_counts=dict(dates),
                median_spread_price=float(spread[0]), p90_spread_price=float(spread[1]),
                rejected_bad_quotes=discarded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--symbols", nargs="+", choices=("XAGUSD", "XAUUSD"), default=("XAGUSD", "XAUUSD"))
    args = parser.parse_args()
    # Bounded diagnostic month, overlapping the verified February FX capture.
    start = datetime(2026, 2, 1, tzinfo=timezone.utc)
    end = datetime(2026, 3, 1, tzinfo=timezone.utc)
    if not start < end <= HOLDOUT:
        raise ValueError("Range overlaps the reserved holdout.")
    args.archive.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    results = []
    for symbol in args.symbols:
        name = f"Exness_{symbol}_Raw_Spread_2026_02"
        url = f"{BASE}/{symbol}_Raw_Spread/2026/02/{name}.zip"
        row = dict(provider="Exness Raw Spread", symbol=symbol, source_month="2026-02",
                   source_clock="UTC", normalized_clock="UTC Unix milliseconds", archive_url=url,
                   data_scope="provider-separated; diagnostic only")
        try:
            row.update(status="verified", **qualify(archive_for(args.archive, url, name), name, symbol, start, end))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
            row.update(status="unavailable", error=str(error).replace(str(args.archive), "archive"))
        results.append(row)
        args.manifest.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
        print(symbol, row["status"], row.get("ticks", row.get("error")), flush=True)


if __name__ == "__main__":
    main()
