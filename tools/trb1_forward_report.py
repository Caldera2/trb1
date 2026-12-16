"""Produce a local dashboard from one reconciled TRB1 forward demo dataset."""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from html import escape
from io import StringIO
import json
import os
from pathlib import Path
import re
from statistics import mean
from tempfile import NamedTemporaryFile

from trb1_forward_plan import (EXPERIMENT_EARLIEST_START, REPLACEMENT_HOLDOUT_END,
                               REPLACEMENT_HOLDOUT_START, monitoring_plan as approval, run_magics,
                               utc as approved_utc)


REPLACEMENT_HOLDOUT_START_DATE = REPLACEMENT_HOLDOUT_START.date()
REPLACEMENT_HOLDOUT_END_DATE = REPLACEMENT_HOLDOUT_END.date()
ZERO = Decimal(0)
CASH_FIELDS = ("profit", "commission", "swap", "fee")
SIGNAL_DIMENSIONS = ("strategy", "symbol", "session", "regime")
STRATEGIES = (
    "ORB", "Momentum", "Retest", "Continuation", "FVG", "OrderBlock", "OTE", "SweepMSS",
    "SilverBullet", "IFVG", "Breaker", "PowerOfThree", "SMT", "Judas", "TurtleSoup",
    "MMBM", "MMSM", "BPR", "VolumeImbalance", "RejectionBlock", "MitigationBlock",
)
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "XAGUSD")


class ReportError(ValueError):
    """An invalid, ineligible or ambiguous report input."""


def amount(value):
    if value is None or value == "":
        return None
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ReportError(f"Invalid numeric report value: {value!r}") from error
    if not result.is_finite() or abs(result) > Decimal("1e100"):
        raise ReportError("Nonfinite or oversized numeric report value.")
    return result


def utc_stamp(value):
    try:
        timestamp = datetime.fromisoformat(value)
        if timestamp.tzinfo is None:
            raise ValueError
        timestamp = timestamp.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError) as error:
        raise ReportError("Outcome timestamps require an explicit UTC offset.") from error
    if timestamp < EXPERIMENT_EARLIEST_START or REPLACEMENT_HOLDOUT_START <= timestamp < REPLACEMENT_HOLDOUT_END:
        raise ReportError("An input timestamp predates the approved experiment or overlaps the replacement sealed holdout.")
    return timestamp


def broker_day(value):
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise ReportError("An outcome requires an explicit broker date.") from error
    if (day < EXPERIMENT_EARLIEST_START.date() or
            REPLACEMENT_HOLDOUT_START_DATE <= day < REPLACEMENT_HOLDOUT_END_DATE):
        raise ReportError("An input broker date predates the approved experiment or overlaps the replacement sealed holdout.")
    return day.isoformat()


def metrics(rows):
    profit = [row["net"] for row in rows if row["net"] is not None]
    wins = sum(p > 0 for p in profit)
    losses = sum(p < 0 for p in profit)
    winning = sum((p for p in profit if p > 0), ZERO)
    losing = -sum((p for p in profit if p < 0), ZERO)
    r_values = [row["net_r"] for row in rows if row["net_r"] is not None]
    streak = maximum_streak = 0
    for row in sorted(rows, key=lambda row: (row["closed_utc"], row["position_id"])):
        item = row["net"]
        streak = streak + 1 if item is not None and item < 0 else 0
        maximum_streak = max(maximum_streak, streak)
    result = dict(
        closed_positions=len(rows), reconciled_positions=len(profit), wins=wins, losses=losses,
        breakeven=len(profit) - wins - losses, net=sum(profit, ZERO) if profit else None,
        win_rate=Decimal(wins) / len(profit) if profit else None,
        profit_factor=winning / losing if losing else None,
        profit_factor_status="measured" if losing else ("no losing positions" if winning else "unmeasured"),
        net_expectancy_r=mean(r_values) if r_values else None, expectancy_r_positions=len(r_values),
        maximum_observed_loss_streak=maximum_streak if profit else None,
    )
    for field in ("mfe_r", "mae_r", "planned_reward_r", "spread_points", "slippage_points"):
        values = [row[field] for row in rows if row[field] is not None]
        result[f"mean_{field}"] = mean(values) if values else None
        result[f"{field}_positions"] = len(values)
    return result


def drawdown(values):
    peak = None
    maximum = maximum_ratio = ZERO
    observations = 0
    for item in values:
        if item is None:
            continue
        observations += 1
        peak = item if peak is None else max(peak, item)
        loss = peak - item
        maximum = max(maximum, loss)
        if peak > 0:
            maximum_ratio = max(maximum_ratio, loss / peak)
    if observations < 2:
        return dict(cash=None, fraction=None, snapshots=observations)
    return dict(cash=maximum, fraction=maximum_ratio if peak and peak > 0 else None, snapshots=observations)


def unique_rows(rows, key):
    if not isinstance(rows, list):
        raise ReportError("Report observations must be a sequence of objects.")
    unique = {}
    for row in rows:
        if not isinstance(row, dict) or not row.get(key):
            raise ReportError(f"Every {key} observation needs a nonempty identity.")
        identity = str(row[key])
        if identity in unique and row != unique[identity]:
            raise ReportError(f"Conflicting {key} rows in the report input.")
        unique[identity] = row
    return list(unique.values())


def atomic_write(path, text):
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        output.write(text)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def json_format(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    raise TypeError(type(value).__name__)


def get_json(data):
    return json.dumps(data, default=json_format, ensure_ascii=False, indent=2, allow_nan=False)


def csv_text(rows, fields):
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: ("'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value)
                         for key, value in row.items()})
    return buffer.getvalue()


GROUP_COLUMNS = (
    ("name", "Name"), ("closed_positions", "Closed"), ("reconciled_positions", "Reconciled"),
    ("wins", "Wins"), ("losses", "Losses"), ("win_rate", "Win rate"), ("profit_factor", "Profit factor"),
    ("net", "Net"), ("net_expectancy_r", "Net expectancy (R)"), ("expectancy_r_positions", "R count"),
    ("net_return_pct_of_starting_equity", "Net % of starting equity"),
    ("mean_mfe_r", "Mean MFE (R)"), ("mean_mae_r", "Mean MAE (R)"),
    ("mean_planned_reward_r", "Mean planned reward (R)"), ("maximum_observed_loss_streak", "Longest loss run"),
)
DAILY_COLUMNS = (("broker_date", "Broker date"), ("profit", "Profit"), ("commission", "Commission"),
                 ("swap", "Swap"), ("fee", "Fee"), ("net", "Net"), ("cumulative_net", "Cumulative net"),
                 ("daily_return_pct_of_starting_balance", "Daily % of starting balance"),
                 ("cumulative_return_pct_of_starting_balance", "Cumulative %"),
                 ("deal_count", "Attributed records"))
TRADE_COLUMNS = (
    ("position_id", "Position"), ("strategy", "Strategy"), ("symbol", "Instrument"), ("session", "Session"),
    ("regime", "Regime"), ("entry_utc", "Entry (UTC)"), ("closed_utc", "Exit (UTC)"),
    ("entry_price", "Entry"), ("exit_price", "Exit"), ("stop", "SL"), ("target", "TP"),
    ("profit", "Profit"), ("commission", "Commission"), ("swap", "Swap"), ("fee", "Fee"), ("net", "Net"),
    ("initial_risk", "Initial risk"), ("net_r", "Net R"), ("planned_reward_r", "Planned reward (R)"),
    ("spread_points", "Spread (points)"), ("slippage_points", "Slippage (points)"),
    ("mfe_r", "MFE (R)"), ("mae_r", "MAE (R)"), ("exit_reason", "Exit reason"),
)
DECISION_COLUMNS = (("decision", "Decision"), ("reason", "Reason"), ("count", "Events"))
ERROR_COLUMNS = (("category", "Category"), ("code", "Code"), ("count", "Events"))
SNAPSHOT_COLUMNS = (("time_utc", "Time (UTC)"), ("broker_date", "Broker date"), ("equity", "Equity"),
                    ("balance", "Balance"))


def display_value(field, value, row=None):
    if field == "profit_factor" and value is None and row and row.get("profit_factor_status") == "no losing positions":
        return "No losing positions"
    if value is None:
        return "—"
    if field in {"win_rate", "fraction", "percent", "net_return_pct_of_starting_equity",
                 "daily_return_pct_of_starting_balance", "cumulative_return_pct_of_starting_balance",
                 "margin_utilization_percent"}:
        return f"{value:.1%}"
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    if isinstance(value, Decimal):
        return f"{value:,.5f}".rstrip("0").rstrip(".") if field in {"entry_price", "exit_price", "stop", "target"} else f"{value:,.2f}"
    return str(value)


def html_table(caption, columns, rows):
    if not rows:
        return '<p class="empty">No observations in this capture.</p>'
    heads = "".join(f"<th scope=\"col\">{escape(label)}</th>" for _, label in columns)
    body = "".join("<tr>" + "".join(f"<td>{escape(display_value(key, row.get(key), row))}</td>"
                                    for key, _ in columns) + "</tr>" for row in rows)
    return (f'<div class="table-wrap"><table><caption class="visually-hidden">{escape(caption)}</caption>'
            f"<thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table></div>")


CSS = """
:root{color-scheme:dark;--ink:#e9eef6;--muted:#b0bfd1;--edge:#293850;--card:#142035;--bg:#0c1524;--green:#6de4be;--blue:#94bbff}
*{box-sizing:border-box}body{color:var(--ink);background:var(--bg);margin:0;font:15px/1.55 system-ui,sans-serif}
main{max-width:1380px;margin:auto;padding:32px clamp(16px,4vw,48px) 64px}h1,h2,h3,p{margin:0}
h1{font-size:clamp(28px,5vw,44px);line-height:1.15;letter-spacing:-.045em}h2{font-size:21px;letter-spacing:-.025em}h3{font-size:16px}
a{color:var(--blue);text-underline-offset:3px}a:focus-visible,summary:focus-visible{outline:2px solid var(--green);outline-offset:4px}
header{display:grid;gap:12px;padding:10px 0 22px;border-bottom:1px solid var(--edge)} .meta,.muted,.empty{color:var(--muted)}
.notice{border:1px solid #d6ab6e;color:#ffe0ac;padding:8px 12px;border-radius:6px;max-width:max-content}
nav{display:flex;gap:16px;flex-wrap:wrap;font-size:14px;padding:16px 0 10px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(158px,1fr));gap:12px;margin:14px 0 25px}
.card{border:1px solid var(--edge);background:var(--card);border-radius:9px;padding:13px 15px}.card dt{color:var(--muted);font-size:13px}
.card dd{font-size:25px;margin:5px 0 0;line-height:1.3;letter-spacing:-.03em;font-variant-numeric:tabular-nums}
.charts{display:grid;grid-template-columns:1.2fr 1fr;gap:14px}.panel{border:1px solid var(--edge);background:var(--card);border-radius:9px;padding:16px;min-width:0}
canvas{width:100%;height:218px;display:block}.panel ul{display:flex;gap:16px;padding:0;margin:10px 0 0;list-style:none;font-size:13px}.line{display:inline-block;width:13px;border-top:2px solid var(--green);margin:0 5px 3px 0}.line.balance{border-color:var(--blue)}
section{margin-top:27px}section h2{margin-bottom:9px}.section-copy,.empty{padding:3px 0 11px}.table-wrap{overflow:auto;border:1px solid var(--edge);border-radius:8px;max-height:445px}
table{border-collapse:collapse;width:100%;min-width:max-content;background:var(--card);font-size:13px}thead{position:sticky;top:0}th{background:#1e2d46}
th,td{border-bottom:1px solid var(--edge);text-align:left;padding:9px 12px;white-space:nowrap}td{font-variant-numeric:tabular-nums}
tr:last-child td{border-bottom:0}tbody tr:nth-child(even){background:#17253c}summary{cursor:pointer;color:var(--blue);margin:8px 0}
.visually-hidden{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap}
@media(max-width:760px){.charts{grid-template-columns:1fr}}@media print{:root{color-scheme:light;--ink:#111;--muted:#333;--edge:#ccc;--card:#fff;--bg:#fff;--blue:#254266}main{padding:0}nav{display:none}.table-wrap{max-height:none}th,tbody tr:nth-child(even){background:#eee}section{break-inside:avoid}}
"""


CHART_SCRIPT = """
const charts = JSON.parse(document.getElementById('chart-data').textContent);
function draw(canvas, lines) {
  const box = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(box.width * ratio); canvas.height = Math.round(box.height * ratio);
  const ctx = canvas.getContext('2d'); ctx.scale(ratio, ratio);
  const width = box.width, height = box.height;
  const styles = getComputedStyle(document.documentElement);
  const plot = {left:64, right:width - 18, top:21, bottom:height - 28};
  if (plot.right <= plot.left) return;
  const points = lines.flatMap(line => line.values).filter(point => point[1] !== null);
  ctx.font = '11px system-ui'; ctx.fillStyle = styles.getPropertyValue('--muted');
  if (!points.length) { ctx.fillText('No observations in this capture.', 10, height / 2); return; }
  const times = points.map(point => Date.parse(point[0]));
  const minTime = Math.min(...times), maxTime = Math.max(...times);
  const values = points.map(point => point[1]);
  let minimum = Math.min(...values), maximum = Math.max(...values);
  const pad = minimum === maximum ? Math.max(.01, Math.abs(minimum) * .003) : (maximum - minimum) * .12;
  minimum -= pad; maximum += pad;
  const dateLabel = timestamp => new Date(timestamp).toISOString().slice(0, 10);
  const x = time => maxTime === minTime ? (plot.left + plot.right) / 2 : plot.left + (time - minTime) / (maxTime - minTime) * (plot.right - plot.left);
  const y = value => plot.bottom - (value - minimum) / (maximum - minimum) * (plot.bottom - plot.top);
  ctx.strokeStyle = styles.getPropertyValue('--edge'); ctx.lineWidth = 1;
  const labels = new Intl.NumberFormat(undefined, {maximumFractionDigits:2});
  for (let i = 0; i < 5; i++) {
    const value = minimum + (maximum - minimum) * i / 4;
    const row = y(value); ctx.beginPath(); ctx.moveTo(plot.left, row); ctx.lineTo(plot.right, row); ctx.stroke();
    ctx.textAlign = 'right'; ctx.fillText(labels.format(value), plot.left - 7, row + 3);
  }
  ctx.textAlign = 'left'; ctx.fillText(dateLabel(minTime), plot.left, height - 8);
  if (maxTime !== minTime) { ctx.textAlign = 'right'; ctx.fillText(dateLabel(maxTime), plot.right, height - 8); }
  for (const line of lines) {
    const color = styles.getPropertyValue(line.color);
    ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = 2; ctx.beginPath();
    let segment = false; let lastPoint = null;
    for (const [time, value] of line.values) {
      if (value === null) { segment = false; continue; }
      const px = x(Date.parse(time)), py = y(value);
      if (segment) ctx.lineTo(px, py); else ctx.moveTo(px, py);
      segment = true; lastPoint = [px, py];
    }
    ctx.stroke();
    if (lastPoint) { ctx.beginPath(); ctx.arc(lastPoint[0], lastPoint[1], 2.5, 0, Math.PI * 2); ctx.fill(); }
  }
}
for (const [id, lines] of Object.entries(charts)) {
  const canvas = document.getElementById(id);
  draw(canvas, lines);
  if (window.ResizeObserver) new ResizeObserver(() => draw(canvas, lines)).observe(canvas);
}
"""


NO_ORDER = {
    "lower_rank", "opposing_rank", "occupied_shadow", "direction_conflict", "expired",
    "pending_cancelled", "pending_canceled", "pending_expired",
}
ACCEPTED = {"filled", "placed", "pending", "order_sent", "executed"}


def row_source(row, source):
    if row.get("source", source) != source:
        raise ReportError("A mixed-source record cannot enter the demo report.")


def record_time(value, start, end, as_of):
    stamp = utc_stamp(value)
    if not start <= stamp < end or stamp > as_of:
        raise ReportError("An observation is outside the pinned report window.")
    return stamp


def record_day(row, stamp, offsets):
    supplied = row.get("broker_date")
    if offsets is None:
        return broker_day(supplied) if supplied is not None else stamp.date().isoformat()
    matches = [day for delta in (-1, 0, 1)
               if (day := (stamp.date() + timedelta(days=delta)).isoformat()) in offsets
               and (stamp + timedelta(minutes=offsets[day])).date().isoformat() == day]
    if len(matches) != 1 or (supplied is not None and broker_day(supplied) != matches[0]):
        raise ReportError("An observation cannot be mapped to an approved broker trading date.")
    return matches[0]


def cash_values(row):
    values = {field: amount(row.get(field)) for field in CASH_FIELDS}
    values["profit"] = amount(row.get("gross", row.get("profit")))
    net = sum(values.values(), ZERO) if all(value is not None for value in values.values()) else None
    supplied = amount(row.get("net"))
    if net is not None and supplied is not None and abs(supplied - net) > Decimal("0.0000001"):
        raise ReportError("Net P&L disagrees with recorded signed costs.")
    return values | {"net": net}


def records(data, field):
    value = data.get(field, [])
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ReportError(f"Report field {field} must be a sequence of objects.")
    return value


def dims(row, required):
    strategy, symbol = row.get("model", row.get("strategy")), row.get("symbol")
    if required and (strategy not in STRATEGIES or symbol not in SYMBOLS):
        raise ReportError("An attributed trade requires a frozen detector and instrument.")
    return dict(strategy=strategy, symbol=symbol, session=row.get("session"), regime=row.get("regime"))


def decision_class(status):
    if status in ACCEPTED:
        return "Broker request accepted"
    if status in NO_ORDER:
        return "Missed opportunity"
    if status in {"shadow_eligible", "shadow", "shadow_signal"}:
        return "Shadow observation"
    if status in {"detected", "formation", "candidate"}:
        return "Formation"
    if status in {"uncertain", "recovery_error", "execution_error"}:
        return "Execution outcome unconfirmed"
    return "Rejected or blocked"


def build_dataset(data, source, plan=None, now=None):
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ReportError("Expected a schema version 1 report dataset.")
    if data.get("source") != source or source not in {"synthetic", "headway_demo"}:
        raise ReportError("The source label does not match the selected report mode.")
    if data.get("shadow_outcomes") or data.get("hypothetical_trades"):
        raise ReportError("Hypothetical outcomes belong in the separate Shadow reporting pipeline.")
    run_id = data.get("run_id")
    run_magics(run_id)
    currency = data.get("currency")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise ReportError("Expected the three-letter account currency.")
    capital_snapshot=data.get("capital_snapshot")
    if source=="headway_demo":
        required_capital=("balance","equity","allocated_trading_capital","margin_cap",
            "broker_open_margin","broker_pending_order_margin","unresolved_local_request_reservation",
            "used_margin_including_unresolved","free_margin","available_margin_budget",
            "margin_utilization_percent","aggregate_open_stop_risk","aggregate_stop_risk_cap")
        if not isinstance(capital_snapshot,dict) or any(
                amount(capital_snapshot.get(field)) is None for field in required_capital):
            raise ReportError("Actual demo reporting requires a reconciled current capital and margin snapshot.")
        if capital_snapshot.get("over_allocated") not in (True,False):
            raise ReportError("The capital snapshot needs an explicit over-allocation decision.")
    start, end, as_of = (utc_stamp(data.get(field)) for field in ("start_utc", "end_utc", "as_of_utc"))
    if not start < end or as_of < start or end - start > timedelta(days=180):
        raise ReportError("Invalid bounded report window or as-of date.")
    offsets = None
    if source == "headway_demo":
        if (plan is None or now is None or now < approved_utc(plan["start_utc"]) or as_of > now or
                REPLACEMENT_HOLDOUT_START <= now < REPLACEMENT_HOLDOUT_END):
            raise ReportError("Actual reporting requires a started exact run, current as-of time, and a clock outside the replacement sealed holdout.")
        if (plan["run_id"] != run_id or approved_utc(plan["start_utc"]) != start or
                approved_utc(plan["end_utc"]) != end or
                data.get("approval_sha256") != plan.get("_final_approval_sha256",data.get("approval_sha256"))):
            raise ReportError("The outcome dataset does not match the approved run or calendar.")
        offsets = dict(plan.get("broker_utc_offsets_minutes", {}))
        if "calendar_policy_binding_sha256" in plan:
            from trb1_calendar import verified_calendar
            offsets, progress = verified_calendar(data.get("calendar_decisions",[]),plan,data["approval_sha256"],as_of)
            if (data.get("demo_login")!=plan["demo_login"] or data.get("server")!=plan["server"] or
                    data.get("broker_dates")!=sorted(offsets) or data.get("calendar_progress")!=progress or
                    data.get("monitoring",{}).get("no_send") is not bool(plan.get("_rehearsal")) or
                    (plan.get("_rehearsal") and (data.get("trades") or data.get("cash_deals")))):
                raise ReportError("Rolling calendar, monitoring mode or account binding mismatch.")
        elif data.get("broker_dates",plan.get("broker_dates",[])) != plan.get("broker_dates",[]):
            raise ReportError("Unverified broker dates.")

    def stamp(row, field):
        row_source(row, source)
        return record_time(row.get(field), start, end, as_of)

    trades = []
    for item in unique_rows(records(data, "trades"), "position_id"):
        opened, closed = stamp(item, "opened_utc"), stamp(item, "closed_utc")
        if opened > closed:
            raise ReportError("A position closes before its opening timestamp.")
        if offsets is not None:
            record_day({}, opened, offsets)
        cash = cash_values(item)
        risk = amount(item.get("initial_risk"))
        trades.append(dims(item, required=True) | cash | dict(
            position_id=str(item["position_id"]), side=item.get("side"), entry_utc=opened, closed_utc=closed,
            broker_date=record_day(item, closed, offsets), initial_risk=risk,
            net_r=cash["net"] / risk if risk is not None and risk > 0 and cash["net"] is not None else None,
            stop=amount(item.get("initial_sl")), target=amount(item.get("initial_tp")), exit_reason=item.get("exit_reason"),
        ) | {field: amount(item.get(field)) for field in ("volume", "entry_price", "exit_price", "spread_points",
               "slippage_points", "mfe_r", "mae_r", "planned_reward_r")})
    trades.sort(key=lambda row: (row["closed_utc"], row["position_id"]))

    snapshots = []
    for item in unique_rows(records(data, "account_snapshots"), "timestamp_utc"):
        seen = stamp(item, "timestamp_utc")
        snapshots.append(dict(time_utc=seen, broker_date=record_day(item, seen, offsets),
                              equity=amount(item.get("equity")), balance=amount(item.get("balance"))))
    snapshots.sort(key=lambda row: row["time_utc"])
    starting_balance = next((row["balance"] for row in snapshots if row["balance"] is not None), None)
    current_balance = next((row["balance"] for row in reversed(snapshots) if row["balance"] is not None), None)
    starting_equity = next((row["equity"] for row in snapshots if row["equity"] is not None), None)
    current_equity = next((row["equity"] for row in reversed(snapshots) if row["equity"] is not None), None)

    def return_pct(start_value, current_value):
        return ((current_value-start_value)/start_value*Decimal(100)
                if start_value is not None and current_value is not None and start_value>0 else None)

    if "cash_deals" in data:
        cash_by_position = defaultdict(list)
        positions = {row["position_id"]: row for row in trades}
        for item in unique_rows(records(data, "cash_deals"), "deal_id"):
            seen = stamp(item, "timestamp_utc")
            position = positions.get(str(item.get("position_id")))
            if position is None or not position["entry_utc"] <= seen <= position["closed_utc"]:
                raise ReportError("A cash deal does not match a reconciled closed position.")
            row = cash_values(item) | {"broker_date": record_day(item, seen, offsets)}
            if row["net"] is None:
                raise ReportError("An attributed cash deal is missing signed cost fields.")
            cash_by_position[position["position_id"]].append(row)
        for trade in trades:
            items = cash_by_position[trade["position_id"]]
            if not items or any(trade[field] is None or abs(sum((x[field] for x in items), ZERO) - trade[field]) > Decimal("0.0000001")
                                for field in (*CASH_FIELDS, "net")):
                raise ReportError("Position P&L does not reconcile to the supplied cash deals.")
        cash_rows = [row for groups in cash_by_position.values() for row in groups]
        daily_basis = "Deal booking dates for reconciled closed positions"
    else:
        cash_rows = [row for row in trades if row["net"] is not None]
        daily_basis = "Position close dates for reconciled closed positions"

    decisions = []
    decision_keys = {}
    for item in records(data, "decisions"):
        seen = stamp(item, "timestamp_utc")
        status = item.get("status")
        if not isinstance(status, str) or not status:
            raise ReportError("An entry decision is missing its status.")
        row = dims(item, required=False) | dict(timestamp_utc=seen, broker_date=record_day(item, seen, offsets),
              status=status, decision=decision_class(status), reason=item.get("reason") or status,
              side=item.get("side"), setup_id=item.get("setup_id"), event_id=item.get("event_id"))
        key = ("event", str(row["event_id"])) if row["event_id"] is not None else tuple(str(value) for value in row.values())
        if key in decision_keys and row != decision_keys[key]:
            raise ReportError("Conflicting entry decision records.")
        if key not in decision_keys:
            decisions.append(row)
            decision_keys[key] = row

    errors = []
    for item in records(data, "errors"):
        seen = stamp(item, "timestamp_utc")
        code = item.get("status")
        if not isinstance(code, str) or not code:
            raise ReportError("An error is missing its recorded status.")
        errors.append(dict(timestamp_utc=seen, broker_date=record_day(item, seen, offsets), symbol=item.get("symbol"),
                           category=item.get("category") or "Execution or recovery", code=code))
    unresolved = []
    for item in records(data, "unresolved"):
        row_source(item, source)
        if item.get("timestamp_utc") is not None:
            stamp(item, "timestamp_utc")
        unresolved.append(dict(position_id=item.get("position_id"), symbol=item.get("symbol"),
                               reason=item.get("reason") or item.get("status") or "Unresolved observation"))

    counts = defaultdict(list)
    for row in cash_rows:
        counts[row["broker_date"]].append(row)
    daily, cumulative = [], ZERO
    observed_days = {row["broker_date"] for row in [*snapshots, *trades, *decisions, *errors]} | set(counts)
    if offsets is not None:
        for day, minutes in offsets.items():
            begins = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(minutes=minutes)
            if begins <= min(as_of, end):
                observed_days.add(day)
    known_cash = False
    for day in sorted(observed_days):
        items = counts[day]
        values = {field: sum((item[field] for item in items), ZERO) if items else None for field in (*CASH_FIELDS, "net")}
        if items:
            cumulative += values["net"]
            known_cash = True
        daily.append(dict(broker_date=day, deal_count=len(items), cumulative_net=cumulative if known_cash else None,
                          daily_return_pct_of_starting_balance=(values["net"]/starting_balance*Decimal(100)
                              if values["net"] is not None and starting_balance else None),
                          cumulative_return_pct_of_starting_balance=(cumulative/starting_balance*Decimal(100)
                              if known_cash and starting_balance else None)) | values)

    defaults = {"strategy": STRATEGIES, "symbol": SYMBOLS}
    groups = {}
    for field in SIGNAL_DIMENSIONS:
        buckets = defaultdict(list)
        for row in trades:
            buckets[str(row[field]) if row[field] not in (None, "") else "Unspecified"].append(row)
        names = list(dict.fromkeys([*defaults.get(field, ()), *sorted(buckets)]))
        groups[field] = []
        for name in names:
            measured=metrics(buckets[name])
            measured["net_return_pct_of_starting_equity"]=(
                measured["net"]/starting_equity*Decimal(100)
                if measured["net"] is not None and starting_equity else None)
            groups[field].append(dict(name=name)|measured)

    decision_counts = Counter((row["decision"], str(row["reason"])) for row in decisions)
    error_counts = Counter((str(row["category"]), row["code"]) for row in errors)
    return dict(schema_version=1, run_id=run_id, source=source, currency=currency, start_utc=start, end_utc=end, as_of_utc=as_of,
                monitoring=data.get("monitoring",{}),calendar_progress=data.get("calendar_progress"),
                dataset_stale=bool(now and (now-as_of).total_seconds()>300),
                summary=metrics(trades) | {"starting_balance":starting_balance,"current_balance":current_balance,
                "starting_equity":starting_equity,"current_equity":current_equity,
                "raw_balance_return_pct":return_pct(starting_balance,current_balance),
                "raw_equity_return_pct":return_pct(starting_equity,current_equity),
                "capital_allocation":capital_snapshot,
                "equity_drawdown": drawdown(row["equity"] for row in snapshots),
                "balance_drawdown": drawdown(row["balance"] for row in snapshots)},
                groups=groups, trades=trades, snapshots=snapshots, daily=daily, daily_basis=daily_basis,
                decisions=decisions, errors=errors, unresolved=unresolved,
                decision_counts=[dict(decision=kind, reason=reason, count=count)
                                 for (kind, reason), count in sorted(decision_counts.items())],
                error_counts=[dict(category=kind, code=code, count=count) for (kind, code), count in sorted(error_counts.items())])


def read_actual(path, approval_path, now):
    # Verify the wall clock before opening either approval or outcome files.
    if now < EXPERIMENT_EARLIEST_START or REPLACEMENT_HOLDOUT_START <= now < REPLACEMENT_HOLDOUT_END:
        raise ReportError("Actual outcomes are unavailable before the experiment or during the replacement sealed holdout.")
    plan, digest = approval(approval_path)
    if now < approved_utc(plan["start_utc"]):
        raise ReportError("The authorized demo window has not opened; exploratory outcome access has not begun.")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("approval_sha256") != digest:
        raise ReportError("The outcome dataset is missing an exact approval binding.")
    if "calendar_policy_binding_sha256" in plan:
        from trb1_calendar import validate_journal
        common = Path(plan["terminal_data_path"]).resolve(strict=True).parent/"Common"/"Files"
        root = common/("TRB1Rehearsal" if plan.get("_rehearsal") else "TRB1Forward")/plan["run_id"]
        rows = validate_journal(root/"calendar_journal.jsonl")
        embedded = data.get("calendar_decisions",[])
        if not embedded or list(rows[:len(embedded)])!=embedded:
            raise ReportError("Dataset calendar differs from the private journal.")
        if (root/"STOP").exists():
            data["monitoring"]["stopped"]=True
    return build_dataset(data, "headway_demo", plan, now)


def example_dataset():
    opening = dict(model="ORB", symbol="EURUSD", session="A", regime="Trend", side=1,
                   volume="0.01", initial_risk="1.15", entry_price="1.0801", initial_sl="1.07995",
                   initial_tp="1.08055", spread_points=11, slippage_points=2, planned_reward_r=3)
    return dict(schema_version=1, run_id="synthetic-preview", source="synthetic", currency="USD",
        start_utc="2027-06-01T00:00:00Z", end_utc="2027-09-01T00:00:00Z", as_of_utc="2027-06-03T20:00:00Z",
        trades=[opening | dict(position_id="example-1", opened_utc="2027-06-01T07:00:00Z", closed_utc="2027-06-01T09:00:00Z",
                 exit_price="1.0805", gross="2.6", commission="-0.08", swap=0, fee="-0.02", net="2.5", mfe_r="2.6", mae_r="0.3"),
                opening | dict(position_id="example-2", model="FVG", symbol="GBPUSD", session="B",
                 opened_utc="2027-06-02T14:00:00Z", closed_utc="2027-06-03T07:00:00Z", exit_price="1.07995",
                 gross="-0.93", commission="-0.07", swap="-0.12", fee=0, net="-1.12", mfe_r="0.45", mae_r="0.9")],
        account_snapshots=[dict(timestamp_utc=stamp, equity=equity, balance=balance) for stamp, equity, balance in (
           ("2027-06-01T07:00:00Z", "1120.00", "1120.00"), ("2027-06-01T09:00:00Z", "1122.50", "1122.50"),
           ("2027-06-02T09:00:00Z", "1122.43", "1122.50"), ("2027-06-03T08:00:00Z", "1121.38", "1121.38"))],
        decisions=[dict(timestamp_utc=stamp, model=model, symbol=symbol, session="A", regime="Trend", status=status, setup_id=setup)
                   for stamp, model, symbol, status, setup in (
            ("2027-06-01T07:00:00Z", "ORB", "EURUSD", "filled", "synthetic-1"),
            ("2027-06-01T08:00:00Z", "FVG", "GBPUSD", "lower_rank", "synthetic-2"),
            ("2027-06-02T09:00:00Z", "SMT", "XAUUSD", "size_or_margin", "synthetic-3"),
            ("2027-06-03T09:00:00Z", "OTE", "XAGUSD", "shadow_eligible", "synthetic-4"))],
        errors=[dict(timestamp_utc="2027-06-03T10:00:00Z", symbol="EURUSD", status="example_recovery_error", category="Recovery")],
        unresolved=[])


def chart_points(rows, x, y, limit=900):
    points = [[row[x], row[y]] for row in rows]
    if len(points) <= limit:
        return points
    # Limit the HTML payload while retaining the extrema of each chronological bucket.
    bucket_size = (len(points) - 2) // (limit // 2 - 1) + 1
    output = [points[0]]
    for left in range(1, len(points) - 1, bucket_size):
        right = min(left + bucket_size, len(points) - 1)
        available = [i for i in range(left, right) if points[i][1] is not None]
        if not available:
            output.append(points[left])
            continue
        chosen = {min(available, key=lambda i: points[i][1]), max(available, key=lambda i: points[i][1])}
        output.extend(points[i] for i in sorted(chosen))
    output.append(points[-1])
    return output


def render_html(data):
    summary = data["summary"]
    cards = (
        ("Net profit", "net", summary["net"]), ("Reconciled positions", "reconciled_positions", summary["reconciled_positions"]),
        ("Starting balance", "starting_balance", summary["starting_balance"]),
        ("Current balance", "current_balance", summary["current_balance"]),
        ("Starting equity", "starting_equity", summary["starting_equity"]),
        ("Current equity", "current_equity", summary["current_equity"]),
        ("Raw balance return", "percent", summary["raw_balance_return_pct"]),
        ("Raw equity return", "percent", summary["raw_equity_return_pct"]),
        ("Win rate", "win_rate", summary["win_rate"]), ("Profit factor", "profit_factor", summary["profit_factor"]),
        ("Net expectancy (R)", "net_expectancy_r", summary["net_expectancy_r"]),
        ("Observed equity drawdown", "fraction", summary["equity_drawdown"]["fraction"]),
        ("Longest loss run", "maximum_observed_loss_streak", summary["maximum_observed_loss_streak"]),
        ("Unresolved observations", "count", len(data["unresolved"])),
    )
    cards_html = "".join(f'<div class="card"><dt>{escape(title)}</dt><dd>{escape(display_value(field, value, summary))}</dd></div>'
                         for title, field, value in cards)
    capital=summary.get("capital_allocation")
    if isinstance(capital,dict):
        capital_cards=(
            ("Free margin","free_margin",capital.get("free_margin")),
            ("Allocated trading capital","allocated_trading_capital",capital.get("allocated_trading_capital")),
            ("Used broker and reserved margin","used_margin_including_unresolved",capital.get("used_margin_including_unresolved")),
            ("Available margin budget","available_margin_budget",capital.get("available_margin_budget")),
            ("Margin utilization","margin_utilization_percent",capital.get("margin_utilization_percent")),
            ("Open stop risk","aggregate_open_stop_risk",capital.get("aggregate_open_stop_risk")),
            ("Remaining stop-risk capacity","remaining_aggregate_stop_risk",capital.get("remaining_aggregate_stop_risk")),
        )
        cards_html += "".join(f'<div class="card"><dt>{escape(title)}</dt><dd>{escape(display_value(field, value, capital))}</dd></div>'
                              for title,field,value in capital_cards)
    currency = escape(data["currency"])
    charts = {
        "equity-chart": [dict(color=color, values=chart_points(data["snapshots"], "time_utc", key))
                         for key, color in (("equity", "--green"), ("balance", "--blue"))],
        "net-chart": [dict(color="--green", values=chart_points(data["daily"], "broker_date", "cumulative_net"))],
    }
    charts_json = get_json(charts).replace("<", r"\u003c")
    headings = {"strategy": "By strategy", "symbol": "By instrument", "session": "By session", "regime": "By regime"}
    groups_html = "".join(f'<section id="{field}"><h2>{title}</h2>{html_table(title, GROUP_COLUMNS, data["groups"][field])}</section>'
                          for field, title in headings.items())
    source = 'Headway-Demo broker observations' if data["source"] == "headway_demo" else 'Synthetic fixture. No broker observations.'
    health = data.get("monitoring",{})
    if health:
        progress = data["calendar_progress"] or {}
        if health["no_send"]:
            source += " | NO-SEND rehearsal. Trading performance unmeasured."
        if health["stopped"]:
            source += " | STOP latched."
        if health["stopped"]:
            progress = progress | {"status":"stopped"}
        source += f" | {progress.get('count')} counted days, {progress.get('status')}. "
        source += f"Open positions {health['positions']}, pending {health['pending']}."
        if (health["missing_sources"] or health["stale_symbols"] or health.get("unmapped_symbols") or
                health["missing_current_broker_date"] or data["dataset_stale"]):
            source += " | Missing or stale observations. Activity unknown. " + str(health)
    unresolved = html_table("Unresolved observations", (("position_id", "Position"), ("symbol", "Instrument"), ("reason", "Reason")), data["unresolved"])
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TRB1 Forward Demo Performance</title><style>{CSS}</style></head><body><main>
<header><h1>TRB1 Forward Demo Performance</h1><p class="notice">{escape(source)}</p>
<p class="meta">Run {escape(data['run_id'])} · {currency} · As of {escape(data['as_of_utc'].isoformat(timespec='seconds'))}</p></header>
<nav aria-label="Report sections"><a href="#daily">Daily net</a><a href="#capital">Capital and margin</a><a href="#strategy">Strategies</a><a href="#symbol">Instruments</a>
<a href="#session">Sessions</a><a href="#decisions">Decisions</a><a href="#execution">Execution errors</a><a href="#trades">Positions</a></nav>
<dl class="cards">{cards_html}</dl>
<section id="capital"><h2>Capital and margin allocation</h2>
<p class="section-copy muted">Broker-reported open-position margin and pending-order margin reservations are shown separately from the local unresolved request reservation. Existing visible orders are not re-added using OrderCalcMargin. These values describe current account state, not trading capital deposited into a separate account.</p>
{html_table('Capital and margin allocation',(('name','Measure'),('value','Value'),('basis','Basis')),[
dict(name='Current account balance',value=capital.get('balance') if capital else None,basis='Headway account snapshot'),
dict(name='Current account equity',value=capital.get('equity') if capital else None,basis='Headway account snapshot'),
dict(name='Trading capital budget',value=capital.get('allocated_trading_capital') if capital else None,basis='10% of current equity'),
dict(name='Broker margin: open positions',value=capital.get('broker_open_margin') if capital else None,basis='ACCOUNT_MARGIN'),
dict(name='Broker margin: pending orders',value=capital.get('broker_pending_order_margin') if capital else None,basis='ACCOUNT_MARGIN_INITIAL'),
dict(name='Local unresolved request reservation',value=capital.get('unresolved_local_request_reservation') if capital else None,basis='Only while broker result is unreconciled'),
dict(name='Maximum margin budget',value=capital.get('margin_cap') if capital else None,basis='10% of current equity'),
dict(name='Margin budget available',value=capital.get('available_margin_budget') if capital else None,basis='Minimum of cap remainder and free margin'),
dict(name='Buffered open stop risk',value=capital.get('aggregate_open_stop_risk') if capital else None,basis='OrderCalcProfit with registered cost reserves'),
dict(name='Remaining portfolio risk',value=(max(0,capital.get('aggregate_stop_risk_cap',0)-capital.get('aggregate_open_stop_risk',0)) if capital else None),basis='0.50% of current equity'),
])}</section>
<div class="charts"><div class="panel"><h3>Account equity and balance</h3>
<canvas id="equity-chart" role="img" aria-label="Observed account equity and balance in {currency}"></canvas>
<ul><li><span class="line"></span>Equity</li><li><span class="line balance"></span>Balance</li></ul></div>
<div class="panel"><h3>Cumulative net profit</h3><canvas id="net-chart" role="img" aria-label="Cumulative net profit in {currency}"></canvas></div></div>
<p class="section-copy muted">Equity and balance use account snapshots. Drawdown is observed peak to trough across those snapshots. Net expectancy uses realized net P&amp;L divided by each position's recorded initial cash risk. By-strategy and by-instrument raw percentages use each group’s net cash P&amp;L divided by the first captured starting equity, so the FX and metals allocations can be compared on both cash and risk-normalized bases. Each table gives its measured R count.</p>
<section id="daily"><h2>Daily net profit</h2><p class="section-copy muted">{escape(data['daily_basis'])}. Raw daily and cumulative percentages use the first captured starting balance. Blank net indicates no attributed cash observation for the date.</p>
{html_table('Daily net profit', DAILY_COLUMNS, data['daily'])}</section>
{groups_html}
<section id="decisions"><h2>Missed and rejected opportunities</h2><p class="section-copy muted">The counts describe recorded decisions. Missed includes competition, occupancy and expiry. The Shadow category describes eligibility observations only and contributes no P&amp;L.</p>
{html_table('Entry decisions', DECISION_COLUMNS, data['decision_counts'])}<p><a href="decisions.csv">Download all entry decisions</a></p></section>
<section id="execution"><h2>Execution and recovery errors</h2>{html_table('Execution and recovery errors', ERROR_COLUMNS, data['error_counts'])}
<details><summary>Unresolved observations</summary>{unresolved}</details></section>
<section id="trades"><h2>Closed positions</h2><p class="section-copy muted">Up to 250 recent records are shown. Full data includes spread, slippage, MFE, MAE and planned reward to risk.</p>
{html_table('Closed positions', TRADE_COLUMNS, data['trades'][-250:])}<p><a href="trades.csv">Download all closed positions</a> · <a href="account.csv">Download full account snapshots</a></p></section>
<script id="chart-data" type="application/json">{charts_json}</script><script>{CHART_SCRIPT}</script></main></body></html>'''


def write_report(directory, data):
    directory.mkdir(parents=True, exist_ok=True)
    atomic_write(directory / "index.html", render_html(data))
    atomic_write(directory / "summary.json", get_json({k: v for k, v in data.items() if k not in {"trades", "snapshots", "decisions", "errors"}}) + "\n")
    for name, rows, fields in (
        ("trades", data["trades"], [key for key, _ in TRADE_COLUMNS] + ["broker_date", "volume", "side"]),
        ("account", data["snapshots"], [key for key, _ in SNAPSHOT_COLUMNS]),
        ("daily", data["daily"], [key for key, _ in DAILY_COLUMNS]),
        ("decisions", data["decisions"], ["timestamp_utc", "broker_date", "symbol", "strategy", "session", "regime", "side",
                "status", "decision", "reason", "setup_id", "event_id"]),
        ("errors", data["errors"], ["timestamp_utc", "broker_date", "symbol", "category", "code"]),
    ):
        atomic_write(directory / f"{name}.csv", csv_text(rows, fields))
    return directory / "index.html"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--synthetic", action="store_true", help="Render the built-in, offline synthetic fixture.")
    mode.add_argument("--input", type=Path, help="Read a reconciled actual Headway-Demo dataset after release.")
    parser.add_argument("--approved-plan", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.synthetic and args.approved_plan is not None:
        parser.error("The synthetic mode accepts no approval or outcome input files.")
    if args.input and args.approved_plan is None:
        parser.error("Actual reporting requires the privately approved forward plan.")
    try:
        data = build_dataset(example_dataset(), "synthetic") if args.synthetic else read_actual(
            args.input, args.approved_plan, datetime.now(timezone.utc))
        print(write_report(args.output, data))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(2, f"Report blocked: {error}\n")


if __name__ == "__main__":
    main()
