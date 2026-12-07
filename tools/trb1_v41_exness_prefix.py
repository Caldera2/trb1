"""Verify the complete records in bounded Exness metal ZIP prefixes."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
import math
import os
from pathlib import Path
import re
from struct import Struct
from urllib.request import Request, urlopen
import zlib

import numpy as np

from trb1_v41_exness import BASE, REGULAR_HEADERS
from trb1_v41_history import HOLDOUT, RECORD
from hashlib import sha256


PREFIX_SIZE = 128 * 1024
INFLATED_LIMIT = 8 * 1024 * 1024
ZIP_LOCAL = Struct("<4s5H3I2H")
START = datetime(2026, 2, 1, tzinfo=timezone.utc)
END = datetime(2026, 3, 1, tzinfo=timezone.utc)
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
UTC_OFFSET = timedelta(0)
QUOTE_COLUMNS = ["Exness", "Symbol", "Timestamp", "Bid", "Ask"]


def fetch(url):
    requested_range = f"bytes=0-{PREFIX_SIZE - 1}"
    request = Request(url, headers=REGULAR_HEADERS | {"Range": requested_range})
    with urlopen(request, timeout=25) as response:
        content_range = response.headers.get("Content-Range", "")
        match = re.fullmatch(rf"bytes 0-{PREFIX_SIZE - 1}/(\d+)", content_range)
        if response.status != 206 or match is None or int(match[1]) <= PREFIX_SIZE:
            raise ValueError("Provider did not return the exact bounded ZIP prefix.")
        archive_length = int(match[1])
        revision = response.headers.get("ETag")
        data = response.read(PREFIX_SIZE + 1)
    if len(data) != PREFIX_SIZE:
        raise ValueError("Incomplete bounded ZIP prefix.")
    return data, archive_length, revision


def unpack_csv(prefix, name):
    signature, _, flags, method, _, _, _, _, _, name_size, extra_size = ZIP_LOCAL.unpack_from(prefix)
    if signature != b"PK\x03\x04" or flags & 1 or method != 8:
        raise ValueError("Unexpected first ZIP member or compression.")
    name_end = ZIP_LOCAL.size + name_size
    data_start = name_end + extra_size
    if prefix[ZIP_LOCAL.size:name_end] != (name + ".csv").encode("ascii") or data_start >= len(prefix):
        raise ValueError("ZIP member does not identify the requested tick CSV.")
    decompressor = zlib.decompressobj(-zlib.MAX_WBITS)
    inflated = decompressor.decompress(prefix[data_start:], INFLATED_LIMIT)
    if decompressor.unconsumed_tail or len(inflated) == INFLATED_LIMIT:
        raise ValueError("Inflated prefix exceeded its safety bound.")
    last_line_end = inflated.rfind(b"\n")
    if last_line_end < 0:
        raise ValueError("ZIP prefix contains no complete CSV lines.")
    return inflated[:last_line_end + 1].decode("utf-8-sig")


def verify_quotes(csv_text, symbol):
    rows = csv.DictReader(StringIO(csv_text), strict=True)
    if rows.fieldnames != QUOTE_COLUMNS:
        raise ValueError("Unexpected quote CSV schema.")
    previous = -1
    first = None
    dates = Counter()
    tape = bytearray()
    spreads = []
    for row in rows:
        if None in row or None in row.values() or row["Symbol"] != symbol + "_Raw_Spread":
            raise ValueError("Malformed row or unexpected symbol in quote CSV.")
        stamp = datetime.fromisoformat(row["Timestamp"])
        if stamp.utcoffset() != UTC_OFFSET or not START <= stamp < END <= HOLDOUT:
            raise ValueError("Timestamp lies outside the requested pre-holdout UTC month.")
        elapsed = stamp - EPOCH
        timestamp_ms = (elapsed.days * 86400 + elapsed.seconds) * 1000 + elapsed.microseconds // 1000
        if elapsed.microseconds % 1000 or timestamp_ms < previous:
            raise ValueError("Quote timestamps are not monotonic UTC milliseconds.")
        bid, ask = float(row["Bid"]), float(row["Ask"])
        if not (0 < bid <= ask and math.isfinite(ask)):
            raise ValueError("Nonpositive, crossed, or nonfinite quote in ZIP prefix.")
        if first is None:
            first = timestamp_ms
        previous = timestamp_ms
        tape.extend(RECORD.pack(timestamp_ms, bid, ask))
        dates[stamp.date().isoformat()] += 1
        spreads.append(ask - bid)
    if first is None:
        raise ValueError("ZIP prefix contains no complete quote rows.")
    median, p90 = np.quantile(spreads, [0.5, 0.9])
    return tape, dict(ticks=len(spreads), first_utc_msc=first, last_utc_msc=previous,
                      utc_date_tick_counts=dict(dates), median_spread_price=float(median),
                      p90_spread_price=float(p90))


def atomic_write(path, data):
    staged = path.with_suffix(path.suffix + f".{os.getpid()}.partial")
    try:
        staged.write_bytes(data)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def sample(archive, symbol):
    name = f"Exness_{symbol}_Raw_Spread_2026_02"
    url = f"{BASE}/{symbol}_Raw_Spread/2026/02/{name}.zip"
    row = dict(provider="Exness Raw Spread", symbol=symbol, source_month="2026-02",
               source_clock="UTC", normalized_clock="UTC Unix milliseconds", archive_url=url,
               data_scope="complete CSV rows from first 128 KiB of the ZIP only; provider-separated diagnostic",
               full_zip_crc_verified=False, complete_market_days_claimed=0)
    try:
        prefix, archive_length, revision = fetch(url)
        tape, stats = verify_quotes(unpack_csv(prefix, name), symbol)
        archive_path = archive / (name + ".prefix128.zip-part")
        tape_path = archive / (name + ".prefix128.q24")
        atomic_write(archive_path, prefix)
        atomic_write(tape_path, tape)
        row.update(status="verified_prefix", archive_length_bytes=archive_length,
                   request_range_start=0, request_range_end_inclusive=PREFIX_SIZE - 1,
                   archive_revision=revision, prefix_file=archive_path.name, tape=tape_path.name,
                   prefix_sha256=sha256(prefix).hexdigest(), normalized_sha256=sha256(tape).hexdigest(),
                   **stats)
    except (OSError, ValueError, zlib.error, csv.Error) as error:
        row.update(status="unavailable", error=str(error).replace(str(archive), "archive"))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    if not START < END <= HOLDOUT:
        raise ValueError("Requested sample overlaps the reserved holdout.")
    args.archive.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as executor:
        results = list(executor.map(lambda name: sample(args.archive, name), ("XAUUSD", "XAGUSD")))
    atomic_write(args.manifest, (json.dumps(results, indent=2) + "\n").encode("utf-8"))
    for row in results:
        print(row["symbol"], row["status"], row.get("ticks", row.get("error")), flush=True)
    return 0 if all(row["status"] == "verified_prefix" for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
