from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trb1_forward_report import (ReportError, build_dataset, example_dataset, read_actual, render_html,
                                 write_report)


class ForwardReportTest(unittest.TestCase):
    def test_signed_costs_r_drawdown_and_group_coverage(self):
        report = build_dataset(example_dataset(), "synthetic")
        summary = report["summary"]
        self.assertEqual(summary["net"], Decimal("1.38"))
        self.assertEqual(summary["win_rate"], Decimal("0.50"))
        self.assertEqual(summary["profit_factor"], Decimal("2.5") / Decimal("1.12"))
        self.assertAlmostEqual(summary["net_expectancy_r"], Decimal("1.38") / Decimal("2.30"))
        self.assertEqual(summary["equity_drawdown"]["cash"], Decimal("1.12"))
        self.assertEqual(summary["maximum_observed_loss_streak"], 1)
        self.assertEqual(summary["starting_balance"], Decimal("1120.00"))
        self.assertEqual(summary["current_equity"], Decimal("1121.38"))
        self.assertAlmostEqual(summary["raw_balance_return_pct"], Decimal("1.38")/Decimal("1120")*100)
        self.assertEqual(len(report["groups"]["strategy"]), 21)
        self.assertEqual(len(report["groups"]["symbol"]), 5)
        eur = next(row for row in report["groups"]["symbol"] if row["name"]=="EURUSD")
        self.assertAlmostEqual(eur["net_return_pct_of_starting_equity"], Decimal("2.50")/Decimal("1120")*100)
        self.assertEqual(report["daily"][1]["net"], None)
        self.assertIn("Missed opportunity", {row["decision"] for row in report["decision_counts"]})

    def test_no_observations_means_no_measured_profit_or_drawdown(self):
        data = example_dataset()
        data["trades"] = []
        data["account_snapshots"] = []
        summary = build_dataset(data, "synthetic")["summary"]
        self.assertIsNone(summary["net"])
        self.assertIsNone(summary["profit_factor"])
        self.assertIsNone(summary["equity_drawdown"]["cash"])

    def test_actual_files_are_not_opened_before_the_approved_experiment_start(self):
        outcome, plan = Mock(), Mock()
        with self.assertRaisesRegex(ReportError, "before the experiment"):
            read_actual(outcome, plan, datetime(2026, 12, 9, tzinfo=timezone.utc))
        self.assertEqual(outcome.mock_calls + plan.mock_calls, [])

    def test_actual_file_requires_exact_approval_digest(self):
        outcome = Mock()
        outcome.read_text.return_value = json.dumps({"approval_sha256": "different"})
        plan = {"start_utc": "2027-06-01T00:00:00Z"}
        with patch("trb1_forward_report.approval", return_value=(plan, "approved")):
            with self.assertRaisesRegex(ReportError, "exact approval binding"):
                read_actual(outcome, Mock(), datetime(2027, 6, 2, tzinfo=timezone.utc))

    def test_shadow_payload_fails_closed(self):
        data = example_dataset()
        data["trades"][0]["source"] = "shadow"
        with self.assertRaisesRegex(ReportError, "mixed-source"):
            build_dataset(data, "synthetic")

    def test_malformed_net_fails_closed(self):
        data = example_dataset()
        data["trades"][0]["net"] = "999.00"
        with self.assertRaisesRegex(ReportError, "signed costs"):
            build_dataset(data, "synthetic")

    def test_duplicate_trade_is_idempotent_and_conflict_is_rejected(self):
        data = example_dataset()
        repeated = deepcopy(data["trades"][0])
        data["trades"].append(repeated)
        self.assertEqual(build_dataset(data, "synthetic")["summary"]["closed_positions"], 2)
        repeated["side"] = -1
        with self.assertRaisesRegex(ReportError, "Conflicting position_id"):
            build_dataset(data, "synthetic")

    def test_provided_deals_are_reconciled_and_booked_per_deal_date(self):
        data = example_dataset()
        data["cash_deals"] = [
            dict(deal_id="d1", position_id="example-1", timestamp_utc="2027-06-01T09:00:00Z",
                 gross="2.6", commission="-0.08", swap=0, fee="-0.02"),
            dict(deal_id="d2", position_id="example-2", timestamp_utc="2027-06-02T14:00:00Z",
                 gross=0, commission="-0.07", swap=0, fee=0),
            dict(deal_id="d3", position_id="example-2", timestamp_utc="2027-06-03T07:00:00Z",
                 gross="-0.93", commission=0, swap="-0.12", fee=0),
        ]
        report = build_dataset(data, "synthetic")
        self.assertEqual(report["daily"][1]["net"], Decimal("-0.07"))
        self.assertEqual(report["daily"][2]["net"], Decimal("-1.05"))
        self.assertEqual(report["daily"][2]["cumulative_net"], Decimal("1.38"))
        data["cash_deals"][2]["swap"] = 0
        with self.assertRaisesRegex(ReportError, "does not reconcile"):
            build_dataset(data, "synthetic")

    def test_unapproved_interval_and_broker_date_are_rejected(self):
        data = example_dataset() | {"source": "headway_demo"}
        data["capital_snapshot"] = dict(balance=1000,equity=1000,allocated_trading_capital=100,
            margin_cap=100,broker_open_margin=0,broker_pending_order_margin=0,
            unresolved_local_request_reservation=0,used_margin_including_unresolved=0,
            free_margin=1000,available_margin_budget=100,margin_utilization_percent=0,
            aggregate_open_stop_risk=0,aggregate_stop_risk_cap=5,
            remaining_aggregate_stop_risk=5,over_allocated=False)
        plan = dict(run_id=data["run_id"], start_utc=data["start_utc"], end_utc=data["end_utc"],
                    broker_dates=["2027-06-01", "2027-06-02", "2027-06-03"],
                    broker_utc_offsets_minutes={day: 120 for day in ("2027-06-01", "2027-06-02", "2027-06-03")})
        after = datetime(2027, 6, 4, tzinfo=timezone.utc)
        self.assertEqual(build_dataset(data, "headway_demo", plan, after)["source"], "headway_demo")
        data["trades"][0]["broker_date"] = "2027-06-02"
        with self.assertRaisesRegex(ReportError, "broker trading date"):
            build_dataset(data, "headway_demo", plan, after)
        data["trades"][0]["closed_utc"] = "2027-05-31T23:00:00Z"
        with self.assertRaisesRegex(ReportError, "outside the pinned report window"):
            build_dataset(data, "headway_demo", plan, after)

    def test_dashboard_and_exports_are_self_contained(self):
        data = example_dataset()
        data["unresolved"] = [dict(position_id="=1", reason="<script>alert(1)</script>")]
        report = build_dataset(data, "synthetic")
        html = render_html(report)
        self.assertIn("Synthetic fixture", html)
        self.assertIn("Account equity and balance", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            self.assertEqual(write_report(output, report), output / "index.html")
            self.assertEqual(set(path.name for path in output.iterdir()),
                             {"index.html", "summary.json", "trades.csv", "account.csv", "daily.csv", "decisions.csv", "errors.csv"})
            summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["source"], "synthetic")


if __name__ == "__main__":
    unittest.main()
