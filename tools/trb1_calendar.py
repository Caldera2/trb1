"""Fail-closed rolling Headway calendar decisions for the forward-demo run.

This module validates operator-collected official calendar evidence and writes
an append-only, hash-chained decision journal. It never submits broker orders.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlparse

from trb1_forward_plan import SERVER, SYMBOLS, utc

from trb1_notices import INDEX, VERSION

POLICY_VERSION = "headway-rolling-calendar-v2"
TARGET_ELIGIBLE_DAYS = 90
MAX_DURATION_DAYS = 180
MAX_CLOCK_SKEW_SECONDS = 90
MAX_OFFICIAL_CHECK_AGE = timedelta(hours=24)
MAX_SESSION_SPEC_AGE = timedelta(days=7)
MAX_RUNTIME_LEASE_AGE_SECONDS = 15
SESSION_SPEC_SOURCES = frozenset({
    "MT5 SymbolInfoSessionQuote/SymbolInfoSessionTrade",
    "MT5 Market Watch Specification dialog",
})
GENESIS = "0" * 64


class CalendarError(ValueError):
    """Missing, stale, conflicting, or unsupported calendar evidence."""


def canonical_hash(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def _time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, TypeError, ValueError) as error:
        raise CalendarError("A calendar evidence timestamp is invalid.") from error
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise CalendarError("Calendar evidence timestamps must be explicit UTC.")
    return parsed.astimezone(timezone.utc)


def policy_binding(root: Path) -> dict[str, str]:
    code = root / "tools" / "trb1_calendar.py"
    policy = root / "checks" / "forward_demo" / "CALENDAR_POLICY.md"
    if not code.is_file() or not policy.is_file():
        raise CalendarError("Calendar implementation or policy is missing.")
    code_hash = sha256(code.read_bytes()).hexdigest()
    notice_hash = sha256((root/"tools"/"trb1_notices.py").read_bytes()).hexdigest()
    policy_hash = sha256(policy.read_bytes()).hexdigest()
    return {
        "version": POLICY_VERSION,
        "implementation_sha256": code_hash, "notice_sha256": notice_hash,
        "policy_sha256": policy_hash,
        "binding_sha256": canonical_hash({
            "version": POLICY_VERSION,
            "implementation_sha256": code_hash, "notice_sha256": notice_hash,
            "policy_sha256": policy_hash,
        }),
    }


def official_headway_url(value: str) -> bool:
    try:
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        return parsed.scheme == "https" and (host == "hw.online" or host.endswith(".hw.online") or
                                             host == "hw.site" or host.endswith(".hw.site"))
    except (TypeError, ValueError):
        return False


def evaluate_day(evidence: dict, *, expected_run: str, expected_login: int,
                 approval_sha256: str, policy_sha256: str, now: datetime | None = None,
                 previous_confirmed_offset: int | None = None) -> dict:
    """Validate one day. Unknown dates remain counted, while entries fail closed."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    if not isinstance(evidence, dict):
        raise CalendarError("A calendar evidence object is required.")
    if (evidence.get("run_id") != expected_run or evidence.get("demo_login") != expected_login or
            evidence.get("server") != SERVER or evidence.get("approval_sha256") != approval_sha256 or
            evidence.get("policy_version") != POLICY_VERSION or
            evidence.get("policy_sha256") != policy_sha256):
        raise CalendarError("Calendar evidence does not match the exact run, account, and policy.")

    try:
        broker_day = date.fromisoformat(evidence["broker_date"])
        if broker_day.isoformat() != evidence["broker_date"]:
            raise ValueError
        offset = evidence["offset_minutes"]
        if type(offset) is not int or not -720 <= offset <= 840:
            raise ValueError
    except (KeyError, TypeError, ValueError) as error:
        raise CalendarError("The broker date or UTC offset is invalid.") from error

    blockers: list[str] = []
    offset_verified = False
    system_utc = _time(evidence.get("system_utc"))
    server_utc = _time(evidence.get("fresh_server_timestamp_utc"))
    if abs((system_utc - server_utc).total_seconds()) > MAX_CLOCK_SKEW_SECONDS:
        blockers.append("broker_timestamp_stale_or_unsynchronized")
    if abs((system_utc-now).total_seconds()) > MAX_CLOCK_SKEW_SECONDS:
        blockers.append("system_timestamp_stale")
    broker_wall = evidence.get("broker_server_wall_time")
    try:
        wall = datetime.fromisoformat(broker_wall)
        if wall.tzinfo is not None:
            raise ValueError
        measured = (wall - system_utc.replace(tzinfo=None)).total_seconds()
        if abs(measured - offset * 60) > MAX_CLOCK_SKEW_SECONDS:
            blockers.append("server_offset_disagrees_with_fresh_clock")
        else:
            offset_verified = True
    except (TypeError, ValueError):
        blockers.append("server_wall_clock_unavailable")

    ntp = evidence.get("ntp")
    if not isinstance(ntp, dict) or ntp.get("verified") is not True:
        blockers.append("system_clock_sync_unverified")
    try:
        ntp_source = str(ntp["source"]).strip()
        synced = _time(ntp["last_successful_sync_utc"])
        if not ntp_source or ntp_source.lower() in {"local cmos clock", "unsynchronized", "unknown"}:
            blockers.append("trusted_ntp_source_unverified")
        if not timedelta(0) <= now - synced <= MAX_OFFICIAL_CHECK_AGE:
            blockers.append("system_clock_sync_stale")
    except (KeyError, TypeError, CalendarError):
        if "system_clock_sync_unverified" not in blockers:
            blockers.append("system_clock_sync_unverified")

    notice = evidence.get("headway_notice_check")
    try:
        notice_url = notice["source_url"]
        retrieved = _time(notice["retrieved_utc"])
        notice_hash = notice["page_sha256"]
        status = notice["status"]
        if (notice_url != INDEX or notice.get("fingerprint_version") != VERSION or
                notice.get("verified") is not True or
                not re.fullmatch("[0-9a-f]{64}",notice.get("content_sha256","")) or
                not re.fullmatch("[0-9a-f]{64}",notice_hash) or status not in {"no_relevant_change", "notice_recorded"}):
            blockers.append("official_headway_notice_check_invalid")
        if not timedelta(0) <= now - retrieved <= MAX_OFFICIAL_CHECK_AGE:
            blockers.append("official_headway_notice_check_stale")
    except (KeyError, TypeError, CalendarError):
        blockers.append("official_headway_notice_check_missing")

    sessions = evidence.get("symbol_sessions")
    if not isinstance(sessions, dict) or set(sessions) != set(SYMBOLS):
        blockers.append("all_five_symbol_sessions_not_verified")
    else:
        for symbol in SYMBOLS:
            item = sessions[symbol]
            try:
                verified = _time(item["verified_utc"])
                if item.get("source") not in SESSION_SPEC_SOURCES:
                    raise CalendarError("unsupported session source")
                for key in ("quote_session_sha256", "trade_session_sha256"):
                    if not isinstance(item.get(key), str) or len(item[key]) != 64:
                        raise CalendarError("missing session fingerprint")
                if not timedelta(0) <= now - verified <= MAX_SESSION_SPEC_AGE:
                    blockers.append(f"{symbol}_session_spec_stale")
            except (KeyError, TypeError, CalendarError):
                blockers.append(f"{symbol}_session_spec_unverified")

    offset_notice = evidence.get("offset_change_notice")
    if previous_confirmed_offset is not None and offset != previous_confirmed_offset:
        try:
            if (not offset_notice.get("confirmed") or
                    not official_headway_url(offset_notice["source_url"]) or
                    len(offset_notice["source_sha256"]) != 64 or
                    offset_notice.get("broker_date") != broker_day.isoformat() or
                    _time(offset_notice["published_utc"]) > _time(offset_notice["retrieved_utc"]) or
                    _time(offset_notice["retrieved_utc"]) > now):
                blockers.append("offset_change_lacks_official_evidence")
            else:
                offset_verified = True
        except (AttributeError, KeyError, TypeError):
            blockers.append("offset_change_lacks_official_evidence")

    eligible_windows = evidence.get("eligible_window_symbols")
    if (not isinstance(eligible_windows, list) or not eligible_windows or
            any(symbol not in SYMBOLS for symbol in eligible_windows) or
            len(set(eligible_windows)) != len(eligible_windows)):
        blockers.append("eligible_strategy_window_not_verified")

    closure = evidence.get("broker_wide_full_closure")
    confirmed_closure = False
    if closure is not None:
        try:
            confirmed_closure = (
                closure.get("confirmed") is True and
                closure.get("broker_date") == broker_day.isoformat() and
                closure.get("eliminates_every_eligible_window") is True and
                eligible_windows == [] and
                set(closure.get("affected_symbols", [])) == set(SYMBOLS) and
                official_headway_url(closure["source_url"]) and
                len(closure["source_sha256"]) == 64 and
                _time(closure["published_utc"]) <= _time(closure["retrieved_utc"]) <= now
            )
        except (AttributeError, KeyError, TypeError, CalendarError):
            confirmed_closure = False
        if closure.get("confirmed") is True and not confirmed_closure:
            blockers.append("full_closure_claim_not_verified")

    # Unknown calendar details never make an unfavourable weekday disappear.
    counted = broker_day.weekday() < 5 and not confirmed_closure
    if broker_day.weekday() >= 5:
        blockers.append("weekend_no_broker_day")
    if confirmed_closure:
        blockers.append("official_broker_wide_full_closure")
    entry_allowed = not blockers
    return {
        "schema_version": 1,
        "policy_version": POLICY_VERSION,
        "broker_date": broker_day.isoformat(),
        "offset_minutes": offset,
        "counted_toward_90_day_objective": counted,
        "excluded_confirmed_full_closure": confirmed_closure,
        "entry_allowed": entry_allowed,
        "offset_verified": offset_verified,
        "eligible_window_symbols": eligible_windows if isinstance(eligible_windows, list) else [],
        "blockers": blockers,
        "source_url": notice.get("source_url") if isinstance(notice, dict) else None,
        "review_status": notice.get("status") if isinstance(notice,dict) else None,
        "notice_version": notice.get("fingerprint_version") if isinstance(notice,dict) else None,
        "notice_content_sha256": notice.get("content_sha256") if isinstance(notice,dict) else None,
        "article_raw_sha256": notice.get("article_raw_sha256") if isinstance(notice,dict) else None,
        "closure_evidence": closure if confirmed_closure else None,
        "offset_change_notice": offset_notice,
        "notice_page_sha256": notice.get("page_sha256") if isinstance(notice, dict) else None,
        "notice_retrieved_utc": notice.get("retrieved_utc") if isinstance(notice, dict) else None,
        "quote_session_hashes": {
            symbol: sessions[symbol].get("quote_session_sha256") for symbol in SYMBOLS
        } if isinstance(sessions, dict) and set(sessions) == set(SYMBOLS) else {},
        "session_spec_hashes": {
            symbol: sessions[symbol].get("trade_session_sha256")
            for symbol in SYMBOLS
        } if isinstance(sessions, dict) and set(sessions) == set(SYMBOLS) else {},
        "session_spec_verified_utc": {
            symbol: sessions[symbol].get("verified_utc")
            for symbol in SYMBOLS
        } if isinstance(sessions, dict) and set(sessions) == set(SYMBOLS) else {},
        "ntp_source": ntp.get("source") if isinstance(ntp, dict) else None,
        "ntp_verified": ntp.get("verified") is True if isinstance(ntp, dict) else False,
        "ntp_last_successful_sync_utc": ntp.get("last_successful_sync_utc") if isinstance(ntp, dict) else None,
        "system_utc": system_utc.isoformat(),
        "fresh_server_timestamp_utc": server_utc.isoformat(),
        "decided_utc": now.isoformat(),
        "run_id": expected_run,
        "demo_login": expected_login,
        "server": SERVER,
        "approval_sha256": approval_sha256,
        "policy_sha256": policy_sha256,
    }


def append_hash_chained(journal: Path, decision: dict) -> dict:
    journal.parent.mkdir(parents=True, exist_ok=True)
    previous = GENESIS
    if journal.exists():
        with journal.open("r", encoding="utf-8") as source:
            for line in source:
                if not line.strip():
                    continue
                row = json.loads(line)
                supplied = row.pop("record_sha256", None)
                if row.get("previous_sha256") != previous or supplied != canonical_hash(row):
                    raise CalendarError("Calendar journal chain is damaged; operator recovery is required.")
                previous = supplied
    row = dict(decision, previous_sha256=previous)
    row["record_sha256"] = canonical_hash(row)
    with journal.open("a", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n")
        output.flush()
        os.fsync(output.fileno())
    return row


def validate_journal(journal: Path) -> tuple[dict, ...]:
    previous = GENESIS
    rows = []
    if not journal.exists():
        return ()
    with journal.open("r", encoding="utf-8") as source:
        for line in source:
            if not line.strip():
                continue
            row = json.loads(line)
            supplied = row.pop("record_sha256", None)
            if row.get("previous_sha256") != previous or supplied != canonical_hash(row):
                raise CalendarError("Calendar journal chain is damaged.")
            row["record_sha256"] = supplied
            previous = supplied
            rows.append(row)
    return tuple(rows)


def write_runtime_lease(path: Path, *, run_id: str, login: int, approval_sha256: str,
                        policy_sha256: str, decision: dict, broker_date: str,
                        offset_minutes: int, now_epoch: int, symbol: str) -> None:
    if (not decision.get("entry_allowed") or decision.get("broker_date") != broker_date or
            decision.get("offset_minutes") != offset_minutes or symbol not in SYMBOLS or
            decision.get("run_id") != run_id or decision.get("demo_login") != login or
            decision.get("approval_sha256") != approval_sha256 or
            decision.get("policy_sha256") != policy_sha256):
        raise CalendarError("The current calendar decision cannot authorize this symbol.")
    content = "|".join((run_id, str(login), SERVER, approval_sha256, policy_sha256,
                        broker_date.replace("-", "."), str(offset_minutes), str(now_epoch),
                        symbol, decision["record_sha256"])) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="ascii", newline="\n", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        output.write(content)
        output.flush()
        os.fsync(output.fileno())
    os.replace(temporary, path)


def calendar_progress(*, start_utc: datetime, deadline_utc: datetime,
                              now: datetime, decisions: tuple[dict, ...] | list[dict]) -> dict:
    """Count all weekdays in the fixed window; only confirmed full closures are omitted."""
    start_utc = start_utc.astimezone(timezone.utc)
    deadline_utc = deadline_utc.astimezone(timezone.utc)
    now = now.astimezone(timezone.utc)
    if now < start_utc:
        return {"schema_version": 1, "counted_broker_days": [], "count": 0,
                "target": TARGET_ELIGIBLE_DAYS, "status": "not_started"}
    def broker_day(at):
        applicable = [r for r in decisions if r.get("offset_verified") and _time(r["decided_utc"]) <= at]
        initial = next((r for r in decisions if r.get("offset_verified")), {})
        offset = (applicable[-1] if applicable else initial).get("offset_minutes", 0)
        return (at + timedelta(minutes=offset)).date()
    through = broker_day(min(now, deadline_utc-timedelta(microseconds=1)))
    current = broker_day(start_utc)
    excluded = {row["broker_date"] for row in decisions
                if row.get("excluded_confirmed_full_closure") is True}
    counted = []
    while current <= through and len(counted) < TARGET_ELIGIBLE_DAYS:
        iso = current.isoformat()
        # In the absence of official all-market closure evidence, a weekday is
        # counted even when evidence, quotes, signals, or execution are absent.
        if current.weekday() < 5 and iso not in excluded:
            counted.append(iso)
        current += timedelta(days=1)
    completed = len(counted) >= TARGET_ELIGIBLE_DAYS
    expired = now >= deadline_utc
    state = "complete_90_days" if completed else ("deadline_incomplete" if expired else "in_progress")
    result = {
        "schema_version": 1,
        "counted_broker_days": counted,
        "confirmed_full_closure_exclusions": sorted(excluded),
        "count": len(counted),
        "target": TARGET_ELIGIBLE_DAYS,
        "day_30_review_due": len(counted) >= 30,
        "day_60_review_due": len(counted) >= 60,
        "absolute_deadline_utc": deadline_utc.isoformat(),
        "status": state,
        "updated_utc": now.isoformat(),
    }
    return result


def advance_calendar_progress(path: Path, **kwargs):
    result = calendar_progress(**kwargs)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        output.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n")
        output.flush()
        os.fsync(output.fileno())
    os.replace(temporary, path)
    return result


def verified_calendar(rows, plan, proof, observed):
    """Revalidate embedded journal rows, including chain and observed broker clock."""
    offsets, previous, prior, last_offset = {}, GENESIS, None, None
    if not rows:
        raise CalendarError("Missing rolling calendar journal.")
    start, end = utc(plan["start_utc"]), utc(plan["end_utc"])
    if end-start != timedelta(days=180) or plan["absolute_deadline_utc"] != plan["end_utc"]:
        raise CalendarError("Invalid calendar deadline.")
    excluded = {}
    for row in rows:
        body = dict(row)
        supplied = body.pop("record_sha256", None)
        if (body.get("previous_sha256") != previous or canonical_hash(body) != supplied or
                body.get("run_id") != plan["run_id"] or body.get("demo_login") != plan["demo_login"] or
                body.get("server") != SERVER or body.get("approval_sha256") != proof or
                body.get("policy_version") != POLICY_VERSION or
                body.get("policy_sha256") != plan["calendar_policy_binding_sha256"]):
            raise CalendarError("Calendar chain, identity or policy mismatch.")
        previous = supplied
        when = _time(row["decided_utc"])
        day, offset = row["broker_date"], row["offset_minutes"]
        if (when > observed or when >= end or (prior and when < prior) or
                (row["entry_allowed"] and abs((_time(row["fresh_server_timestamp_utc"])-
                                              _time(row["system_utc"])).total_seconds()) > MAX_CLOCK_SKEW_SECONDS) or
                type(offset) is not int or not -720 <= offset <= 840 or
                row.get("offset_verified") is not True or offsets.get(day,offset) != offset or
                abs((when-_time(row["system_utc"])).total_seconds()) > MAX_CLOCK_SKEW_SECONDS or
                (_time(row["system_utc"])+timedelta(minutes=offset)).date().isoformat() != day or
                (start+timedelta(minutes=offset)).date().isoformat() > day):
            raise CalendarError("Inconsistent rolling timestamp, offset or enrollment date.")
        if last_offset not in (None,offset):
            change = row.get("offset_change_notice") or {}
            if (change.get("confirmed") is not True or change.get("broker_date") != day or
                    not official_headway_url(change.get("source_url","")) or
                    len(change.get("source_sha256","")) != 64 or
                    not _time(change["published_utc"]) <= _time(change["retrieved_utc"]) <= when):
                raise CalendarError("Unverified offset transition.")
        closure = row.get("closure_evidence") or {}
        closed = bool(closure)
        if closed and (closure.get("confirmed") is not True or closure.get("broker_date") != day or
                       closure.get("eliminates_every_eligible_window") is not True or
                       set(closure.get("affected_symbols",[])) != set(SYMBOLS) or row["eligible_window_symbols"] or
                       not official_headway_url(closure["source_url"]) or len(closure["source_sha256"]) != 64 or
                       not _time(closure["published_utc"]) <= _time(closure["retrieved_utc"]) <= when):
            raise CalendarError("Invalid exclusion evidence.")
        counted = date.fromisoformat(day).weekday() < 5 and not closed
        if (row["counted_toward_90_day_objective"] is not counted or
                row["excluded_confirmed_full_closure"] is not closed or excluded.get(day,closed) != closed or
                row["entry_allowed"] is not (not row["blockers"]) or
                (row["entry_allowed"] and (not counted or row.get("notice_version") != VERSION or
                    row.get("review_status") not in {"notice_recorded","no_relevant_change"} or
                    row.get("source_url") != INDEX or not row.get("ntp_verified") or
                    not re.fullmatch("[0-9a-f]{64}",row.get("notice_content_sha256","")) or
                    not re.fullmatch("[0-9a-f]{64}",row.get("notice_page_sha256","")) or
                    not row["eligible_window_symbols"] or not set(row["eligible_window_symbols"])<=set(SYMBOLS) or
                    any(set(row[key])!=set(SYMBOLS) for key in ("session_spec_hashes","quote_session_hashes")) or
                    not timedelta(0) <= when-_time(row["notice_retrieved_utc"]) <= MAX_OFFICIAL_CHECK_AGE))):
            raise CalendarError("Inconsistent broker day classification.")
        excluded[day], offsets[day], prior, last_offset = closed, offset, when, offset
    return offsets, calendar_progress(start_utc=start,deadline_utc=end,now=observed,decisions=rows)
