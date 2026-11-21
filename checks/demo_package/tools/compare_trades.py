"""Offline comparison of normalized demo/tester CSVs; never connects to MT5."""
import argparse
import csv
import datetime as dt
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

BUILD = "4df0ad173a64c3b506bf6715d0540a2ca2407cfa5c7f5d24f9710965f93f6d27"
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY")
FIELDS = ("side", "entry_time", "entry", "SL", "TP", "lots", "intended_risk_USD",
          "native_loss_at_SL_USD", "exit_time", "exit_price", "exit_reason", "net_profit_USD")
NUMERIC = {"entry", "SL", "TP", "lots", "intended_risk_USD", "native_loss_at_SL_USD",
           "exit_price", "net_profit_USD"}


def read_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"date", "symbol", "session", "side", "entry", "lots", "exit_price"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"{path}: missing columns {sorted(required - set(reader.fieldnames or []))}")
        return list(reader)


def compare(demo_path, tester_path, metadata_path, start, end):
    start, end = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    if start > end:
        raise ValueError("start is after end")
    exclusions_file = Path(__file__).resolve().parent.parent / "comparison_exclusions.json"
    if exclusions_file.exists():
        exclusions = json.loads(exclusions_file.read_text(encoding="utf-8"))
        blocked = [day for day, item in exclusions.get("sessions", {}).items()
                   if item.get("eligible") is False and start <= dt.date.fromisoformat(day) <= end]
        if blocked:
            raise ValueError("NOT_COMPARABLE: interrupted session excluded by recorded decision: " + ", ".join(sorted(blocked)))
    meta = json.loads(Path(metadata_path).read_text(encoding="utf-8"))
    if meta.get("build_sha256") != BUILD or meta.get("broker_dates_verified") is not True:
        raise ValueError("NOT_COMPARABLE: tester build/date provenance is not verified")
    if not (dt.date.fromisoformat(meta["from"]) <= start <= end <= dt.date.fromisoformat(meta["through"])):
        raise ValueError("NOT_COMPARABLE: requested dates are outside tester coverage; obtain fresh same-date tester runs")
    if set(meta.get("symbols", [])) != set(SYMBOLS):
        raise ValueError("NOT_COMPARABLE: tester evidence must cover all three forex symbols")
    if meta.get("all_76_inputs_verified") is not True:
        raise ValueError("NOT_COMPARABLE: verify all 76 tester inputs before comparison")
    coverage = meta.get("complete_days", [])
    days = [start + dt.timedelta(days=n) for n in range((end-start).days+1)]
    for day in days:
        for symbol in SYMBOLS:
            if f"{day}:{symbol}" not in coverage:
                raise ValueError(f"NOT_COMPARABLE: tester has no verified complete-day evidence for {day} {symbol}")
    demo_rows, tester_rows = read_rows(demo_path), read_rows(tester_path)
    def index(rows, label):
        result, day_evidence = {}, set()
        for row in rows:
            date = dt.date.fromisoformat(row["date"])
            if not start <= date <= end or row["symbol"] not in SYMBOLS:
                continue
            day_evidence.add((str(date), row["symbol"]))
            # Every no-trade day must have a status row: side=NONE.
            if row["side"].upper() == "NONE":
                if row.get("evidence_status") not in ("REVIEWED_NO_TRADE", "TESTER_NO_TRADE"):
                    raise ValueError(f"NOT_COMPARABLE: {label} no-trade day is not reviewed: {date} {row['symbol']}")
                continue
            if row["side"].upper() not in ("BUY", "SELL") or not row.get("entry"):
                raise ValueError(f"{label}: invalid trade row for {date} {row['symbol']}")
            key = (str(date), row["symbol"], row.get("session", ""))
            if key in result:
                raise ValueError(f"INVESTIGATE: multiple {label} entries in a session: {key}")
            result[key] = row
        for day in days:
            for symbol in SYMBOLS:
                if (str(day), symbol) not in day_evidence:
                    raise ValueError(f"NOT_COMPARABLE: {label} missing trade or reviewed no-trade row: {day} {symbol}")
        return result
    demo, tester = index(demo_rows, "demo"), index(tester_rows, "tester")
    output = []
    for key in sorted(demo.keys() | tester.keys()):
        left, right = demo.get(key), tester.get(key)
        status = "DEMO_ONLY" if right is None else "TESTER_ONLY" if left is None else "SAME"
        out = dict(zip(("date", "symbol", "session"), key))
        differences, missing = [], []
        for field in FIELDS:
            a, b = (left or {}).get(field, ""), (right or {}).get(field, "")
            out["demo_"+field], out["tester_"+field] = a, b
            if left is None or right is None:
                continue
            if not a or not b:
                missing.append(field)
            elif field in NUMERIC:
                try:
                    delta = Decimal(a)-Decimal(b)
                    if not delta.is_finite():
                        raise InvalidOperation
                    out["delta_"+field] = str(delta)
                    if delta:
                        differences.append(field)
                except InvalidOperation:
                    raise ValueError(f"invalid numeric field {key} {field}")
            elif a.lower() != b.lower():
                differences.append(field)
        if status == "SAME" and (differences or missing):
            status = "DIFFERENT" if differences else "INCOMPLETE_EVIDENCE"
        out.update(status=status, differing_fields="|".join(differences), missing_fields="|".join(missing))
        output.append(out)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", required=True)
    parser.add_argument("--tester", required=True)
    parser.add_argument("--tester-metadata", required=True)
    parser.add_argument("--from", dest="start", required=True)
    parser.add_argument("--through", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        rows = compare(args.demo, args.tester, args.tester_metadata, args.start, args.through)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(2, f"{error}\nNo comparison written.\n")
    fields = ["date", "symbol", "session", "status", "differing_fields", "missing_fields"]
    for field in FIELDS:
        fields += ["demo_"+field, "tester_"+field]
        if field in NUMERIC:
            fields.append("delta_"+field)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"trade_rows": len(rows), "same": sum(r["status"] == "SAME" for r in rows),
                      "output": str(path), "note": "Differences require review; this is not an automatic mechanics PASS."}))


if __name__ == "__main__":
    main()
