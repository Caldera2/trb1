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
HOLDOUT_END = datetime(2027, 6, 1, tzinfo=timezone.utc)
SERVER = "Headway-Demo"
RISK = (0.10, 0.50, 1.00)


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
    if (data.get("schema_version") != 1 or data.get("status") != "approved" or
            data.get("authorize_demo_orders") is not True or data.get("authorize_outcome_access") is not True or
            data.get("exclusive_account_confirmed") is not True or data.get("server") != SERVER or
            type(data.get("demo_login")) is not int or not 0 < data["demo_login"] < 2**63 or
            not isinstance(data.get("terminal_data_path"), str) or
            not PureWindowsPath(data["terminal_data_path"]).is_absolute() or
            not isinstance(data.get("approval_reference"), str) or not data["approval_reference"].strip()):
        raise ValueError("A complete, exact Headway-Demo approval and isolation record is required.")
    if data.get("symbols") != list(SYMBOLS) or data.get("risk_limits") != {
            "per_trade_percent": RISK[0], "aggregate_open_percent": RISK[1], "daily_loss_percent": RISK[2]}:
        raise ValueError("The approved five-symbol scope and 0.10/0.50/1.00 percent risk ceilings must be exact.")
    run_magics(data.get("run_id"))
    start, end = utc(data["start_utc"]), utc(data["end_utc"])
    if start < HOLDOUT_END or not timedelta(89) <= end - start <= timedelta(180):
        raise ValueError("Window must start after the holdout and have a bounded 90-day calendar.")
    days = data.get("broker_dates")
    offsets = data.get("broker_utc_offsets_minutes")
    if not isinstance(days, list) or any(type(d) is not str for d in days) or len(days) != 90 or sorted(set(days)) != days:
        raise ValueError("Pin exactly 90 distinct, ascending broker trading dates.")
    if not isinstance(offsets, dict) or set(offsets) != set(days) or any(type(v) is not int or not -720 <= v <= 840 for v in offsets.values()):
        raise ValueError("Each trading date requires a documented broker-to-UTC clock offset.")
    for day in days:
        calendar = date.fromisoformat(day)
        if calendar.isoformat() != day or calendar.weekday() >= 5 or calendar < HOLDOUT_END.date():
            raise ValueError("Use post-holdout broker weekdays.")
        midnight = datetime.fromisoformat(day).replace(tzinfo=timezone.utc) - timedelta(minutes=offsets[day])
        if midnight + timedelta(days=1) <= start or midnight >= end:
            raise ValueError("A broker trading date does not intersect the approved UTC window.")
    return data, sha256(raw).hexdigest()
