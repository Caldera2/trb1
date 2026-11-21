"""Copy ORB messages into daily symbol CSVs. Read-only, offline, Python standard library."""
import argparse
import calendar
import csv
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

PREFIX = re.compile(r"ORB \[(EURUSD|GBPUSD|USDJPY) / (\d+)\] (.*)")
STAMP = re.compile(r"(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})")
MAGICS = {"EURUSD": "26021201", "GBPUSD": "26021202", "USDJPY": "26021203"}


def text(path):
    data = Path(path).read_bytes()
    return data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")


def eu_offset(utc, standard):
    def last_sunday(month):
        day = dt.datetime(utc.year, month, calendar.monthrange(utc.year, month)[1], 1)
        return day - dt.timedelta(days=(day.weekday()+1) % 7)
    return standard + (60 if last_sunday(3) <= utc < last_sunday(10) else 0)


def parse_line(line, path, number, pc_utc_minutes, broker_standard, tester):
    match = PREFIX.search(line)
    if not match:
        return None
    symbol, magic, message = match.groups()
    stamp = re.search(r"broker_time=(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})", message)
    if stamp:
        broker = dt.datetime.strptime(stamp[1], "%Y.%m.%d %H:%M:%S")
        basis = "explicit_broker_time"
    elif tester:
        # Native agent rows can contain local time before a full broker timestamp.
        stamps = STAMP.findall(line[:match.start()])
        if not stamps:
            raise ValueError(f"{path}:{number}: tester broker timestamp missing")
        broker = dt.datetime.strptime(stamps[-1], "%Y.%m.%d %H:%M:%S")
        basis = "tester_broker_time"
    else:
        filename_date = re.search(r"(?<!\d)(20\d{6})(?!\d)", Path(path).stem)
        clock = re.search(r"(?<!\d)(\d{2}:\d{2}:\d{2})(?:\.\d+)?", line[:match.start()])
        if not filename_date or not clock:
            raise ValueError(f"{path}:{number}: live file needs original YYYYMMDD filename and local HH:MM:SS")
        local = dt.datetime.strptime(filename_date[1]+" "+clock[1], "%Y%m%d %H:%M:%S")
        utc = local - dt.timedelta(minutes=pc_utc_minutes)
        broker = utc + dt.timedelta(minutes=eu_offset(utc, broker_standard))
        basis = "PC_clock_plus_verified_EU_broker_offset"
    cause = ""
    diag = re.search(r"DIAG (L[1-4]) cause=(.*?) broker_time=", message)
    if diag:
        cause = diag[1]+":"+diag[2]
    elif "BLOCK " in message:
        cause = "BLOCK:"+message.split("BLOCK ", 1)[1]
    return {"date": broker.date().isoformat(), "broker_time": broker.isoformat(sep=" "),
            "symbol": symbol, "magic": magic, "cause": cause, "message": message,
            "time_basis": basis, "source": str(Path(path).resolve()), "line": number}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+")
    parser.add_argument("--date", required=True, help="broker date YYYY-MM-DD")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--tester", action="store_true")
    parser.add_argument("--pc-utc-minutes", type=int, help="verified LOCAL log clock offset; Lagos=60")
    parser.add_argument("--broker-standard-minutes", type=int, default=120)
    args = parser.parse_args()
    dt.date.fromisoformat(args.date)
    if not args.tester and args.pc_utc_minutes is None:
        parser.error("Live logs require a verified --pc-utc-minutes; do not guess the log time zone")
    dest = Path(args.out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    rows, sources, wrong_magic, seen = [], [], [], set()
    for filename in args.logs:
        path = Path(filename)
        sources.append({"path": str(path.resolve()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        for number, line in enumerate(text(path).splitlines(), 1):
            try:
                row = parse_line(line, path, number, args.pc_utc_minutes, args.broker_standard_minutes, args.tester)
            except ValueError as error:
                parser.exit(2, str(error)+"\n")
            if not row or row["date"] != args.date:
                continue
            if not args.tester and row["magic"] != MAGICS[row["symbol"]]:
                wrong_magic.append(row)
                continue
            # Only suppress exact duplicate copies of the same physical source line.
            identity = (row["source"], number)
            if identity not in seen:
                rows.append(row)
                seen.add(identity)
    fields = ["date", "broker_time", "symbol", "magic", "cause", "message", "time_basis", "source", "line"]
    for symbol in MAGICS:
        with (dest/f"{args.date}_{symbol}_experts.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(r for r in rows if r["symbol"] == symbol)
    metadata = {"date": args.date, "sources": sources, "matching_lines": len(rows),
                "wrong_magic_lines": wrong_magic, "pc_utc_minutes": args.pc_utc_minutes,
                "broker_standard_minutes": args.broker_standard_minutes,
                "broker_DST": "EU", "empty_symbol_file": "INVESTIGATE; absence is not proof of normal operation",
                "warning": "Verify one native broker timestamp against the converted live log clock every day."}
    (dest/f"{args.date}_log_export.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps({"lines": len(rows), "wrong_magic_lines": len(wrong_magic), "out": str(dest)}))
    if wrong_magic:
        parser.exit(2, "INVESTIGATE: unexpected magic numbers found; see log export JSON.\n")


if __name__ == "__main__":
    main()
