"""Fetch and verify provider-separated Exness Raw Spread Bid/Ask archives in resumable ranges."""

import argparse
from collections import Counter
from contextlib import contextmanager
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zipfile

import numpy as np

from trb1_v41_exness import BASE, REGULAR_HEADERS, qualify
from trb1_v41_history import HOLDOUT, SYMBOLS, TAPE, digest

PROVIDER = "Exness Raw Spread"
PROVIDER_DIR = "exness_raw_spread"
MIB = 1024 * 1024
RETRYABLE_HTTP = {408, 425, 429, 500, 502, 503, 504}
RANGE = re.compile(r"bytes (\d+)-(\d+)/(\d+)")
STRONG_ETAG = re.compile(r'"[^"\r\n]+"')
TERMS_FIELDS = ("contract_size", "minimum_lot", "trading_hours", "commission_per_lot_per_side", "commission_currency")


@dataclass(frozen=True)
class Slice:
    data: bytes
    total: int
    etag: str


def month_bounds(text):
    if not re.fullmatch(r"\d{4}-\d{2}", text):
        raise ValueError("Archive month must use YYYY-MM.")
    start = datetime.fromisoformat(text + "-01").replace(tzinfo=timezone.utc)
    end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    if end > HOLDOUT:
        raise ValueError("Archive month reaches the sealed holdout.")
    return start, end


@contextmanager
def dataset_lock(path):
    # The OS releases the lock even when the process is interrupted.
    with path.open("a+b", buffering=0) as stream:
        if stream.tell() == 0:
            stream.write(b"\0")
        stream.seek(0)
        if os.name == "nt":
            from msvcrt import LK_NBLCK, LK_UNLCK, locking
            try:
                locking(stream.fileno(), LK_NBLCK, 1)
            except OSError as failure:
                raise ValueError("This provider dataset already has an active writer.") from failure
            try:
                yield
            finally:
                stream.seek(0)
                locking(stream.fileno(), LK_UNLCK, 1)
        else:
            from fcntl import LOCK_EX, LOCK_NB, LOCK_UN, flock
            try:
                flock(stream, LOCK_EX | LOCK_NB)
            except OSError as failure:
                raise ValueError("This provider dataset already has an active writer.") from failure
            try:
                yield
            finally:
                flock(stream, LOCK_UN)


@contextmanager
def atomic_output(destination):
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=destination.name + ".",
                                     suffix=".partial", delete=False) as handle:
        staged = Path(handle.name)
    try:
        yield staged
        with staged.open("r+b") as handle:
            os.fsync(handle.fileno())
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)


def write_json(destination, payload):
    with atomic_output(destination) as staged:
        staged.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def transport(url, start, end, revision=None, timeout=20):
    headers = {**REGULAR_HEADERS, "Range": f"bytes={start}-{end}"}
    if revision:
        headers["If-Range"] = revision
    with urlopen(Request(url, headers=headers), timeout=timeout) as response:
        match = RANGE.fullmatch(response.headers.get("Content-Range", ""))
        etag = response.headers.get("ETag", "")
        encoding = response.headers.get("Content-Encoding", "identity").lower()
        if response.status != 206 or match is None or encoding != "identity" or not STRONG_ETAG.fullmatch(etag):
            raise ValueError("Provider did not return a revision-pinned identity byte range.")
        actual_start, actual_end, total = (int(number) for number in match.groups())
        if (actual_start, actual_end) != (start, min(end, total - 1)) or actual_end < start:
            raise ValueError("Provider response range differs from the requested slice.")
        if revision and etag != revision:
            raise ValueError("Provider archive revision changed. Choose a new archive root.")
        size = actual_end - actual_start + 1
        payload = response.read(size + 1)
        if len(payload) != size:
            raise OSError("Incomplete provider byte range.")
        return Slice(payload, total, etag)


def retry_range(fetch, url, start, end, revision, timeout, attempts):
    for attempt in range(attempts):
        try:
            return fetch(url, start, end, revision, timeout)
        except HTTPError as failure:
            if failure.code not in RETRYABLE_HTTP or attempt + 1 == attempts:
                raise
        except (OSError, URLError, http.client.HTTPException):
            if attempt + 1 == attempts:
                raise
        sleep(min(2 ** attempt, 4))


def read_terms(path, symbol, month):
    if path is None:
        return {
            "status": "not_verified_for_source_month",
            "provider": PROVIDER, "symbol": symbol, "source_month": month,
            **dict.fromkeys(TERMS_FIELDS),
        }
    terms = json.loads(path.read_text(encoding="utf-8-sig"))
    if (terms.get("provider") != PROVIDER or terms.get("symbol") != symbol or terms.get("source_month") != month
            or not terms.get("source") or any(field not in terms for field in TERMS_FIELDS)):
        raise ValueError("Contract metadata must identify this provider, symbol and month and include a source.")
    return {**terms, "terms_file_sha256": digest(path)}


def clean_gaps(tape, output, start, end, gap_msc):
    gaps = 0
    largest = 0
    previous = None
    counts = Counter()
    unix_date = datetime(1970, 1, 1, tzinfo=timezone.utc).date()
    with tape.open("rb") as source, atomic_output(output) as staged:
        with staged.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("previous_utc_msc", "next_utc_msc", "gap_msc"))
            while (block := np.fromfile(source, dtype=TAPE, count=262_144)).size:
                timestamps = block["time_msc"]
                days, rows = np.unique(timestamps // 86_400_000, return_counts=True)
                for day, count in zip(days, rows):
                    counts[(unix_date+timedelta(days=int(day))).isoformat()] += int(count)
                if previous is not None:
                    timestamps = np.r_[previous, timestamps]
                durations = np.diff(timestamps)
                if durations.size:
                    largest = max(largest, int(durations.max()))
                    for index in np.flatnonzero(durations > gap_msc):
                        writer.writerow((int(timestamps[index]), int(timestamps[index + 1]), int(durations[index])))
                        gaps += 1
                previous = int(timestamps[-1])
    return {
        "threshold_msc": gap_msc, "observed_gap_count": gaps, "largest_observed_gap_msc": largest,
        "gap_file": output.name, "gap_sha256": digest(output),
        "definition": "Elapsed time between adjacent quotes. Includes market closures.",
        "requested_first_utc_msc": int(start.timestamp()) * 1000,
        "requested_exclusive_end_utc_msc": int(end.timestamp()) * 1000,
        "normalized_utc_date_tick_counts": dict(sorted(counts.items())),
    }


def missing_weekdays(start, end, counts):
    missing = []
    cursor = start.date()
    while cursor < end.date():
        if cursor.weekday() < 5 and cursor.isoformat() not in counts:
            missing.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return missing


def valid_chunk(path, entry, start, end):
    return (entry is not None and entry["start"] == start and entry["end"] == end
            and path.is_file() and path.stat().st_size == end - start + 1
            and digest(path) == entry["sha256"])


def use_completed(folder, ledger, gaps, terms, manifest_path):
    if not manifest_path.is_file():
        return None
    candidate = json.loads(manifest_path.read_text(encoding="utf-8"))
    if any(candidate.get(field) != ledger[field] for field in ("provider", "symbol", "month", "url", "etag")):
        raise ValueError("Published archive source differs from the range ledger.")
    if candidate["coverage"]["threshold_msc"] != gaps or candidate["contract_terms"] != terms:
        return None
    files = [(candidate["package"], candidate["package_sha256"]), (candidate["tape"], candidate["normalized_sha256"]),
             (candidate["coverage"]["gap_file"], candidate["coverage"]["gap_sha256"])]
    if all((folder / name).is_file() and digest(folder / name) == proof for name, proof in files):
        return candidate
    return None


def acquire(root, symbol, month, chunk_bytes, max_chunks, timeout, attempts, max_bytes, free_mib, gaps, terms,
            fetch=transport):
    start_date, end_date = month_bounds(month)
    if symbol not in SYMBOLS or not 1024 <= chunk_bytes <= 4 * MIB or max_chunks < 1:
        raise ValueError("Invalid symbol, range size or per-run chunk budget.")
    folder = root / PROVIDER_DIR / symbol / month
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"Exness_{symbol}_Raw_Spread_{month.replace('-', '_')}"
    url = f"{BASE}/{symbol}_Raw_Spread/{start_date:%Y/%m}/{stem}.zip"
    pinned = {"provider": PROVIDER, "symbol": symbol, "month": month, "url": url, "chunk_bytes": chunk_bytes}
    ledger_path = folder / "range_ledger.json"
    manifest_path = folder / "manifest.json"
    with dataset_lock(folder / "writer.lock"):
        stage = folder / "chunks"
        stage.mkdir(exist_ok=True)
        fetched = 0
        first = None
        if ledger_path.is_file():
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            if any(ledger.get(key) != value for key, value in pinned.items()):
                raise ValueError("The archive identity or chunk size changed. Reuse the original arguments or a new root.")
        else:
            if shutil.disk_usage(folder).free < free_mib * MIB + chunk_bytes:
                raise ValueError("Insufficient available disk space for the next archive range.")
            first = retry_range(fetch, url, 0, chunk_bytes - 1, None, timeout, attempts)
            if not first.data.startswith(b"PK\x03\x04") or not STRONG_ETAG.fullmatch(first.etag):
                raise ValueError("The provider did not return a revision-pinned ZIP.")
            if not 0 < first.total <= max_bytes:
                raise ValueError("Provider archive exceeds the configured size limit.")
            ledger = {**pinned, "etag": first.etag, "archive_bytes": first.total, "chunks": {}}
            write_json(ledger_path, ledger)
            fetched = 1

        if not 0 < ledger["archive_bytes"] <= max_bytes:
            raise ValueError("Pinned archive exceeds the configured size limit.")
        cached = use_completed(folder, ledger, gaps, terms, manifest_path)
        if cached is not None:
            return {"status": "verified", "new_ranges": 0, "manifest": cached}

        slices = [(offset, min(offset + chunk_bytes, ledger["archive_bytes"]) - 1)
                  for offset in range(0, ledger["archive_bytes"], chunk_bytes)]
        good = []
        for offset, end in slices:
            path = stage / f"{offset:012d}.bin"
            if valid_chunk(path, ledger["chunks"].get(str(offset)), offset, end):
                good.append(path)
                continue
            if first is not None and offset == 0:
                delivery, first = first, None
            else:
                if fetched >= max_chunks:
                    continue
                if shutil.disk_usage(folder).free < free_mib * MIB + chunk_bytes:
                    raise ValueError("Insufficient available disk space for the next archive range.")
                delivery = retry_range(fetch, url, offset, end, ledger["etag"], timeout, attempts)
                fetched += 1
            if (delivery.total != ledger["archive_bytes"] or delivery.etag != ledger["etag"]
                    or len(delivery.data) != end - offset + 1):
                raise ValueError("Delivered range differs from the pinned revision, archive size or byte boundaries.")
            with atomic_output(path) as staged:
                staged.write_bytes(delivery.data)
            ledger["chunks"][str(offset)] = {"start": offset, "end": end, "sha256": digest(path)}
            write_json(ledger_path, ledger)
            good.append(path)
        if len(good) != len(slices):
            return {"status": "paused", "new_ranges": fetched, "verified_ranges": len(good), "total_ranges": len(slices)}

        archive = folder / (stem + ".zip")
        if shutil.disk_usage(folder).free < free_mib * MIB + ledger["archive_bytes"]:
            raise ValueError("Insufficient available disk space to assemble the verified ranges.")
        with atomic_output(archive) as staged:
            with staged.open("wb") as stream:
                for path in good:
                    with path.open("rb") as piece:
                        shutil.copyfileobj(piece, stream)
            if staged.stat().st_size != ledger["archive_bytes"]:
                raise ValueError("Assembled archive exceeds its pinned dimensions.")
            with zipfile.ZipFile(staged) as package:
                members = package.infolist()
                if len(members) != 1 or members[0].filename != stem + ".csv":
                    raise ValueError("ZIP did not contain exactly the expected tick CSV.")
                if shutil.disk_usage(folder).free < free_mib * MIB + members[0].file_size:
                    raise ValueError("Insufficient available disk space to verify and normalize the ZIP.")
                if package.testzip() is not None:
                    raise ValueError("Provider ZIP failed member CRC verification.")

        evidence = qualify(archive, stem, symbol, start_date, end_date)
        coverage = clean_gaps(folder / evidence["tape"], folder / "gaps.csv", start_date, end_date, gaps)
        evidence["utc_date_tick_counts"] = coverage.pop("normalized_utc_date_tick_counts")
        coverage.update(missing_utc_weekdays=missing_weekdays(start_date, end_date, evidence["utc_date_tick_counts"]))
        completed = {
            "schema_version": 1, **pinned, "etag": ledger["etag"], "archive_bytes": ledger["archive_bytes"],
            "range_ledger_sha256": digest(ledger_path), "zip_crc_verified": True,
            "source_clock": "UTC-normalized explicit-offset provider timestamps", "record_layout": "<qdd",
            "native_headway_execution_evidence": False, "contract_terms": terms,
            **evidence, "coverage": coverage,
        }
        write_json(manifest_path, completed)
        return {"status": "verified", "new_ranges": fetched, "manifest": completed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Folder for provider-separated datasets.")
    parser.add_argument("--symbol", required=True, choices=SYMBOLS)
    parser.add_argument("--month", required=True, help="Complete pre-holdout UTC month in YYYY-MM format.")
    parser.add_argument("--chunk-kib", type=int, default=512)
    parser.add_argument("--max-chunks", type=int, default=8, help="Maximum new ranges in this invocation.")
    parser.add_argument("--max-archive-mib", type=int, default=512)
    parser.add_argument("--min-free-mib", type=int, default=512)
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--gap-seconds", type=int, default=300)
    parser.add_argument("--terms", type=Path, help="Dated provider-specific contract and cost metadata as JSON.")
    args = parser.parse_args()
    if not (1 <= args.timeout <= 45 and 1 <= args.attempts <= 5 and args.max_archive_mib > 0
            and args.min_free_mib >= 0 and args.gap_seconds > 0):
        parser.error("Invalid timeout, attempt, gap or disk bounds.")
    try:
        result = acquire(args.root.resolve(), args.symbol, args.month, args.chunk_kib * 1024,
                         args.max_chunks, args.timeout, args.attempts, args.max_archive_mib * MIB,
                         args.min_free_mib, args.gap_seconds * 1000, read_terms(args.terms, args.symbol, args.month))
    except (ValueError, OSError, zipfile.BadZipFile, KeyError, http.client.HTTPException) as failure:
        parser.exit(1, f"Archive paused after error. Verified ranges remain available for the next run. {failure}\n")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 3 if result["status"] == "paused" else 0


if __name__ == "__main__":
    raise SystemExit(main())
