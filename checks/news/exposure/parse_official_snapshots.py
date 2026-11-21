"""Parse the archived official-page text retrieved with the web tool.

The workstation's direct HTTP request to BLS returned 403. The web tool could read
the official pages; its source-linked line snapshots are archived beside this
script. No secondary calendar and no MT5 calendar is used.
"""
import csv
import hashlib
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
SOURCES = OUT / "release_sources"
START, END = date(2026, 7, 22), date(2026, 10, 20)


def chunks():
    for name in ("official_web_snapshot_1.txt", "official_web_snapshot_2.txt"):
        path = SOURCES / name
        for block in path.read_text(encoding="utf-8").split("--------------------------------------------------------------------------------"):
            header = re.search(r"^.+\((https://(?:www\.)?(?:bls\.gov|bea\.gov|federalreserve\.gov)/[^\s)]+)\)", block, re.M)
            if header:
                text = "\n".join(re.sub(r"^L\d+: ?", "", line) for line in block.splitlines() if re.match(r"^L\d+:", line))
                yield header[1], text, name


def main():
    events, coverage = [], []
    for url, text, filename in chunks():
        if "bls.gov/schedule/2026/" in url:
            month = int(re.search(r"2026/(\d\d)_", url)[1])
            rows = []
            for line in text.splitlines():
                match = re.match(r"([A-Za-z]+, [A-Za-z]+ \d{1,2}, 2026)\s+(\d\d:\d\d [AP]M)\s+(.+)", line)
                if match:
                    day = datetime.strptime(match[1], "%A, %B %d, %Y").date()
                    rows.append((day, match[2], match[3]))
            if not rows or any(day.month != month for day, _, _ in rows):
                raise RuntimeError(f"Missing/wrong BLS month rows: {url}")
            for day, time, release in rows:
                if START <= day <= END and time == "08:30 AM":
                    events.append({"agency": "BLS", "date": day.isoformat(), "time_NewYork": "08:30", "release": release, "source_url": url, "snapshot": filename})
            coverage.append({"agency": "BLS", "month": f"2026-{month:02d}", "source_url": url, "snapshot": filename,
                             "status": "PARSED_OFFICIAL_LIST_VIEW", "selected_releases": sum(e["source_url"] == url for e in events)})
        elif "bea.gov/news/schedule/full" in url:
            rows = []
            for line in text.splitlines():
                match = re.match(r"([A-Za-z]+ \d{1,2}) (\d{1,2}:\d\d [AP]M)\s*\|[^|]*\|\s*(.*?)\s*\|", line)
                if not match:
                    continue
                day = datetime.strptime(match[1] + " 2026", "%B %d %Y").date()
                rows.append((day, match[2], match[3]))
                if START <= day <= END and match[2] == "8:30 AM":
                    events.append({"agency": "BEA", "date": day.isoformat(), "time_NewYork": "08:30", "release": match[3], "source_url": url, "snapshot": filename})
            if not any(START <= day <= END for day, _, _ in rows):
                raise RuntimeError("Missing BEA in-window rows")
            coverage.append({"agency": "BEA", "month": "2026-07 through 2026-10", "source_url": url, "snapshot": filename,
                             "status": "PARSED_OFFICIAL_FULL_SCHEDULE", "selected_releases": sum(e["agency"] == "BEA" for e in events)})
        elif "federalreserve.gov/newsevents/2026-" in url:
            month_text = re.search(r"2026-([a-z]+)\.htm", url)[1]
            section = text.split("#### Statistical Releases", 1)[1].split("#### Other", 1)[0].split("Last Update:", 1)[0]
            if "G.17" not in section or "H.4.1" not in section:
                raise RuntimeError(f"Incomplete Fed statistical section: {url}")
            if re.search(r"\b8:30\s*a\.?m\.?", section, re.I):
                raise RuntimeError(f"Unexpected 08:30 Fed statistical release: parse before continuing: {url}")
            coverage.append({"agency": "Federal Reserve Board", "month": "2026-"+month_text, "source_url": url, "snapshot": filename,
                             "status": "STATISTICAL_SECTION_CHECKED", "selected_releases": 0})
    assert len(coverage) == 9, len(coverage)
    assert len({c["source_url"] for c in coverage}) == 9
    events.sort(key=lambda r: (r["date"], r["agency"], r["release"]))
    result = {"recorded_utc": datetime.now(timezone.utc).isoformat(),
              "retrieval_method": "Official pages via web tool; direct workstation BLS HTTP returned 403. Snapshots retained with URLs and line labels.",
              "scope": "BLS, BEA, Federal Reserve Board statistical releases at 08:30 New York; excludes other agencies, regional Fed surveys and speeches.",
              "as_of_caveat": "Retrieved retrospectively in November 2026, not an archived point-in-time schedule available before each trade.",
              "events": events, "coverage": coverage,
              "snapshot_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCES.glob("official_web_snapshot_*.txt")}}
    (OUT / "official_releases.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    with (OUT / "official_0830_releases.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(events[0]))
        writer.writeheader()
        writer.writerows(events)
    print(json.dumps({"events": len(events), "dates": len({e["date"] for e in events}), "coverage": coverage}, indent=2))


if __name__ == "__main__":
    main()
