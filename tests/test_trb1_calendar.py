from datetime import datetime, timedelta, timezone
from hashlib import sha256
import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trb1_calendar import (CalendarError, POLICY_VERSION, append_hash_chained,
                           advance_calendar_progress, evaluate_day,
                           validate_journal, write_runtime_lease)
from trb1_forward_plan import SERVER, SYMBOLS


class RollingCalendarTest(unittest.TestCase):
    def evidence(self, now, **updates):
        digest = lambda text: sha256(text.encode()).hexdigest()
        observed = now.isoformat().replace("+00:00", "Z")
        evidence = {
            "run_id": "test-run-01", "demo_login": 123456, "server": SERVER,
            "approval_sha256": "a" * 64, "policy_version": POLICY_VERSION,
            "policy_sha256": "b" * 64, "broker_date": "2026-12-09",
            "offset_minutes": 120, "system_utc": observed,
            "fresh_server_timestamp_utc": observed,
            "broker_server_wall_time": (now.replace(tzinfo=None) + timedelta(minutes=120)).isoformat(),
            "ntp": {"verified": True, "source": "time.windows.com", "last_successful_sync_utc":
                    (now-timedelta(hours=1)).isoformat().replace("+00:00", "Z")},
            "headway_notice_check": {
                "source_url": "https://hw.online/company-news/company/",
                "retrieved_utc": observed, "page_sha256": digest("notice-index"),
                "status": "no_relevant_change", "verified":True,
                "fingerprint_version":"headway-company-content-v1", "content_sha256":digest("content"),
            },
            "symbol_sessions": {
                symbol: {"source": "MT5 SymbolInfoSessionQuote/SymbolInfoSessionTrade",
                         "verified_utc": observed, "quote_session_sha256": digest(symbol+"q"),
                         "trade_session_sha256": digest(symbol+"t")}
                for symbol in SYMBOLS
            },
            "eligible_window_symbols": list(SYMBOLS),
        }
        evidence.update(updates)
        return evidence

    def test_unknown_calendar_day_is_counted_but_entries_fail_closed(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        evidence = self.evidence(now)
        evidence.pop("headway_notice_check")
        result = evaluate_day(evidence, expected_run="test-run-01", expected_login=123456,
            approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        self.assertTrue(result["counted_toward_90_day_objective"])
        self.assertFalse(result["entry_allowed"])
        self.assertIn("official_headway_notice_check_missing", result["blockers"])

    def test_complete_fresh_evidence_allows_calendar_gate(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        result = evaluate_day(self.evidence(now), expected_run="test-run-01",
            expected_login=123456, approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        self.assertTrue(result["counted_toward_90_day_objective"])
        self.assertTrue(result["entry_allowed"])
        self.assertEqual(result["offset_minutes"], 120)

    def test_fresh_read_only_mt5_specification_dialog_is_accepted_as_session_evidence(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        evidence = self.evidence(now)
        for item in evidence["symbol_sessions"].values():
            item["source"] = "MT5 Market Watch Specification dialog"
        result = evaluate_day(evidence, expected_run="test-run-01",
            expected_login=123456, approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        self.assertTrue(result["entry_allowed"])
        self.assertEqual(set(result["session_spec_hashes"]), set(SYMBOLS))

    def test_clock_skew_or_unannounced_offset_change_blocks_entries(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        evidence = self.evidence(now, offset_minutes=180)
        result = evaluate_day(evidence, expected_run="test-run-01",
            expected_login=123456, approval_sha256="a"*64, policy_sha256="b"*64,
            now=now, previous_confirmed_offset=120)
        self.assertFalse(result["entry_allowed"])
        self.assertIn("server_offset_disagrees_with_fresh_clock", result["blockers"])
        self.assertIn("offset_change_lacks_official_evidence", result["blockers"])
        self.assertFalse(result["offset_verified"])

    def test_recent_sync_timestamp_without_verified_windows_sync_blocks_entries(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        evidence = self.evidence(now)
        evidence["ntp"] = {"verified":False,"source":"time.windows.com",
                            "reason":"windows_time_service_unsynchronized"}
        result = evaluate_day(evidence, expected_run="test-run-01",
            expected_login=123456, approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        self.assertFalse(result["entry_allowed"])
        self.assertIn("system_clock_sync_unverified", result["blockers"])
        self.assertEqual(result["blockers"].count("system_clock_sync_unverified"),1)

    def test_offset_change_needs_dated_official_evidence_and_can_then_become_baseline(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        notice = {"confirmed": True, "broker_date": "2026-12-09",
                  "source_url": "https://hw.online/company-news/server-time/",
                  "source_sha256": sha256(b"server offset notice").hexdigest(),
                  "published_utc": "2026-12-09T08:00:00Z",
                  "retrieved_utc": "2026-12-09T11:00:00Z"}
        evidence = self.evidence(now, offset_minutes=180,
            broker_server_wall_time=(now.replace(tzinfo=None)+timedelta(minutes=180)).isoformat(),
            offset_change_notice=notice)
        result = evaluate_day(evidence, expected_run="test-run-01", expected_login=123456,
            approval_sha256="a"*64, policy_sha256="b"*64, now=now,
            previous_confirmed_offset=120)
        self.assertTrue(result["entry_allowed"])
        self.assertTrue(result["offset_verified"])

    def test_only_official_full_market_closure_excludes_a_day(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        closure = {"confirmed": True, "broker_date": "2026-12-09",
                   "eliminates_every_eligible_window": True,
                   "affected_symbols": list(SYMBOLS),
                   "source_url": "https://hw.online/company-news/holiday/",
                   "source_sha256": sha256(b"closure").hexdigest(),
                   "published_utc": "2026-12-08T10:00:00Z",
                   "retrieved_utc": "2026-12-09T11:00:00Z"}
        result = evaluate_day(self.evidence(now, broker_wide_full_closure=closure,
                                            eligible_window_symbols=[]),
            expected_run="test-run-01", expected_login=123456,
            approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        self.assertFalse(result["counted_toward_90_day_objective"])
        self.assertFalse(result["entry_allowed"])
        self.assertTrue(result["excluded_confirmed_full_closure"])

    def test_closure_claim_cannot_exclude_day_without_window_elimination_evidence(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        closure = {"confirmed": True, "broker_date": "2026-12-09",
                   "affected_symbols": list(SYMBOLS),
                   "source_url": "https://hw.online/company-news/holiday/",
                   "source_sha256": sha256(b"closure").hexdigest(),
                   "published_utc": "2026-12-08T10:00:00Z",
                   "retrieved_utc": "2026-12-09T11:00:00Z"}
        result = evaluate_day(self.evidence(now, broker_wide_full_closure=closure),
            expected_run="test-run-01", expected_login=123456,
            approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        self.assertTrue(result["counted_toward_90_day_objective"])
        self.assertFalse(result["excluded_confirmed_full_closure"])
        self.assertIn("full_closure_claim_not_verified", result["blockers"])

    def test_journal_is_append_only_hash_chained_and_tamper_evident(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        result = evaluate_day(self.evidence(now), expected_run="test-run-01",
            expected_login=123456, approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        with tempfile.TemporaryDirectory() as temp:
            journal = Path(temp) / "calendar.jsonl"
            first = append_hash_chained(journal, result)
            second = append_hash_chained(journal, result | {"broker_date": "2026-12-10"})
            rows = validate_journal(journal)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[-1]["previous_sha256"], first["record_sha256"])
            journal.write_text(journal.read_text().replace('"entry_allowed":true', '"entry_allowed":false', 1))
            with self.assertRaises(CalendarError):
                validate_journal(journal)

    def test_runtime_lease_binds_exact_run_date_symbol_and_policy(self):
        now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
        decision = evaluate_day(self.evidence(now), expected_run="test-run-01",
            expected_login=123456, approval_sha256="a"*64, policy_sha256="b"*64, now=now)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "calendar.txt"
            with tempfile.TemporaryDirectory() as journal_dir:
                persisted = append_hash_chained(Path(journal_dir) / "calendar.jsonl", decision)
            write_runtime_lease(path, run_id="test-run-01", login=123456,
                approval_sha256="a"*64, policy_sha256="b"*64, decision=persisted,
                broker_date="2026-12-09", offset_minutes=120, now_epoch=int(now.timestamp()),
                symbol="EURUSD")
            self.assertIn("EURUSD", path.read_text())
            with self.assertRaises(CalendarError):
                write_runtime_lease(path, run_id="test-run-01", login=123456,
                    approval_sha256="a"*64, policy_sha256="b"*64, decision=persisted,
                    broker_date="2026-12-10", offset_minutes=120,
                    now_epoch=int(now.timestamp()), symbol="EURUSD")

    def test_downtime_and_unknown_calendar_days_count_without_trade_outcomes(self):
        start = datetime(2026, 12, 9, 0, tzinfo=timezone.utc)
        deadline = start + timedelta(days=180)
        now = datetime(2026, 12, 14, 23, tzinfo=timezone.utc)
        closure = {"broker_date": "2026-12-10", "excluded_confirmed_full_closure": True}
        with tempfile.TemporaryDirectory() as temp:
            result = advance_calendar_progress(Path(temp)/"progress.json",
                start_utc=start, deadline_utc=deadline, now=now, decisions=[closure])
        self.assertEqual(result["counted_broker_days"],
                         ["2026-12-09", "2026-12-11", "2026-12-14"])
        self.assertEqual(result["count"], 3)

    def test_absolute_deadline_reports_incomplete_instead_of_extending(self):
        start = datetime(2026, 12, 9, 0, tzinfo=timezone.utc)
        deadline = start + timedelta(days=180)
        closures=[]
        current=start.date()
        while current<deadline.date():
            if current.weekday()<5:
                closures.append({"broker_date":current.isoformat(),"excluded_confirmed_full_closure":True})
            current+=timedelta(days=1)
        closures=closures[:-2]
        with tempfile.TemporaryDirectory() as temp:
            result = advance_calendar_progress(Path(temp)/"progress.json",
                start_utc=start, deadline_utc=deadline, now=deadline+timedelta(days=2), decisions=closures)
        self.assertEqual(result["status"], "deadline_incomplete")
        self.assertEqual(result["absolute_deadline_utc"], deadline.isoformat())


if __name__ == "__main__":
    unittest.main()
