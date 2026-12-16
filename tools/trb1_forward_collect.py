"""Reconcile approved, post-holdout Headway-Demo outcomes by exact broker identity."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from trb1_forward_plan import (EXPERIMENT_EARLIEST_START, REPLACEMENT_HOLDOUT_END,
                               REPLACEMENT_HOLDOUT_START, SERVER, monitoring_plan, run_magics, utc)


STRATEGIES = frozenset((
    "ORB", "Momentum", "Retest", "Continuation", "FVG", "OrderBlock", "OTE", "SweepMSS",
    "SilverBullet", "IFVG", "Breaker", "PowerOfThree", "SMT", "Judas", "TurtleSoup",
    "MMBM", "MMSM", "BPR", "VolumeImbalance", "RejectionBlock", "MitigationBlock",
))
JOURNAL_REQUIRED = {
    "event", "time", "symbol", "magic", "setup", "strategy", "direction", "regime",
    "status", "entry", "stop", "target", "position", "order", "session_id", "qualification",
    "decision_msc", "decision_bid", "decision_ask", "slippage_points", "planned_entry", "initial_risk",
    "opened_msc", "closed_msc", "mfe_r", "mae_r", "observations", "exit_reason",
}
TELEMETRY_REQUIRED = {
    "utc_epoch", "kind", "status", "symbol", "magic", "strategy", "regime", "side", "session_slot",
    "origin_broker_epoch", "position_id", "balance", "equity",
}
CASH = ("commission", "swap", "fee")
VOLUME_EPS = Decimal("0.00000001")


class CollectionError(ValueError):
    """An ineligible, unreconciled or ambiguous input."""


def require_collection_date(now, plan=None):
    if now.tzinfo is None or now < EXPERIMENT_EARLIEST_START or \
            REPLACEMENT_HOLDOUT_START <= now < REPLACEMENT_HOLDOUT_END:
        raise CollectionError("Outcome collection is outside the approved exploratory window or inside the replacement sealed holdout.")
    if plan is not None and not utc(plan["start_utc"]) <= now < utc(plan["end_utc"]):
        raise CollectionError("Outcome collection is outside the exact approved experiment dates.")


def stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds")


def decimal(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise CollectionError("A required monetary, price or volume value is unavailable.") from error
    if not result.is_finite() or abs(result) > Decimal("1e30"):
        raise CollectionError("A broker or journal value is out of bounds.")
    return result


def positive(value):
    n = decimal(value)
    if n <= 0:
        raise CollectionError("A required price or volume is nonpositive.")
    return n


def identifier(value):
    result = str(value)
    if not re.fullmatch(r"[1-9][0-9]{0,19}", result) or int(result) >= 2**64:
        raise CollectionError("An exact broker identifier is unavailable.")
    return result


def optional_id(value):
    return None if value in (0, "0", "", None) else identifier(value)


@dataclass(frozen=True)
class Clock:
    start: datetime
    end: datetime
    observed: datetime
    offsets: dict[str, int]

    def contains(self, when):
        return self.start <= when < self.end and when <= self.observed

    def broker(self, wall):
        day = wall.date().isoformat()
        if day not in self.offsets:
            raise CollectionError("An observed broker event has no approved clock mapping.")
        when = wall - timedelta(minutes=self.offsets[day])
        if not self.contains(when):
            raise CollectionError("A broker event is outside the observable approved window.")
        return when, day

    def milliseconds(self, epoch):
        return self.broker(datetime.fromtimestamp(int(epoch) / 1000, timezone.utc))

    def utc_day(self, when):
        if not self.contains(when):
            return None
        matches = [day for day, offset in self.offsets.items()
                   if (when + timedelta(minutes=offset)).date().isoformat() == day]
        return matches[0] if len(matches) == 1 else None


def frozen_journal_name(symbol, magic, login, run):
    """Derive the frozen ORB_EA.mq5 chart namespace without scanning other files."""
    first, second = 2166136261, 5381
    for byte in f"{SERVER}|{symbol}|{login}|{magic}".encode("ascii"):
        first = ((first ^ byte) * 16777619) & 0xFFFFFFFF
        second = (second * 33 + byte) & 0xFFFFFFFF
    return f"TRB1_O{first:08X}{second:08X}.v33_{run}.csv"


def csv_rows(path, expected):
    if not path.is_file() or not path.stat().st_size:
        return
    # MQL writes ASCII-compatible FILE_ANSI records while open. Ignore a
    # writer's incomplete final line and revisit it on the next refresh.
    with path.open(encoding="cp1252", newline="") as stream:
        header = stream.readline()
        columns = next(csv.reader([header], delimiter=";")) if header else []
        if len(columns) != len(set(columns)) or not expected.issubset(columns):
            raise CollectionError(f"Unrecognized journal schema for {path.name}.")
        for line in stream:
            if not line.endswith(("\n", "\r")):
                break
            row = next(csv.reader([line], delimiter=";"))
            if len(row) != len(columns):
                raise CollectionError(f"Truncated or malformed record in {path.name}.")
            yield dict(zip(columns, row))


def verify_scope(row, symbol, magic):
    if row["symbol"] != symbol or row["magic"] != str(magic):
        raise CollectionError("A journal contains an identity from outside its run and instrument.")


def event_key(row):
    source = json.dumps(row, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(source.encode()).hexdigest()


def journal_decision(row, when):
    valid_session = row["session_id"] in ("A", "B") or (
        row["strategy"] == "SilverBullet" and row["session_id"] == "SilverBullet")
    if row["strategy"] not in STRATEGIES or row["direction"] not in ("1", "-1") or not valid_session:
        raise CollectionError("A native signal lacks an attributable strategy, direction or session.")
    return dict(timestamp_utc=stamp(when), model=row["strategy"], symbol=row["symbol"],
                session=row["session_id"], regime=row["regime"], side="long" if row["direction"] == "1" else "short",
                status=row["status"], setup_id=identifier(row["setup"]), event_id=event_key(row),
                qualification=row["qualification"], method=row.get("method"), reason=row["status"])


def read_native(files, plan, clock):
    native = dict(decisions={}, equity={}, errors={}, closes={}, candidate_orders={}, observed_positions={})
    native["missing"] = []
    native["stale"] = []
    native["unmapped"] = set()
    for symbol, magic in run_magics(plan["run_id"]).items():
        journal = files / frozen_journal_name(symbol, magic, plan["demo_login"], plan["run_id"])
        ledger = files / f"TRB1Forward_{plan['run_id']}_{symbol}.csv"
        for source in (journal,ledger):
            if not source.is_file() or not source.stat().st_size:
                native["missing"].append(source.name)
        latest = None
        for row in csv_rows(journal, JOURNAL_REQUIRED):
            verify_scope(row, symbol, magic)
            event = row["event"]
            if event not in {"signal", "closed", "pending_result", "pending_cancel_request"}:
                continue
            wall = datetime.strptime(row["time"], "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
            try:
                when, _ = clock.broker(wall)
            except CollectionError:
                native["unmapped"].add(symbol)
                if event == "closed":
                    native["observed_positions"][identifier(row["position"])] = (symbol, magic, "closed_event_outside_window")
                continue
            if event == "signal":
                native["decisions"][event_key(row)] = journal_decision(row, when)
                order = optional_id(row["order"])
                if row["qualification"] == "Active" and order:
                    native["candidate_orders"].setdefault(order, []).append(row)
            if event in {"pending_result", "pending_cancel_request"} and row["qualification"] == "Active":
                event_id = event_key(row)
                native["decisions"][event_id] = journal_decision(row, when) | dict(
                    status=event, reason=row["status"], event_id=event_id)
                if optional_id(row["order"]):
                    native["candidate_orders"].setdefault(row["order"], []).append(row)
            if event == "closed" and row["qualification"] == "Active" and row["status"] == "realized":
                position = identifier(row["position"])
                native["closes"].setdefault(position, {})[event_key(row)] = row
        for row in csv_rows(ledger, TELEMETRY_REQUIRED):
            verify_scope(row, symbol, magic)
            when = datetime.fromtimestamp(int(row["utc_epoch"]), timezone.utc)
            if when <= clock.observed:
                latest = when if latest is None else max(latest,when)
            day = clock.utc_day(when)
            if row["kind"] in {"deal", "broker_deal"} and day:
                position = optional_id(row["position_id"])
                if position:
                    native["observed_positions"][position] = (symbol, magic, "deal_observed")
            if not day:
                if clock.contains(when):
                    native["unmapped"].add(symbol)
                continue
            key = event_key(row)
            if row["kind"] == "equity" and symbol == "EURUSD":
                native["equity"][key] = dict(timestamp_utc=stamp(when), broker_date=day,
                                             equity=float(decimal(row["equity"])), balance=float(decimal(row["balance"])))
            if (row["kind"] in {"error", "recovery_error", "protection_error"} or
                    row["kind"] == "health" and row["status"].startswith("forward_") or
                    row["kind"] == "broker" and row["status"] not in {"10008", "10009", "10010", "10025"}):
                native["errors"][key] = dict(timestamp_utc=stamp(when), symbol=symbol, status=row["status"],
                                              category=row["kind"], event_id=key)
            if row["kind"] == "formation":
                if row["strategy"] not in STRATEGIES:
                    raise CollectionError("Unknown formation strategy in the forward journal.")
                origin = identifier(row["origin_broker_epoch"])
                session = int(row["session_slot"])
                silver_session = row["strategy"] == "SilverBullet" and session in (2, 3, 4)
                if not (0 <= session <= 3 or silver_session) or row["side"] not in ("1", "-1"):
                    raise CollectionError("Unknown formation session or side in the forward journal.")
                native["decisions"][key] = dict(timestamp_utc=stamp(when), symbol=symbol, model=row["strategy"],
                    session=("SilverBullet" if silver_session else "A" if session < 2 else "B"),
                    regime=row["regime"], side="long" if row["side"] == "1" else "short",
                    status="formation_detected", setup_id=origin, event_id=key)
        if latest is None or clock.observed-latest > timedelta(seconds=120):
            native["stale"].append(symbol)
    return native


def historical_order(mt5, ticket, symbol, magic):
    rows = mt5.history_orders_get(ticket=int(ticket))
    if not rows or len(rows) != 1:
        raise CollectionError("The exact opening order is unavailable or ambiguous.")
    row = rows[0]
    if identifier(row.ticket) != ticket or row.symbol != symbol or row.magic != magic:
        raise CollectionError("The broker order disagrees with the native order identity.")
    return row


def prices_match(one, other):
    return abs(one - other) <= max(abs(one), abs(other), Decimal(1)) * Decimal("0.000000000001")


def quote_columns(tick):
    return int(tick["time_msc"]), positive(tick["bid"]), positive(tick["ask"])


def excursions(mt5, symbol, clock, decision, opening_msc, closing_msc, entry, stop, side):
    """Measure executable-side path excursions only after validating the raw tick clock."""
    if not decision or not 0 < closing_msc-opening_msc <= 86_400_000 or side * (entry-stop) <= 0:
        return None, None, 0
    try:
        benchmark = int(decision["decision_msc"])
        bid, ask = positive(decision["decision_bid"]), positive(decision["decision_ask"])
        if not 0 < benchmark <= opening_msc or ask < bid:
            return None, None, 0
        first_second, last_second = (opening_msc+999)//1000, closing_msc//1000
        anchor = benchmark//1000
        # The approved per-day clock conversion protects the holdout even if the
        # local bridge rejects the terminal's native millisecond timestamps.
        for endpoint in (anchor*1000, (anchor+1)*1000, first_second*1000, last_second*1000):
            clock.milliseconds(endpoint)
        anchor_ticks = mt5.copy_ticks_range(symbol, anchor, anchor+1, mt5.COPY_TICKS_INFO)
        if anchor_ticks is None or not any(int(tick["time_msc"]) == benchmark and
                prices_match(positive(tick["bid"]), bid) and prices_match(positive(tick["ask"]), ask)
                for tick in anchor_ticks):
            return None, None, 0
        mfe = mae = Decimal(0)
        count = 0
        previous = opening_msc
        risk = abs(entry-stop)
        for first in range(first_second,last_second+1,900):
            last = min(first+899,last_second)
            ticks = mt5.copy_ticks_range(symbol, first, last, mt5.COPY_TICKS_INFO)
            if ticks is None:
                return None, None, 0
            for tick in ticks:
                when, tick_bid, tick_ask = quote_columns(tick)
                if (not first*1000 <= when <= last*1000+999 or when < previous or when > closing_msc or
                        tick_ask < tick_bid or when-previous > (5000 if not count else 60_000)):
                    return None, None, 0
                move = side * ((tick_bid if side == 1 else tick_ask) - entry) / risk
                mfe, mae = max(mfe, move), min(mae, move)
                previous = when
                count += 1
        if count and closing_msc-previous <= 5000:
            return mfe, mae, count
    except (CollectionError, KeyError, IndexError, TypeError, ValueError, OverflowError):
        pass
    return None, None, 0


def reconcile_position(mt5, row, clock, active, points, decisions=()):
    position, ticket = identifier(row["position"]), identifier(row["order"])
    symbol, magic = row["symbol"], int(row["magic"])
    if position in active:
        raise CollectionError("This position still has live broker volume.")
    valid_session = row["session_id"] in ("A", "B") or (
        row["strategy"] == "SilverBullet" and row["session_id"] == "SilverBullet")
    if row["strategy"] not in STRATEGIES or not valid_session or row["direction"] not in ("1", "-1"):
        raise CollectionError("The closed ledger lacks a valid strategy, session or direction.")
    side = int(row["direction"])
    order = historical_order(mt5, ticket, symbol, magic)
    if identifier(order.position_id) != position:
        raise CollectionError("The opening order belongs to another position.")
    comment = re.fullmatch(r"ORB\|.*\|V([1-9][0-9]*)", order.comment)
    if not comment or comment[1] != identifier(row["setup"]):
        raise CollectionError("The broker opening order does not retain the exact native setup identity.")
    stop, target = positive(order.sl), positive(order.tp)
    if not prices_match(stop, positive(row["stop"])) or not prices_match(target, positive(row["target"])):
        raise CollectionError("Original broker SL or TP disagrees with the native setup.")
    deals = mt5.history_deals_get(position=int(position))
    if not deals:
        raise CollectionError("Exact-position broker deal history is unavailable.")
    expected_in = mt5.DEAL_TYPE_BUY if side == 1 else mt5.DEAL_TYPE_SELL
    expected_out = mt5.DEAL_TYPE_SELL if side == 1 else mt5.DEAL_TYPE_BUY
    protective = {getattr(mt5, name) for name in ("DEAL_REASON_SL", "DEAL_REASON_TP")}
    incoming, outgoing, cash = [], [], []
    seen = set()
    for deal in sorted(deals, key=lambda item: (item.time_msc, item.ticket)):
        deal_id = identifier(deal.ticket)
        if deal_id in seen or identifier(deal.position_id) != position or deal.symbol != symbol:
            raise CollectionError("Broker history contains a duplicate or foreign exact-position deal.")
        seen.add(deal_id)
        when, broker_date = clock.milliseconds(deal.time_msc)
        if (deal.entry == mt5.DEAL_ENTRY_IN and deal.type == expected_in and
                deal.magic == magic and identifier(deal.order) == ticket):
            incoming.append(deal)
        elif (deal.entry == mt5.DEAL_ENTRY_OUT and deal.type == expected_out and
              (deal.magic == magic or deal.magic == 0 and deal.reason in protective)):
            if not incoming:
                raise CollectionError("An exit preceded the exact opening attribution.")
            outgoing.append(deal)
        else:
            raise CollectionError("A deal has unsupported cashflow, direction, ownership or execution semantics.")
        positive(deal.volume)
        positive(deal.price)
        terms = {key: decimal(getattr(deal, key, None)) for key in CASH}
        gross = decimal(deal.profit)
        cash.append(dict(deal_id=deal_id, position_id=position, timestamp_utc=stamp(when), broker_date=broker_date,
                         gross=gross, net=gross + sum(terms.values()), **terms))
    if not incoming or not outgoing:
        raise CollectionError("This position has no complete opening and closing deal pair.")
    if any(deal.time_msc > outgoing[0].time_msc for deal in incoming):
        raise CollectionError("Position history overlaps entry and exit fills.")
    in_volume = sum(positive(item.volume) for item in incoming)
    out_volume = sum(positive(item.volume) for item in outgoing)
    if abs(in_volume - out_volume) > VOLUME_EPS or abs(in_volume - positive(row["volume"])) > VOLUME_EPS:
        raise CollectionError("Broker entry, exit and native closed volumes do not reconcile.")
    if int(row["opened_msc"]) != incoming[0].time_msc or int(row["closed_msc"]) != outgoing[-1].time_msc:
        raise CollectionError("Broker and native position timestamps disagree. Verify the source clock.")
    entry = sum(positive(item.price) * positive(item.volume) for item in incoming) / in_volume
    exit_price = sum(positive(item.price) * positive(item.volume) for item in outgoing) / out_volume
    if side * (entry - stop) <= 0:
        raise CollectionError("Actual entry has no valid protection distance.")
    context = [item for item in decisions if item["event"] == "signal" and all(
        item[key] == row[key] for key in ("symbol", "magic", "setup", "strategy", "direction", "session_id"))]
    decision = context[0] if len({(item["decision_msc"], item["decision_bid"], item["decision_ask"])
                                  for item in context}) == 1 else None
    spread_points = None
    spread_price = None
    point = points.get(symbol)
    if decision is not None:
        bid, ask = decimal(decision["decision_bid"]), decimal(decision["decision_ask"])
        if ask >= bid > 0:
            spread_price = ask - bid
            if point is not None:
                spread_points = spread_price / point
    mfe, mae, samples = excursions(mt5, symbol, clock, decision, incoming[0].time_msc, outgoing[-1].time_msc,
                                   entry, stop, side)
    risk = decimal(row["initial_risk"])
    planned_entry = decimal(row["planned_entry"])
    reward = side * (target - planned_entry) / (side * (planned_entry - stop)) if side * (planned_entry - stop) > 0 else None
    total = {key: sum(item[key] for item in cash) for key in ("gross", *CASH, "net")}
    trade = dict(position_id=position, opening_order_id=ticket, model=row["strategy"], symbol=symbol,
                 session=row["session_id"], regime=row["regime"], side="long" if side == 1 else "short",
                 opened_utc=cash[0]["timestamp_utc"], closed_utc=cash[-1]["timestamp_utc"], broker_date=cash[-1]["broker_date"],
                 volume=in_volume, initial_risk=risk if risk > 0 else None, planned_reward_r=reward if reward is not None and reward > 0 else None,
                 mfe_r=mfe, mae_r=mae, excursion_quote_count=samples,
                 spread_points=spread_points, decision_spread_price=spread_price,
                 slippage_points=decimal(row["slippage_points"]) if planned_entry > 0 else None,
                 entry_price=entry, exit_price=exit_price, initial_sl=stop, initial_tp=target, exit_reason=row["exit_reason"], **total)
    return trade, cash


def aggregate(files, plan, mt5, account, observed, plan_sha256):
    rows, progress = [], None
    journal_path = plan.get("_calendar_journal")
    offsets = dict(plan.get("broker_utc_offsets_minutes", {}))
    if journal_path is not None:
        from trb1_calendar import validate_journal, verified_calendar
        rows = list(validate_journal(Path(journal_path)))
        offsets, progress = verified_calendar(rows, plan, plan_sha256, observed)
        latest = Path(journal_path).with_name("calendar_authorization.json")
        if plan.get("_control_directory") and (not latest.is_file() or
                json.loads(latest.read_bytes()) != rows[-1]):
            raise CollectionError("Calendar head missing, truncated or inconsistent.")
    clock = Clock(utc(plan["start_utc"]), utc(plan["end_utc"]), observed, offsets)
    native = read_native(files, plan, clock)
    magics = run_magics(plan["run_id"])
    # Use the exact MT5 connection supplied by the collector.  Calling the
    # maintenance module's global account_inventory() here could silently
    # inspect a different terminal/account than the one being reconciled.
    all_positions = mt5.positions_get()
    all_pending = mt5.orders_get()
    if plan.get("_rehearsal") and (all_positions or all_pending or native["closes"] or native["candidate_orders"]):
        raise CollectionError("No-send monitoring refuses exposure or history requests.")
    if all_positions is None or all_pending is None:
        raise CollectionError("Connected account exposure inventory is unavailable.")
    from trb1_forward_control import capital_margin_snapshot,verify_owned_inventory
    verify_owned_inventory(all_positions,all_pending,magics,account.equity)
    control_directory=plan.get("_control_directory")
    capital=capital_margin_snapshot(account,all_positions,all_pending,plan,plan_sha256,
                                    Path(control_directory) if control_directory else Path(files))
    open_positions = mt5.positions_get()
    if open_positions is None or open_positions != all_positions or mt5.orders_get() != all_pending:
        raise CollectionError("Live position inventory is unavailable. Reconciliation cannot establish closure.")
    active = {identifier(item.identifier) for item in open_positions}
    points = {symbol: positive(info["point"]) for symbol, info in plan.get("instrument_contracts", {}).items()
              if symbol in magics and isinstance(info, dict) and info.get("point") is not None}
    trades, cash_deals, unresolved = [], [], []
    completed = set()
    for position, ledgers in sorted(native["closes"].items(), key=lambda item: int(item[0])):
        if len(ledgers) != 1:
            unresolved.append(dict(position_id=position, reason="Conflicting native closed-position attribution."))
            continue
        row = next(iter(ledgers.values()))
        try:
            trade, cash = reconcile_position(mt5, row, clock, active, points,
                                             native["candidate_orders"].get(row["order"], ()))
        except CollectionError as error:
            unresolved.append(dict(position_id=position, symbol=row["symbol"], reason=str(error)))
        else:
            trades.append(trade)
            cash_deals.extend(cash)
            completed.add(position)
    observed_positions = dict(native["observed_positions"])
    for position in open_positions:
        if magics.get(position.symbol) == position.magic:
            observed_positions[identifier(position.identifier)] = (position.symbol, position.magic, "still_open")
    for order, decisions in native["candidate_orders"].items():
        first = decisions[0]
        candidates = {(item["symbol"], item["magic"], item["setup"]) for item in decisions}
        if len(candidates) != 1:
            unresolved.append(dict(order_id=order, reason="Conflicting native order attribution."))
            continue
        try:
            history = historical_order(mt5, order, first["symbol"], int(first["magic"]))
        except CollectionError as error:
            unresolved.append(dict(order_id=order, symbol=first["symbol"], reason=str(error)))
            continue
        position = optional_id(history.position_id)
        if position:
            observed_positions.setdefault(position, (first["symbol"], int(first["magic"]), "accepted_order"))
        else:
            status = getattr(history, "state", None)
            unfilled = {getattr(mt5, key, None) for key in ("ORDER_STATE_CANCELED", "ORDER_STATE_EXPIRED", "ORDER_STATE_REJECTED")}
            unfilled.discard(None)
            if status not in unfilled:
                unresolved.append(dict(order_id=order, symbol=first["symbol"], reason="Accepted order has no observed position or verified unfilled termination."))
    incomplete = {item["position_id"] for item in unresolved if "position_id" in item}
    for position, (symbol, _, state) in sorted(observed_positions.items()):
        if position not in completed and position not in incomplete:
            unresolved.append(dict(position_id=position, symbol=symbol, reason=f"{state}: no complete in-window native closing receipt."))
    equity = {}
    inconsistent = set()
    for row in native["equity"].values():
        tick = row["timestamp_utc"]
        if tick in equity and equity[tick] != row:
            inconsistent.add(tick)
        equity[tick] = row
    for tick in inconsistent:
        del equity[tick]
        native["errors"][tick] = dict(timestamp_utc=tick, symbol="EURUSD", status="conflicting_account_snapshot",
                                     category="collection")
    observed_day = clock.utc_day(observed)
    if observed_day:
        equity[stamp(observed)] = dict(timestamp_utc=stamp(observed),broker_date=observed_day,
                                       equity=account.equity,balance=account.balance)
    stopped = bool(control_directory and (Path(control_directory)/"STOP").exists())
    return dict(schema_version=1, source="headway_demo", run_id=plan["run_id"], currency=account.currency,
                approval_sha256=plan_sha256, start_utc=stamp(clock.start), end_utc=stamp(clock.end),
                as_of_utc=stamp(observed), broker_dates=sorted(offsets), calendar_decisions=rows,
                calendar_progress=progress, demo_login=plan["demo_login"],server=SERVER,
                monitoring=dict(no_send=bool(plan.get("_rehearsal")), stopped=stopped,
                                positions=len(all_positions),pending=len(all_pending),
                                missing_sources=native["missing"],stale_symbols=native["stale"],
                                unmapped_symbols=sorted(native["unmapped"]),
                                missing_current_broker_date=not observed_day),
                capital_snapshot=capital,
                account_snapshots=list(equity.values()),
                trades=trades, cash_deals=cash_deals, decisions=list(native["decisions"].values()),
                errors=list(native["errors"].values()), unresolved=unresolved)


def matching_processes(path, psutil):
    found = []
    for process in psutil.process_iter(["pid", "name", "exe", "create_time"]):
        try:
            name, exe = process.info["name"], process.info["exe"]
            if name and name.casefold() == "terminal64.exe" and exe and Path(exe).resolve() == path:
                found.append((process.info["pid"], process.info["create_time"]))
        except (OSError, psutil.AccessDenied, psutil.NoSuchProcess):
            continue
    return found


class ReadOnlyBroker:
    reads = frozenset(("positions_get", "orders_get", "history_orders_get", "history_deals_get", "copy_ticks_range"))

    def __init__(self, mt5, verify, common=None, no_send=False):
        self.common = common
        self.no_send = no_send
        self._calls = {name:getattr(mt5,name) for name in self.reads
                       if hasattr(mt5,name) and (not no_send or name in {"positions_get","orders_get"})}
        self._constants = {k:getattr(mt5,k) for k in dir(mt5)
                           if k.startswith(("DEAL_", "ORDER_STATE_", "COPY_TICKS_")) and k.isupper()}
        self._verify = verify

    def __getattr__(self, name):
        if name in self._constants:
            return self._constants[name]
        if name not in self._calls:
            raise AttributeError(name)

        def read(*args, **kwargs):
            self._verify()
            result = self._calls[name](*args, **kwargs)
            self._verify()
            return result

        return read


@contextmanager
def connect(terminal, data, plan, mt5, psutil):
    executable = terminal.resolve(strict=True)
    if executable.name.casefold() != "terminal64.exe":
        raise CollectionError("Expected the experiment installation's existing terminal64.exe.")
    existing = matching_processes(executable, psutil)
    if len(existing) != 1:
        raise CollectionError("A unique already-running approved MT5 installation is required.")
    if not mt5.initialize(path=str(executable), timeout=2500):
        raise CollectionError("Cannot attach the read-only bridge to the approved experiment terminal.")
    try:
        common = (data.parent/"Common").resolve(strict=True)
        def verify():
            info, account = mt5.terminal_info(), mt5.account_info()
            if (not info or not account or not info.connected or account.server != SERVER or
                    account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO or account.login != plan["demo_login"] or
                    account.margin_mode != mt5.ACCOUNT_MARGIN_MODE_RETAIL_HEDGING or
                    account.currency!="USD" or (plan.get("_rehearsal") and info.trade_allowed) or
                    Path(plan["terminal_data_path"]).resolve(strict=True)!=data or
                    Path(info.commondata_path).resolve(strict=True)!=common or
                    Path(info.path).resolve() != executable.parent or Path(info.data_path).resolve() != data or
                    matching_processes(executable, psutil) != existing):
                raise CollectionError("The existing terminal, exact demo identity or approved data directory changed.")
            return account

        account = verify()
        yield ReadOnlyBroker(mt5, verify, common, plan.get("_rehearsal",False)), account
        verify()
    finally:
        mt5.shutdown()


def write_dataset(path, dataset):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(dataset, stream, default=float, allow_nan=False, ensure_ascii=False)
            stream.write("\n")
        except (OSError, ValueError, TypeError):
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-plan", required=True, type=Path)
    parser.add_argument("--terminal", required=True, type=Path)
    parser.add_argument("--data-directory", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        now = datetime.now(timezone.utc)
        now = now.replace(microsecond=now.microsecond//1000*1000)
        require_collection_date(now)  # Generic gate before opening the private plan.
        plan, digest = monitoring_plan(args.approved_plan)
        require_collection_date(now, plan)
        if args.output.resolve() == args.approved_plan.resolve():
            raise CollectionError("The output cannot replace the approved plan.")
        data = args.data_directory.resolve(strict=True)
        if Path(plan["terminal_data_path"]).resolve(strict=True) != data:
            raise CollectionError("The data directory must match the exact approved terminal path.")
        if args.output.resolve().is_relative_to(data):
            raise CollectionError("Keep exported reports outside the terminal's data directory.")
        import MetaTrader5 as mt5
        import psutil

        with connect(args.terminal, data, plan, mt5, psutil) as (broker, account):
            calendar_journal = broker.common/"Files"/("TRB1Rehearsal" if plan.get("_rehearsal") else "TRB1Forward")/plan["run_id"]/"calendar_journal.jsonl"
            if args.output.resolve().is_relative_to(broker.common):
                raise CollectionError("Output may not replace MT5 controls.")
            plan["_calendar_journal"] = calendar_journal
            plan["_control_directory"] = calendar_journal.parent
            dataset = aggregate(data / "MQL5" / "Files", plan, broker, account, now, digest)
            if plan.get("_rehearsal") and (broker.positions_get() != () or broker.orders_get() != ()):
                raise CollectionError("Read-only account changed during monitoring.")
        write_dataset(args.output, dataset)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        parser.exit(2, f"Forward collection refused: {error}\n")


if __name__ == "__main__":
    main()
