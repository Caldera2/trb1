"""Run the registered TRB1 V3.2 pre-holdout research in portable MT5."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
from types import SimpleNamespace

from run_trb1_v3 import PERIODS, ROOT, digest, native_run, read_preset, research_input
from run_trb1_v31 import optimize
from trb1_v31_results import tagged_exits

CHECKS = ROOT / "checks/orb_v32"
FX = ("EURUSD", "GBPUSD", "USDJPY")
METALS = ("XAUUSD", "XAGUSD")
WINDOWS = {"march": ("2026.03.02", "2026.04.01"), "august": ("2026.08.03", "2026.08.28")}
METAL_COVERAGE = ("2026.11.02", "2026.11.12")
TREATMENTS = [
    "adaptive_turtle_shadow", "turtle_original_combined", "turtle_confirmed_combined",
    "turtle_shadow_explicit", "turtle_original_isolated", "turtle_confirmed_isolated",
    "fixed_2r", "liquidity_only", "delayed_break_even", "structural_trailing",
    "no_partials", "failed_setup", "volatility_trailing",
    "market_confirmation", "near_limit", "volatility_spread",
    "only_silver_bullet", "only_ifvg", "only_breaker", "only_mmbm", "only_mmsm", "only_bpr",
    "only_mitigation", "turtle_restricted_empty",
]


def instrument_input(symbol: str) -> dict[str, str]:
    base = research_input(symbol) if symbol in FX else research_input("EURUSD")
    base.update(read_preset(CHECKS / "presets" / f"{symbol}.set"))
    return base


def persist(args: argparse.Namespace, results: dict) -> None:
    (args.output / "study.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def cases(args: argparse.Namespace, results: dict) -> None:
    for window in args.windows:
        for symbol in args.symbols:
            key = f"{window}_{symbol}"
            try:
                result = optimize(
                    args, symbol, args.output / key, treatments=TREATMENTS,
                    input_key="InpV32ResearchCase", window=WINDOWS[window], inputs=instrument_input(symbol),
                )
                results["matrix"][key] = {"symbol": symbol, "window": window, "cases": result}
            except (OSError, RuntimeError, ValueError, KeyError) as exc:
                results["errors"].append({"symbol": symbol, "window": window, "arm": "matrix", "error": str(exc)})
            persist(args, results)
    if args.wide and "EURUSD" in args.symbols and "march" in args.windows:
        inputs = instrument_input("EURUSD")
        inputs.update(InpSessionB="true", InpZoneB="3", InpStartB="09:30", InpCutoffB="14:50", InpEndB="16:00")
        try:
            result = optimize(
                args, "EURUSD", args.output / "march_EURUSD_wide", treatments=TREATMENTS,
                input_key="InpV32ResearchCase", window=WINDOWS["march"], inputs=inputs,
            )
            results["matrix"]["march_EURUSD_wide"] = {
                "symbol": "EURUSD", "window": "march", "wide": True, "cases": result
            }
        except (OSError, RuntimeError, ValueError, KeyError) as exc:
            results["errors"].append({"symbol": "EURUSD", "window": "march", "arm": "wide_matrix", "error": str(exc)})
        persist(args, results)


def native_controls(args: argparse.Namespace, results: dict) -> None:
    windows = {"november_metal_coverage": METAL_COVERAGE} if args.metal_coverage else WINDOWS
    for window in args.windows:
        PERIODS[f"v32_{window}"] = windows[window]
        for symbol in args.symbols:
            try:
                config = SimpleNamespace(**vars(args), baseline=args.frozen,
                                         full_input=instrument_input(symbol))
                row = native_run(config, args.output, symbol, "v3_v32_control", f"v32_{window}")
                results["direct"].append({key: value for key, value in row.items() if key not in ("orders", "deals")})
            except (OSError, RuntimeError, ValueError) as exc:
                results["errors"].append({"symbol": symbol, "window": window, "arm": "direct", "error": str(exc)})
            persist(args, results)


def operator_fixtures(args: argparse.Namespace, results: dict) -> None:
    PERIODS["v32_march"] = WINDOWS["march"]
    fixtures = [(symbol, f"v3_v32_fault_{fault}", args.candidate, {"InpV31Fault": str(fault)}, fault)
                for symbol, fault in (("EURUSD", 6), ("GBPUSD", 4)) if symbol in args.symbols]
    if args.fx_portfolio_bin:
        fixtures.append(("EURUSD", "fx_portfolio", args.fx_portfolio_bin, {"InpEntryModel": "0"}, 0))
    if args.portfolio_bin:
        fixtures.append(("XAUUSD", "mixed_portfolio", args.portfolio_bin, {
            "InpEntryModel": "0", "InpV3CurrencyRisk": "2.0", "InpV32MetalRisk": "0.5",
        }, 0))
    for symbol, arm, binary, overrides, fault in fixtures:
        try:
            inputs = instrument_input(symbol)
            inputs.update(overrides)
            config = SimpleNamespace(**(vars(args) | {
                "candidate": binary, "baseline": args.frozen, "full_input": inputs,
            }))
            row = native_run(config, args.output, symbol, arm, "v32_march")
            folder = Path(row["folders"])
            log = (folder / "agent.log").read_text(encoding="utf-8")
            if fault:
                observed = re.findall(rf"V31_FAULT {fault} action=([A-Z0-9_]+)", log)
                tagged, duplicates = tagged_exits(folder / "report.htm")
                if not observed or not tagged or duplicates:
                    raise RuntimeError(f"Fault {fault} events={observed}, tagged deals={tagged}, duplicates={duplicates}")
                row["fault_observed"] = f"{','.join(observed)}; {tagged} tagged exits; {duplicates} duplicates"
            else:
                passed = re.search(r"TRB1_(?:V31_PORTFOLIO|V32_MIXED_PORTFOLIO) checks=(\d+) failures=0", log)
                if not passed:
                    raise RuntimeError("The portfolio fixture did not report a pass. Inspect the agent log.")
                row["fixture_checks"] = passed[1]
            results["direct"].append({key: value for key, value in row.items() if key not in ("orders", "deals")})
        except (OSError, RuntimeError, ValueError) as exc:
            results["errors"].append({"symbol": symbol, "window": "march", "arm": arm, "error": str(exc)})
        persist(args, results)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("terminal", "candidate", "frozen", "output"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    parser.add_argument("--login", type=int)
    parser.add_argument("--server", default="Headway-Demo")
    parser.add_argument("--timeout", type=int, default=400)
    parser.add_argument("--symbols", nargs="+", choices=FX+METALS, default=FX+METALS)
    parser.add_argument("--windows", nargs="+", choices=tuple(WINDOWS), default=list(WINDOWS))
    parser.add_argument("--wide", action="store_true")
    parser.add_argument("--single-tests", action="store_true")
    parser.add_argument("--single-only", action="store_true")
    parser.add_argument("--fixtures-only", action="store_true")
    parser.add_argument("--metal-coverage", action="store_true",
                        help="Run November direct controls for both metals after historical coverage failures.")
    parser.add_argument("--portfolio-bin", type=Path)
    parser.add_argument("--fx-portfolio-bin", type=Path)
    args = parser.parse_args()
    for key in ("terminal", "candidate", "frozen", "output"):
        setattr(args, key, getattr(args, key).resolve())
    if args.portfolio_bin:
        args.portfolio_bin = args.portfolio_bin.resolve()
    if args.fx_portfolio_bin:
        args.fx_portfolio_bin = args.fx_portfolio_bin.resolve()
    if args.fixtures_only and (args.single_tests or args.single_only):
        parser.error("Use --fixtures-only separately from direct research controls.")
    windows = WINDOWS
    if args.metal_coverage:
        if args.fixtures_only or args.wide:
            parser.error("Use --metal-coverage separately from fixtures and extended sessions.")
        args.single_only = True
        args.symbols = [symbol for symbol in args.symbols if symbol in METALS]
        if not args.symbols:
            parser.error("Select XAUUSD or XAGUSD for --metal-coverage.")
        windows = {"november_metal_coverage": METAL_COVERAGE}
        args.windows = list(windows)
    if args.terminal.name != "trb1_v3_terminal":
        parser.error("The tester path must be the dedicated portable trb1_v3_terminal.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,18}", args.output.name):
        parser.error("Use a new output directory with a simple label of up to 18 characters.")
    args.output.mkdir(parents=True)
    results = {"candidate": digest(args.candidate), "frozen_v31": digest(args.frozen),
               "windows": {key: windows[key] for key in args.windows}, "matrix": {}, "direct": [], "errors": []}
    if not args.single_only and not args.fixtures_only:
        cases(args, results)
    if args.single_tests or args.single_only:
        native_controls(args, results)
    if args.fixtures_only:
        operator_fixtures(args, results)
    print(f"Recorded {len(results['matrix'])} matrices, {len(results['direct'])} direct tests and "
          f"{len(results['errors'])} run errors.", flush=True)


if __name__ == "__main__":
    main()
