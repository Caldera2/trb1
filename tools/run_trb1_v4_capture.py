"""Capture no-send frozen TRB1 detector signals in the dedicated MT5 Strategy Tester."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import shutil
from types import SimpleNamespace

import numpy as np

from run_trb1_v3 import ROOT, PERIODS, digest, native_run
from run_trb1_v32 import instrument_input
from trb1_v4_quote_export import NATIVE_RECORD, day, midnight_ms, observed_dates, verify_arrays, weekdays, write_json

PROTOCOL = ROOT / "checks/orb_v4/protocol.json"
HOLDOUT = "2026.12.01"
ARM = "v3_shadow_v4"


def tape_names(case_name: str) -> tuple[str, str]:
    prefix = f"V4Quotes_{case_name}"
    return f"{prefix}.bin", f"{prefix}_meta.csv"


def verify_context_quotes(context: Path, stamps, bid, ask, point: float) -> int:
    count = 0
    with context.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            stamp = int(row["time_msc"])
            start = int(np.searchsorted(stamps, stamp, side="left"))
            end = int(np.searchsorted(stamps, stamp, side="right"))
            if not np.any(
                (abs(bid[start:end] - float(row["bid"])) <= point / 10)
                & (abs(ask[start:end] - float(row["ask"])) <= point / 10)
            ):
                raise ValueError(f"Context quote {stamp} is absent from the same-agent OnTick tape.")
            count += 1
    return count


def package_quotes(
    directory: Path, context: Path, files: Path, case_name: str, symbol: str, window: str,
    registered: dict, start: str, native: dict, binary_sha256: str,
) -> dict:
    raw_name, manifest_name = tape_names(case_name)
    raw_file, manifest_file = files / raw_name, files / manifest_name
    with manifest_file.open(newline="", encoding="utf-8-sig") as stream:
        records = list(csv.DictReader(stream))
    if len(records) != 1 or records[0]["symbol"] != symbol or records[0]["status"] != "complete":
        raise ValueError("The same-agent quote tape did not finish cleanly.")
    row = records[0]
    lower, upper = midnight_ms(day(start)), midnight_ms(day(registered["to"]))
    count = int(row["ticks"])
    if (
        int(row["from_msc"]) != lower or int(row["to_exclusive_msc"]) != upper
        or count <= 0 or raw_file.stat().st_size != count * NATIVE_RECORD.itemsize
    ):
        raise ValueError("OnTick tape boundaries or binary record count do not match its final manifest.")
    native_ticks = int(re.sub(r"[\s,]", "", str(native["properties"]["Ticks"])))
    excluded = int(row["invalid_ticks"]) + int(row["outside_ticks"])
    if native["properties"]["History Quality"] != "100% real ticks" or count + excluded > native_ticks:
        raise ValueError("The OnTick record count does not reconcile to the verified tester run.")
    quotes = np.memmap(raw_file, dtype=NATIVE_RECORD, mode="r")
    stamps, bid, ask = (quotes[field] for field in ("time_msc", "bid", "ask"))
    verify_arrays(stamps, bid, ask, lower, upper)
    if (int(stamps[0]), int(stamps[-1])) != (int(row["first_msc"]), int(row["last_msc"])):
        raise ValueError("OnTick tape endpoints do not match its final manifest.")
    spec = {field: float(row[field]) for field in ("point", "tick_size", "minimum_lot", "contract")}
    stops, currency = int(row["stop_points"]), row["price_currency"]
    if stops < 0 or not currency or not all(np.isfinite(value) and value > 0 for value in spec.values()):
        raise ValueError("The tester did not record usable native contract specifications.")
    context_rows = verify_context_quotes(context, stamps, bid, ask, spec["point"])
    directory.mkdir(parents=True, exist_ok=True)
    tape = directory / f"{symbol}.npz"
    staged = tape.with_suffix(".tmp.npz")
    np.savez(staged, time_msc=stamps, bid=bid, ask=ask)
    staged.replace(tape)
    expected_days = weekdays(day(registered["from"]), day(registered["to"]))
    days = observed_dates(stamps)
    summary = dict(
        window=window, symbol=symbol, **{"from": registered["from"]}, capture_from=start,
        to_exclusive=registered["to"], status="exported", source="Headway-Demo MT5 Strategy Tester OnTick",
        server="Headway-Demo", ticks=count, native_processed_ticks=native_ticks,
        invalid_ticks=int(row["invalid_ticks"]), outside_ticks=int(row["outside_ticks"]),
        missing_chunks=None, price_currency=currency, stop_points=stops, **spec,
        sha256=digest(tape), first_msc=int(stamps[0]), last_msc=int(stamps[-1]),
        observed_weekdays=sorted(expected_days & days), missing_weekdays=sorted(expected_days - days),
        tester_history_quality=native["properties"]["History Quality"], context_quotes_verified=context_rows,
        binary_sha256=binary_sha256, capture_case=case_name,
    )
    coverage_file = directory / "coverage.json"
    previous = json.loads(coverage_file.read_text(encoding="utf-8")) if coverage_file.exists() else []
    coverage = {entry["symbol"]: entry for entry in previous}
    coverage[symbol] = summary
    write_json(coverage_file, [coverage[name] for name in sorted(coverage)])
    return summary


def capture(args):
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    record = {"protocol_sha256": digest(PROTOCOL), "binary_sha256": digest(args.binary), "cases": []}
    args.output.mkdir(parents=True)
    for window in args.windows:
        bounds = protocol["periods"][window]
        for symbol in args.symbols:
            start = args.from_date or bounds["from"]
            if not bounds["from"] <= start < bounds["to"] <= HOLDOUT:
                raise ValueError("Capture dates must stay within the preregistered window.")
            PERIODS[window] = (start, bounds["to"])
            inputs = instrument_input(symbol)
            inputs.update(InpV32ShadowMask=str(protocol["policy"]["native_shadow_mask"]), InpV32RestrictedMask="0",
                          InpV32ValidatedCells="", InpV32JournalTrace="true", InpV3AllowDemo="false")
            if args.export_quotes:
                inputs.update(InpV4ExportQuotes="true", InpV4QuoteFromMsc=str(midnight_ms(day(start))),
                              InpV4QuoteToMsc=str(midnight_ms(day(bounds["to"]))))
            source = SimpleNamespace(**vars(args), candidate=args.binary, baseline=args.binary, full_input=inputs)
            outcome = dict(symbol=symbol, period=window, start=start, end_exclusive=bounds["to"],
                           instrument_inputs=inputs)
            try:
                if args.export_quotes:
                    alias = f"{args.output.name}_{symbol}_{window}_{ARM}"
                    for name in tape_names(alias):
                        if any((args.terminal / "Tester").glob(f"Agent-*/MQL5/Files/{name}")):
                            raise ValueError("An agent already has tapes with this run alias. Use a new output name.")
                row = native_run(source,args.output,symbol,ARM,window)
                case = Path(row["folders"])
                contexts = list((args.terminal/"Tester").glob(f"Agent-*/MQL5/Files/V4Context_{case.name}.csv"))
                if len(contexts)!=1:
                    raise ValueError("Exactly one isolated context journal is required.")
                context = case/"context.csv"
                shutil.copy2(contexts[0],context)
                orders = row["orders"]
                executions = [deal for deal in row["deals"] if deal["Direction"] in {"in","out","in/out"}]
                if orders or executions or row["trades"] or row["net"]:
                    raise ValueError("Shadow research safety invariant failed: simulator execution observed.")
                with (case/"journal.csv").open(newline="",encoding="utf-8-sig") as handle:
                    signal = [line for line in csv.DictReader(handle,delimiter=";") if line["event"]=="signal"]
                if any(line["qualification"]!="Shadow" for line in signal):
                    raise ValueError("An emitted native strategy was not in Shadow.")
                outcome.update(case=case.name, quality=row["properties"]["History Quality"],
                               count=len(signal), tick_count=row["properties"]["Ticks"], orders=0, executions=0,
                               journal_sha256=digest(case/"journal.csv"), context_sha256=digest(context))
                if args.export_quotes:
                    try:
                        directory = args.output / f"quotes_{window}"
                        tape = package_quotes(directory, context, contexts[0].parent, case.name, symbol, window,
                                              bounds, start, row, record["binary_sha256"])
                        outcome.update(quote_dir=directory.name, quote_sha256=tape["sha256"], quote_count=tape["ticks"])
                    except (OSError, ValueError, RuntimeError, KeyError) as error:
                        outcome["quote_error"] = str(error).replace(str(ROOT) + chr(92), "")
            except (OSError, ValueError, RuntimeError) as error:
                outcome["error"]=str(error).replace(str(ROOT)+chr(92),"")
            record["cases"].append(outcome)
            (args.output/"capture.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")


def main():
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("terminal","binary","output"):
        parser.add_argument(f"--{name}",required=True,type=Path)
    parser.add_argument("--windows",nargs="+",choices=list(protocol["periods"]),required=True)
    parser.add_argument("--symbols",nargs="+",choices=protocol["symbols"],required=True)
    parser.add_argument("--from-date",help="Later observed availability bound, within a single registered window.")
    parser.add_argument("--export-quotes",action="store_true",help="Package the verified tester's OnTick Bid/Ask tape.")
    parser.add_argument("--timeout",type=int,default=200)
    parser.add_argument("--login",type=int)
    parser.add_argument("--server",default="Headway-Demo",choices=("Headway-Demo",))
    args=parser.parse_args()
    for name in ("terminal","binary","output"):
        setattr(args,name,getattr(args,name).resolve())
    if args.terminal.name!="trb1_v3_terminal" or not re.fullmatch(r"[A-Za-z0-9_-]{1,18}",args.output.name):
        parser.error("Use the existing dedicated tester and a new simple validation output name.")
    if args.from_date and (len(args.windows)!=1 or not re.fullmatch(r"\d{4}\.\d{2}\.\d{2}",args.from_date)):
        parser.error("Availability bounds apply to one registered window and use YYYY.MM.DD.")
    capture(args)


if __name__=="__main__":
    main()
