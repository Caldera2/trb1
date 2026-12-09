"""Frozen identities and approval validation shared by the isolated forward tools."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path, PureWindowsPath
import re
from hashlib import sha256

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
CAPITAL_ALLOCATION_PERCENT = 10.00
MAX_MARGIN_UTILIZATION_PERCENT = 10.00
MAX_EXPERIMENT_DURATION_DAYS = 180
ELIGIBLE_BROKER_DAYS = 90
CALENDAR_POLICY = {
    "version": "headway-rolling-calendar-v1",
    "eligible_broker_days": 90,
    "maximum_duration_calendar_days": 180,
    "unknown_weekdays": "counted_entries_blocked",
    "exclusion": "confirmed_official_broker_wide_full_closure_only",
    "day_30_review_after_counted_days": 30,
    "day_60_review_after_counted_days": 60,
    "clock_skew_tolerance_seconds": 90,
    "daily_lease_ttl_seconds": 15,
    "official_notice_max_age_hours": 24,
    "official_notice_poll_seconds": 300,
    "closure_proof": "official_all_symbols_and_all_registered_windows",
    "entry_calendar_evidence": "five_symbol_sessions_and_nonempty_eligible_window_symbols",
    "calendar_journal": "sha256_hash_chain_v1",
}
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


def policy_bindings():
    from trb1_calendar import policy_binding

    calendar = policy_binding(ROOT)
    risk_path = ROOT / "checks" / "forward_demo" / "CAPITAL_RISK_CONFIG.json"
    return calendar, sha256(risk_path.read_bytes()).hexdigest()


def validate_calendar_plan(data):
    calendar, risk_hash = policy_bindings()
    if (data.get("calendar_policy") != CALENDAR_POLICY or
            data.get("calendar_policy_binding_sha256") != calendar["binding_sha256"]):
        raise ValueError("The rolling calendar policy version and source hashes must be exact.")
    if data.get("capital_risk_config_sha256") != risk_hash:
        raise ValueError("The capital/risk configuration hash must match the approved source.")
    start, end = utc(data["start_utc"]), utc(data["end_utc"])
    if start.time() != datetime.min.time():
        raise ValueError("Pin the experiment start at 00:00 UTC so the first broker day is not a partial enrollment day.")
    if start < REPLACEMENT_HOLDOUT_END and end > REPLACEMENT_HOLDOUT_START:
        raise ValueError("The experiment window overlaps the replacement sealed holdout.")
    if (end-start != timedelta(days=MAX_EXPERIMENT_DURATION_DAYS) or
            data.get("absolute_deadline_utc") != data.get("end_utc")):
        raise ValueError("Pin the exact 180-calendar-day absolute deadline before activation.")
    return calendar, risk_hash


def approval(path):
    """Validate an operator-held approval record. This never supplies consent itself."""
    raw = path.read_bytes()
    data = json.loads(raw)
    if (data.get("schema_version") != 3 or data.get("status") != "approved" or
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
            "daily_loss_percent": DAILY_LOSS_PERCENT,
            "capital_allocation_percent": CAPITAL_ALLOCATION_PERCENT,
            "maximum_aggregate_margin_percent": MAX_MARGIN_UTILIZATION_PERCENT} or data.get("execution_cost_reserve") != EXECUTION_COST_RESERVE:
        raise ValueError("The approved capital/margin budgets, symbol-specific 0.10/0.40 percent limits, shared 0.50/1.00 percent limits, and cost reserve must be exact.")
    if data.get("safety_limits") != {"max_drawdown_percent": SAFETY[0],
                                      "max_consecutive_losses": SAFETY[1]}:
        raise ValueError("The 5.00 percent peak-equity drawdown and three-loss safety limits must be exact.")
    run_magics(data.get("run_id"))
    start, end = utc(data["start_utc"]), utc(data["end_utc"])
    if start < EXPERIMENT_EARLIEST_START:
        raise ValueError("Window is earlier than the approved immediate-start scope.")
    validate_calendar_plan(data)
    return data, sha256(raw).hexdigest()


def disarmed_candidate(path):
    """Validate an account-bound preparation plan that cannot authorize orders."""
    raw = path.read_bytes()
    data = json.loads(raw)
    if (data.get("schema_version") != 3 or data.get("status") != "prepared_not_approved" or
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
            "daily_loss_percent": DAILY_LOSS_PERCENT,
            "capital_allocation_percent": CAPITAL_ALLOCATION_PERCENT,
            "maximum_aggregate_margin_percent": MAX_MARGIN_UTILIZATION_PERCENT} or data.get("execution_cost_reserve") != EXECUTION_COST_RESERVE:
        raise ValueError("The exact symbol-specific 0.10/0.40 percent limits, shared 0.50/1.00 percent limits, and cost reserve are required.")
    if data.get("safety_limits") != {"max_drawdown_percent": SAFETY[0],
                                      "max_consecutive_losses": SAFETY[1]}:
        raise ValueError("The 5.00 percent peak-equity drawdown and three-loss stops must be exact.")
    if data.get("calendar_verified") is not False or data.get("calendar_status") != "rolling_evidence_required":
        raise ValueError("The disarmed candidate must retain the explicit rolling-calendar evidence gate.")
    run_magics(data.get("run_id"))
    start = utc(data["start_utc"])
    if start < EXPERIMENT_EARLIEST_START:
        raise ValueError("Candidate start is earlier than the approved immediate-start scope.")
    validate_calendar_plan(data)
    if data.get("broker_dates") not in (None, []) or data.get("broker_utc_offsets_minutes") not in (None, {}):
        raise ValueError("Rolling calendar candidates must not pin guessed future dates or offsets.")
    return data, sha256(raw).hexdigest()
