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
    "version": "headway-rolling-calendar-v2",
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
    run = data.get("run_id", "")
    if run == "trb1fd-20261216T0400":
        raise ValueError("The failed attended enrollment is permanently retired.")
    if start.time() != datetime.min.time() or re.fullmatch(r"trb1fd-\d{8}T\d{4}", run):
        if (start.second or start.microsecond or run != start.strftime("trb1fd-%Y%m%dT%H%M")
                or data["start_utc"] != start.strftime("%Y-%m-%dT%H:%M:00Z")
                or data.get("status") not in ("artifact_generation_approved", "approved")
                or (data["status"] == "approved" and not data.get("artifact_manifest_sha256"))):
            raise ValueError("Intraday enrollment requires the exact reviewed start, run and two-stage artifact binding.")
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
    if any(k.startswith("_") for k in data) or str(data.get("run_id")).startswith("nosend-"):
        raise ValueError("Internal identity fields and rehearsal namespaces cannot be approved.")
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
    proof = sha256(raw).hexdigest()
    artifact_fields = {
        "artifact_generation_plan_path", "artifact_generation_plan_sha256",
        "artifact_manifest_path", "artifact_manifest_sha256",
        "artifact_binary_path", "artifact_binary_sha256", "artifact_preset_sha256s",
    }
    if artifact_fields.intersection(data):
        if not artifact_fields.issubset(data):
            raise ValueError("A final activation plan must bind the complete generated artifact and all five presets.")
        _validate_artifact_activation_binding(data)
        # The EA embeds the generation-plan digest. A separate final approval
        # binds the exact artifact and is still required for this supervisor to
        # issue that digest as a short-lived runtime lease.
        data = data | {"_lease_approval_sha256": data["artifact_generation_plan_sha256"],
                       "_final_approval_sha256": proof}
    return data, proof


def runtime_identity(plan, proof):
    """Only a validated binding maps the final record to the installed EA token."""
    if not isinstance(proof,str) or not re.fullmatch("[0-9a-f]{64}", proof):
        raise ValueError("Invalid final record digest.")
    token = plan.get("_lease_approval_sha256")
    if (not isinstance(token,str) or token != plan.get("artifact_generation_plan_sha256")
            or not re.fullmatch("[0-9a-f]{64}", token) or token == proof
            or plan.get("_final_approval_sha256") != proof):
        raise ValueError("Missing or inconsistent two-stage EA identity.")
    return token


def _validate_prepared_candidate(data):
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
        raise ValueError("The candidate must retain the explicit rolling-calendar evidence gate.")
    run_magics(data.get("run_id"))
    start = utc(data["start_utc"])
    if start < EXPERIMENT_EARLIEST_START:
        raise ValueError("Candidate start is earlier than the approved immediate-start scope.")
    validate_calendar_plan(data)
    if data.get("broker_dates") not in (None, []) or data.get("broker_utc_offsets_minutes") not in (None, {}):
        raise ValueError("Rolling calendar candidates must not pin guessed future dates or offsets.")


def _validate_artifact_activation_binding(data):
    """At final approval, verify that all supplied files match the reviewed package."""
    paths = ("artifact_generation_plan_path", "artifact_manifest_path", "artifact_binary_path")
    resolved = {}
    for name in paths:
        value = data.get(name)
        if not isinstance(value, str) or not PureWindowsPath(value).is_absolute():
            raise ValueError("Final activation artifact paths must be absolute local paths.")
        resolved[name] = Path(value)
    generation_path = resolved["artifact_generation_plan_path"]
    manifest_path = resolved["artifact_manifest_path"]
    binary_path = resolved["artifact_binary_path"]
    try:
        generation_raw = generation_path.read_bytes()
        manifest_raw = manifest_path.read_bytes()
        manifest = json.loads(manifest_raw)
        generation = json.loads(generation_raw)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError("The generation plan or reviewed build manifest is unavailable.") from error
    expected_generation = data["artifact_generation_plan_sha256"]
    expected_manifest = data["artifact_manifest_sha256"]
    expected_binary = data["artifact_binary_sha256"]
    for value in (expected_generation, expected_manifest, expected_binary):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError("Final activation artifact bindings must be SHA-256 digests.")
    if sha256(generation_raw).hexdigest() != expected_generation:
        raise ValueError("The generation-only approval plan changed after artifact generation.")
    if artifact_generation_candidate(generation_path)[1] != expected_generation:
        raise ValueError("Generation authorization changed during verification.")
    if sha256(manifest_raw).hexdigest() != expected_manifest:
        raise ValueError("The build manifest differs from the exact hash receiving final approval.")
    if sha256(binary_path.read_bytes()).hexdigest() != expected_binary:
        raise ValueError("The EA binary differs from the exact hash receiving final approval.")
    detached = manifest_path.with_name("manifest.sha256")
    if not detached.is_file() or detached.read_text(encoding="ascii").strip() != f"{expected_manifest}  manifest.json":
        raise ValueError("The detached manifest checksum does not match the reviewed manifest.")
    file_hashes = manifest.get("sha256", {})
    if (manifest.get("armed") is not False or manifest.get("runtime_activation_authorized") is not False or
            manifest.get("approval_sha256")!=expected_generation or manifest.get("no_send_diagnostics") is not False or
            manifest.get("execution_authorized") is not True or
            manifest.get("profile") != "execution_capable_pending_final_activation" or
            manifest.get("artifact_generation_authorized") is not True or
            manifest.get("final_activation_required") is not True or
            manifest.get("artifact_generation_plan_sha256") != expected_generation or
            manifest.get("artifact_generation_approval_sha256") != generation.get("artifact_generation_approval_sha256") or
            manifest.get("run_id") != data.get("run_id") or
            manifest.get("start_utc") != data.get("start_utc") or
            manifest.get("end_utc") != data.get("end_utc") or
            manifest.get("symbols") != list(SYMBOLS) or
            manifest.get("eligible_broker_days") != ELIGIBLE_BROKER_DAYS or
            manifest.get("maximum_duration_calendar_days") != MAX_EXPERIMENT_DURATION_DAYS or
            manifest.get("calendar_policy") != data.get("calendar_policy") or
            manifest.get("capital_risk_config_sha256") != data.get("capital_risk_config_sha256") or
            manifest.get("execution_cost_reserve") != data.get("execution_cost_reserve") or
            file_hashes.get("artifact_generation_plan.json") != expected_generation or
            file_hashes.get("ORB_TRB1_Forward_Demo.ex5") != expected_binary):
        raise ValueError("The manifest does not describe this run-bound, execution-capable pending-activation artifact.")
    binding = manifest.get("calendar_policy_binding", {})
    safety = manifest.get("safety_limits", {})
    cadence = manifest.get("opportunity_cadence", {})
    routing = manifest.get("routing_treatment", {})
    if (binding.get("binding_sha256") != data.get("calendar_policy_binding_sha256") or
            safety.get("per_trade_percent_by_symbol") != data["risk_limits"]["per_trade_percent_by_symbol"] or
            safety.get("dynamic_trading_capital_percent") != data["risk_limits"]["capital_allocation_percent"] or
            safety.get("maximum_aggregate_margin_percent") != data["risk_limits"]["maximum_aggregate_margin_percent"] or
            safety.get("aggregate_open_percent") != data["risk_limits"]["aggregate_open_percent"] or
            safety.get("daily_loss_percent") != data["risk_limits"]["daily_loss_percent"] or
            safety.get("maximum_peak_equity_drawdown_percent") != data["safety_limits"]["max_drawdown_percent"] or
            safety.get("maximum_consecutive_losses") != data["safety_limits"]["max_consecutive_losses"] or
            safety.get("broker_expiration") != "ORDER_TIME_DAY" or
            cadence.get("max_trades_per_session") != 0 or cadence.get("signal_timeframe") != "M5" or
            cadence.get("max_simultaneous_positions_or_pending") != 3 or
            routing.get("enabled") is not True or
            routing.get("independent_models") != ["FVG", "OTE", "BPR", "SilverBullet"]):
        raise ValueError("The final artifact manifest has a calendar, risk, cadence, or routing mismatch.")
    generation_fields = ("schema_version", "server", "demo_login", "terminal_data_path", "run_id",
                         "start_utc", "end_utc", "absolute_deadline_utc", "calendar_policy",
                         "calendar_policy_binding_sha256", "capital_risk_config_sha256", "symbols",
                         "risk_limits", "execution_cost_reserve", "safety_limits")
    if generation.get("status") != "artifact_generation_approved" or any(
            generation.get(key) != data.get(key) for key in generation_fields):
        raise ValueError("The final order approval does not match the exact generation-only account and risk plan.")
    expected_presets = {symbol: file_hashes.get(f"presets/{symbol}.set") for symbol in SYMBOLS}
    if (data.get("artifact_preset_sha256s") != expected_presets or
            any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
                for value in expected_presets.values())):
        raise ValueError("Final activation must approve the exact hash of each of the five symbol presets.")
    for symbol, expected in expected_presets.items():
        preset = manifest_path.parent/"presets"/f"{symbol}.set"
        if not preset.is_file() or sha256(preset.read_bytes()).hexdigest()!=expected:
            raise ValueError("Reviewed preset file missing or changed.")
    for name in ("trb1_forward_control.py","trb1_forward_plan.py","trb1_forward_collect.py",
                 "trb1_forward_report.py","trb1_calendar.py","trb1_notices.py"):
        if file_hashes.get("tools/"+name)!=sha256((ROOT/"tools"/name).read_bytes()).hexdigest():
            raise ValueError("Reviewed runtime component changed: "+name)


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
    _validate_prepared_candidate(data)
    return data, sha256(raw).hexdigest()


def artifact_generation_candidate(path):
    """Validate a separate generation-approved plan without order authority."""
    raw = path.read_bytes()
    data = json.loads(raw)
    if (str(data.get("run_id")).startswith("nosend-") or any(k.startswith("_") for k in data) or
            data.get("schema_version") != 3 or data.get("status") != "artifact_generation_approved" or
            data.get("authorize_demo_orders") is not False or
            data.get("authorize_outcome_access") is not False or
            data.get("exclusive_account_confirmed") is not False or data.get("server") != SERVER or
            type(data.get("demo_login")) is not int or not 0 < data["demo_login"] < 2**63 or
            not isinstance(data.get("terminal_data_path"), str) or
            not PureWindowsPath(data["terminal_data_path"]).is_absolute() or
            not isinstance(data.get("artifact_generation_reference"), str) or
            not data["artifact_generation_reference"].strip() or
            not isinstance(data.get("artifact_generation_approval_sha256"), str) or
            not re.fullmatch(r"[0-9a-f]{64}", data["artifact_generation_approval_sha256"]) or
            not isinstance(data.get("artifact_generation_approval_path"), str) or
            not PureWindowsPath(data["artifact_generation_approval_path"]).is_absolute() or
            data.get("artifact_generation_scope") != "compile_and_isolated_validation_only"):
        raise ValueError("A generation-only approval plan is required; it cannot authorize orders or outcomes.")
    try:
        authorization_raw=Path(data["artifact_generation_approval_path"]).read_bytes()
    except OSError as error:
        raise ValueError("The referenced generation-only user approval text is unavailable.") from error
    if sha256(authorization_raw).hexdigest()!=data["artifact_generation_approval_sha256"]:
        raise ValueError("The generation-only approval text hash does not match the plan.")
    _validate_prepared_candidate(data)
    return data, sha256(raw).hexdigest()

def monitoring_plan(path):
    """Read a final approval or a disarmed rehearsal. Never used by activation."""
    if json.loads(path.read_bytes()).get("status") != "prepared_not_approved":
        return approval(path)
    plan, token = disarmed_candidate(path)
    if not re.fullmatch(r"nosend-[a-f0-9]{12}",plan["run_id"]) or any(k.startswith("_") for k in plan):
        raise ValueError("Only the reserved no-send namespace may use the rehearsal bridge.")
    receipt = sha256(("TRB1-no-send-monitor-v1:"+token).encode()).hexdigest()
    return plan | {"_rehearsal":True, "_lease_approval_sha256":token,
                   "_final_approval_sha256":receipt,"artifact_generation_plan_sha256":token}, receipt
