"""Run quote-only or synthetic V4.1 cases in the dedicated local Headway tester."""

import argparse
from collections import Counter
import csv
from datetime import date
import json
from pathlib import Path
import re
import shutil
from types import SimpleNamespace

from run_trb1_v3 import PERIODS, ROOT, digest, native_run
from run_trb1_v32 import instrument_input
from run_trb1_v4_capture import package_quotes, tape_names
from trb1_v41_history import SYMBOLS
from trb1_v4_quote_export import midnight_ms

TESTER = ROOT / ".validation/trb1_v3_terminal"
HOLDOUT = date(2026, 12, 1)


def summarize_formations(source, case, cases_start, cases_end):
    protocol = json.loads((ROOT / "checks/orb_v4/protocol.json").read_text(encoding="utf-8"))
    models = protocol["experiments"][:21]
    counts = {model: Counter() for model in models}
    with source.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            model = models[int(row["model_index"])]
            if not midnight_ms(cases_start) <= int(row["decision"])*1000 < midnight_ms(cases_end):
                raise ValueError("Formation timestamp outside the research bounds.")
            counts[model]["pre_emission_formations"] += 1
    with (case / "journal.csv").open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream, delimiter=";"):
            event = row["event"]
            if event == "signal":
                if row["qualification"] != "Shadow":
                    raise ValueError("Non-shadow detector appeared in the audit.")
                counts[row["strategy"]]["emitted_proposals"] += 1
                counts[row["strategy"]][row["status"]] += 1
            elif event == "scan" and row["status"] in {"usable_session_bars", "time_window_bars"}:
                counts[row["strategy"]][row["status"]] += int(row["observations"])
    for counter in counts.values():
        if counter["emitted_proposals"] > counter["pre_emission_formations"]:
            raise ValueError("Emission count exceeds instrumented formation attempts.")
    return counts


def verify_no_orders(result):
    trading_deals = {"in", "out", "in/out"}
    if result["orders"] or result["trades"] or result["net"] or any(
        row["Direction"] in trading_deals for row in result["deals"]
    ):
        raise ValueError("Research tester produced trading activity.")


def run(args):
    start, end = args.start.strftime("%Y.%m.%d"), args.end.strftime("%Y.%m.%d")
    period = "v41"
    PERIODS[period] = start, end
    args.output.mkdir(parents=True, exist_ok=True)
    binary_hash = digest(args.binary)
    rows = []
    for symbol in args.symbols:
        inputs = {}
        if args.kind == "history":
            inputs.update(InpV4QuoteFromMsc=str(midnight_ms(args.start)),
                          InpV4QuoteToMsc=str(midnight_ms(args.end)))
        elif args.kind == "fixtures":
            inputs.update(InpV3AllowDemo="false", InpV32ShadowMask="2097151",
                          InpV32RestrictedMask="0", InpV32ValidatedCells="",
                          InpV3SMTSymbol="V41_SYNTH_PEER")
        else:
            inputs = instrument_input(symbol)
            inputs.update(InpV3AllowDemo="false", InpV32ShadowMask="2097151", InpV32RestrictedMask="0",
                          InpV32ValidatedCells="", InpV32JournalTrace="true",
                          InpV41FromMsc=str(midnight_ms(args.start)), InpV41ToMsc=str(midnight_ms(args.end)))
        source = SimpleNamespace(terminal=TESTER, baseline=args.binary, candidate=args.binary, login=None,
                                 full_input=inputs, server="Headway-Demo", timeout=args.timeout)
        row = dict(provider="Headway-Demo", symbol=symbol, start=start, end_exclusive=end,
                   kind=args.kind, binary_sha256=binary_hash)
        try:
            result = native_run(source, args.output, symbol, args.kind, period)
            verify_no_orders(result)
            case = Path(result["folders"])
            row.update(history_quality=result["properties"]["History Quality"], orders=0, executions=0,
                       report_sha256=digest(case / "report.htm"))
            if args.kind == "history":
                _, meta = tape_names(case.name)
                artifacts = list((TESTER / "Tester").glob(f"Agent-*/MQL5/Files/{meta}"))
                if len(artifacts) != 1:
                    raise ValueError("Missing or ambiguous native quote metadata.")
                context = case / "empty_context.csv"
                context.write_text("time_msc;bid;ask\n", encoding="ascii")
                coverage = package_quotes(args.output / "quotes", context, artifacts[0].parent, case.name,
                                          symbol, args.output.name, {"from": start, "to": end}, start,
                                          result, binary_hash)
                row.update(status="verified", **{key: coverage[key] for key in (
                    "ticks", "sha256", "first_msc", "last_msc", "observed_weekdays", "missing_weekdays",
                    "point", "tick_size", "minimum_lot", "contract", "price_currency", "stop_points")})
            elif args.kind == "fixtures":
                name = f"V41Fixtures_{case.name}.csv"
                artifacts = list((TESTER / "Tester").glob(f"Agent-*/MQL5/Files/{name}"))
                if len(artifacts) != 1:
                    raise ValueError("Missing or ambiguous fixture results.")
                fixture = args.output / "fixtures.csv"
                shutil.copy2(artifacts[0], fixture)
                row.update(status="complete", fixtures_sha256=digest(fixture))
            else:
                name = f"V41Formations_{case.name}.csv"
                artifacts = list((TESTER / "Tester").glob(f"Agent-*/MQL5/Files/{name}"))
                if len(artifacts) != 1 or not result["real_ticks"]:
                    raise ValueError("Missing unique formation trace or 100% real-tick report.")
                trace = case / "formations.csv"
                shutil.copy2(artifacts[0], trace)
                row.update(status="complete", formation_sha256=digest(trace),
                           journal_sha256=digest(case / "journal.csv"),
                           counts=summarize_formations(trace, case, args.start, args.end))
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            detail = str(error).replace(str(ROOT) + chr(92), "")
            row.update(status="unverified", error=detail)
        rows.append(row)
        (args.output / "manifest.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("history", "fixtures", "funnel"))
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--binary", type=lambda path: Path(path).resolve(), required=True)
    parser.add_argument("--output", type=lambda path: Path(path).resolve(), required=True)
    parser.add_argument("--symbols", nargs="+", choices=SYMBOLS, required=True)
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args()
    if not args.start < args.end <= HOLDOUT or (args.end - args.start).days > 10:
        parser.error("Use a positive, at most ten-day, pre-holdout interval.")
    if not args.output.is_relative_to(ROOT / ".validation") or not re.fullmatch(
        r"v41[a-z0-9_]{1,14}", args.output.name
    ) or args.output.exists():
        parser.error("Choose a fresh, simple V4.1 output directory inside .validation.")
    if args.kind == "fixtures" and len(args.symbols) != 1:
        parser.error("The fixture checks need one tester host instrument.")
    run(args)


if __name__ == "__main__":
    main()
