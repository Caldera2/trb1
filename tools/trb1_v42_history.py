"""Recover and verify bounded pre-holdout alternate-provider quote prefixes."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import zlib
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from trb1_v41_exness import BASE, REGULAR_HEADERS
from trb1_v41_exness_prefix import ZIP_LOCAL, atomic_write, unpack_csv, verify_quotes
from trb1_v41_history import CLIENT, SITE, DownloadForm, digest, month_bounds, qualify

HISTDATA_MONTH = "2026-02"
EXNESS_MONTH = "2026-02"
PROVENANCE_BYTES = 131_072
HISTDATA_MAX_BYTES = 40 * 2**20
EXNESS_RANGE_BYTES = 512 * 2**10
UTC_ARCHIVE_BOUND = date(2026, 12, 1)


def verify_histdata_source(source, symbol, start):
    landing = (f"{SITE}/download-free-forex-data/?/ascii/tick-data-quotes/"
               f"{symbol.lower()}/{start.year}/{start.month}")
    with urlopen(Request(landing, headers=CLIENT), timeout=20) as response:
        form = DownloadForm()
        form.feed(response.read(2**20).decode("utf-8"))
    if not {"tk", "fxpair", "platform", "timeframe", "date", "datemonth"} <= form.fields.keys():
        raise ValueError("HistData did not return its archive download form.")
    request = Request(SITE + "/get.php", data=urlencode(form.fields).encode(),
                      headers=CLIENT | {"Referer": landing})
    with urlopen(request, timeout=20) as response:
        new_prefix = response.read(PROVENANCE_BYTES)
        advertised = int(response.headers.get("Content-Length", 0))
    with source.open("rb") as stream:
        if len(new_prefix) != PROVENANCE_BYTES or stream.read(PROVENANCE_BYTES) != new_prefix:
            raise ValueError("Cached prefix disagrees with a fresh provider response.")
    if advertised <= source.stat().st_size:
        raise ValueError("Expected a bounded, incomplete provider archive.")
    return landing, advertised, sha256(new_prefix).hexdigest()


def recover_csv(source, recovered, member):
    """Preserve every complete line from the first unencrypted DEFLATE member."""
    staged = recovered.with_suffix(".partial")
    try:
        with source.open("rb") as compressed:
            raw = compressed.read(ZIP_LOCAL.size)
            sig, _, flags, method, _, _, _, _, _, name_bytes, extra_bytes = ZIP_LOCAL.unpack(raw)
            if sig != b"PK\x03\x04" or flags & 1 or method != 8 or not 0 < name_bytes <= 256:
                raise ValueError("Unexpected first ZIP member.")
            if compressed.read(name_bytes) != member.encode("ascii"):
                raise ValueError("Incorrect provider ZIP member for requested symbol and month.")
            compressed.seek(extra_bytes, 1)
            decompress = zlib.decompressobj(-zlib.MAX_WBITS)
            partial_line = b""
            total = 0
            with ZipFile(staged, "w", compression=ZIP_DEFLATED, compresslevel=1) as package:
                with package.open(member, "w") as csv_rows:
                    while block := compressed.read(2**15):
                        inflated = decompress.decompress(block, 2**22)
                        total += len(inflated)
                        if decompress.unconsumed_tail or total > 512 * 2**20:
                            raise ValueError("Inflated provider excerpt exceeded its bound.")
                        lines = partial_line + inflated
                        last_break = lines.rfind(b"\n") + 1
                        csv_rows.write(lines[:last_break])
                        partial_line = lines[last_break:]
                        if len(partial_line) > 256:
                            raise ValueError("Unexpected provider row length.")
                        if decompress.eof:
                            raise ValueError("Expected an incomplete CSV member.")
        staged.replace(recovered)
    finally:
        staged.unlink(missing_ok=True)


def histdata_gold(archive, source):
    symbol = "XAUUSD"
    start, end = month_bounds(HISTDATA_MONTH)
    base = dict(provider="HistData", symbol=symbol, source_month=HISTDATA_MONTH,
                source_clock="fixed UTC-05:00", normalized_clock="UTC milliseconds",
                scope="recovered complete rows from bounded ZIP prefix",
                original_full_zip_crc_verified=False)
    try:
        source_bytes = source.stat().st_size
        if not PROVENANCE_BYTES <= source_bytes <= HISTDATA_MAX_BYTES:
            raise ValueError("The cached archive exceeds the requested recovery bound.")
        landing, advertised, first_bytes_sha = verify_histdata_source(source, symbol, start)
        name = f"DAT_ASCII_{symbol}_T_{start:%Y%m}.csv"
        recovered = archive / f"{HISTDATA_MONTH}_{symbol}.rows_from_prefix.zip"
        tape = archive / f"{HISTDATA_MONTH}_{symbol}.rows_from_prefix.q24"
        cached_sha = digest(source)
        recover_csv(source, recovered, name)
        if source.stat().st_size != source_bytes or digest(source) != cached_sha:
            raise ValueError("Original cached prefix changed during recovery.")
        verified = qualify(recovered, tape, symbol, start, end)
        return base | dict(status="verified_prefix", archive_url=landing, source_filename=source.name,
                           source_prefix_bytes=source_bytes, advertised_archive_bytes=advertised,
                           source_prefix_sha256=cached_sha, provider_matched_prefix_bytes=PROVENANCE_BYTES,
                           provider_matched_prefix_sha256=first_bytes_sha, reconstructed_zip=recovered.name,
                           tape=tape.name) | verified
    except (OSError, ValueError, zlib.error) as error:
        return base | dict(status="unavailable", error=str(error))


def exness_sample(archive, symbol):
    start = date.fromisoformat(EXNESS_MONTH + "-01")
    # This diagnostic deliberately uses the same historical month as V4.1.
    if not start < date(2026, 3, 1) <= UTC_ARCHIVE_BOUND:
        raise ValueError("Requested Exness sample overlaps the reserved data.")
    name = f"Exness_{symbol}_Raw_Spread_2026_02"
    url = f"{BASE}/{symbol}_Raw_Spread/2026/02/{name}.zip"
    base = dict(provider="Exness Raw Spread", symbol=symbol, source_month=EXNESS_MONTH,
                source_clock="UTC", normalized_clock="UTC milliseconds", archive_url=url,
                scope="complete rows from bounded ZIP prefix", original_full_zip_crc_verified=False,
                complete_market_days_claimed=0)
    try:
        end = EXNESS_RANGE_BYTES - 1
        request = Request(url, headers=REGULAR_HEADERS | {"Range": f"bytes=0-{end}"})
        with urlopen(request, timeout=25) as response:
            content_range = re.fullmatch(rf"bytes 0-{end}/(\d+)", response.headers.get("Content-Range", ""))
            if response.status != 206 or content_range is None or int(content_range[1]) <= EXNESS_RANGE_BYTES:
                raise ValueError("Provider did not return the exact bounded ZIP prefix.")
            prefix = response.read(EXNESS_RANGE_BYTES + 1)
            revision = response.headers.get("ETag")
        if len(prefix) != EXNESS_RANGE_BYTES:
            raise ValueError("Incomplete Exness prefix.")
        quote_bytes, stats = verify_quotes(unpack_csv(prefix, name), symbol)
        source = archive / f"{name}.prefix512.zip-part"
        tape = archive / f"{name}.prefix512.q24"
        atomic_write(source, prefix)
        atomic_write(tape, quote_bytes)
        return base | dict(status="verified_prefix", archive_length_bytes=int(content_range[1]),
                           request_range_start=0, request_range_end_inclusive=end,
                           archive_revision=revision, prefix_file=source.name, tape=tape.name,
                           prefix_sha256=sha256(prefix).hexdigest(),
                           normalized_sha256=sha256(quote_bytes).hexdigest()) | stats
    except (OSError, ValueError, zlib.error) as error:
        return base | dict(status="unavailable", error=str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--histdata-prefix", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    args.archive.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as combined:
        histdata = combined.submit(histdata_gold, args.archive, args.histdata_prefix)
        exness = [combined.submit(exness_sample, args.archive, symbol) for symbol in ("XAUUSD", "XAGUSD")]
        rows = [histdata.result(), *(task.result() for task in exness)]
    atomic_write(args.manifest, (json.dumps(rows, indent=2) + "\n").encode("utf-8"))
    for row in rows:
        print(row["provider"], row["symbol"], row["status"], row.get("ticks", row.get("error")), flush=True)


if __name__ == "__main__":
    main()
