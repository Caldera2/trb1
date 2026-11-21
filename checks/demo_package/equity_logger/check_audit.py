"""Offline evidence-audit checks; does not execute or attach the MQL5 logger."""
import csv
import datetime as dt
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"tools"))
from audit_equity import HEADER, audit


class EquityEvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.rows=[]
        utc=dt.datetime(2026,10,31,22)
        for minute in range(1440):
            stamp=utc+dt.timedelta(minutes=minute)
            row=dict(zip(HEADER,[stamp.strftime("%Y.%m.%d %H:%M:%S"),
                     (stamp+dt.timedelta(hours=2)).strftime("%Y.%m.%d %H:%M:%S"),
                     "1000","1000","0","0","1000","0","5636781","Headway-Demo","USD","1",
                     (stamp+dt.timedelta(hours=2)).strftime("%Y.%m.%d %H:%M:%S")]))
            self.rows.append(row)

    def files(self):
        paths=[]
        for month in ("2026.10","2026.11"):
            path=self.root/(month+".csv")
            with path.open("w",newline="",encoding="utf-8") as handle:
                writer=csv.DictWriter(handle,fieldnames=HEADER)
                writer.writeheader()
                writer.writerows(row for row in self.rows if row["utc_time"].startswith(month))
            paths.append(path)
        return paths

    def run_audit(self):
        return audit(self.files(),5636781,"Headway-Demo","2026-11-01","2026-11-01")

    def test_complete_day_across_utc_month_files(self):
        result=self.run_audit()
        self.assertEqual(result["samples"],1440)
        self.assertEqual(result["status"],"SAMPLED_COVERAGE_OK")

    def test_observed_equity_breach_requires_halt_review(self):
        self.rows[700].update(equity="879",drawdown_pct="12.1")
        self.assertEqual(self.run_audit()["status"],"HALT_AND_REVIEW")

    def test_exactly_twelve_is_not_over_twelve(self):
        self.rows[700].update(equity="880",drawdown_pct="12")
        self.assertEqual(self.run_audit()["status"],"SAMPLED_COVERAGE_OK")

    def test_gap_requires_investigation(self):
        del self.rows[700:705]
        result=self.run_audit()
        self.assertEqual(result["status"],"INVESTIGATE")
        self.assertEqual(len(result["gaps"]),1)

    def test_recorded_peak_cannot_reset_on_restart(self):
        self.rows[700].update(equity="990",running_peak="990")
        self.assertTrue(any("peak decreased" in item for item in self.run_audit()["issues"]))

    def test_disconnected_sample_requires_investigation(self):
        self.rows[700]["connected"]="0"
        self.assertEqual(self.run_audit()["status"],"INVESTIGATE")

    def test_incomplete_row_is_not_accepted(self):
        paths=self.files()
        with paths[-1].open("a",encoding="utf-8") as handle:
            handle.write("2026.11.01 23:59:00,partial\n")
        with self.assertRaisesRegex(ValueError,"Incomplete row"):
            audit(paths,5636781,"Headway-Demo","2026-11-01","2026-11-01")

    def test_duplicate_minute_is_reported(self):
        self.rows.append(self.rows[700].copy())
        self.assertTrue(any("Duplicate account UTC minute" in item for item in self.run_audit()["issues"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
