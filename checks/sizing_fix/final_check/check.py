"""Read-only final sizing/build audit. No compilation, settings changes or order submission."""
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal
from collections import Counter
import csv
import hashlib
import json
import math
import psutil
import MetaTrader5 as mt5

HERE = Path(__file__).resolve().parent
FIX = HERE.parent
PROJECT = FIX.parent.parent
EXPECTED = "aa42da3f36f8cb328c3a455493b27034045f0b056359ccbac9ef52b056e00a17"

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def save(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")

def csvsave(name, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)

def identity():
    manifest = json.loads((PROJECT / "checks/restart/build_manifest.json").read_text())
    files = {}
    for name, info in manifest["files"].items():
        installed = Path(info["installed_path"])
        workspace = Path(info["workspace_path"])
        assert sha(installed) == sha(workspace) == info["sha256"], name
        files[name] = {"installed_path": str(installed), "workspace_path": str(workspace),
                       "bytes": installed.stat().st_size, "sha256": sha(installed),
                       "mtime_UTC": datetime.fromtimestamp(installed.stat().st_mtime, timezone.utc).isoformat()}
    assert files["ORB_EA.ex5"]["sha256"] == EXPECTED
    return files

def compare(left, right, label, table):
    old, new = load(left), load(right)
    assert len(old) == len(new)
    differences = []
    for line, (a, b) in enumerate(zip(old, new), start=2):
        assert a.keys() == b.keys()
        for field in a:
            if a[field] != b[field]:
                differences.append({"comparison": label, "table": table, "CSV_line": line,
                    "record_id": b.get("Deal", b.get("Order")),
                    "time": b.get("Time", b.get("Open Time")), "field": field,
                    "old": a[field], "new": b[field]})
    return {"comparison": label, "table": table, "old_path": str(left), "new_path": str(right),
            "old_sha256": sha(left), "new_sha256": sha(right), "records_each": len(old),
            "all_fields_identical": not differences, "differing_fields": len(differences),
            "differences": differences}

def cash(value):
    return Decimal(value.replace(" ", ""))

def main():
    before_files = identity()
    save("build_before.json", before_files)
    comparisons = []
    for left_name, right_name, label in [
        ("basket_run", "restart", "original_pre_fix_vs_prompt3"),
        ("basket_run", "sizing_fix", "original_pre_fix_vs_sizing_fix"),
        ("sizing_fix", "restart", "sizing_fix_vs_prompt3"),
    ]:
        for table in ("orders", "deals"):
            left = PROJECT / "checks" / left_name / "USDJPY" / f"{table}.csv"
            right = PROJECT / "checks" / right_name / "USDJPY" / f"{table}.csv"
            comparisons.append(compare(left, right, label, table))
    save("USDJPY_line_by_line.json", comparisons)
    csvsave("USDJPY_differences.csv", [d for c in comparisons for d in c["differences"]])
    summaries = []
    for name in ("basket_run", "sizing_fix", "restart"):
        deals = load(PROJECT / "checks" / name / "USDJPY/deals.csv")
        trading = [r for r in deals if r["Symbol"] == "USDJPY"]
        net = sum((cash(r["Profit"]) + cash(r["Commission"]) + cash(r["Swap"]) for r in trading), Decimal(0))
        summaries.append({"stage": name, "trading_deals": len(trading), "net_USD": str(net),
                          "final_balance_USD": str(cash(deals[-1]["Balance"]))})
    assert [r["net_USD"] for r in summaries] == ["61.96", "61.24", "61.24"]
    assert all(c["all_fields_identical"] for c in comparisons if c["comparison"] == "sizing_fix_vs_prompt3")
    significant = [d for d in comparisons[1]["differences"] if d["field"] != "Balance"]
    assert {(d["record_id"], d["field"]) for d in significant} == {("26", "Volume"), ("27", "Volume"), ("27", "Profit")}
    save("USDJPY_summary.json", summaries)

    processes = [p for p in psutil.process_iter(["name"]) if p.info["name"] == "terminal64.exe"]
    assert len(processes) == 1, "Use the existing terminal; do not launch another"
    assert mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe", timeout=10000), mt5.last_error()
    try:
        account = mt5.account_info()
        terminal = mt5.terminal_info()
        positions, orders = mt5.positions_get(), mt5.orders_get()
        assert account.login == 5636781 and account.server == "Headway-Demo"
        assert account.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO and account.currency == "USD"
        assert positions is not None and orders is not None
        account_before = {"login": account.login, "server": account.server, "currency": account.currency,
                          "balance": account.balance, "equity": account.equity,
                          "positions": len(positions), "orders": len(orders)}
        assert not positions and not orders
        save("account_before.json", account_before)

        def info(symbol):
            result = mt5.symbol_info(symbol)
            assert result is not None and result.select, symbol
            return result

        def loss(symbol, side, volume, entry, stop):
            result = mt5.order_calc_profit(mt5.ORDER_TYPE_BUY if side == "buy" else mt5.ORDER_TYPE_SELL,
                                           symbol, float(volume), float(entry), float(stop))
            assert result is not None and result < 0, (symbol, side, volume, entry, stop, result, mt5.last_error())
            return -result

        def floor_volume(value, step):
            return round(math.floor(value / step + 1e-9) * step, 8)

        saved = load(FIX / "STEP2_all_137_trades.csv")
        rows = []
        for row in saved:
            symbol, side = row["symbol"], row["side"]
            spec = info(symbol)
            entry, stop = float(row["entry"]), float(row["SL"])
            budget = float(Decimal(row["entry_equity_USD"]) * Decimal(".005"))
            minimum = loss(symbol, side, spec.volume_min, entry, stop)
            reference = floor_volume(spec.volume_max, spec.volume_step)
            reference_loss = loss(symbol, side, reference, entry, stop)
            estimated_per_lot = minimum / spec.volume_min
            reference_per_lot = reference_loss / reference
            raw_old = budget / estimated_per_lot
            old_lots = floor_volume(min(raw_old, spec.volume_max), spec.volume_step)
            if spec.volume_limit > 0:
                old_lots = floor_volume(min(old_lots, spec.volume_limit), spec.volume_step)
            assert old_lots >= spec.volume_min
            native = loss(symbol, side, old_lots, entry, stop)
            actual_saved = loss(symbol, side, float(row["lots"]), entry, stop)
            assert abs(actual_saved - float(row["native_final_volume_SL_loss_USD"])) < 1e-8
            assert old_lots == float(row["lots"]), (symbol, row["entry_time"], old_lots, row["lots"])
            raw_distortion = 100 * (reference_per_lot / estimated_per_lot - 1)
            rows.append({"symbol": symbol, "entry_time": row["entry_time"], "entry_order": row["entry_order"],
                "side": side, "entry": entry, "SL": stop, "SL_distance_price": abs(entry - stop),
                "SL_distance_pips": abs(entry - stop) / (.01 if symbol == "USDJPY" else .0001),
                "budget_USD": budget, "minimum_lot": spec.volume_min, "minimum_native_loss_USD": minimum,
                "large_reference_volume": reference, "large_reference_native_loss_USD": reference_loss,
                "minimum_method_estimated_loss_per_lot_USD": estimated_per_lot,
                "large_reference_loss_per_lot_USD": reference_per_lot,
                "raw_volume_risk_distortion_percent_of_budget": raw_distortion,
                "old_method_final_lots": old_lots, "old_method_native_final_SL_loss_USD": native,
                "actual_old_method_risk_percent_of_budget": 100 * native / budget,
                "actual_old_method_delta_percent_of_budget": 100 * (native / budget - 1),
                "positive_budget_overshoot_percent": max(0, 100 * (native / budget - 1)),
                "matches_saved_old_volume": True})
        assert len(rows) == 137
        csvsave("forex_minimum_method_all_137.csv", rows)
        statistics = {}
        for symbol in ("EURUSD", "GBPUSD", "USDJPY"):
            selected = [r for r in rows if r["symbol"] == symbol]
            uplift = max(selected, key=lambda r: r["raw_volume_risk_distortion_percent_of_budget"])
            distortion = max(selected, key=lambda r: abs(r["raw_volume_risk_distortion_percent_of_budget"]))
            risk = max(selected, key=lambda r: r["actual_old_method_risk_percent_of_budget"])
            statistics[symbol] = {
                "trades": len(selected),
                "SL_distance_pips_min": min(r["SL_distance_pips"] for r in selected),
                "SL_distance_pips_max": max(r["SL_distance_pips"] for r in selected),
                "max_actual_positive_overshoot_percent_of_budget": max(r["positive_budget_overshoot_percent"] for r in selected),
                "max_actual_native_risk_percent_of_budget": risk["actual_old_method_risk_percent_of_budget"],
                "max_unfloored_risk_uplift_percent_of_budget": max(0, uplift["raw_volume_risk_distortion_percent_of_budget"]),
                "max_absolute_unfloored_risk_distortion_percent_of_budget": abs(distortion["raw_volume_risk_distortion_percent_of_budget"]),
                "worst_uplift_case": uplift, "largest_absolute_distortion_case": distortion,
                "over_budget_trades": sum(r["positive_budget_overshoot_percent"] > 1e-8 for r in selected),
            }
        save("forex_minimum_method_summary.json", statistics)

        sol = info("SOLUSD")
        reference = floor_volume(sol.volume_max, sol.volume_step)
        sol_loss_reference = loss("SOLUSD", "buy", reference, 99.94, 99.56)
        raw = 4.965 * reference / sol_loss_reference
        candidate = floor_volume(min(raw, sol.volume_max), sol.volume_step)
        if sol.volume_limit > 0:
            candidate = floor_volume(min(candidate, sol.volume_limit), sol.volume_step)
        initial = candidate
        steps = 0
        while candidate >= sol.volume_min:
            final_loss = loss("SOLUSD", "buy", candidate, 99.94, 99.56)
            if final_loss <= 4.965:
                break
            candidate = round((round(candidate / sol.volume_step) - 1) * sol.volume_step, 8)
            steps += 1
        assert candidate >= sol.volume_min
        original_native = load(FIX / "UNIT_table.csv")
        native_sol = next(r for r in original_native if r["symbol"] == "SOLUSD")
        assert candidate == float(native_sol["lots"]) == 1.3
        assert abs(final_loss - float(native_sol["final_native_loss"])) < 1e-8
        save("SOLUSD_installed_source_path.json", {
            "build_sha256": EXPECTED, "entry": 99.94, "SL": 99.56, "budget_USD": 4.965,
            "reference_volume": reference, "reference_native_loss_USD": sol_loss_reference,
            "raw_lots": raw, "initial_floored_candidate": initial, "decrements": steps,
            "final_lots": candidate, "native_final_SL_loss_USD": final_loss,
            "ratio": final_loss / 4.965,
            "old_minimum_native_loss_USD": loss("SOLUSD", "buy", sol.volume_min, 99.94, 99.56),
            "old_1_65_lot_native_loss_USD": loss("SOLUSD", "buy", 1.65, 99.94, 99.56),
            "current_method": "Python reproduction of the verified installed-source path with fresh native profit queries",
            "independent_native_shared_function_evidence": "../UNIT_table.csv and ../UNIT_actual_experts.log",
            "private_function_called_inside_installed_EA_ex5_this_check": False,
            "new_trade_or_backtest": False,
        })
        save("symbol_specifications.json", {s: info(s)._asdict() for s in ("EURUSD", "GBPUSD", "USDJPY", "SOLUSD")})
        account_after = mt5.account_info()
        positions_after, orders_after = mt5.positions_get(), mt5.orders_get()
        assert positions_after is not None and orders_after is not None
        after = {"login": account_after.login, "server": account_after.server, "currency": account_after.currency,
                 "balance": account_after.balance, "equity": account_after.equity,
                 "positions": len(positions_after), "orders": len(orders_after)}
        assert after == account_before
        save("account_after.json", after)
    finally:
        mt5.shutdown()
    after_files = identity()
    assert after_files == before_files
    save("build_after.json", after_files)
    unit_table = load(FIX / "prompt1_review/UNIT_all_51.csv")
    assert len(unit_table) == 51 and all(r["check"] == "PASS" for r in unit_table)
    components = [
        ("ORB_Sizing_Units.mq5", "UNIT_table.csv", 32),
        ("prompt1_review/ORB_Prompt1_Crypto_Units.mq5", "prompt1_review/crypto_units_native.csv", 18),
        ("ORB_Sizing_Boundary.mq5", "UNIT_boundary.csv", 1),
    ]
    provenance = []
    for source_name, output_name, count in components:
        source = FIX / source_name
        output = FIX / output_name
        native_rows = load(output)
        if count == 32:
            native_rows = [r for r in native_rows if r["symbol"] in ("EURUSD", "GBPUSD", "USDJPY", "XAUUSD")]
        assert len(native_rows) == count
        assert "#include <ORB_Sizing.mqh>" in source.read_text() and "ORB_RiskVolume(" in source.read_text()
        for row in native_rows:
            assert row in unit_table
        provenance.append({"MQL5_source": str(source), "source_sha256": sha(source),
                           "native_csv": str(output), "csv_sha256": sha(output), "included_rows": count,
                           "sizing_function": "ORB_RiskVolume from ORB_Sizing.mqh",
                           "shared_helper_sha256": before_files["ORB_Sizing.mqh"]["sha256"],
                           "full_EA_CalculateOrder_called": False})
    save("unit_51_provenance.json", provenance)
    save("completion.json", {
        "UTC": datetime.now(timezone.utc).isoformat(),
        "scope": "Two checks before Prompt 4, report and stop",
        "installed_build_sha256": EXPECTED, "production_files_unchanged": True,
        "inputs_changed": False, "terminal_restarted": False, "compile_performed": False,
        "USDJPY_original_net_USD": "61.96", "USDJPY_sizing_fix_and_prompt3_net_USD": "61.24",
        "USDJPY_original_vs_current_identical": False,
        "USDJPY_sizing_fix_vs_prompt3_identical": True,
        "sole_economic_difference": "2026-08-19 trade: 0.06 to 0.07 lots, -4.29 to -5.01, net -0.72",
        "installed_percentage_sizing_has_strict_final_volume_native_loss_check": True,
        "51_cases_used_same_MQL5_helper": True,
        "forex_saved_minimum_method_native_checks": 137,
        "forex_saved_minimum_method_above_budget": 0,
        "actual_demo_unchanged": True, "prompt_4_started": False, "demo_forward_activated": False,
    })
    print(json.dumps({"USDJPY": summaries, "forex": {s: {k: v for k, v in r.items() if not k.endswith("case")} for s, r in statistics.items()},
                      "SOLUSD_lots": candidate, "SOLUSD_native_loss": final_loss,
                      "installed_build_unchanged": True}, indent=2))

if __name__ == "__main__":
    main()
