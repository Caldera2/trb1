from datetime import date, timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trb1_forward_plan import RISK, SYMBOLS, approval, run_magics, utc
from trb1_forward_collect import CollectionError, aggregate, require_collection_date
from build_trb1_forward_demo import inputs_for


def approved_plan():
    days = []
    current = date(2027, 6, 1)
    while len(days) < 90:
        if current.weekday() < 5:
            days.append(current.isoformat())
        current += timedelta(days=1)
    return {
        "schema_version": 1, "status": "approved", "authorize_demo_orders": True,
        "authorize_outcome_access": True, "exclusive_account_confirmed": True,
        "server": "Headway-Demo", "demo_login": 123456, "terminal_data_path": r"C:\MT5\Data",
        "approval_reference": "test-only", "run_id": "test-forward-01",
        "start_utc": "2027-06-01T00:00:00Z",
        "end_utc": (current + timedelta(days=1)).isoformat() + "T00:00:00Z",
        "broker_dates": days, "broker_utc_offsets_minutes": {day: 120 for day in days},
        "symbols": list(SYMBOLS),
        "risk_limits": {"per_trade_percent": RISK[0], "aggregate_open_percent": RISK[1],
                        "daily_loss_percent": RISK[2]},
    }


class ForwardPlanTest(unittest.TestCase):
    def test_run_magics_are_distinct_and_deterministic(self):
        first = run_magics("test-forward-01")
        self.assertEqual(first, run_magics("test-forward-01"))
        self.assertEqual(tuple(first), SYMBOLS)
        self.assertEqual(len(set(first.values())), 5)

    def test_only_the_separate_approved_demo_copy_activates_the_detectors(self):
        shadow = inputs_for("EURUSD", "test-forward-01", 0)
        experiment = inputs_for("EURUSD", "test-forward-01", 123456)
        self.assertEqual(shadow["InpV32ShadowMask"], "2097151")
        self.assertEqual(experiment["InpV32ShadowMask"], "0")
        self.assertEqual(shadow["InpV32RestrictedMask"], "0")
        self.assertEqual(experiment["InpV32RestrictedMask"], "0")
        self.assertEqual(experiment["InpV3AdvancedMask"], "511")
        self.assertTrue(all(experiment[f"InpMulti{name}"] == "true" for name in (
            "Baseline", "Momentum", "Retest", "Continuation", "FVG", "OrderBlock", "OTE",
            "SweepMSS", "SilverBullet", "IFVG", "Breaker", "PO3")))
        self.assertEqual(experiment["InpRiskPercent"], "0.10")
        self.assertEqual(experiment["InpV3PortfolioRisk"], "0.50")

    def test_approval_requires_exact_post_holdout_plan_and_risk(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            plan = approved_plan()
            path.write_text(json.dumps(plan), encoding="utf-8")
            accepted, digest = approval(path)
            self.assertEqual(accepted["risk_limits"]["per_trade_percent"], 0.10)
            self.assertEqual(len(digest), 64)
            plan["risk_limits"]["per_trade_percent"] = 0.20
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "risk ceilings"):
                approval(path)

    def test_incomplete_or_pre_holdout_approval_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            plan = approved_plan()
            plan["authorize_demo_orders"] = False
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "approval and isolation"):
                approval(path)
            plan = approved_plan()
            plan["start_utc"] = "2027-05-31T23:59:00Z"
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "start after the holdout"):
                approval(path)

    def test_utc_parser_requires_explicit_zero_offset(self):
        with self.assertRaisesRegex(ValueError, "explicit UTC"):
            utc("2027-06-01T00:00:00+02:00")

    def test_collection_guard_stops_before_release(self):
        from datetime import datetime, timezone
        with self.assertRaisesRegex(CollectionError, "reserved holdout"):
            require_collection_date(datetime(2027, 5, 31, 23, 59, tzinfo=timezone.utc))

    def test_empty_collection_uses_the_dashboard_approval_binding_field(self):
        from datetime import datetime, timezone
        plan = approved_plan()
        with tempfile.TemporaryDirectory() as temp:
            dataset = aggregate(Path(temp), plan, SimpleNamespace(positions_get=lambda: []),
                                SimpleNamespace(currency="USD"),
                                datetime(2027, 6, 2, tzinfo=timezone.utc), "a" * 64)
        self.assertEqual(dataset["approval_sha256"], "a" * 64)
        self.assertEqual(dataset["source"], "headway_demo")
        self.assertEqual(dataset["trades"], [])


if __name__ == "__main__":
    unittest.main()
