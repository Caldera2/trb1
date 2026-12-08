"""Offline checks for one-shot Headway demo pending entries and attribution."""

import importlib.util
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
HAS_MT5 = (importlib.util.find_spec("MetaTrader5") is not None and
           "APPDATA" in os.environ and "LOCALAPPDATA" in os.environ)
if HAS_MT5:
    import trb1_demo_maintenance as maintenance


@unittest.skipUnless(HAS_MT5, "The MT5 demo maintenance controller requires Windows and MetaTrader5.")
class PendingDemoTest(unittest.TestCase):
    def setUp(self):
        self.run = dict(tag="TRabc123", magics={"EURUSD": 901, "native": 900})
        mt5 = maintenance.mt5
        self.request = dict(symbol="EURUSD", magic=901, comment="TRabc123L", price=1.0851, sl=1.0846,
                            tp=1.0861, volume=0.01, type=mt5.ORDER_TYPE_BUY_LIMIT, type_time=mt5.ORDER_TIME_DAY)
        self.order = SimpleNamespace(ticket=501, symbol="EURUSD", magic=901, type=self.request["type"],
                                     type_time=self.request["type_time"], volume_initial=0.01, price_open=1.0851,
                                     sl=1.0846, tp=1.0861, position_id=701)
        self.deal = SimpleNamespace(ticket=601, order=501, symbol="EURUSD", magic=901,
                                    entry=mt5.DEAL_ENTRY_IN, type=mt5.DEAL_TYPE_BUY, position_id=701, volume=0.01)
        self.position = SimpleNamespace(identifier=701, sl=1.0846, tp=1.0861)

    def test_intent_is_present_before_submission_and_replay_does_not_send(self):
        with TemporaryDirectory() as directory:
            journal = Path(directory) / "pending-intent.json"

            def original_send(run, request):
                self.assertIn('"request"', journal.read_text())
                return dict(status="accepted", order=501)

            with patch.object(maintenance, "checked_send", side_effect=original_send) as send:
                first = maintenance.submit_pending(self.run, journal, self.request)
                replay = maintenance.submit_pending(self.run, journal, dict(self.request))
                self.assertEqual(first["order"], 501)
                self.assertEqual(replay, dict(status="duplicate_blocked", order_send_attempted=False))
                with self.assertRaises(maintenance.Halt):
                    maintenance.submit_pending(self.run, journal, self.request | {"volume": 0.02})
                send.assert_called_once()

    def inspect(self, positions, deals):
        with (patch.object(maintenance, "ensure_trade_identity"),
              patch.object(maintenance, "owned_inventory", return_value=(positions, ())),
              patch.object(maintenance, "positions_protected"),
              patch.object(maintenance.mt5, "symbol_info", return_value=SimpleNamespace(trade_tick_size=0.00001)),
              patch.object(maintenance.mt5, "history_orders_get", return_value=(self.order,)) as history_orders,
              patch.object(maintenance.mt5, "history_deals_get", return_value=deals) as history_deals):
            evidence = maintenance.pending_snapshot(self.run, self.request, 501)
            history_orders.assert_called_once_with(ticket=501)
            history_deals.assert_called_once_with(position=701)
            return evidence

    def test_order_history_alone_does_not_establish_activation(self):
        _, _, deals, position, has_position = self.inspect((), ())
        self.assertEqual(deals, [])
        self.assertIsNone(position)
        self.assertFalse(has_position)

    def test_exact_opening_deal_attributes_activated_position(self):
        _, _, deals, position, _ = self.inspect((self.position,), (self.deal,))
        self.assertEqual([item.ticket for item in deals], [601])
        self.assertEqual(position.identifier, 701)

    def test_deal_for_another_order_cannot_attribute_a_position(self):
        self.deal.order = 502
        with self.assertRaises(maintenance.Halt):
            self.inspect((self.position,), (self.deal,))

    def test_position_with_changed_broker_protection_is_rejected(self):
        self.position.sl = 1.0830
        with self.assertRaises(maintenance.Halt):
            self.inspect((self.position,), (self.deal,))

    def test_position_lookup_ignores_the_distinct_closing_order(self):
        close = SimpleNamespace(ticket=602, order=502, position_id=701, entry=maintenance.mt5.DEAL_ENTRY_OUT)
        _, _, deals, position, _ = self.inspect((), (self.deal, close))
        self.assertEqual([item.ticket for item in deals], [601])
        self.assertIsNone(position)


if __name__ == "__main__":
    unittest.main()
