import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trb1_capital import (account_size_examples, margin_budget, size_volume,
                          trading_capital)


class CapitalAllocationTest(unittest.TestCase):
    def test_trading_capital_tracks_current_equity(self):
        self.assertEqual(trading_capital(1000), 100)
        self.assertEqual(trading_capital(700), 70)
        self.assertEqual([row["trading_capital"] for row in account_size_examples()],
                         [10, 50, 100, 500, 1000, 10000])

    def test_distinct_broker_components_and_local_reservation_are_counted_once(self):
        budget = margin_budget(equity=1000, broker_open_margin=45,
            broker_pending_margin=5, broker_free_margin=950,
            unresolved_reservations=10, proposed_margin=35,
            ordercheck_projected_margin=90)
        self.assertEqual(budget.used_margin, 60)
        self.assertEqual(budget.projected_margin, 100)
        self.assertEqual(budget.available_margin_budget, 40)
        self.assertTrue(budget.approved)

    def test_ordercheck_projection_is_conservative(self):
        budget = margin_budget(equity=1000, broker_open_margin=10,
            broker_pending_margin=0, broker_free_margin=990,
            unresolved_reservations=0, proposed_margin=20,
            ordercheck_projected_margin=150)
        self.assertFalse(budget.approved)
        self.assertEqual(budget.reason, "aggregate_margin_cap")

    def test_existing_margin_over_budget_blocks_without_forced_liquidation(self):
        budget = margin_budget(equity=500, broker_open_margin=52,
            broker_pending_margin=0, broker_free_margin=448,
            unresolved_reservations=0)
        self.assertTrue(budget.over_allocated)
        self.assertFalse(budget.approved)
        self.assertEqual(budget.reason, "existing_margin_over_allocation")

    def test_minimum_volume_and_separate_risk_cap(self):
        kwargs = dict(symbol="EURUSD", equity=1000, per_lot_risk=100,
            volume_min=0.01, volume_step=0.01, volume_max=10,
            margin_for_volume=lambda volume: volume * 2000,
            broker_open_margin=0, broker_pending_margin=0,
            broker_free_margin=1000)
        fx = size_volume(**kwargs)
        self.assertTrue(fx.accepted)
        self.assertEqual(fx.volume, 0.01)
        metal = size_volume(**(kwargs | dict(symbol="XAUUSD", per_lot_risk=1000)))
        self.assertFalse(metal.accepted)
        self.assertEqual(metal.reason, "minimum_volume_stop_risk")

    def test_margin_cap_can_reject_a_risk_eligible_minimum_lot(self):
        decision = size_volume(symbol="EURUSD", equity=1000, per_lot_risk=50,
            volume_min=0.01, volume_step=0.01, volume_max=1,
            margin_for_volume=lambda volume: volume * 2000,
            broker_open_margin=95, broker_pending_margin=0,
            broker_free_margin=905)
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "aggregate_margin_cap")

    def test_uncertain_reservation_reduces_budget_without_double_counting(self):
        decision = size_volume(symbol="EURUSD", equity=1000, per_lot_risk=50,
            volume_min=0.01, volume_step=0.01, volume_max=1,
            margin_for_volume=lambda volume: volume * 1000,
            broker_open_margin=40, broker_pending_margin=0,
            broker_free_margin=960, unresolved_reservations=50)
        self.assertTrue(decision.accepted)
        self.assertEqual(decision.volume, 0.01)

    def test_invalid_or_zero_broker_margin_fails_closed(self):
        decision = size_volume(symbol="EURUSD", equity=1000, per_lot_risk=10,
            volume_min=0.01, volume_step=0.01, volume_max=1,
            margin_for_volume=lambda volume: 0,
            broker_open_margin=0, broker_pending_margin=0,
            broker_free_margin=1000)
        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "OrderCalcMargin_unavailable")


if __name__ == "__main__":
    unittest.main()
