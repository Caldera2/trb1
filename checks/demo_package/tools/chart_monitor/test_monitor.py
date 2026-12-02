"""Meaningful detection checks; no terminal, GUI or notification is used."""
import ast
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import monitor

CONFIG = {"watched_order_tickets":[100], "quote_stale_seconds":120,
          "account_login":6533241, "account_server":"Headway-Demo",
          "account_trade_mode":1, "account_currency":"USC"}


def snapshot():
    return {"observed_UTC":"2026-11-23T12:00:00+00:00", "health":"OK",
            "account":{"currency":"USC"}, "algo_trading_enabled":True,
            "tracked_orders":[100], "positions":[], "orders":[], "deals":[],
            "order_history":[], "quotes":{"EURUSD":{"bid":1.10,"ask":1.1001,"age_seconds":0,"market_hours_estimated_open":True}}}


def deal(ticket, entry, reason, profit=0, volume=.01):
    return {"ticket":ticket,"position_id":100,"symbol":"EURUSD","volume":volume,
            "price":1.10,"entry_label":entry,"reason_label":reason,"profit":profit,
            "commission":0.0,"swap":0.0,"fee":0.0,"time_msc":ticket}


class DetectionTests(unittest.TestCase):
    def test_configured_tp_does_not_make_sl_exit_a_tp(self):
        s=snapshot(); s["deals"]=[deal(1,"IN","EXPERT"),deal(2,"OUT","SL",-.67)]
        s["deals"][-1]["comment"]="TP=1.09565"
        events=monitor.Engine(CONFIG).process(s)
        self.assertEqual([e["kind"] for e in events],["FILL","EXIT_SL"])
        self.assertAlmostEqual(events[-1]["deal_net"],-.67)

    def test_tp_uses_broker_reason_even_if_costs_make_net_negative(self):
        s=snapshot(); d=deal(2,"OUT","TP",.1); d["commission"]=-.2
        s["deals"]=[deal(1,"IN","EXPERT"),d]
        event=monitor.Engine(CONFIG).process(s)[-1]
        self.assertEqual(event["kind"],"EXIT_TP")
        self.assertAlmostEqual(event["deal_net"],-.1)

    def test_fills_and_exits_survive_restart_without_duplicate_alerts(self):
        s=snapshot(); s["deals"]=[deal(1,"IN","EXPERT"),deal(2,"OUT","SL",-.5)]
        engine=monitor.Engine(CONFIG)
        self.assertEqual(len(engine.process(s)),2)
        restored=monitor.Engine(CONFIG,json.loads(json.dumps(engine.state)))
        self.assertEqual(restored.process(s),[])

    def test_partial_then_final_exit_between_polls_classified_separately(self):
        s=snapshot(); s["deals"]=[deal(1,"IN","EXPERT",volume=.02),deal(2,"OUT","TP",.4),deal(3,"OUT","SL",-.2)]
        events=monitor.Engine(CONFIG).process(s)
        self.assertTrue(events[1]["partial"])
        self.assertFalse(events[2]["partial"])

    def test_entry_costs_in_position_net_to_date(self):
        s=snapshot(); entry=deal(1,"IN","EXPERT"); entry["commission"]=-.1
        s["deals"]=[entry,deal(2,"OUT","SL",-.6)]
        event=monitor.Engine(CONFIG).process(s)[-1]
        self.assertAlmostEqual(event["deal_net"],-.6)
        self.assertAlmostEqual(event["position_net_to_date"],-.7)

    def test_missing_sl_and_tp_alert_once_then_again_if_lost_after_repair(self):
        s=snapshot(); s["positions"]=[{"ticket":100,"identifier":100,"symbol":"EURUSD","sl":0,"tp":0}]
        engine=monitor.Engine(CONFIG)
        self.assertEqual({e["kind"] for e in engine.process(s)},{"MISSING_SL","MISSING_TP"})
        self.assertEqual(engine.process(s),[])
        s["positions"][0].update(sl=1.09,tp=1.12); self.assertEqual(engine.process(s),[])
        s["positions"][0]["sl"]=0
        self.assertEqual([e["kind"] for e in engine.process(s)],["MISSING_SL"])

    def test_target_price_visited_while_pending_is_not_trade_profit(self):
        s=snapshot(); s["orders"]=[{"ticket":100,"symbol":"EURUSD","type":3,"price_open":1.12,"tp":1.101}]
        engine=monitor.Engine(CONFIG)
        events=engine.process(s)
        self.assertEqual([e["kind"] for e in events],["PENDING_TARGET_VISITED"])
        self.assertIn("NOT a TP exit",events[0]["message"])
        self.assertEqual(engine.process(s),[])

    def test_pending_short_target_uses_ask_not_bid(self):
        s=snapshot(); s["quotes"]["EURUSD"].update(bid=1.0999,ask=1.1001)
        s["orders"]=[{"ticket":100,"symbol":"EURUSD","type":3,"price_open":1.12,"tp":1.1}]
        self.assertEqual(monitor.Engine(CONFIG).process(s),[])

    def test_disconnect_and_recovery_rate_limited(self):
        engine=monitor.Engine(CONFIG)
        bad={"observed_UTC":"2026-11-23T12:00:00+00:00","health":"BROKER_DISCONNECTED"}
        self.assertEqual(engine.process(bad)[0]["kind"],"MONITOR_PAUSED")
        self.assertEqual(engine.process(bad),[])
        self.assertEqual(engine.process(snapshot())[0]["kind"],"MONITOR_RECOVERED")

    def test_account_guard_rejects_other_login_real_mode_and_currency(self):
        good=SimpleNamespace(login=6533241,server="Headway-Demo",trade_mode=1,currency="USC")
        self.assertTrue(monitor.account_matches(good,CONFIG))
        for key,value in (("login",5636781),("trade_mode",2),("currency","USD")):
            changed=copy.copy(good);setattr(changed,key,value)
            self.assertFalse(monitor.account_matches(changed,CONFIG))

    def test_account_mismatch_does_not_process_exposure(self):
        engine=monitor.Engine(CONFIG)
        s={"observed_UTC":"2026-11-23T12:00:00+00:00","health":"ACCOUNT_MISMATCH_PAUSED"}
        self.assertEqual([e["kind"] for e in engine.process(s)],["MONITOR_PAUSED"])
        self.assertEqual(engine.state["seen_deals"],[])

    def test_expired_order_is_deduplicated(self):
        s=snapshot();s["order_history"]=[{"ticket":100,"symbol":"EURUSD","state_label":"EXPIRED"}]
        engine=monitor.Engine(CONFIG)
        self.assertEqual(engine.process(s)[0]["kind"],"ORDER_EXPIRED")
        self.assertEqual(engine.process(s),[])

    def test_stale_quote_once_and_recovered_quote_clears_latch(self):
        s=snapshot();s["quotes"]["EURUSD"]["age_seconds"]=200
        engine=monitor.Engine(CONFIG)
        self.assertEqual(engine.process(s)[0]["kind"],"STALE_QUOTE")
        self.assertEqual(engine.process(s),[])
        s["quotes"]["EURUSD"]["age_seconds"]=0;self.assertEqual(engine.process(s),[])
        s["quotes"]["EURUSD"]["age_seconds"]=200
        self.assertEqual(engine.process(s)[0]["kind"],"STALE_QUOTE")

    def test_read_api_rejects_trading_account_and_symbol_mutation_calls(self):
        api=monitor.ReadOnlyApi(SimpleNamespace(account_info=lambda:"read"))
        self.assertEqual(api.account_info(),"read")
        for name in ("order_send","login","symbol_select","market_book_add"):
            with self.assertRaises(RuntimeError):getattr(api,name)

    def test_all_direct_sdk_calls_are_allowlisted_reads(self):
        tree=ast.parse((Path(monitor.__file__)).read_text(encoding="utf-8"))
        calls=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                obj=node.func.value
                if isinstance(obj,ast.Attribute) and obj.attr=="api":calls.append(node.func.attr)
        self.assertTrue(calls)
        self.assertTrue(set(calls)<=monitor.READ_METHODS)
        self.assertFalse(set(calls)&{"order_send","login","symbol_select"})

    def test_autumn_and_spring_clock_boundaries(self):
        from datetime import datetime,timezone
        parse=lambda s:datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        self.assertEqual(monitor.broker_offset(parse("2026-10-25T00:59:59")),180)
        self.assertEqual(monitor.broker_offset(parse("2026-10-25T01:00:00")),120)
        self.assertEqual(monitor.broker_offset(parse("2026-03-29T00:59:59")),120)
        self.assertEqual(monitor.broker_offset(parse("2026-03-29T01:00:00")),180)

    def test_absent_terminal_never_initializes_or_launches_one(self):
        collector=monitor.Collector.__new__(monitor.Collector)
        collector.config=CONFIG
        collector.pid=None
        collector.api=Mock()
        collector.matching_processes=lambda:[]
        result=collector.poll({})
        self.assertEqual(result["health"],"TERMINAL_NOT_UNIQUE_OR_NOT_RUNNING")
        collector.api.initialize.assert_not_called()

    def test_ambiguous_terminal_processes_never_connect(self):
        collector=monitor.Collector.__new__(monitor.Collector)
        collector.config=CONFIG
        collector.pid=None
        collector.api=Mock()
        collector.matching_processes=lambda:[object(),object()]
        result=collector.poll({})
        self.assertEqual(result["matching_processes"],2)
        collector.api.initialize.assert_not_called()


if __name__=="__main__":unittest.main()
