"""Frozen identities and approval validation shared by the isolated forward tools."""

from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import re

ROOT = Path(__file__).resolve().parents[1]
STRATEGY = "5852791155e9cce8bacf000d6c4400b8589b5fe5"
ENGINE = "036fc6ca9c54915ea3eb4f2812acb15688c53d0b"
HANDOVER = "2bb93009d3c90c8ae82d2ceb7bdd66761cd8763f"
SYMBOLS = ("EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "XAGUSD")
EXPERIMENT_EARLIEST_START = datetime(2026, 12, 9, 22, tzinfo=timezone.utc)
REPLACEMENT_HOLDOUT_START = datetime(2028, 3, 1, tzinfo=timezone.utc)
REPLACEMENT_HOLDOUT_END = datetime(2028, 9, 1, tzinfo=timezone.utc)
SERVER = "Headway-Demo"
TRADE_RISK_PERCENT = {
    "EURUSD": 0.10,
    "GBPUSD": 0.10,
    "USDJPY": 0.10,
    "XAUUSD": 0.40,
    "XAGUSD": 0.40,
}
PORTFOLIO_RISK_PERCENT = 0.50
DAILY_LOSS_PERCENT = 1.00
MAX_SPREAD_POINTS_BY_SYMBOL = {
    "EURUSD": 40,
    "GBPUSD": 40,
    "USDJPY": 40,
    "XAUUSD": 85,
    "XAGUSD": 45,
}
RISK = (PORTFOLIO_RISK_PERCENT, DAILY_LOSS_PERCENT)
EXECUTION_COST_RESERVE = {
    "maximum_adverse_deviation_points": 20,
    "additional_adverse_stop_spread_reserve": "max of observed full spread and configured symbol spread ceiling",
    "configured_max_spread_points_by_symbol": MAX_SPREAD_POINTS_BY_SYMBOL,
    "round_trip_commission_usd_per_lot": 3.00,
    "account_currency": "USD",
}
SAFETY = (5.00, 3)
KNOWN_FULL_CLOSE_DATES = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 3, 26)}


def utc(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() != timedelta(0):
        raise ValueError("Expected an explicit UTC timestamp.")
    return parsed.astimezone(timezone.utc)


def run_magics(run):
    if not isinstance(run, str) or not re.fullmatch(r"[A-Za-z0-9_-]{4,24}", run):
        raise ValueError("Run ID requires 4–24 ASCII letters, numbers, underscores or hyphens.")
    prefix = 420000000 + int(sha256(run.encode()).hexdigest()[:6], 16) * 5
    return {symbol: prefix + index for index, symbol in enumerate(SYMBOLS)}


def approval(path):
    """Validate an operator-held approval record. This never supplies consent itself."""
    raw = path.read_bytes()
    data = json.loads(raw)
    if (data.get("schema_version") != 2 or data.get("status") != "approved" or
            data.get("authorize_demo_orders") is not True or data.get("authorize_outcome_access") is not True or
            data.get("exclusive_account_confirmed") is not True or data.get("server") != SERVER or
            type(data.get("demo_login")) is not int or not 0 < data["demo_login"] < 2**63 or
            not isinstance(data.get("terminal_data_path"), str) or
            not PureWindowsPath(data["terminal_data_path"]).is_absolute() or
            not isinstance(data.get("approval_reference"), str) or not data["approval_reference"].strip()):
        raise ValueError("A complete, exact Headway-Demo approval and isolation record is required.")
    if data.get("symbols") != list(SYMBOLS) or data.get("risk_limits") != {
            "per_trade_percent_by_symbol": TRADE_RISK_PERCENT,
            "aggregate_open_percent": PORTFOLIO_RISK_PERCENT,
            "daily_loss_percent": DAILY_LOSS_PERCENT} or data.get("execution_cost_reserve") != EXECUTION_COST_RESERVE:
        raise ValueError("The approved symbol-specific 0.10/0.40 percent limits, shared 0.50/1.00 percent limits, and cost reserve must be exact.")
    if data.get("safety_limits") != {"max_drawdown_percent": SAFETY[0],
                                      "max_consecutive_losses": SAFETY[1]}:
        raise ValueError("The 5.00 percent peak-equity drawdown and three-loss safety limits must be exact.")
    run_magics(data.get("run_id"))
    start, end = utc(data["start_utc"]), utc(data["end_utc"])
    if (start < EXPERIMENT_EARLIEST_START or not start < end or
            not timedelta(89) <= end - start <= timedelta(180) or
            start < REPLACEMENT_HOLDOUT_END and end > REPLACEMENT_HOLDOUT_START):
        raise ValueError("Window must use the approved immediate-start scope, last 90 trading days, and avoid the replacement holdout.")
    days = data.get("broker_dates")
    offsets = data.get("broker_utc_offsets_minutes")
    if not isinstance(days, list) or any(type(d) is not str for d in days) or len(days) != 90 or sorted(set(days)) != days:
        raise ValueError("Pin exactly 90 distinct, ascending broker trading dates.")
    if not isinstance(offsets, dict) or set(offsets) != set(days) or any(type(v) is not int or not -720 <= v <= 840 for v in offsets.values()):
        raise ValueError("Each trading date requires a documented broker-to-UTC clock offset.")
    for day in days:
        calendar = date.fromisoformat(day)
        if (calendar.isoformat() != day or calendar.weekday() >= 5 or calendar in KNOWN_FULL_CLOSE_DATES or
                REPLACEMENT_HOLDOUT_START.date() <= calendar < REPLACEMENT_HOLDOUT_END.date()):
            raise ValueError("Use broker weekdays outside the replacement sealed holdout.")
        midnight = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(minutes=offsets[day])
        if midnight + timedelta(days=1) <= start or midnight >= end:
            raise ValueError("A broker trading date does not intersect the approved UTC window.")
    return data, sha256(raw).hexdigest()


def disarmed_candidate(path):
    """Validate an account-bound preparation plan that cannot authorize orders."""
    raw = path.read_bytes()
    data = json.loads(raw)
    if (data.get("schema_version") != 2 or data.get("status") != "prepared_not_approved" or
            data.get("authorize_demo_orders") is not False or
            data.get("authorize_outcome_access") is not False or
            data.get("exclusive_account_confirmed") is not False or data.get("server") != SERVER or
            type(data.get("demo_login")) is not int or not 0 < data["demo_login"] < 2**63 or
            not isinstance(data.get("terminal_data_path"), str) or
            not PureWindowsPath(data["terminal_data_path"]).is_absolute() or
            not isinstance(data.get("candidate_reference"), str) or not data["candidate_reference"].strip()):
        raise ValueError("A non-authorizing exact demo candidate plan is required.")
    if data.get("symbols") != list(SYMBOLS) or data.get("risk_limits") != {
            "per_trade_percent_by_symbol": TRADE_RISK_PERCENT,
            "aggregate_open_percent": PORTFOLIO_RISK_PERCENT,
            "daily_loss_percent": DAILY_LOSS_PERCENT} or data.get("execution_cost_reserve") != EXECUTION_COST_RESERVE:
        raise ValueError("The exact symbol-specific 0.10/0.40 percent limits, shared 0.50/1.00 percent limits, and cost reserve are required.")
    if data.get("safety_limits") != {"max_drawdown_percent": SAFETY[0],
                                      "max_consecutive_losses": SAFETY[1]}:
        raise ValueError("The 5.00 percent peak-equity drawdown and three-loss stops must be exact.")
    if data.get("calendar_verified") is not False or data.get("calendar_status") != "provisional_unverified_headway_2026_2027":
        raise ValueError("The disarmed candidate must retain the explicit unverified-calendar gate.")
    run_magics(data.get("run_id"))
    start, end = utc(data["start_utc"]), utc(data["end_utc"])
    if (start < EXPERIMENT_EARLIEST_START or not start < end or
            not timedelta(89) <= end - start <= timedelta(180) or
            start < REPLACEMENT_HOLDOUT_END and end > REPLACEMENT_HOLDOUT_START):
        raise ValueError("Candidate dates must fit the immediate 90-day scope and avoid the replacement sealed holdout.")
    days = data.get("broker_dates")
    offsets = data.get("broker_utc_offsets_minutes")
    if not isinstance(days, list) or any(type(d) is not str for d in days) or len(days) != 90 or sorted(set(days)) != days:
        raise ValueError("Candidate requires exactly 90 distinct ascending dates.")
    if not isinstance(offsets, dict) or set(offsets) != set(days) or any(
            type(v) is not int or not -720 <= v <= 840 for v in offsets.values()):
        raise ValueError("Candidate requires a provisional UTC offset for each date.")
    for day in days:
        calendar = date.fromisoformat(day)
        if (calendar.isoformat() != day or calendar.weekday() >= 5 or calendar in KNOWN_FULL_CLOSE_DATES or
                REPLACEMENT_HOLDOUT_START.date() <= calendar < REPLACEMENT_HOLDOUT_END.date()):
            raise ValueError("Candidate dates must be weekdays outside known full closures and the sealed holdout.")
        midnight = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(minutes=offsets[day])
        if midnight + timedelta(days=1) <= start or midnight >= end:
            raise ValueError("A candidate date does not intersect the UTC window.")
    return data, sha256(raw).hexdigest()
