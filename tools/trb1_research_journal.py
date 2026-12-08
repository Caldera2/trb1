"""Verify and import closed Shadow monitor segments into a restart-safe journal."""

from __future__ import annotations

import argparse
from contextlib import closing
import csv
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from shutil import disk_usage
import sqlite3
import time

import numpy as np

from trb1_v41_history import SYMBOLS, TAPE, digest
from trb1_v42_followup import FIRST_DAY, LAST_DAY, OUTCOME_RELEASE

BASE = "5852791155e9cce8bacf000d6c4400b8589b5fe5"
ROOT = Path(__file__).resolve().parents[1]
DETECTORS = tuple(json.loads((ROOT / "checks/orb_v4/protocol.json").read_text(encoding="utf-8"))["experiments"][:21])
ARMS = ("original", "independent")
HOLDOUT_START = 1796083200000
REQUIRED = ("complete.csv", "signals.csv", "exposure.csv", "quotes.bin")
OPTIONAL = ("formations.csv", "scan_coverage.csv", "health.csv")
KINDS = ("signals", "exposure", "formations", "scan_coverage", "health")
MIB = 1 << 20
GAP_MSC = 300_000
SCHEMA = """
CREATE TABLE IF NOT EXISTS segments (
    segment_id TEXT PRIMARY KEY, provider TEXT NOT NULL, activity_class TEXT NOT NULL,
    symbol TEXT NOT NULL, arm TEXT NOT NULL, prefix TEXT NOT NULL, folder TEXT NOT NULL,
    signals_sha256 TEXT NOT NULL, start_msc INTEGER NOT NULL, until_msc INTEGER NOT NULL,
    first_quote INTEGER NOT NULL, last_quote INTEGER NOT NULL, quotes INTEGER NOT NULL,
    observed_gaps INTEGER NOT NULL, longest_gap_msc INTEGER NOT NULL, close_state TEXT NOT NULL,
    received_at INTEGER NOT NULL, duplicate_events INTEGER NOT NULL, files_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY, segment_id TEXT NOT NULL REFERENCES segments(segment_id),
    kind TEXT NOT NULL, stamp INTEGER NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_kind_stamp ON events (kind, stamp, event_id);
"""


class JournalError(ValueError):
    pass


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def identity(x):
    return sha256(encode(x).encode()).hexdigest()


def rows(path, required):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        csv_rows = csv.DictReader(stream, strict=True)
        fields = csv_rows.fieldnames or []
        if len(fields) != len(set(fields)) or not set(required) <= set(fields):
            raise JournalError(f"Unexpected columns in {path.name}.")
        result = list(csv_rows)
    if any(None in row or any(value is None for value in row.values()) for row in result):
        raise JournalError(f"Malformed row in {path.name}.")
    return result


def find_files(folder, prefix):
    if Path(prefix).name != prefix or prefix in (".", ".."):
        raise JournalError("Use a single filename prefix.")
    found = {name: folder / (prefix + name) for name in (*REQUIRED, *OPTIONAL)}
    if not found["complete.csv"].is_file():
        raise JournalError("Segment is still open or lacks a completion marker.")
    if any(not found[name].is_file() for name in REQUIRED):
        raise JournalError("Completed segment is missing a required file.")
    return {name: path for name, path in found.items() if path.is_file()}


def range_allowed(start, until, activity):
    if not 0 < start < until:
        return False
    if activity in ("historical_smoke", "synthetic"):
        return until <= HOLDOUT_START
    return activity == "prospective" and FIRST_DAY <= start < until <= LAST_DAY


def numbered(value):
    decimal = Decimal(value)
    if not decimal.is_finite():
        raise JournalError("Nonfinite signal price.")
    return str(decimal.normalize())


def event_key(kind, row):
    # Distinct native formations can reuse the same native setup ID. Include
    # geometry and event timing so reimport never drops those observations.
    if kind == "signals":
        return [row[key] for key in ("strategy", "setup", "direction", "session", "origin", "decision_msc")] + [
            numbered(row["reference"]), numbered(row["structural_stop"])
        ]
    if kind == "formations":
        return [row[key] for key in ("strategy", "native_setup", "direction", "session", "origin",
                                      "decision_msc", "stage")] + [
            numbered(row["reference"]), numbered(row["structural_stop"])
        ]
    if kind in ("exposure", "scan_coverage"):
        return [row[key] for key in ("strategy", "nominal_session", "direction", "bar", "decision")]
    raise JournalError(f"Unsupported strategy event type {kind!r}.")


def match_quotes(path, marker, start, until, signals):
    count = int(marker["quote_count"])
    if count <= 0 or path.stat().st_size != count*TAPE.itemsize:
        raise JournalError("Quote tape size does not reconcile with its completion marker.")
    tape = np.memmap(path, dtype=TAPE, mode="r")
    stamps, bid, ask = (tape[name] for name in ("time_msc", "bid", "ask"))
    first, last = int(stamps[0]), int(stamps[-1])
    if not start <= first <= last < until or int(marker["last_quote"]) != last:
        raise JournalError("Quote tape dates or last quote do not reconcile.")
    gaps = longest = 0
    for offset in range(0, count, 1_000_000):
        end = min(count, offset+1_000_000)
        low, high = bid[offset:end], ask[offset:end]
        if not np.all((low > 0) & (low <= high) & np.isfinite(high)):
            raise JournalError("Quote tape contains invalid Bid/Ask.")
        jumps = np.diff(stamps[max(0, offset-1):end])
        if jumps.size:
            if np.any(jumps < 0):
                raise JournalError("Quote tape is not sorted.")
            gaps += int(np.count_nonzero(jumps > GAP_MSC))
            longest = max(longest, int(jumps.max()))
    for signal in signals:
        stamp = int(signal["decision_msc"])
        left, right = stamps.searchsorted(stamp,"left"), stamps.searchsorted(stamp,"right")
        point = float(signal["point"])
        if not (np.isfinite(point) and point > 0 and np.any(
                (np.abs(bid[left:right]-float(signal["bid"])) <= point/100) &
                (np.abs(ask[left:right]-float(signal["ask"])) <= point/100))):
            raise JournalError("Signal decision quote is absent from the same-run tape.")
    return first,last,count,gaps,longest


def read_segment(folder, prefix, provider, activity, symbol, arm, manifest=None):
    paths = find_files(folder, prefix)
    original_stats = {name: (path.stat().st_size, path.stat().st_mtime_ns) for name,path in paths.items()}
    marker, = rows(paths["complete.csv"], ("from", "until", "quote_count", "last_quote", "signal_count", "status"))
    start, until = int(marker["from"])*1000, int(marker["until"])*1000
    if marker["status"] != "closed" or not range_allowed(start, until, activity):
        raise JournalError("Monitor segment did not close cleanly inside an allowed interval.")
    if provider != ("Synthetic" if activity == "synthetic" else "Headway-Demo"):
        raise JournalError("Provider and activity class do not identify a supported Shadow feed.")
    if symbol not in SYMBOLS or arm not in ARMS:
        raise JournalError("Choose one registered symbol and routing arm per segment.")
    if activity == "historical_smoke" and manifest is None:
        raise JournalError("Historical tester captures require their no-order manifest.")

    base_fields = ("strategy", "symbol", "direction")
    signal_fields = (*base_fields, "arm", "setup", "session", "origin", "formation_closed",
                     "reference", "structural_stop", "decision_msc", "native_reason", "qualification",
                     "bid", "ask", "point")
    formation_fields = (*base_fields, "arm", "native_setup", "session", "origin", "reference",
                        "structural_stop", "decision_msc", "stage")
    exposure_fields = (*base_fields, "decision", "bar", "nominal_session", "scheduled", "available", "reason")
    csvs = {"signals": rows(paths["signals.csv"], signal_fields)}
    if len(csvs["signals"]) != int(marker["signal_count"]):
        raise JournalError("Signal rows do not reconcile with their completion marker.")
    for kind, fields in (("exposure", exposure_fields), ("scan_coverage", exposure_fields),
                         ("formations", formation_fields),
                         ("health", ("state", "sequence", "wall_time", "quote_msc", "segment_bytes",
                                     "spool_bytes", "free_mib"))):
        if kind+".csv" in paths:
            csvs[kind] = rows(paths[kind+".csv"], fields)

    close_state = "closed_without_heartbeat"
    if "health" in csvs:
        health_rows = csvs["health"]
        if (not health_rows or not health_rows[-1]["state"].startswith("closed")
                or int(health_rows[-1]["quote_msc"]) != int(marker["last_quote"])
                or any(int(row["sequence"])!=index for index,row in enumerate(health_rows,1))):
            raise JournalError("Health sequence or last quote does not reconcile.")
        for row in health_rows:
            quote = int(row["quote_msc"])
            if quote and not start <= quote < until:
                raise JournalError("Health stream includes a quote outside the capture interval.")
        close_state = health_rows[-1]["state"]

    pending = []
    for kind, records in csvs.items():
        for row in records:
            if kind == "health":
                continue
            if row["symbol"] != symbol or row.get("arm",arm) != arm or row["strategy"] not in DETECTORS:
                raise JournalError("Unexpected symbol, route or detector in segment.")
            if row["direction"] not in ("-1","1"):
                raise JournalError("Unexpected direction in segment.")
            if kind == "signals" and row["qualification"] != "Shadow":
                raise JournalError("Journal accepts Shadow signals only.")
            stamp = int(row["decision_msc"]) if "decision_msc" in row else int(row["decision"])*1000
            if not start <= stamp < until:
                raise JournalError("An observation lies outside the declared segment.")
            if kind in ("exposure", "scan_coverage") and not int(row["bar"])*1000 <= stamp < (int(row["bar"])+300)*1000:
                raise JournalError("Exposure is outside its nominal M5 bar.")
            row["arm"] = arm
            event = identity((provider, activity, symbol, arm, kind, event_key(kind,row)))
            pending.append((event,kind,stamp,encode(row)))

    first,last,count,gaps,longest = match_quotes(paths["quotes.bin"], marker, start, until, csvs["signals"])
    files = {name: {"sha256":digest(path),"bytes":path.stat().st_size} for name,path in paths.items()}
    if original_stats != {name: (path.stat().st_size,path.stat().st_mtime_ns) for name,path in paths.items()}:
        raise JournalError("A source file changed during verification.")
    if manifest is not None:
        declared = json.loads(manifest.read_text(encoding="utf-8-sig"))
        if (declared["orders"] != 0 or declared["executions"] != 0 or
                declared["symbol"] != symbol or declared.get("mode",declared.get("arm")) != arm or
                any(name not in declared["artifacts"] or declared["artifacts"][name] != file["sha256"]
                    for name,file in files.items())):
            raise JournalError("Segment differs from the supplied no-order manifest.")
    segment = identity((BASE, provider, activity, symbol, arm, {name:f["sha256"] for name,f in files.items()}))
    for row in csvs.get("health",()):
        event = identity((segment,"health",row["sequence"]))
        pending.append((event,"health",int(row["wall_time"])*1000,encode(row)))
    record = (segment,provider,activity,symbol,arm,prefix,str(folder),files["signals.csv"]["sha256"],
              start,until,first,last,count,gaps,longest,close_state,int(time.time()))
    return record,files,pending


def sqlite_usage(path):
    return sum(file.stat().st_size for file in (path, path.with_name(path.name+"-journal"),
                path.with_name(path.name+"-wal"), path.with_name(path.name+"-shm")) if file.exists())


def ingest(db, folder, symbol, arm, activity_class, provider=None, prefix="", manifest=None,
           database_limit=MIB*256, min_free=MIB*128):
    provider = provider or ("Synthetic" if activity_class == "synthetic" else "Headway-Demo")
    db, folder = Path(db).resolve(), Path(folder).resolve()
    if database_limit < 64*1024 or min_free < 0:
        raise JournalError("Use a database limit of at least 64 KiB and a nonnegative free-space reserve.")
    db.parent.mkdir(parents=True,exist_ok=True)
    if sqlite_usage(db)>database_limit or disk_usage(db.parent).free < min_free+database_limit:
        raise JournalError("Database quota or disk free-space reserve blocks ingestion.")
    record,files,events = read_segment(folder,prefix,provider,activity_class,symbol,arm,manifest)
    # Rollback journaling keeps one bounded writer and FULL sync gives a durable
    # transaction. Reserve half the quota for transient rollback pages.
    with closing(sqlite3.connect(db, timeout=15, isolation_level=None)) as cx:
        cx.execute("PRAGMA journal_mode=DELETE")
        cx.execute("PRAGMA synchronous=FULL")
        cx.execute("PRAGMA foreign_keys=ON")
        page = cx.execute("PRAGMA page_size").fetchone()[0]
        pages = max(1,(database_limit-8192)//(2*page))
        if cx.execute(f"PRAGMA max_page_count={pages}").fetchone()[0] > pages:
            raise JournalError("Existing SQLite pages exceed the requested disk budget.")
        cx.executescript(SCHEMA)
        cx.execute("BEGIN IMMEDIATE")
        try:
            existing = cx.execute("SELECT duplicate_events FROM segments WHERE segment_id=?",(record[0],)).fetchone()
            if existing:
                cx.rollback()
                return dict(status="already_imported", segment_id=record[0], duplicate_events=existing[0], new_events=0)
            cx.execute("INSERT INTO segments VALUES ("+",".join("?" for _ in range(len(record)+2))+")",
                       (*record,0,encode(files)))
            duplicates = 0
            for event,kind,stamp,payload in events:
                prior = cx.execute("SELECT payload FROM events WHERE event_id=?",(event,)).fetchone()
                if prior is not None:
                    if prior[0] != payload:
                        raise JournalError(f"Conflicting observations share one {kind} event identity.")
                    duplicates += 1
                else:
                    cx.execute("INSERT INTO events VALUES (?,?,?,?,?)",(event,record[0],kind,stamp,payload))
            if sqlite_usage(db) > database_limit or disk_usage(db.parent).free < min_free:
                raise JournalError("Disk budget reached during import.")
            cx.execute("UPDATE segments SET duplicate_events=? WHERE segment_id=?",(duplicates,record[0]))
            cx.commit()
        except BaseException:
            cx.rollback()
            raise
    return dict(status="imported",segment_id=record[0],duplicate_events=duplicates,new_events=len(events)-duplicates)


def readonly(path):
    return closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True,timeout=5))


def iter_rows(db_path, kind):
    if kind not in KINDS:
        raise JournalError("Unknown journal stream.")
    with readonly(db_path) as cx:
        if kind != "health" and datetime.now(timezone.utc) < OUTCOME_RELEASE and cx.execute(
            "SELECT 1 FROM segments WHERE activity_class='prospective' LIMIT 1"
        ).fetchone():
            raise JournalError("Use health while prospective strategy journal contents are sealed.")
        query = """SELECT e.event_id,e.segment_id,s.provider,s.activity_class,s.signals_sha256,e.payload
                   FROM events e JOIN segments s USING(segment_id) WHERE e.kind=?
                   ORDER BY e.stamp,e.event_id"""
        for event_id,segment_id,provider,activity_class,signals_sha256,payload in cx.execute(query,(kind,)):
            yield json.loads(payload) | dict(event_id=event_id,segment_id=segment_id,provider=provider,
                                             activity_class=activity_class,signals_sha256=signals_sha256)


def health(db, spool=None, verify=False, stale_seconds=600,
           database_limit=MIB*256, spool_limit=MIB*1024, min_free=MIB*128):
    db=Path(db).resolve()
    target=Path(spool).resolve() if spool else db.parent
    used=sqlite_usage(db)
    read_bytes=0
    pending=[]
    if spool:
        for path in target.rglob("TRB1_V42_*"):
            if path.is_file():
                read_bytes+=path.stat().st_size
                if path.name.endswith("quotes.bin"):
                    marker=path.with_name(path.name.removesuffix("quotes.bin")+"complete.csv")
                    if not marker.is_file():
                        heartbeat=path.with_name(path.name.removesuffix("quotes.bin")+"health.csv")
                        last_quote_write=path.stat().st_mtime
                        last_activity=max(last_quote_write, heartbeat.stat().st_mtime) if heartbeat.is_file() else last_quote_write
                        idle=max(0,int(time.time()-last_quote_write))
                        stale=time.time()-last_activity>stale_seconds
                        pending.append(dict(name=path.name,stale=stale,quote_idle_seconds=idle))
    free=min(disk_usage(db.parent if db.parent.exists() else db.parent.parent).free,disk_usage(target).free)
    issues=[]
    if used>=database_limit: issues.append("database_limit")
    if read_bytes>=spool_limit: issues.append("spool_limit")
    if free<min_free: issues.append("low_free_space")
    if any(row["stale"] for row in pending): issues.append("stale_unclosed_segment")
    summaries=[]
    if db.is_file():
        with readonly(db) as cx:
            integrity=[row[0] for row in cx.execute("PRAGMA quick_check")]
            if integrity!=["ok"]: issues.append("database_integrity")
            cx.row_factory=sqlite3.Row
            for row in cx.execute("SELECT * FROM segments ORDER BY received_at,segment_id"):
                files = json.loads(row["files_json"])
                values = {key:row[key] for key in ("segment_id","provider","activity_class","symbol","arm",
                         "first_quote","last_quote","quotes","observed_gaps","longest_gap_msc","close_state",
                         "received_at","duplicate_events")}
                errors=[]
                for name, spec in files.items():
                    path=Path(row["folder"])/(row["prefix"]+name)
                    if not path.is_file() or path.stat().st_size!=spec["bytes"] or (
                            verify and digest(path)!=spec["sha256"]):
                        errors.append(name)
                if errors: issues.append("segment_source_integrity")
                if values["close_state"].startswith("closed_after_"): issues.append("collection_stopped_at_limit")
                summaries.append(values | {"unverified_files":errors})
    return dict(status="warning" if issues else "ok",issues=sorted(set(issues)),segments=summaries,
                database_bytes=used,spool_bytes=read_bytes,free_bytes=free,open_segments=pending)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cases=parser.add_subparsers(dest="command",required=True)
    load=cases.add_parser("ingest")
    check=cases.add_parser("health")
    for case in (load,check):
        case.add_argument("--db",type=Path,required=True)
        case.add_argument("--database-limit-mib",type=int,default=256)
        case.add_argument("--min-free-mib",type=int,default=128)
    load.add_argument("--segment",type=Path,required=True)
    load.add_argument("--symbol",choices=SYMBOLS,required=True)
    load.add_argument("--arm",choices=ARMS,required=True)
    load.add_argument("--activity-class",choices=("historical_smoke","prospective","synthetic"),required=True)
    load.add_argument("--prefix",default="")
    load.add_argument("--manifest",type=Path)
    check.add_argument("--spool",type=Path)
    check.add_argument("--spool-limit-mib",type=int,default=1024)
    check.add_argument("--stale-seconds",type=int,default=600)
    check.add_argument("--verify-hashes",action="store_true")
    args=parser.parse_args()
    limits=dict(database_limit=args.database_limit_mib*MIB,min_free=args.min_free_mib*MIB)
    try:
        if args.command=="ingest":
            result=ingest(args.db,args.segment,args.symbol,args.arm,args.activity_class,
                          prefix=args.prefix,manifest=args.manifest,**limits)
        else:
            result=health(args.db,args.spool,args.verify_hashes,args.stale_seconds,
                          spool_limit=args.spool_limit_mib*MIB,**limits)
    except (OSError,ValueError,sqlite3.Error,csv.Error,KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result,indent=2))
    return 1 if result.get("status")=="warning" else 0


if __name__=="__main__":
    raise SystemExit(main())
