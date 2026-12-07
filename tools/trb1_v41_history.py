"""Acquire and verify provider-separated, pre-holdout HistData Bid/Ask archives."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import file_digest
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import struct
from time import monotonic
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import zipfile

import numpy as np

SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "XAGUSD")
SITE = "https://www.histdata.com"
HOLDOUT = datetime(2026, 12, 1, tzinfo=timezone.utc)
EST = timezone(timedelta(hours=-5))
RECORD = struct.Struct("<qdd")
TAPE = np.dtype([("time_msc", "<i8"), ("bid", "<f8"), ("ask", "<f8")])
CLIENT = {"User-Agent": "Mozilla/5.0 (compatible; TRB1 research archive reader)"}


class DownloadForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "form":
            self.active = values.get("action") == "/get.php" and values.get("method", "").lower() == "post"
        if self.active and tag == "input" and values.get("type") == "hidden":
            self.fields[values["name"]] = values["value"]

    def handle_endtag(self, tag):
        if tag == "form":
            self.active = False


def month_bounds(month):
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError("Use YYYY-MM.")
    start = datetime.fromisoformat(month + "-01").replace(tzinfo=EST)
    end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    if end > HOLDOUT:
        raise ValueError("The complete source month must end before the holdout.")
    return start, end


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def download(archive, symbol, start):
    url = (f"{SITE}/download-free-forex-data/?/ascii/tick-data-quotes/"
           f"{symbol.lower()}/{start.year}/{start.month}")
    if not archive.is_file():
        with urlopen(Request(url, headers=CLIENT), timeout=35) as response:
            form = DownloadForm()
            form.feed(response.read().decode("utf-8"))
        if not {"tk", "fxpair", "platform", "timeframe", "date", "datemonth"} <= form.fields.keys():
            raise ValueError("Provider did not return its tick archive download form.")
        request = Request(SITE + "/get.php", urlencode(form.fields).encode(),
                          headers=CLIENT | {"Referer": url})
        staged = archive.with_suffix(f".{os.getpid()}.partial")
        try:
            deadline = monotonic() + 180
            with urlopen(request, timeout=25) as response, staged.open("wb") as target:
                announced = response.headers.get("Content-Length")
                while block := response.read1(65_536):
                    target.write(block)
                    if monotonic() > deadline:
                        raise TimeoutError("Provider archive-transfer deadline exceeded.")
            if announced and staged.stat().st_size != int(announced):
                raise ValueError("Provider archive did not match its advertised length.")
            if not zipfile.is_zipfile(staged):
                raise ValueError("Provider response was not a ZIP archive.")
            staged.replace(archive)
        finally:
            staged.unlink(missing_ok=True)
    return url


def qualify(archive, tape, symbol, start, end):
    label = start.strftime("%Y%m")
    first, previous, count = 0, -1, 0
    utc_dates = Counter()
    timestamps = {}
    staged = tape.with_suffix(f".{os.getpid()}.qpartial")
    with zipfile.ZipFile(archive) as package, staged.open("wb") as output:
        candidates = [name for name in package.namelist()
                      if Path(name).name.upper() == f"DAT_ASCII_{symbol}_T_{label}.CSV"]
        if len(candidates) != 1:
            raise ValueError("The archive does not contain the requested instrument and month.")
        with package.open(candidates[0]) as stream:
            buffer = bytearray()
            for line in stream:
                stamp, bid, ask, _volume = line.strip().split(b",")
                day = stamp[:8]
                if day not in timestamps:
                    date = datetime.strptime(day.decode(), "%Y%m%d").replace(tzinfo=EST)
                    if not start <= date < end:
                        raise ValueError("Intraday data is outside the requested month.")
                    timestamps[day] = int(date.timestamp()) * 1000
                hour, minute, second, ms = (int(stamp[a:b]) for a, b in ((9, 11), (11, 13), (13, 15), (15, 18)))
                if len(stamp) != 18 or stamp[8:9] != b" " or hour > 23 or minute > 59 or second > 59:
                    raise ValueError("Invalid provider timestamp.")
                utc = timestamps[day] + ((hour * 60 + minute) * 60 + second) * 1000 + ms
                bid, ask = float(bid), float(ask)
                if utc < previous or not (0 < bid <= ask < float("inf")):
                    raise ValueError("Nonmonotonic timestamp or invalid quote.")
                if not count:
                    first = utc
                previous = utc
                count += 1
                utc_dates[utc // 86_400_000] += 1
                buffer.extend(RECORD.pack(utc, bid, ask))
                if len(buffer) >= 1 << 20:
                    output.write(buffer)
                    buffer.clear()
            output.write(buffer)
    if not count or previous >= int(HOLDOUT.timestamp()) * 1000:
        raise ValueError("Empty tape or holdout boundary breach.")
    if tape.is_file() and digest(tape) == digest(staged):
        staged.unlink()
    else:
        staged.replace(tape)
    quotes = np.memmap(tape, dtype=TAPE, mode="r")
    spread = quotes["ask"] - quotes["bid"]
    quantiles = np.quantile(spread, [0.5, 0.9]).tolist()
    dates = {
        (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(days=int(day))).date().isoformat(): n
        for day, n in sorted(utc_dates.items())
    }
    return dict(ticks=count, first_utc_msc=first, last_utc_msc=previous, utc_date_tick_counts=dates,
                median_spread_price=quantiles[0], p90_spread_price=quantiles[1],
                package_sha256=digest(archive), normalized_sha256=digest(tape))


def acquire(job):
    folder, start, end, symbol = job
    prefix = start.strftime("%Y-%m") + "_" + symbol
    archive = folder / f"{prefix}.zip"
    tape = folder / f"{prefix}.q24"
    base = dict(provider="HistData", symbol=symbol, source_month=start.strftime("%Y-%m"),
                source_clock="fixed UTC-05:00", normalized_clock="UTC Unix milliseconds",
                data_scope="provider-separated; diagnostic only")
    try:
        url = download(archive, symbol, start)
        result = qualify(archive, tape, symbol, start, end)
        row = base | dict(status="verified", archive_url=url, package=archive.name, tape=tape.name) | result
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        row = base | dict(status="unavailable", error=str(error).replace(str(folder), "archive"))
    print(symbol, base["source_month"], row["status"], row.get("ticks") or row.get("error"), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--symbols", nargs="+", choices=SYMBOLS, default=SYMBOLS)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=3)
    args = parser.parse_args()
    start, end = month_bounds(args.month)
    args.archive.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.workers) as workers:
        results = list(workers.map(acquire, [(args.archive, start, end, symbol) for symbol in args.symbols]))
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if not all(row["status"] == "verified" for row in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
