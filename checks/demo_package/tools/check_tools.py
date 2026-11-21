"""Meaningful offline checks for date provenance, missing evidence and execution differences."""
import csv
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import compare_trades as comparison
import extract_experts as logs

PACKAGE = Path(__file__).resolve().parent.parent


class ComparisonChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dest = Path(self.temp.name)
        self.rows = comparison.read_rows(PACKAGE/"baseline/trades.csv")
        self.metadata = json.loads((PACKAGE/"baseline/metadata.json").read_text())

    def run_compare(self, rows=None, meta=None, start="2026-07-22", through="2026-10-20"):
        path = self.dest/"demo.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.rows[0].keys())
            writer.writeheader()
            writer.writerows(self.rows if rows is None else rows)
        metadata_path = self.dest/"metadata.json"
        metadata_path.write_text(json.dumps(self.metadata if meta is None else meta))
        return comparison.compare(path, PACKAGE/"baseline/trades.csv", metadata_path, start, through)

    def test_all_137_reference_trades_reconcile(self):
        result = self.run_compare()
        self.assertEqual(len(result), 137)
        self.assertTrue(all(row["status"] == "SAME" for row in result))

    def test_november_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside tester coverage"):
            self.run_compare(start="2026-11-02", through="2026-11-06")

    def test_wrong_build_is_rejected(self):
        self.metadata["build_sha256"] = "aa42_retired"
        with self.assertRaisesRegex(ValueError, "provenance"):
            self.run_compare(meta=self.metadata)

    def test_unverified_inputs_are_rejected(self):
        self.metadata["all_76_inputs_verified"] = False
        with self.assertRaisesRegex(ValueError, "76 tester inputs"):
            self.run_compare(meta=self.metadata)

    def test_missing_day_is_not_treated_as_no_trade(self):
        with self.assertRaisesRegex(ValueError, "missing trade or reviewed no-trade"):
            self.run_compare(rows=self.rows[1:])

    def test_unreviewed_silent_day_requires_investigation(self):
        for row in self.rows:
            if row["side"] == "NONE":
                row["evidence_status"] = "INVESTIGATE_NO_TRADE_NO_SKIP"
                break
        with self.assertRaisesRegex(ValueError, "no-trade day is not reviewed"):
            self.run_compare()

    def test_volume_and_fill_differences_are_visible(self):
        trade = next(row for row in self.rows if row["side"] != "NONE")
        trade["lots"], trade["entry"] = "0.99", "1.11111"
        result = next(row for row in self.run_compare() if row["date"] == trade["date"] and row["symbol"] == trade["symbol"])
        self.assertEqual(result["status"], "DIFFERENT")
        self.assertIn("lots", result["differing_fields"])
        self.assertIn("entry", result["differing_fields"])

    def test_duplicate_session_is_rejected(self):
        self.rows.append(next(row for row in self.rows if row["side"] != "NONE").copy())
        with self.assertRaisesRegex(ValueError, "multiple demo entries"):
            self.run_compare()

    def test_missing_exit_evidence_is_named(self):
        trade = next(row for row in self.rows if row["side"] != "NONE")
        trade["exit_price"] = ""
        result = next(row for row in self.run_compare() if row["date"] == trade["date"] and row["symbol"] == trade["symbol"])
        self.assertEqual(result["status"], "INCOMPLETE_EVIDENCE")
        self.assertIn("exit_price", result["missing_fields"])


class LogChecks(unittest.TestCase):
    def test_all_fourteen_verified_causes_are_preserved(self):
        path = PACKAGE/"evidence/fixture_log_lines.txt"
        rows = [logs.parse_line(line, path, n, None, 120, True)
                for n,line in enumerate(logs.text(path).splitlines(),1)]
        causes = {row["cause"] for row in rows if row and row["cause"]}
        self.assertEqual(len(causes),14)
        self.assertIn("L3:missing quote or invalid stop",causes)

    def test_live_server_day_can_differ_from_pc_day(self):
        line = "0\t0\t23:30:00.123\tORB_EA (EURUSD,M5)\tORB [EURUSD / 26021201] BLOCK test"
        row = logs.parse_line(line,"20261102.log",1,60,120,False)
        self.assertEqual(row["broker_time"],"2026-11-03 00:30:00")

    def test_eu_rollback_applies_at_utc_boundary(self):
        self.assertEqual(logs.eu_offset(dt.datetime(2026,10,25,0,59),120),180)
        self.assertEqual(logs.eu_offset(dt.datetime(2026,10,25,1,0),120),120)

    def test_explicit_broker_time_wins_over_local_clock(self):
        line = "0\t0\t06:00:01.123\tORB [EURUSD / 26021201] DIAG L1 cause=current_bar_unavailable broker_time=2026.10.26 08:00:01"
        row = logs.parse_line(line,"20261026.log",1,60,120,False)
        self.assertEqual(row["broker_time"],"2026-10-26 08:00:01")
        self.assertEqual(row["time_basis"],"explicit_broker_time")

    def test_unusable_live_clock_is_not_guessed(self):
        with self.assertRaisesRegex(ValueError,"original YYYYMMDD"):
            logs.parse_line("ORB [EURUSD / 26021201] BLOCK test","renamed.log",1,60,120,False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
