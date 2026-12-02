"""Apply the registered acceptance rule to a completed target comparison."""
from decimal import Decimal
import json

from run import HERE, TARGETS, WINDOWS, mt5, register


def pool(rows):
    trades = sum(row["trades"] for row in rows)
    wins = sum(row["wins"] for row in rows)
    gross_wins = sum(row["gross_wins"] for row in rows)
    gross_losses = sum(row["gross_losses"] for row in rows)
    return {
        "trades": trades,
        "wins": wins,
        "losses": sum(row["losses"] for row in rows),
        "flat": trades - wins - sum(row["losses"] for row in rows),
        "win_rate_pct": round(wins / trades * 100, 4) if trades else None,
        "net_usd": round(sum(row["net"] for row in rows), 2),
        "profit_factor": round(gross_wins / gross_losses, 4) if gross_losses else None,
        "net_after_extra_cost_usd": round(sum(row["net_after_extra_cost"] for row in rows), 2),
    }


def main():
    plan_hash = register()
    progress = json.loads((HERE / "progress.json").read_text(encoding="utf-8"))
    if progress["plan_sha256"] != plan_hash:
        raise RuntimeError("Results and study plan differ.")
    observed = {(r["window"], r["symbol"], r["variant"]): r for r in progress["cases"]}
    control, candidate = TARGETS
    windows = {}
    for window in WINDOWS:
        row_pairs = [(observed[window, symbol, control], observed[window, symbol, candidate])
                     for symbol in mt5.SYMBOLS]
        baseline = pool([reference for reference, _ in row_pairs])
        variant = pool([alternative for _, alternative in row_pairs])
        equal_coverage = {a["symbol"]: all(a[k] == b[k] for k in ("history_quality", "bars", "ticks"))
                          for a, b in row_pairs}
        dd_deltas = {a["symbol"]: round(b["relative_equity_dd_pct"] - a["relative_equity_dd_pct"], 2)
                     for a, b in row_pairs}
        checks = {
            "comparable_history": all(equal_coverage.values()),
            "higher_win_rate": (
                variant["trades"] > 0 and baseline["trades"] > 0
                and variant["wins"] * baseline["trades"] > baseline["wins"] * variant["trades"]
            ),
            "higher_net": Decimal(str(variant["net_usd"])) > Decimal(str(baseline["net_usd"])),
            "positive_after_cost": Decimal(str(variant["net_after_extra_cost_usd"])) > 0,
            "no_drawdown_increase": all(delta <= 0 for delta in dd_deltas.values()),
        }
        windows[window] = {
            "control": baseline, "candidate": variant, "checks": checks,
            "matched_data_by_symbol": equal_coverage,
            "drawdown_change_percentage_points_by_symbol": dd_deltas,
            "pass": all(checks.values()),
        }
    data = {"plan_sha256": plan_hash, "windows": windows, "pass": all(r["pass"] for r in windows.values())}
    mt5.save(HERE / "summary.json", data)
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
