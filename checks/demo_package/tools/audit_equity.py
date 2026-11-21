"""Audit minute equity CSVs offline; no connection to MT5 and no account actions."""
import argparse
import csv
import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

HEADER = "utc_time broker_time balance equity margin open_positions running_peak drawdown_pct account server currency connected last_quote_broker".split()


def timestamp(value):
    return dt.datetime.strptime(value, "%Y.%m.%d %H:%M:%S")


def audit(files, account, server, start, through):
    first = dt.datetime.combine(dt.date.fromisoformat(start), dt.time())
    until = dt.datetime.combine(dt.date.fromisoformat(through)+dt.timedelta(days=1), dt.time())
    if first >= until:
        raise ValueError("Invalid broker-date range")
    rows, issues, seen = [], [], set()
    for filename in files:
        with Path(filename).open(encoding="utf-8-sig",newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != HEADER:
                raise ValueError(f"Wrong/incomplete schema: {filename}")
            for n,row in enumerate(reader,2):
                if set(row) != set(HEADER) or any(value is None for value in row.values()):
                    raise ValueError(f"Incomplete row: {filename}:{n}")
                if row["account"] != str(account) or row["server"] != server:
                    continue
                utc, broker = timestamp(row["utc_time"]), timestamp(row["broker_time"])
                if not first <= broker < until:
                    continue
                numeric = {key:Decimal(row[key]) for key in ("balance","equity","margin","running_peak","drawdown_pct")}
                if not all(value.is_finite() for value in numeric.values()) or numeric["running_peak"] <= 0:
                    raise ValueError(f"Invalid numeric sample: {filename}:{n}")
                expected_dd = 100*(numeric["running_peak"]-numeric["equity"])/numeric["running_peak"]
                if numeric["running_peak"] < numeric["equity"] or abs(expected_dd-numeric["drawdown_pct"]) > Decimal("0.000001"):
                    raise ValueError(f"Inconsistent peak/DD: {filename}:{n}")
                identity = utc.replace(second=0,microsecond=0)
                if identity in seen:
                    issues.append(f"Duplicate account UTC minute: {identity}")
                seen.add(identity)
                rows.append({**row, **numeric, "utc":utc,"broker":broker,"source":f"{filename}:{n}"})
    rows.sort(key=lambda row:row["utc"])
    if not rows:
        raise ValueError("No account samples in requested broker dates")
    peak, max_period_dd, max_stored_dd, gaps = rows[0]["equity"], Decimal(0), Decimal(0), []
    if peak <= 0:
        raise ValueError("Nonpositive initial period equity; review required")
    for index,row in enumerate(rows):
        peak=max(peak,row["equity"])
        max_period_dd=max(max_period_dd,100*(peak-row["equity"])/peak)
        max_stored_dd=max(max_stored_dd,row["drawdown_pct"])
        if row["connected"] != "1":
            issues.append("Disconnected/stale account sample: "+row["source"])
        if index:
            previous=rows[index-1]
            seconds=(row["utc"]-previous["utc"]).total_seconds()
            if seconds > 90:
                gaps.append({"after":previous["utc_time"],"before":row["utc_time"],"seconds":seconds})
            if row["running_peak"] < previous["running_peak"]:
                issues.append("Recorded running peak decreased: "+row["source"])
    if (rows[0]["broker"]-first).total_seconds() > 90:
        issues.append("Missing samples at start of requested broker period")
    if (until-rows[-1]["broker"]).total_seconds() > 90:
        issues.append("Missing samples at end of requested broker period")
    if gaps:
        issues.append("Sampling gaps longer than 90 seconds")
    breached=max_period_dd > 12
    return {"status":"HALT_AND_REVIEW" if breached else "INVESTIGATE" if issues else "SAMPLED_COVERAGE_OK",
            "samples":len(rows),"from_broker":str(first),"through_broker_exclusive":str(until),
            "period_start_equity":str(rows[0]["equity"]),"period_peak":str(peak),
            "max_period_sampled_drawdown_pct":str(max_period_dd),
            "max_recorded_drawdown_pct_since_logger_start":str(max_stored_dd),
            "drawdown_over_12_pct_in_requested_period":breached,"gaps":gaps,"issues":issues,
            "limit":"Minute samples cannot detect every between-sample equity excursion; this utility never halts trading."}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs="+")
    parser.add_argument("--account",required=True)
    parser.add_argument("--server",required=True)
    parser.add_argument("--from-broker",required=True)
    parser.add_argument("--through-broker",required=True)
    parser.add_argument("--out",required=True)
    args=parser.parse_args()
    try:
        result=audit(args.files,args.account,args.server,args.from_broker,args.through_broker)
    except (ValueError,OSError,ArithmeticError) as error:
        parser.exit(2,f"INVESTIGATE: {error}\n")
    path=Path(args.out)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result))
    if result["status"] != "SAMPLED_COVERAGE_OK":
        parser.exit(2,"Review equity evidence; see report.\n")


if __name__ == "__main__":
    main()
