"""Normalize archived first-party schedules; never import a trading client."""
from __future__ import annotations
import csv
import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "sources"
START, END = date(2026, 7, 21), date(2026, 10, 21)
EVENTS, COVERAGE = [], []


def meta(name):
    return json.loads((SRC / (name+".json")).read_text(encoding="utf-8"))


def soup(name):
    return BeautifulSoup((SRC / (name+".body")).read_bytes(), "html.parser")


def norm(value):
    return re.sub(r"\s+", " ", value.replace("\xa0", " ")).strip()


def broker_offset(utc):
    def last_sunday(month):
        next_month = datetime(utc.year, month+1, 1, tzinfo=timezone.utc)
        last = next_month-timedelta(days=1)
        return last-timedelta(days=(last.weekday()+1) % 7)
    spring = last_sunday(3).replace(hour=1)
    autumn = last_sunday(10).replace(hour=1)
    return 120 + (60 if spring <= utc < autumn else 0)


def add(agency, name, day, clock, zone, currency, snapshot, source_url=None, basis="OFFICIAL_RECORD", notes="", extra=()):
    if isinstance(day, str):
        day = date.fromisoformat(day)
    if not START <= day <= END:
        return
    if source_url is None:
        source_url = meta(snapshot.removesuffix(".body"))["url"]
    path = SRC / snapshot
    assert path.exists(), snapshot
    local_date = day.isoformat()
    row = {"agency": agency, "name": norm(name), "currency": currency,
           "official_local_date": local_date, "official_local_time": clock,
           "official_zone": zone, "time_basis": basis if clock else "DATE_ONLY",
           "source_url": source_url, "source_snapshot": "sources/"+snapshot,
           "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
           "retrieved_date": "2026-11-18", "additional_snapshots": list(extra), "notes": notes}
    if clock:
        h, m = map(int, clock.split(":"))
        local = datetime(day.year, day.month, day.day, h, m, tzinfo=ZoneInfo(zone))
        utc = local.astimezone(timezone.utc)
        offset = broker_offset(utc)
        row.update(utc=utc.isoformat(), broker_time=(utc+timedelta(minutes=offset)).replace(tzinfo=None).isoformat(sep=" "),
                   broker_UTC_offset_minutes=offset, utc_possible_start=None, utc_possible_end=None)
    else:
        local = datetime.combine(day, datetime.min.time(), tzinfo=ZoneInfo(zone))
        row.update(utc=None, broker_time=None, broker_UTC_offset_minutes=None,
                   utc_possible_start=local.astimezone(timezone.utc).isoformat(),
                   utc_possible_end=(local+timedelta(days=1)).astimezone(timezone.utc).isoformat())
    row["id"] = agency+":"+hashlib.sha256((row["name"]+"|"+local_date+"|"+str(clock)+"|"+source_url).encode()).hexdigest()[:16]
    EVENTS.append(row)


def table_rows(name):
    return [[[norm(c.get_text(" ", strip=True)) for c in row.find_all(["td", "th"], recursive=False)] for row in table.find_all("tr")] for table in soup(name).find_all("table")]


def english_date(text, default_year=2026):
    text = norm(text).removeprefix("Date of release: ")
    found = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:,\s*(\d{4}))?", text)
    if not found:
        return None
    return datetime.strptime(f"{found[1]} {found[2]} {found[3] or default_year}", "%B %d %Y").date()


def us_sources():
    for number in (1, 2):
        src = ROOT.parent / f"release_sources/official_web_snapshot_{number}.txt"
        shutil.copyfile(src, SRC / f"us_schedule_snapshot_{number}.txt")
        text = src.read_text(encoding="utf-8")
        for block in text.split("--------------------------------------------------------------------------------"):
            match = re.search(r"^.+\((https://[^\s)]+)\)", block, re.M)
            if not match:
                continue
            url = match[1]
            lines = [re.sub(r"^L\d+: ?", "", line) for line in block.splitlines() if re.match(r"^L\d+:", line)]
            snap = f"us_schedule_snapshot_{number}.txt"
            if "bls.gov/schedule/2026/" in url:
                count = 0
                for line in lines:
                    found = re.match(r"([A-Za-z]+, [A-Za-z]+ \d{1,2}, 2026)\s+(\d\d:\d\d [AP]M)\s+(.+)", line)
                    if found:
                        day = datetime.strptime(found[1], "%A, %B %d, %Y").date()
                        clock = datetime.strptime(found[2], "%I:%M %p").strftime("%H:%M")
                        add("BLS", found[3], day, clock, "America/New_York", "USD", snap, url)
                        count += 1
                COVERAGE.append({"source": "BLS", "url": url, "status": "MONTHLY_LIST_READ", "parsed_rows": count})
            elif "bea.gov/news/schedule/full" in url:
                count = 0
                for line in lines:
                    found = re.match(r"([A-Za-z]+ \d{1,2}) (\d{1,2}:\d\d [AP]M)\s*\|([^|]*)\|\s*(.*?)\s*\|", line)
                    if found and ("ews" in found[3] or "ata" in found[3]):
                        day = datetime.strptime(found[1]+" 2026", "%B %d %Y").date()
                        clock = datetime.strptime(found[2], "%I:%M %p").strftime("%H:%M")
                        add("BEA", found[4], day, clock, "America/New_York", "USD", snap, url)
                        count += 1
                COVERAGE.append({"source": "BEA", "url": url, "status": "FULL_2026_SCHEDULE_READ", "parsed_rows": count})
            elif "federalreserve.gov/newsevents/2026-" in url:
                month = datetime.strptime(re.search(r"2026-([a-z]+)\.htm", url)[1], "%B").month
                plain = "\n".join(lines)
                section = plain.split("#### Statistical Releases", 1)[1].split("#### Other", 1)[0].split("Last Update:", 1)[0]
                tokens = [norm(t) for t in section.splitlines() if t.strip() and not t.startswith("######")]
                clock, names = None, []
                for token in tokens:
                    time = re.fullmatch(r"(\d{1,2}:\d\d)\s*([ap])\.m\.", token)
                    if time:
                        clock = datetime.strptime(time[1]+" "+time[2].upper()+"M", "%I:%M %p").strftime("%H:%M")
                    elif re.fullmatch(r"\d{1,2}(?:,\s*\d{1,2})*", token):
                        for day_number in map(int, token.split(",")):
                            title = " ".join(n for n in names if "Publication date" not in n)
                            add("Federal Reserve Board", title, date(2026, month, day_number), clock,
                                "America/New_York", "USD", snap, url,
                                notes="Calendar calls publication date approximate; time is not supplied." if "G.20" in title else "")
                        clock, names = None, []
                    else:
                        names.append(token)
                # The named FOMC statement releases, minutes, and press conferences.
                special = {7: [(8,"14:00","FOMC minutes"),(29,"14:00","FOMC monetary policy statement"),(29,"14:30","FOMC press conference")],
                           8: [(19,"14:00","FOMC minutes")],
                           9: [(2,"14:00","Beige Book"),(16,"14:00","FOMC monetary policy statement"),(16,"14:30","FOMC press conference")],
                           10: [(7,"14:00","FOMC minutes"),(14,"14:00","Beige Book")]}
                for d, t, title in special.get(month, []):
                    required = "FOMC Meeting" if title == "FOMC monetary policy statement" else title
                    assert required.lower() in plain.lower(), title
                    add("Federal Reserve Board", title, date(2026, month, d), t, "America/New_York", "USD", snap, url, basis="OFFICIAL_CALENDAR")
                COVERAGE.append({"source": "Federal Reserve Board", "url": url, "status": "MONTHLY_STATISTICS_AND_POLICY_READ"})


def ons_sources():
    seen = set()
    for name in ("ons_window", "ons_window_p2", "ons_window_p3"):
        for anchor in soup(name).select("a[data-gtm-release-date][data-gtm-release-title]"):
            url = "https://www.ons.gov.uk"+anchor["href"]
            assert url not in seen, "ONS duplicate/pagination repetition"
            seen.add(url)
            day = datetime.strptime(anchor["data-gtm-release-date"], "%Y%m%d").date()
            add("ONS", anchor["data-gtm-release-title"], day, anchor["data-gtm-release-time"],
                "Europe/London", "GBP", name+".body", meta(name)["url"], notes="Publication URL: "+url)
    assert len(seen) == 223, len(seen)
    COVERAGE.append({"source": "ONS", "status": "ALL_3_PUBLISHED_PAGES_READ", "records_with_padding": len(seen),
                     "scope": "All published release types in the supplied date filter, including statistical bulletins and time-series publications. Cancelled entries are excluded."})


def eurostat_sources():
    data = json.loads((SRC / "eurostat_events_iso.body").read_text(encoding="utf-8"))
    assert len(data) == 302
    selected = 0
    for item in data:
        types = {t["label"] for t in item.get("types", [])}
        if "Data release" not in types:
            continue
        selected += 1
        assert item.get("allDay") is True
        add("Eurostat", item["title"]+" — "+item.get("period", ""), item["start"][:10], None,
            "Europe/Luxembourg", "EUR", "eurostat_events_iso.body",
            notes=f"Official calendar record {item['recordid']}; allDay=true. Raw start {item['start']} is retained as metadata, not treated as a genuine release time. Types: {', '.join(sorted(types))}.",
            extra=("sources/eurostat_calendar.body",))
    COVERAGE.append({"source": "Eurostat", "status": "HISTORICAL_DATES_READ_TIMES_NOT_SUPPLIED", "raw_records": len(data), "data_release_records": selected,
                     "note": "All 302 returned records have allDay=true, including all data releases. No 11:00 or UTC time is imputed from the placeholder."})


def policy_sources():
    text = soup("boe_policy_time").get_text(" ", strip=True)
    assert "12 noon" in text
    for day in ("2026-07-30", "2026-09-17"):
        add("Bank of England", "MPC decision, summary and minutes", day, "12:00", "Europe/London", "GBP", "boe_mpc.body",
            basis="OFFICIAL_SCHEDULE_AND_PUBLICATION_RULE", extra=("sources/boe_policy_time.body",))
    COVERAGE.append({"source": "Bank of England", "status": "MPC_DATES_AND_NOON_RULE_READ", "in_window_decisions": 2})
    decision_text = soup("ecb_decisions").get_text(" ", strip=True)
    assert "14:15" in decision_text
    for day, snapshot in (("2026-07-23", "ecb_conference_july"), ("2026-09-10", "ecb_conference_september")):
        assert "14:45" in soup(snapshot).get_text(" ", strip=True)
        add("ECB", "Governing Council monetary policy decisions", day, "14:15", "Europe/Berlin", "EUR", "ecb_decisions.body",
            basis="OFFICIAL_PUBLISHED_CLOCK", notes="ECB timetable labels CET; interpreted as Frankfurt local CET/CEST, consistent with its explicit local-zone calendar convention.", extra=("sources/ecb_and_boe_web_snapshot.txt",))
        add("ECB", "Monetary policy press conference", day, "14:45", "Europe/Berlin", "EUR", snapshot+".body",
            basis="OFFICIAL_PUBLISHED_CLOCK", notes="Frankfurt local CET/CEST; source labels its clock CET.", extra=("sources/ecb_and_boe_web_snapshot.txt",))
    COVERAGE.append({"source": "ECB", "status": "PARTIAL_POLICY_ONLY", "timed_policy_events": 4,
                     "note": "Historical weekly/statistical calendar for July–October was not retrieved. Current weekly page and statistical-calendar view cover November onward. General statistical calendar URL initially tried returned 404; linked page timed out via direct HTTP but was readable through the web tool as an upcoming calendar."})
    COVERAGE.append({"source": "Destatis", "status": "HISTORICAL_COVERAGE_UNAVAILABLE", "in_window_records": None,
                     "note": "Annual calendar was readable but showed upcoming dates starting November 18. Published text says ICS appointments default to 00:00 and releases are generally 08:00 CET/CEST. Historical text search yielded zero event cards; no complete July–October schedule or exact event times were established. Zero retrieved records is not zero releases.",
                     "snapshots": ["sources/destatis_calendar.body", "sources/destatis_historical_search.body"]})


def japan_sources():
    schedules = [
        ("jp_labour", [(1,"Labour Force Survey — basic tabulation","08:30"),(3,"Labour Force Survey — detailed tabulation","14:00")]),
        ("jp_cpi", [(1,"Consumer Price Index — Japan","08:30"),(3,"Consumer Price Index — Tokyo preliminary","08:30")]),
        ("jp_family", [(1,"Family Income and Expenditure — two-or-more-person households","08:30"),(3,"Family Income and Expenditure — quarterly all-household results","08:30")]),
        ("jp_savings", [(1,"Family Income and Expenditure — savings and liabilities","14:00")]),
        ("jp_retail", [(1,"Retail Price Survey — major cities","08:30"),(3,"Retail Price Survey — Tokyo/uniform prices","08:30")]),
        ("jp_population", [(-1,"Population Estimates — monthly release","14:00")]),
    ]
    for name, specs in schedules:
        for row in table_rows(name)[0]:
            for col, title, clock in specs:
                if len(row) <= (col if col >= 0 else 0):
                    continue
                day = english_date(row[col])
                if day:
                    # Explicit 2025/2027 dates are retained as their actual year,
                    # not coerced into 2026 by the study filter.
                    add("Statistics Bureau of Japan", title+" ("+row[0]+")", day, clock, "Asia/Tokyo", "JPY", name+".body",
                        basis="OFFICIAL_DATE_AND_SERIES_STANDARD_TIME", extra=("sources/jp_general_times.body",),
                        notes="The Bureau publishes series-standard release times, in principle; event-specific timing changes cannot be ruled out retrospectively.")
    for table_number, rows in enumerate(table_rows("jp_household")):
        for row in rows:
            if len(row) < 2:
                continue
            day = english_date(row[1])
            if day:
                add("Statistics Bureau of Japan", "Survey of Household Economy — "+("expenditure" if table_number == 0 else "ICT")+" ("+row[0]+")", day, "08:30", "Asia/Tokyo", "JPY", "jp_household.body",
                    basis="OFFICIAL_DATE_AND_SERIES_STANDARD_TIME", extra=("sources/jp_general_times.body",))
    for row in table_rows("jp_annual_business")[0]:
        if row:
            day = english_date(row[-1])
            if day:
                add("Statistics Bureau of Japan", "Annual Business Survey — "+" / ".join(row[:-1]), day, None, "Asia/Tokyo", "JPY", "jp_annual_business.body",
                    notes="Official release date supplied, no release time established.")
    # The dated MPM schedule is visually checked against the archived PDF.
    for day in ("2026-07-31", "2026-09-18"):
        add("Bank of Japan", "Monetary Policy Meeting decision", day, None, "Asia/Tokyo", "JPY", "boj_schedule_pdf.body",
            notes="Decision immediately after the meeting; the official schedule does not fix an announcement time. No noon/market-convention estimate is used.")
    add("Bank of Japan", "Outlook Report — Bank's View", "2026-07-31", None, "Asia/Tokyo", "JPY", "boj_schedule_pdf.body", notes="Immediately after MPM; no fixed clock time.")
    add("Bank of Japan", "Outlook Report — full text", "2026-08-03", "14:00", "Asia/Tokyo", "JPY", "boj_schedule_pdf.body", basis="OFFICIAL_NEXT_BUSINESS_DAY_RULE", notes="Next business day after Friday July 31 is Monday August 3.")
    for day in ("2026-08-10", "2026-10-01"):
        add("Bank of Japan", "Summary of Opinions", day, "08:50", "Asia/Tokyo", "JPY", "boj_schedule_pdf.body", basis="OFFICIAL_SCHEDULE_FOOTNOTE")
    for day in ("2026-08-05", "2026-09-28"):
        add("Bank of Japan", "MPM minutes", day, "08:50", "Asia/Tokyo", "JPY", "boj_schedule_pdf.body", basis="OFFICIAL_SCHEDULE_FOOTNOTE")
    COVERAGE.append({"source": "Bank of Japan", "status": "POLICY_SCHEDULE_READ_DECISION_TIMES_UNSPECIFIED", "decision_dates": ["2026-07-31", "2026-09-18"], "note": "Minutes/Opinions have scheduled 08:50 times; the decision itself does not."})
    COVERAGE.append({"source": "Statistics Bureau of Japan", "status": "PARTIAL_SERIES_COVERAGE", "note": "Official date tables for labour, CPI, household income/expenditure, savings, household economy, retail prices, population and Annual Business Survey were read. Time rules come from the official Japanese schedule page and labour PDF. Complete historical schedules for migration, monthly services and consumption-trend releases were not established; their current index pages are retained. No zero-release claim is made for those omissions."})


def main():
    us_sources(); ons_sources(); eurostat_sources(); policy_sources(); japan_sources()
    unique = {}
    for event in EVENTS:
        if event["id"] in unique:
            assert unique[event["id"]] == event
        unique[event["id"]] = event
    events = sorted(unique.values(), key=lambda e: (e["official_local_date"], e["utc"] or "", e["agency"], e["name"]))
    (ROOT / "release_catalog.json").write_text(json.dumps(events, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    with (ROOT / "release_catalog.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(events[0]))
        writer.writeheader(); writer.writerows(events)
    (ROOT / "source_coverage.json").write_text(json.dumps(COVERAGE, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"records": len(events), "timed": sum(e["utc"] is not None for e in events), "untimed": sum(e["utc"] is None for e in events), "agencies": dict(Counter(e["agency"] for e in events)), "coverage": COVERAGE}, indent=2), flush=True)


if __name__ == "__main__":
    main()
