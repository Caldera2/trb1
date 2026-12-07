"""Export pre-holdout Headway Bid/Ask ticks from the existing read-only validation instance."""

from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
from pathlib import Path

import numpy as np

FIRST_HOLDOUT = date(2026, 12, 1)


def utc_day(value: date):
    return datetime.combine(value, time.min, timezone.utc)


def package(output, result, quotes):
    if not len(quotes) or np.any(quotes["time_msc"][1:] < quotes["time_msc"][:-1]):
        raise ValueError(f"Invalid quote chronology for {result['symbol']}")
    file=output/f"{result['symbol']}.npz"
    np.savez(file,time_msc=quotes["time_msc"],bid=quotes["bid"],ask=quotes["ask"])
    with file.open("rb") as data:
        result["sha256"]=hashlib.file_digest(data,"sha256").hexdigest()
    result.update(ticks=len(quotes),first_msc=int(quotes["time_msc"][0]),last_msc=int(quotes["time_msc"][-1]))


def convert_native(manifest, output):
    results=[]
    prefix=manifest.name.removesuffix("_meta.csv")
    dtype=np.dtype([("time_msc","<i8"),("bid","<f8"),("ask","<f8")])
    with manifest.open(newline="",encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            source=manifest.parent/f"{prefix}_{row['symbol']}.bin"
            quotes=np.fromfile(source,dtype=dtype)
            if len(quotes)!=int(row["ticks"]) or source.stat().st_size!=dtype.itemsize*len(quotes):
                raise ValueError(f"Incomplete native tape for {row['symbol']}")
            result={"symbol":row["symbol"],"from":row["from"],"to_exclusive":row["to_exclusive"],
                    "server":"Headway-Demo","source":"MT5 script CopyTicksRange",
                    "price_currency":row["price_currency"],"point":float(row["point"]),
                    "minimum_lot":float(row["minimum_lot"]),"contract":float(row["contract"]),
                    "stop_points":int(row["stop_points"]),"missing_chunks":int(row["missing_chunks"])}
            package(output,result,quotes)
            results.append(result)
            print(json.dumps(result),flush=True)
    (output/"coverage.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terminal", type=Path)
    parser.add_argument("--native-meta", type=Path, help="Package an ORB_V33_Tick_Export result set.")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--from-date", type=date.fromisoformat)
    parser.add_argument("--to-date", type=date.fromisoformat)
    parser.add_argument("--symbols", nargs="+", choices=("EURUSD","GBPUSD","USDJPY","XAUUSD","XAGUSD"))
    parser.add_argument("--chunk-hours", type=int, default=4)
    args = parser.parse_args()
    if args.native_meta:
        args.output.mkdir(parents=True)
        convert_native(args.native_meta,args.output)
        return
    if not all((args.terminal,args.symbols,args.from_date,args.to_date)):
        parser.error("Provide --native-meta or the validation terminal, symbols and date bounds.")
    import MetaTrader5 as mt5
    terminal = args.terminal.resolve()
    if terminal.name != "trb1_v3_unit_terminal" or not (terminal / "terminal64.exe").is_file():
        parser.error("Use the existing dedicated trb1_v3_unit_terminal directory.")
    if not args.from_date < args.to_date <= FIRST_HOLDOUT or not 1 <= args.chunk_hours <= 8:
        parser.error("Require an increasing window entirely before the holdout.")
    args.output.mkdir(parents=True)
    if not mt5.initialize(str(terminal / "terminal64.exe"), portable=True, timeout=15000):
        raise RuntimeError(mt5.last_error())
    results = []
    try:
        current, account = mt5.terminal_info(), mt5.account_info()
        if (not current or Path(current.data_path).resolve() != terminal or not account or
                account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO or account.server != "Headway-Demo"):
            raise RuntimeError("IPC did not connect to the existing isolated Headway-Demo validator.")
        for symbol in args.symbols:
            result = {"symbol": symbol, "from": args.from_date.isoformat(), "to_exclusive": args.to_date.isoformat(),
                      "server": account.server}
            if mt5.symbol_select(symbol, True):
                blocks, missing = [], []
                date_start = utc_day(args.from_date)
                while date_start < utc_day(args.to_date):
                    if date_start.weekday()<5:
                        start = date_start
                        while start < date_start+timedelta(days=1):
                            end = min(start+timedelta(hours=args.chunk_hours),date_start+timedelta(days=1))
                            ticks = mt5.copy_ticks_range(symbol,start,end,mt5.COPY_TICKS_ALL)
                            if ticks is not None and len(ticks):
                                mask = (ticks["bid"]>0) & (ticks["ask"]>=ticks["bid"])
                                mask &= ticks["time_msc"] < int(end.timestamp())*1000
                                blocks.append(ticks[mask][["time_msc","bid","ask"]])
                            else:
                                missing.append([start.isoformat(),end.isoformat(),list(mt5.last_error())])
                            start=end
                    date_start+=timedelta(days=1)
                result["missing_chunks"]=missing
                if blocks:
                    quotes = np.concatenate(blocks)
                    try:
                        package(args.output,result,quotes)
                        info = mt5.symbol_info(symbol)
                        result.update(point=info.point,
                                      minimum_lot=info.volume_min, contract=info.trade_contract_size,
                                      base=info.currency_base, price_currency=info.currency_profit,
                                      stop_points=info.trade_stops_level)
                    except ValueError as error:
                        result["error"] = str(error)
                else:
                    result["error"] = "No historical quote chunks returned"
            else:
                result["error"] = list(mt5.last_error())
            results.append(result)
            (args.output / "coverage.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
            print(json.dumps(result), flush=True)
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
