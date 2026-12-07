"""Summarize TRB1 V3 journals by run, strategy, symbol, direction and regime."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from html import escape
from pathlib import Path


def read_journal(path: Path, run: str | None = None) -> list[dict]:
    data = path.read_bytes()
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    text = data.decode(encoding, errors="replace")
    run = run or (path.parent.name if path.name == "journal.csv" else path.stem)
    return [dict(row, run=run) for row in csv.DictReader(text.splitlines(), delimiter=";")
            if row.get("event") in {"signal", "closed"}]


def number(row: dict, field: str) -> float:
    return float(row.get(field) or 0)


def drawdown(rows: list[dict]) -> float:
    high = balance = worst = 0.0
    for row in sorted(rows, key=lambda item: (item["time"], int(item["position"]))):
        balance += number(row, "net")
        high = max(high, balance)
        worst = max(worst, high - balance)
    return worst


def summarize(records: list[dict], stress_per_lot: float) -> list[dict]:
    groups = defaultdict(list)
    for record in records:
        key = tuple(record[name] for name in ("run", "strategy", "symbol", "direction", "regime"))
        groups[key].append(record)
    summary = []
    for key, rows in sorted(groups.items()):
        closed, signals = {}, {}
        for row in rows:
            if row["event"] == "closed":
                closed[(row["magic"], row["position"])] = row
            else:
                signals[(row["setup"], row["session"], row["time"])] = row
        trades = list(closed.values())
        status = Counter(row["status"] for row in signals.values())
        result = [number(row, "net") for row in trades]
        wins = sum(value > 1e-8 for value in result)
        losses = sum(value < -1e-8 for value in result)
        gains = sum(max(0, value) for value in result)
        lost = -sum(min(0, value) for value in result)
        net = sum(result)
        gross = sum(number(row, "gross") for row in trades)
        r = [number(row, "net_r") for row in trades if number(row, "initial_risk") > 0]
        volume = sum(number(row, "volume") for row in trades)
        stress_available = all(number(row, "volume") > 0 for row in trades)
        summary.append(dict(
            zip(("run", "strategy", "symbol", "direction", "regime"), key),
            opportunities=len({row["setup"] for row in signals.values()}),
            occupied=status["occupied_shadow"],
            market_submissions=status["filled"], pending_submissions=status["pending"],
            closed_positions=len(trades), wins=wins, losses=losses, flat=len(trades)-wins-losses,
            win_pct=round(100*wins/len(trades), 2) if trades else "",
            net=round(net, 2), known_costs=round(gross-net, 2),
            expectancy=round(net/len(trades), 4) if trades else "",
            mean_net_r=round(sum(r)/len(r), 4) if r else "",
            profit_factor=round(gains/lost, 4) if lost else ("Infinity" if gains else ""),
            realized_drawdown=round(drawdown(trades), 2),
            stressed_net=round(net-volume*stress_per_lot, 2) if stress_available else "",
            dispositions=", ".join(f"{name or 'unclassified'}={count}" for name, count in sorted(status.items())),
        ))
    return summary


def write_dashboard(path: Path, summary: list[dict], stress: float) -> None:
    columns = (
        ("run", "Run"), ("strategy", "Strategy"), ("symbol", "Symbol"),
        ("direction", "Side"), ("regime", "Regime"), ("opportunities", "Setups"),
        ("occupied", "Occupied"), ("market_submissions", "Market"), ("pending_submissions", "Pending"),
        ("closed_positions", "Positions"), ("win_pct", "Win %"), ("net", "Net"),
        ("expectancy", "Net / position"), ("mean_net_r", "Mean R"),
        ("profit_factor", "Profit factor"), ("realized_drawdown", "Drawdown"),
        ("known_costs", "Costs"), ("stressed_net", "Stressed net"),
    )
    head = "".join(f"<th>{escape(label)}</th>" for _, label in columns)
    body = []
    for row in summary:
        side = "Long" if row["direction"] == "1" else "Short"
        cells = "".join(f"<td>{escape(str(side if key == 'direction' else row[key]))}</td>"
                        for key, _ in columns)
        body.append(f"<tr title='{escape(row['dispositions'], quote=True)}'>{cells}</tr>")
    path.write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>TRB1 V3 performance</title>
<style>
body {{ margin: 2rem; font: 14px system-ui, sans-serif; color: #172332; background: #f6f8fa }}
h1 {{ margin-bottom: .4rem }} p {{ max-width: 74ch; line-height: 1.5 }}
div {{ overflow: auto; max-height: 75vh; border: 1px solid #d6dee5 }}
table {{ border-collapse: collapse; background: white; min-width: max-content }}
th, td {{ padding: .55rem .7rem; text-align: right; border-bottom: 1px solid #e1e6ec }}
th {{ background: #e7eef4; position: sticky; top: 0 }} tr:nth-child(even) {{ background: #f6f9fc }}
td:nth-child(-n+5), th:nth-child(-n+5) {{ text-align: left }}
.filters {{ display: flex; gap: .75rem; flex-wrap: wrap; margin: 1rem 0 }}
label {{ display: grid; gap: .25rem }} select, input {{ padding: .4rem; font: inherit }}
#row-count {{ align-self: end; margin: 0 0 .4rem }}
</style>
<h1>TRB1 V3 performance</h1>
<p>Drawdown uses closed positions within each group. Stressed net adds a round-trip cost of
{stress:.2f} per original lot in the run's account currency. Occupied counts signal evaluations
blocked by a position or order. Hover over a row for its entry dispositions.</p>
<section aria-label="Filter performance" class="filters">
<label>Run <select id="run"></select></label>
<label>Strategy <select id="strategy"></select></label>
<label>Symbol <select id="symbol"></select></label>
<label>Regime <select id="regime"></select></label>
<p id="row-count" role="status"></p>
</section>
<div><table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>
<script>
const rows = Array.from(document.querySelectorAll("tbody tr"));
const dimensions = [["run", 0], ["strategy", 1], ["symbol", 2], ["regime", 4]];
for (const [id, column] of dimensions) {{
  const select = document.getElementById(id);
  const choices = [...new Set(rows.map(row => row.cells[column].textContent))].sort();
  select.add(new Option("All", ""));
  for (const choice of choices) select.add(new Option(choice, choice));
  select.addEventListener("change", filter);
}}
function filter() {{
  const selected = dimensions.map(([id, column]) => [document.getElementById(id).value, column]);
  let visible = 0;
  for (const row of rows) {{
    row.hidden = !selected.every(([value, column]) => !value || row.cells[column].textContent === value);
    if (!row.hidden) visible++;
  }}
  document.getElementById("row-count").textContent = visible + (visible === 1 ? " group" : " groups");
}}
filter();
</script>
</html>
""", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="Journals or tester result directories")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--stress-per-lot", type=float, default=7.0)
    args = parser.parse_args()
    if args.stress_per_lot < 0:
        parser.error("Stress cost must be nonnegative.")
    paths = {path.resolve() for item in args.inputs
             for path in (item.rglob("journal.csv") if item.is_dir() else (item,))}
    if not paths:
        parser.error("No strategy journals were found.")
    summary = summarize([row for path in sorted(paths) for row in read_journal(path)], args.stress_per_lot)
    if not summary:
        parser.error("No completed or candidate signals were found.")
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "performance.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=summary[0])
        writer.writeheader()
        writer.writerows(summary)
    write_dashboard(args.output / "performance.html", summary, args.stress_per_lot)
    print(f"{len(summary)} strategy groups from {len(paths)} journals")


if __name__ == "__main__":
    main()
