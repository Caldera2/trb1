"""Run one integrity-only V4.2 monitor capture on a pre-holdout, previously scored day."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

import numpy as np

from run_trb1_v3 import PERIODS, ROOT, digest, native_run
from run_trb1_v32 import instrument_input
from run_trb1_v41_native import TESTER, verify_no_orders
from trb1_v41_history import TAPE

FILES = ("signals.csv", "exposure.csv", "quotes.bin", "complete.csv")


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def verify_capture(case, paths, symbol, mode):
    marker, = rows(paths["complete.csv"])
    if marker["status"] != "closed":
        raise ValueError("Monitor did not close its journals cleanly.")
    lower, upper = int(marker["from"])*1000, int(marker["until"])*1000
    counts = int(marker["quote_count"])
    tape = np.memmap(paths["quotes.bin"], dtype=TAPE, mode="r")
    t, bid, ask = (tape[k] for k in ("time_msc", "bid", "ask"))
    if not (len(t) == counts > 0 and lower <= t[0] <= t[-1] < upper and int(marker["last_quote"]) == t[-1]
            and np.all(t[:-1] <= t[1:]) and np.all((0 < bid) & (bid <= ask) & np.isfinite(ask))):
        raise ValueError("Monitor quote tape failed bounds or geometry reconciliation.")
    signals = rows(paths["signals.csv"])
    exposure = rows(paths["exposure.csv"])
    if not len(signals) == int(marker["signal_count"]) > 0 or not exposure:
        raise ValueError("Smoke run did not produce reconciled signal and exposure rows.")
    for row in signals:
        stamp = int(row["decision_msc"])
        left, right = np.searchsorted(t, stamp, side="left"), np.searchsorted(t, stamp, side="right")
        if row["symbol"] != symbol or row["arm"] != mode or row["qualification"] != "Shadow":
            raise ValueError("Foreign symbol, arm or qualification in signal journal.")
        tolerance = float(row["point"])/100
        if not np.any((abs(bid[left:right]-float(row["bid"])) <= tolerance) &
                      (abs(ask[left:right]-float(row["ask"])) <= tolerance)):
            raise ValueError("Signal quote is absent from the same-run tape.")
    for row in exposure:
        if row["symbol"] != symbol or not lower <= int(row["decision"])*1000 < upper:
            raise ValueError("Exposure journal crosses the capture bound.")
    return dict(mode=mode, purpose="format and no-order smoke only", symbol=symbol, quote_rows=counts,
                first_quote=int(t[0]), last_quote=int(t[-1]), signal_rows=len(signals), exposure_rows=len(exposure),
                reported_geometry=sorted(set(row["geometry_reason"] for row in signals if row["geometry_reason"])),
                signal_states=dict(Counter(row["native_reason"] for row in signals)),
                artifacts={file:digest(paths[file]) for file in FILES},
                report_sha256=digest(case/"report.htm"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or not output.is_relative_to(ROOT/".validation") or not output.name.startswith("v42"):
        parser.error("Choose a fresh v42 directory under .validation.")
    output.mkdir(parents=True)
    date, next_date = "2026.11.24", "2026.11.25"
    symbol, arm, period = "EURUSD", "monitor", "v42"
    PERIODS[period] = date, next_date
    source = instrument_input(symbol)
    bounds = [str(int(datetime.strptime(day,"%Y.%m.%d").replace(tzinfo=timezone.utc).timestamp()))
              for day in (date,next_date)]
    source.update(InpV42TesterSmoke="true", InpV42From=bounds[0], InpV42Until=bounds[1],
                  InpV42IndependentRouting="true", InpV3AllowDemo="false", InpV32RestrictedMask="0",
                  InpV32ShadowMask="2097151", InpV32ValidatedCells="", InpV31ResearchCase="0",
                  InpV32ResearchCase="0", InpV33ExitCase="0")
    binary = args.binary.resolve()
    config = SimpleNamespace(terminal=TESTER, candidate=binary, baseline=binary, login=None,
                             server="Headway-Demo", timeout=80, full_input=source)
    result = native_run(config, output, symbol, arm, period)
    verify_no_orders(result)
    if not result["real_ticks"]:
        raise ValueError("Smoke run requires 100% native real ticks.")
    case = Path(result["folders"])
    prefix = f"TRB1_V42_{case.name}_{symbol}_"
    paths = {}
    for file in FILES:
        matches = list((TESTER/"Tester").glob("Agent-*/MQL5/Files/"+prefix+file))
        if len(matches) != 1:
            raise ValueError(f"Missing or duplicate monitor artifact {file}.")
        paths[file] = case/file
        shutil.copy2(matches[0], paths[file])
    evidence = verify_capture(case, paths, symbol, "independent")
    evidence.update(binary_sha256=digest(binary), orders=0, executions=0, history_quality=result["properties"]["History Quality"])
    (output/"manifest.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
