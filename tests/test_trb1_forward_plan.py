from datetime import date, timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trb1_forward_plan import (EXECUTION_COST_RESERVE, PORTFOLIO_RISK_PERCENT,
                               DAILY_LOSS_PERCENT, SYMBOLS, TRADE_RISK_PERCENT,
                               approval, disarmed_candidate, run_magics, utc)
from trb1_forward_collect import CollectionError, aggregate, require_collection_date
from build_trb1_forward_demo import inputs_for


def approved_plan():
    days = []
    current = date(2026, 12, 10)
    full_closures = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 3, 26)}
    while len(days) < 90:
        if current.weekday() < 5 and current not in full_closures:
            days.append(current.isoformat())
        current += timedelta(days=1)
    offsets = {day: (180 if date.fromisoformat(day) >= date(2027, 3, 28) else 120) for day in days}
    return {
        "schema_version": 2, "status": "approved", "authorize_demo_orders": True,
        "authorize_outcome_access": True, "exclusive_account_confirmed": True,
        "server": "Headway-Demo", "demo_login": 123456, "terminal_data_path": r"C:\MT5\Data",
        "approval_reference": "test-only", "run_id": "test-forward-01",
        "start_utc": "2026-12-09T22:00:00Z",
        "end_utc": "2027-04-19T21:00:00Z",
        "broker_dates": days, "broker_utc_offsets_minutes": offsets,
        "symbols": list(SYMBOLS),
        "risk_limits": {"per_trade_percent_by_symbol": dict(TRADE_RISK_PERCENT),
                        "aggregate_open_percent": PORTFOLIO_RISK_PERCENT,
                        "daily_loss_percent": DAILY_LOSS_PERCENT},
        "execution_cost_reserve": EXECUTION_COST_RESERVE,
        "safety_limits": {"max_drawdown_percent": 5.0, "max_consecutive_losses": 3},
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
        self.assertEqual(shadow["InpV32ShadowMask"], "0")
        self.assertEqual(experiment["InpV32ShadowMask"], "0")
        self.assertEqual(shadow["InpV32RestrictedMask"], "0")
        self.assertEqual(experiment["InpV32RestrictedMask"], "0")
        self.assertEqual(experiment["InpV3AdvancedMask"], "511")
        self.assertTrue(all(experiment[f"InpMulti{name}"] == "true" for name in (
            "Baseline", "Momentum", "Retest", "Continuation", "FVG", "OrderBlock", "OTE",
            "SweepMSS", "SilverBullet", "IFVG", "Breaker", "PO3")))
        self.assertEqual(experiment["InpRiskPercent"], "0.10")
        for symbol in SYMBOLS[3:]:
            metal = inputs_for(symbol, "test-forward-01", 123456)
            self.assertEqual(metal["InpRiskPercent"], "0.40")
        self.assertEqual(experiment["InpForwardCommissionUSDPerLot"], "3.00")
        self.assertEqual(experiment["InpV3PortfolioRisk"], "0.50")

    def test_approval_requires_exact_amended_calendar_risk_and_safety(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            plan = approved_plan()
            path.write_text(json.dumps(plan), encoding="utf-8")
            accepted, digest = approval(path)
            self.assertEqual(accepted["risk_limits"]["per_trade_percent_by_symbol"]["XAUUSD"], 0.40)
            self.assertEqual(len(digest), 64)
            plan["risk_limits"]["per_trade_percent_by_symbol"]["XAGUSD"] = 0.20
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "0.10/0.40 percent limits"):
                approval(path)

    def test_disarmed_candidate_binds_exact_demo_without_authorizing_orders(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.json"
            plan = approved_plan()
            plan.update(status="prepared_not_approved", authorize_demo_orders=False,
                        authorize_outcome_access=False, exclusive_account_confirmed=False,
                        candidate_reference="candidate-only", calendar_verified=False,
                        calendar_status="provisional_unverified_headway_2026_2027")
            path.write_text(json.dumps(plan), encoding="utf-8")
            candidate, digest = disarmed_candidate(path)
            self.assertEqual(candidate["demo_login"], 123456)
            self.assertEqual(len(digest), 64)
            plan["authorize_demo_orders"] = True
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-authorizing"):
                disarmed_candidate(path)

    def test_candidate_must_keep_unverified_calendar_status_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.json"
            plan = approved_plan()
            plan.update(status="prepared_not_approved", authorize_demo_orders=False,
                        authorize_outcome_access=False, exclusive_account_confirmed=False,
                        candidate_reference="candidate-only", calendar_verified=True,
                        calendar_status="verified")
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unverified-calendar"):
                disarmed_candidate(path)

    def test_incomplete_or_pre_amendment_approval_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            plan = approved_plan()
            plan["authorize_demo_orders"] = False
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "approval and isolation"):
                approval(path)
            plan = approved_plan()
            plan["start_utc"] = "2026-12-08T23:59:00Z"
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "immediate-start scope"):
                approval(path)

    def test_run_dates_cannot_overlap_the_replacement_sealed_holdout(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            plan = approved_plan()
            plan["start_utc"] = "2028-02-01T00:00:00Z"
            plan["end_utc"] = "2028-09-15T00:00:00Z"
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "replacement holdout"):
                approval(path)

    def test_utc_parser_requires_explicit_zero_offset(self):
        with self.assertRaisesRegex(ValueError, "explicit UTC"):
            utc("2027-06-01T00:00:00+02:00")

    def test_collection_guard_stops_before_release(self):
        from datetime import datetime, timezone
        with self.assertRaisesRegex(CollectionError, "replacement sealed holdout"):
            require_collection_date(datetime(2028, 3, 1, 0, 0, tzinfo=timezone.utc))
        with self.assertRaisesRegex(CollectionError, "outside the approved"):
            require_collection_date(datetime(2026, 12, 8, 23, 59, tzinfo=timezone.utc))

    def test_empty_collection_uses_the_dashboard_approval_binding_field(self):
        from datetime import datetime, timezone
        plan = approved_plan()
        with tempfile.TemporaryDirectory() as temp:
            dataset = aggregate(Path(temp), plan, SimpleNamespace(positions_get=lambda: []),
                                SimpleNamespace(currency="USD"),
                                datetime(2027, 1, 4, tzinfo=timezone.utc), "a" * 64)
        self.assertEqual(dataset["approval_sha256"], "a" * 64)
        self.assertEqual(dataset["source"], "headway_demo")
        self.assertEqual(dataset["trades"], [])


if __name__ == "__main__":
    unittest.main()
