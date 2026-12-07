"""Publish the V3.2 treatment results and filterable performance report."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from html import escape
import json
import math
from pathlib import Path
import random
from statistics import mean

from run_trb1_v31 import MODELS, ROOT, journal_rows

POLICY_CONTROL = {
    "fixed_2r": "liquidity_only",
    "delayed_break_even": "liquidity_only",
    "structural_trailing": "liquidity_only",
    "no_partials": "adaptive_turtle_shadow",
    "failed_setup": "liquidity_only",
    "volatility_trailing": "liquidity_only",
}
EXECUTION_PREFIX = ("spread", "limit_", "quality", "trigger_", "liquidity_", "late_quote")
POSITION_COLUMNS = ("time", "setup", "strategy", "direction", "regime", "session_id", "method", "score",
                    "qualification", "exit_policy", "position", "order", "planned_entry", "entry", "stop",
                    "target", "eligibility_target", "exit_price", "exit_reason", "volume", "initial_risk",
                    "gross", "net", "net_r", "cost", "spread_to_risk", "spread_to_reward", "slippage_points",
                    "mfe_r", "mae_r", "observations", "raid_price", "raid_kind", "raid_depth_atr")
ORDER_COLUMNS = ("event", "time", "setup", "strategy", "direction", "regime", "session_id", "method", "score",
                 "occupant_score", "status", "exit_reason", "order", "expiry", "planned_entry", "entry",
                 "stop", "eligibility_target", "spread_to_risk", "spread_to_reward", "observations",
                 "mfe_r", "mae_r")


def money(row: dict, field: str) -> float:
    return float(row.get(field, "") or 0)


def average(rows: list[dict], field: str) -> float | str:
    values = [float(row[field]) for row in rows if row.get(field) not in ("", None)]
    return round(mean(values), 6) if values else ""


def csv_output(path: Path, rows: list[dict], headings: tuple[str, ...] = ()) -> None:
    columns = headings or (tuple(rows[0]) if rows else ("status",))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def day_interval(values: list[tuple[str, float]]) -> tuple[float | str, float | str]:
    """Percentile bootstrap clustered by broker calendar day."""
    by_day = defaultdict(list)
    for day, value in values:
        by_day[day].append(value)
    if len(by_day) < 5:
        return "", ""
    days = [(sum(group), len(group)) for group in by_day.values()]
    randomizer = random.Random(32019)
    samples = []
    for _ in range(600):
        draws = randomizer.choices(days, k=len(days))
        samples.append(sum(value for value, _ in draws) / sum(count for _, count in draws))
    samples.sort()
    return round(samples[15], 6), round(samples[584], 6)


def wilson(wins: int, n: int) -> tuple[float, float]:
    ratio = wins/n
    z = 1.96
    denominator = 1+z*z/n
    center = (ratio+z*z/(2*n))/denominator
    half = z*math.sqrt(ratio*(1-ratio)/n+z*z/(4*n*n))/denominator
    return round(max(0, center-half), 6), round(min(1, center+half), 6)


def stats(rows: list[dict]) -> dict:
    wins = positive = loss = cash = peak = drawdown = 0
    for row in sorted(rows, key=lambda item: (item["time"], int(item["position"]))):
        net = money(row, "net")
        wins += net > 1e-8
        positive += max(net, 0)
        loss += max(-net, 0)
        cash += net
        peak = max(peak, cash)
        drawdown = max(drawdown, peak-cash)
    risk_rows = [row for row in rows if money(row,"initial_risk") > 0]
    quoted = [row for row in rows if int(row.get("observations", "0")) > 0]
    low, high = day_interval([(row["time"][:10], money(row,"net_r")) for row in risk_rows])
    win_low, win_high = wilson(wins,len(rows))
    return {
        "positions": len(rows), "win_fraction": round(wins/len(rows), 6),
        "win_ci_low": win_low, "win_ci_high": win_high, "net_cash": round(cash, 6),
        "expectancy_r": average(risk_rows,"net_r"), "r_ci_low": low, "r_ci_high": high,
        "profit_factor": round(positive/loss, 6) if loss else "Infinity" if positive else "",
        "realized_drawdown_cash": round(drawdown, 6), "fee_swap_commission_cash": round(sum(money(x,"cost") for x in rows), 6),
        "mean_spread_to_risk": average(rows,"spread_to_risk"),
        "mean_slippage_points": average(rows,"slippage_points"),
        "mean_mfe_r": average(quoted,"mfe_r"), "mean_mae_r": average(quoted,"mae_r"),
        "positions_with_quote_history": len(quoted),
    }


def qualification(symbol: str, window: str, variant: str, rows: list[dict],
                  closed: list[dict]) -> list[dict]:
    counter = Counter()
    for row in rows:
        event, model, status = row["event"],row["strategy"],row["status"]
        if event == "scan":
            counter[model,status] += int(row["observations"])
        elif event == "signal":
            counter[model,"emitted"] += 1
            counter[model,status] += 1
        elif event == "pending_result":
            counter[model,f"pending_{status.removeprefix('ORDER_STATE_').lower()}"] += 1
    modes = {row["strategy"]:row["qualification"] for row in rows
             if row["event"]=="scan" and row["status"]=="usable_session_bars"}
    positions = Counter(row["strategy"] for row in closed)
    result = []
    for model in MODELS:
        result.append(dict(
            window=window, symbol=symbol, session_schedule=variant, strategy=model,
            configured_mode=modes.get(model,""), usable_scan_evaluations=counter[model,"usable_session_bars"],
            time_window_evaluations=counter[model,"time_window_bars"], emitted=counter[model,"emitted"],
            passed_as_shadow=counter[model,"shadow_eligible"],
            qual_blocked_as_restricted=counter[model,"restricted_unvalidated"],
            position_blocked=counter[model,"occupied_shadow"], filled_market=counter[model,"filled"],
            placed_pending=counter[model,"pending"], pending_filled=counter[model,"pending_filled"],
            pending_expired=counter[model,"pending_expired"], pending_canceled=counter[model,"pending_canceled"],
            closed_positions=positions[model],
            leading_blockers="; ".join(f"{status}={count}" for (item,status),count in
                                      counter.most_common() if item==model and status.startswith(EXECUTION_PREFIX)),
        ))
    return result


def execution_rows(symbol: str, window: str, schedule: str, arm: str, rows: list[dict]) -> list[dict]:
    counters = Counter()
    for row in rows:
        event, model, status = row["event"],row["strategy"],row["status"]
        if event in {"pending_result", "pending_followup", "pending_cancel_request"}:
            reason = row["exit_reason"] if event=="pending_result" else ""
            counters[model,event,status,reason] += 1
        if event=="signal":
            counters[model,"signal",status,""] += 1
            if status=="occupied_shadow" and int(row["occupant_score"])>=0:
                if int(row["score"])>int(row["occupant_score"]):
                    counters[model,"blocked","higher_heuristic_score",""] += 1
        if event=="turtle":
            counters[model,"turtle",status,""] += int(row["observations"])
    return [dict(window=window,symbol=symbol,session_schedule=schedule,treatment=arm,
                 strategy=key[0],stage=key[1],result=key[2],reason=key[3],count=count)
            for key,count in sorted(counters.items())]


def match_key(position: dict) -> tuple:
    return (position["setup"], position["session_id"],position["direction"], position["entry"],
            position["stop"],round(money(position,"volume"),8),round(money(position,"initial_risk"),6))


def paired_results(symbol: str, window: str, schedule: str, positions: dict[str,list[dict]]) -> list[dict]:
    result = []
    for arm,control in POLICY_CONTROL.items():
        if arm not in positions or control not in positions:
            continue
        earlier = {match_key(x):x for x in positions[control]}
        later = {match_key(x):x for x in positions[arm]}
        matched = [(position,later[key]) for key,position in earlier.items() if key in later]
        groups = defaultdict(list)
        for before,after in matched:
            groups["All"].append((before,after))
            groups[before["strategy"]].append((before,after))
        if not groups:
            groups["All"] = []
        for model, cohort in sorted(groups.items()):
            diffs = [(a["time"][:10],money(b,"net_r")-money(a,"net_r")) for a,b in cohort]
            low,high = day_interval(diffs)
            a_count = sum(model=="All" or item["strategy"]==model for item in earlier.values())
            b_count = sum(model=="All" or item["strategy"]==model for item in later.values())
            result.append(dict(window=window,symbol=symbol,session_schedule=schedule,
                               strategy=model,treatment=arm,control=control,matched=len(cohort),
                               control_unpaired=a_count-len(cohort),treatment_unpaired=b_count-len(cohort),
                               mean_delta_r=round(mean(r for _,r in diffs),6) if diffs else "",
                               delta_ci_low=low,delta_ci_high=high))
    return result


def dashboard(path: Path, rows: list[dict], *, title: str = "TRB1 V3.2 research results",
              description: str = "Compare completed position outcomes on the March and August 2026 Headway tick samples.") -> None:
    filters = ("window","symbol","treatment","strategy","direction","regime","session")
    columns = (
        ("window","Window"), ("symbol","Instrument"), ("treatment","Treatment"),
        ("strategy","Strategy"), ("direction","Side"), ("regime","Regime"), ("session","Session"),
        ("positions","Positions"), ("net_cash","Net"), ("expectancy_r","Expectancy R"),
        ("risk_ci","95% R interval"), ("profit_factor","Profit factor"),
        ("realized_drawdown_cash","Drawdown"), ("mean_mfe_r","MFE R"), ("mean_mae_r","MAE R"),
        ("fee_swap_commission_cash","Fees & swap"), ("mean_spread_to_risk","Spread / risk"),
        ("mean_slippage_points","Slippage pt"),
    )
    table = []
    for item in rows:
        row = dict(item)
        row["risk_ci"] = (f"{row['r_ci_low']:+.3f} to {row['r_ci_high']:+.3f}"
                          if row["r_ci_low"]!="" else "")
        table.append("".join("<td>"+escape(str(row[key]))+"</td>" for key,_ in columns))
    headers = "".join("<th>"+escape(name)+"</th>" for _,name in columns)
    content = "".join("<tr>"+row+"</tr>" for row in table)
    labels = {key:name for key,name in columns}
    controls = "".join(f'<label>{labels[field]}<select id="{field}"></select></label>' for field in filters)
    path.write_text(f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>{escape(title)}</title>
<style>
body {{ margin: 2rem auto; padding: 0 1rem; max-width: 1500px; color: #14283a; background: #f4f7fa;
        font: 14px system-ui, sans-serif }}
h1 {{ font-size: 2rem; margin: 0 0 .6rem }}
p {{ line-height: 1.5; max-width: 85ch }}
.controls {{ display: flex; flex-wrap: wrap; gap: .7rem 1rem; margin: 1.5rem 0 1rem }}
label {{ display: grid; gap: .25rem }}
select {{ padding: .48rem; color: #14283a; border: 1px solid #8094a6; border-radius: 4px; background: white }}
.viewport {{ overflow: auto; max-height: 72vh; border: 1px solid #c1ccd7; background: white }}
table {{ min-width: max-content; border-collapse: collapse }}
th, td {{ text-align: right; padding: .48rem .72rem; border-bottom: 1px solid #dce5ed }}
th {{ background: #dbe9f4; position: sticky; top: 0 }}
th:nth-child(-n+7),td:nth-child(-n+7) {{ text-align: left }}
tbody tr:nth-child(even) {{ background: #f5f8fb }}
</style>
<h1>{escape(title)}</h1>
<p>{escape(description)}
Each treatment is a separate simulation. Drawdown uses closed outcomes in the selected group.
R intervals use days as bootstrap blocks and require at least five distinct broker days.</p>
<div class="controls">{controls}</div>
<p id="count" role="status"></p>
<div class="viewport" tabindex="0"><table><thead><tr>{headers}</tr></thead><tbody>{content}</tbody></table></div>
<script>
const filters = {json.dumps(filters)};
const rows = Array.from(document.querySelectorAll("tbody tr"));
for (const [column, key] of filters.entries()) {{
  const select = document.getElementById(key);
  select.add(new Option("All", ""));
  const options = [...new Set(rows.map(row => row.cells[column].textContent))].sort();
  for (const value of options) select.add(new Option(value, value));
  if (key === "treatment" && options.includes("adaptive_turtle_shadow")) select.value = "adaptive_turtle_shadow";
  select.addEventListener("change", applyFilters);
}}
function applyFilters() {{
  const choices = filters.map(key => document.getElementById(key).value);
  let visible = 0;
  for (const row of rows) {{
    row.hidden = !choices.every((value,index) => !value || row.cells[index].textContent === value);
    if (!row.hidden) visible++;
  }}
  document.getElementById("count").textContent = visible + (visible === 1 ? " group" : " groups");
}}
applyFilters();
</script>
</html>
""", encoding="utf-8")


def report(source: Path, output: Path, supplements: list[Path]) -> dict:
    study = json.loads((source/"study.json").read_text(encoding="utf-8"))
    cases, groups, modes, execution, paired, direct = [], [], [], [], [], []
    position_evidence, quotes, scores = [], [], []
    errors = list(study["errors"])
    studies = [(source, study)]
    matrix_sources = {key: (source, matrix) for key, matrix in study["matrix"].items()}
    for supplement in supplements:
        extra = json.loads((supplement/"study.json").read_text(encoding="utf-8"))
        if extra["candidate"]!=study["candidate"]:
            raise ValueError("The supplementary study used a different build.")
        studies.append((supplement, extra))
        errors.extend(extra["errors"])
        for key, matrix in extra["matrix"].items():
            if key in matrix_sources:
                raise ValueError(f"Duplicate matrix {key}. Supply one completed source for each matrix.")
            matrix_sources[key] = supplement, matrix
    output.mkdir(parents=True,exist_ok=True)
    for key,(folder,data) in matrix_sources.items():
        symbol,window = data["symbol"],data["window"]
        schedule = "extended" if data.get("wide") else "standard"
        cohorts = {}
        for case in data["cases"]:
            native,arm = case.get("native") or {},case["treatment"]
            reason = case.get("error","")
            if not reason and abs(case.get("ledger_difference",0))>0.01:
                reason = f"Unreconciled cash difference {case['ledger_difference']:.2f}"
            cases.append(dict(window=window,symbol=symbol,session_schedule=schedule,case=case["case"],
                              treatment=arm,net=native.get("Profit",""),deal_exits=native.get("Trades",""),
                              positions=case.get("positions",""),equity_drawdown_pct=native.get("Equity DD %",""),
                              candidates=case.get("candidates",""),reason=reason))
            if reason:
                errors.append({"symbol":symbol,"window":window,"arm":arm,"error":reason})
                continue
            data_rows = journal_rows(folder/key/case["journal"])
            closed = list({row["position"]:row for row in data_rows if row["event"]=="closed"}.values())
            cohorts[arm] = closed
            if case["case"]==0:
                modes.extend(qualification(symbol,window,schedule,data_rows,closed))
                score_bands = defaultdict(list)
                for row in closed:
                    score_bands[int(row["score"])//10*10].append(row)
                for band, trades in sorted(score_bands.items()):
                    scores.append(dict(window=window,symbol=symbol,session_schedule=schedule,
                                       score_band=f"{band}–{band+9}",**stats(trades)))
            execution.extend(execution_rows(symbol,window,schedule,arm,data_rows))
            context = dict(window=window,symbol=symbol,session_schedule=schedule,treatment=arm)
            position_evidence.extend({**context, **{field: row[field] for field in POSITION_COLUMNS}} for row in closed)
            quotes.extend({**context, **{field: row[field] for field in ORDER_COLUMNS}} for row in data_rows
                          if row["event"] in {"pending_result", "pending_followup", "pending_cancel_request"}
                          or row["event"]=="signal" and row["status"] in {"filled", "pending", "occupied_shadow"})
            cells = defaultdict(list)
            for row in closed:
                side = "Long" if row["direction"]=="1" else "Short"
                cells[row["strategy"],side,row["regime"],row["session_id"]].append(row)
                cells["All","All","All","All"].append(row)
            for (model,side,regime,session),positions in sorted(cells.items()):
                groups.append(dict(window=window,symbol=symbol,session_schedule=schedule,treatment=arm,
                                   strategy=model,direction=side,regime=regime,session=session,**stats(positions)))
        paired.extend(paired_results(symbol,window,schedule,cohorts))
    for _,run in studies:
        for item in run["direct"]:
            props=item.get("properties",{})
            direct.append(dict(period=item["period"],symbol=item["symbol"],arm=item["arm"],
                               ticks=props.get("Ticks",""),quality=props.get("History Quality",""),
                               net=item["net"],binary_sha256=item["binary_sha256"],
                               checks=item.get("fixture_checks",""),
                               faults=item.get("fault_observed",""),
                               protected_entry_orders=item.get("audit",{}).get("protected_entry_orders",""),
                               stop_improvements=item.get("audit",{}).get("checked_stop_modifications",""),
                               pending_states=json.dumps(item["audit"]["pending_states"],sort_keys=True)
                               if "audit" in item else ""))
    csv_output(output/"experiment_results.csv",cases)
    csv_output(output/"strategy_eligibility.csv",modes)
    csv_output(output/"performance_metrics.csv",groups)
    csv_output(output/"execution_journal_analysis.csv",execution)
    csv_output(output/"position_evidence.csv",position_evidence)
    csv_output(output/"execution_quotes.csv",quotes)
    csv_output(output/"heuristic_score_observations.csv",scores)
    csv_output(output/"paired_exit_results.csv",paired)
    csv_output(output/"native_controls.csv",direct)
    dashboard(output/"performance.html",[row for row in groups if row["session_schedule"]=="standard"])
    windows = {name: dates for _, run in studies for name, dates in run["windows"].items()}
    for error in errors:
        error["error"] = error["error"].replace(str(ROOT) + chr(92), "")
    manifest = {"candidate":study["candidate"],"frozen_v31":study["frozen_v31"],
                "windows":windows,"matrix_attempts":len(cases),"direct_tests":len(direct),
                "zero_positions":sum(row["positions"]==0 for row in cases),
                "ledger_reconciled":sum(not row["reason"] for row in cases),"errors":errors}
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--supplement",type=Path,action="append",default=[])
    args=parser.parse_args()
    print(json.dumps(report(args.source,args.output,args.supplement),indent=2))


if __name__=="__main__":
    main()
