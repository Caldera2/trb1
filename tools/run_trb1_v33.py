"""Run the frozen TRB1 V3.3 research cases in the existing portable MT5 tester."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from types import SimpleNamespace

from run_trb1_v3 import PERIODS, PRESETS, digest, exact_regression, native_run, read_preset, research_input
from run_trb1_v31 import optimize
from run_trb1_v32 import FX, METALS, instrument_input

HISTORY = ("2025.01.06", "2026.12.01")
MARCH = ("2026.03.02", "2026.04.01")
FROZEN_COMPARISON = ("2026.05.04", "2026.06.01")
CACHED_HISTORY = ("2026.01.05", "2026.12.01")
RETROSPECTIVE = ("2025.11.03", "2026.01.01")
METAL_COVERAGE = ("2026.11.23", "2026.11.27")
EXIT_ARMS = ("adaptive", "liquidity", "volatility_trail")


def plan(args):
    if args.suite == "metals":
        for symbol in args.symbols:
            if symbol not in METALS:
                continue
            yield symbol, "solo", "metal", args.v32 or args.candidate, {"InpV3SMTSymbol": ""}
            yield symbol, "smt", "metal", args.candidate, {}
        if args.mixed:
            yield "XAUUSD", "mixed_portfolio", "metal", args.mixed, {
                "InpEntryModel": "0", "InpV3CurrencyRisk": "2.0", "InpV32MetalRisk": "0.5",
            }
    elif args.suite == "benchmark":
        for symbol in args.symbols:
            yield symbol, "legacy", "may", args.v105, {}
            yield symbol, "v105multi", "may", args.v105, {}
            yield symbol, "v3_frozen_30", "may", args.v30, {}
            yield symbol, "v3_frozen_31", "may", args.v31, {}
    elif args.suite == "regression":
        for symbol in args.symbols:
            yield symbol, "v3_frozen_32", "mar", args.v32, {}
            yield symbol, "v3_candidate_33", "mar", args.candidate, {}
    elif args.suite == "verify-coverage":
        for symbol in args.symbols:
            yield symbol, "v3_adaptive", "retro", args.candidate, {}
            yield symbol, "v3_adaptive", "cached", args.candidate, {}
    elif args.suite == "ops":
        yield "XAUUSD", "mixed_portfolio", "metal", args.mixed, {
            "InpEntryModel": "0", "InpV3CurrencyRisk": "2.0", "InpV32MetalRisk": "0.5",
        }
        yield "EURUSD", "fx_portfolio", "mar", args.fx_portfolio, {"InpEntryModel": "0"}
        yield "EURUSD", "v3_fault_6", "mar", args.candidate, {"InpV31Fault": "6"}
        yield "GBPUSD", "v3_fault_4", "mar", args.candidate, {"InpV31Fault": "4"}


def run_plan(args, record):
    versions = {}
    for symbol, arm, window, binary, overrides in plan(args):
        try:
            if not binary or not binary.is_file():
                raise ValueError(f"Missing frozen binary for {arm}")
            if arm in {"legacy","v105multi"}:
                presets=read_preset(PRESETS/f"{symbol}_ALL_MODELS_RESEARCH.set")
            elif arm in {"v3_frozen_30","v3_frozen_31"}:
                presets=research_input(symbol)
            else:
                presets=instrument_input(symbol)
            case = SimpleNamespace(**(vars(args) | {
                "candidate": binary, "baseline": binary, "full_input": presets, "input_overrides": overrides,
            }))
            native_arm = f"v3_{arm}" if arm in {"solo", "smt"} else arm
            row = native_run(case, args.output, symbol, native_arm, window)
            if arm in {"mixed_portfolio", "fx_portfolio"}:
                marker = "TRB1_V32_MIXED_PORTFOLIO checks=8 failures=0" if arm == "mixed_portfolio" else (
                    "TRB1_V31_PORTFOLIO checks=12 failures=0"
                )
                log = (Path(row["folders"]) / "agent.log").read_text(encoding="utf-8")
                if marker not in log:
                    raise ValueError("Portfolio fixture did not pass its native assertions")
                row["fixture"] = marker
            if arm in {"v3_fault_6", "v3_fault_4"}:
                from trb1_v31_results import tagged_exits
                source = Path(row["folders"])
                log = (source / "agent.log").read_text(encoding="utf-8")
                exits, duplicates = tagged_exits(source / "report.htm")
                if not exits or duplicates or f"V31_FAULT {arm[-1]} action=" not in log:
                    raise ValueError(f"Fault cases produced {exits} tagged exits and {duplicates} duplicate stages")
                row["fixture"] = f"{exits} native tagged exits, 0 duplicate stages"
            if args.suite == "regression":
                if symbol in versions:
                    row["exact_orders_and_deals"] = exact_regression(versions[symbol], row)
                    if not row["exact_orders_and_deals"]:
                        raise ValueError("Frozen 3.2 and V3.3 order/deal regression differs")
                else:
                    versions[symbol] = row
            record["direct"].append({key: value for key, value in row.items() if key not in ("orders", "deals")})
        except (OSError, RuntimeError, ValueError) as error:
            record["errors"].append(dict(symbol=symbol, arm=arm, window=window, error=str(error)))
        save(args, record)


def save(args, record):
    (args.output / "study.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def matrices(args, record):
    suites = {
        "history": [("long", HISTORY, 250, False)],
        "coverage": [("cached", CACHED_HISTORY, 250, False), ("retrospective", RETROSPECTIVE, 250, False),
                     ("may", FROZEN_COMPARISON, 250, False)],
        "stress": [("delayed", MARCH, 1000, False), ("wide", MARCH, 250, True)],
    }
    for symbol in args.symbols:
        for label, dates, delay, extended in suites[args.suite]:
            if extended and symbol != "EURUSD":
                continue
            key = f"{label}_{symbol}"
            inputs = instrument_input(symbol)
            if extended:
                inputs.update(InpSessionB="true", InpZoneB="3", InpStartB="09:30", InpCutoffB="14:50", InpEndB="16:00")
            try:
                result = optimize(SimpleNamespace(**vars(args), delay_ms=delay), symbol, args.output / key,
                                  treatments=EXIT_ARMS, input_key="InpV33ExitCase", window=dates, inputs=inputs)
                record["matrix"][key] = dict(symbol=symbol, dates=dates, delay_ms=delay, cases=result)
            except (OSError, RuntimeError, ValueError, KeyError) as error:
                record["errors"].append(dict(symbol=symbol, arm="matrix", window=label, error=str(error)))
            save(args, record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("terminal", "output", "candidate", "v105", "v30", "v31", "v32", "mixed", "fx-portfolio"):
        parser.add_argument(f"--{name}", type=Path, required=name in {"terminal", "output", "candidate"})
    parser.add_argument("--suite", choices=("history", "coverage", "stress", "benchmark", "regression",
                                            "verify-coverage", "metals", "ops"),
                        required=True)
    parser.add_argument("--symbols", nargs="+", choices=FX + METALS)
    parser.add_argument("--login", type=int)
    parser.add_argument("--server", default="Headway-Demo")
    parser.add_argument("--timeout", type=int, default=480)
    args = parser.parse_args()
    if args.symbols is None:
        args.symbols=METALS if args.suite=="metals" else FX
    for name, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, name, value.resolve())
    if args.terminal.name != "trb1_v3_terminal":
        parser.error("Use the dedicated trb1_v3_terminal tester directory.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,18}",args.output.name):
        parser.error("Use a new output directory with a simple label of up to 18 characters.")
    if args.suite in {"history", "coverage", "stress", "benchmark", "regression", "verify-coverage"} and any(
        symbol not in FX for symbol in args.symbols
    ):
        parser.error("These registered windows apply to the three forex symbols.")
    args.output.mkdir(parents=True)
    PERIODS.update(long=HISTORY, mar=MARCH, metal=METAL_COVERAGE, may=FROZEN_COMPARISON,
                   cached=CACHED_HISTORY, retro=RETROSPECTIVE)
    record = dict(suite=args.suite, binary_sha256=digest(args.candidate), matrix={}, direct=[], errors=[])
    save(args, record)
    if args.suite in {"history", "coverage", "stress"}:
        matrices(args, record)
    else:
        run_plan(args, record)
    print(f"{len(record['matrix'])} matrices, {len(record['direct'])} direct runs, {len(record['errors'])} errors", flush=True)


if __name__ == "__main__":
    main()
