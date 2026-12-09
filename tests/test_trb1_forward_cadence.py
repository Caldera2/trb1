"""Regression contract for the disarmed continuous forward-demo candidate."""

from pathlib import Path
from datetime import datetime, timezone
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from trb1_source_locations import source_path
from trb1_forward_plan import MAX_SPREAD_POINTS_BY_SYMBOL, SYMBOLS, TRADE_RISK_PERCENT
from trb1_forward_collect import CollectionError, journal_decision
from build_trb1_forward_demo import inputs_for


class OpportunityHarness:
    """Offline admission fixture mirroring the candidate's non-bypassable gates."""

    def __init__(self, portfolio_limit=3):
        self.portfolio_limit = portfolio_limit
        self.open = {}
        self.consumed = set()
        self.halted = False

    def eligible(self, symbol, setup, valid=True):
        return (valid and not self.halted and symbol not in self.open and
                len(self.open) < self.portfolio_limit and setup not in self.consumed)

    def enter(self, symbol, setup, strategy, session, valid=True):
        if not self.eligible(symbol, setup, valid):
            return False
        self.consumed.add(setup)
        self.open[symbol] = (setup, strategy, session)
        return True

    def close(self, symbol, result):
        self.open.pop(symbol)
        if result == "safety_halt":
            self.halted = True


class ForwardCadenceTest(unittest.TestCase):
    def test_exact_settings_remove_only_the_per_session_trade_count(self):
        for symbol in SYMBOLS:
            values = inputs_for(symbol, "test-forward-01", 123456)
            self.assertEqual(values["InpMaxTrades"], "0")
            self.assertEqual(values["InpV42IndependentRouting"], "true")
            self.assertEqual(values["InpICTMinAgreement"], "1")
            self.assertEqual(values["InpV3PortfolioPositions"], "3")
            self.assertEqual(values["InpRiskPercent"], f"{TRADE_RISK_PERCENT[symbol]:.2f}")
            self.assertEqual(values["InpMaxSpreadPoints"], str(MAX_SPREAD_POINTS_BY_SYMBOL[symbol]))
            self.assertEqual(values["InpForwardCommissionUSDPerLot"], "3.00")
            self.assertEqual(values["InpV3PortfolioRisk"], "0.50")
            self.assertEqual(values["InpMaxDailyLoss"], "1.0")

    def test_all_five_review_presets_pin_unlimited_count_and_registered_route(self):
        for symbol in SYMBOLS:
            values = dict(line.split("=", 1) for line in
                          (ROOT / "forward_demo/presets" / f"{symbol}.set").read_text().splitlines()
                          if "=" in line and not line.startswith(";"))
            self.assertEqual(values["InpMaxTrades"], "0")
            self.assertEqual(values["InpV42IndependentRouting"], "true")
            self.assertEqual(values["InpV3PortfolioPositions"], "3")
            self.assertEqual(values["InpV32RestrictedMask"], "0")
            self.assertEqual(values["InpV32ShadowMask"], "0")
            self.assertEqual(values["InpForwardEnabled"], "false")
            self.assertEqual(values["InpForwardActiveDetectors"], "true")
            self.assertEqual(values["InpV3AllowDemo"], "false")
            self.assertEqual(values["InpRiskPercent"], f"{TRADE_RISK_PERCENT[symbol]:.2f}")
            self.assertEqual(values["InpMaxSpreadPoints"], str(MAX_SPREAD_POINTS_BY_SYMBOL[symbol]))
            self.assertEqual(values["InpForwardCommissionUSDPerLot"], "3.00")
            self.assertEqual(values["InpV32DemoLogin"], "0")

    def test_independent_route_is_an_explicit_forward_only_four_model_treatment(self):
        routing = source_path("forward_demo/ORB_V42_Execution_Routing.mqh", ROOT).read_text()
        baseline = (ROOT / "tests/ORB_V42_Routing.mqh").read_text()
        source = (ROOT / "tools/build/build_trb1_forward_demo.py").read_text()
        self.assertIn("V3_FVG || model==V3_OTE || model==V3_BPR || model==V3_SILVER", routing)
        self.assertIn("V42RouteSignals(bars,setup,now,signals)", source)
        self.assertIn("V42RoutingExposure(now,bars[1].time,true,received==m15_required)", source)
        self.assertIn("V42RouteAt(now)", source)
        self.assertIn("InpV42IndependentRouting=\"true\"", source)
        self.assertIn("V3_FVG || model==V3_OTE || model==V3_BPR || model==V3_SILVER", baseline)
        self.assertIn("V42_SILVER_SLOT=4", routing)
        self.assertIn('session.tag="ORB|SB|"', routing)
        self.assertIn('Session routed_session=V42ExecutionSession(s,now);', source)

    def test_forward_pending_expiry_uses_headway_supported_day_mode(self):
        builder=(ROOT/"tools/build/build_trb1_forward_demo.py").read_text()
        protocol=(ROOT/"checks/forward_demo/PROTOCOL.md").read_text()
        self.assertIn("SYMBOL_EXPIRATION_DAY",builder)
        self.assertIn("ORDER_TIME_DAY,0,comment",builder)
        self.assertIn("ORDER_TIME_SPECIFIED",source_path("ORB_V3_Execution.mqh", ROOT).read_text())
        self.assertIn("never requests `ORDER_TIME_SPECIFIED`",protocol)

    def test_exact_safety_thresholds_and_order_caps_are_pinned(self):
        source=(ROOT/"tools/trb1_forward_plan.py").read_text()
        control=(ROOT/"monitoring/supervisor/trb1_forward_control.py").read_text()
        self.assertIn('"max_drawdown_percent": SAFETY[0]',source)
        self.assertIn("MAX_DRAWDOWN_PERCENT = SAFETY[0]",control)
        self.assertIn("MAX_CONSECUTIVE_LOSSES = SAFETY[1]",control)
        self.assertIn("risk_state.json",control)
        self.assertIn('"drawdown_halt"',control)
        self.assertIn('"consecutive_loss_halt"',control)

    def test_account_bound_preparation_build_stays_hard_disarmed(self):
        builder=(ROOT/"tools/build/build_trb1_forward_demo.py").read_text()
        plan=(ROOT/"tools/trb1_forward_plan.py").read_text()
        self.assertIn("--disarmed-plan",builder)
        self.assertIn("FD_EXECUTION_AUTHORIZED={str(authorized).lower()}",builder)
        self.assertIn('if(!FD_EXECUTION_AUTHORIZED || forward_gate!="")',builder)
        self.assertIn('data.get("authorize_demo_orders") is not False',plan)

    def test_causal_history_warmup_uses_completed_prior_bars_only(self):
        adapter=source_path("forward_demo/TRB1_Forward.mqh", ROOT).read_text()
        self.assertIn("Bars(_Symbol,PERIOD_D1)<=lookback+1",adapter)
        self.assertIn("iTime(_Symbol,PERIOD_D1,lookback)<=0",adapter)
        self.assertNotIn("2027.06.01",adapter)

    def test_frozen_engine_keeps_symbol_portfolio_and_consumed_setup_guards(self):
        ea = source_path("ORB_EA.mq5", ROOT).read_text()
        execution = source_path("ORB_V3_Execution.mqh", ROOT).read_text()
        signal_engine = source_path("ORB_V3.mqh", ROOT).read_text()
        source = (ROOT / "tools/build/build_trb1_forward_demo.py").read_text()
        self.assertIn("if(InpMaxTrades>0 && s.trades>=InpMaxTrades) return true;", ea)
        self.assertIn("bool SymbolBusy()", ea)
        self.assertIn("PositionsTotal()+OrdersTotal()>=InpV3PortfolioPositions", execution)
        self.assertIn('GlobalVariableCheck(V3PlanKey(s.id,"z"))', execution)
        self.assertIn("SessionEntryBlocked(routed_session)", source)
        self.assertIn("else if(busy) status[i]=\"occupied_shadow\";", signal_engine)
        self.assertIn("InpV3PortfolioPositions=\"3\"", source)

    def test_all_detectors_scan_on_each_new_m5_bar_without_a_position_busy_return(self):
        ea = source_path("ORB_EA.mq5", ROOT).read_text()
        signal_engine = source_path("ORB_V3.mqh", ROOT).read_text()
        routing = source_path("forward_demo/ORB_V42_Execution_Routing.mqh", ROOT).read_text()
        self.assertIn("if(new_bar)", ea)
        self.assertIn("if(InpEntryModel==ENTRY_V3) V3Evaluate(now);", ea)
        self.assertIn("V42RouteSignals(bars,setup,now,signals);", Path(__file__).parents[1].joinpath(
            "tools/build/build_trb1_forward_demo.py").read_text())
        self.assertIn('for(int i=0;i<count;i++) V3Audit("signal",now,signals[i],status[i]);', signal_engine)
        self.assertIn("if(busy) status[i]=\"occupied_shadow\";", signal_engine)
        self.assertIn("V42MarketScheduled(session,now)", routing)
        self.assertIn("V42SilverSession(now,silver)", routing)
        self.assertIn("for(int slot=0;slot<4;slot++) V42MarketSignals(slot,bars,setup,now,signals);", routing)
        self.assertIn("V42SilverSignals(bars,now,signals);", routing)
        self.assertNotIn("if(SymbolBusy()) return", signal_engine)

    def test_fresh_setup_can_reenter_same_symbol_in_same_session_after_win_or_loss(self):
        for outcome in ("profit", "loss"):
            harness = OpportunityHarness()
            self.assertTrue(harness.enter("EURUSD", "bar-1-ORB-long", "ORB", "London-AM"))
            harness.close("EURUSD", outcome)
            self.assertTrue(harness.eligible("EURUSD", "bar-2-FVG-long"))
            self.assertTrue(harness.enter("EURUSD", "bar-2-FVG-long", "FVG", "London-AM"))

    def test_new_strategy_can_qualify_after_prior_strategy_closes(self):
        harness = OpportunityHarness()
        self.assertTrue(harness.enter("GBPUSD", "setup-1", "OrderBlock", "Session-A"))
        harness.close("GBPUSD", "profit")
        self.assertTrue(harness.enter("GBPUSD", "setup-2", "OTE", "Session-A"))

    def test_independent_symbols_can_run_together_but_limits_and_duplicates_bind(self):
        harness = OpportunityHarness()
        self.assertTrue(harness.enter("EURUSD", "fx-1", "ORB", "Session-A"))
        self.assertTrue(harness.enter("XAUUSD", "gold-1", "FVG", "Session-A"))
        self.assertTrue(harness.enter("XAGUSD", "silver-1", "SilverBullet", "NY-10"))
        self.assertFalse(harness.eligible("GBPUSD", "fx-2"))
        harness.close("XAUUSD", "profit")
        self.assertFalse(harness.eligible("EURUSD", "fx-1"))
        self.assertTrue(harness.eligible("XAUUSD", "gold-2"))

    def test_a_safety_halt_stops_scanning_eligibility_and_invalid_setups_never_trade(self):
        harness = OpportunityHarness()
        self.assertFalse(harness.enter("EURUSD", "no-setup", "ORB", "Session-A", valid=False))
        self.assertFalse(harness.open)
        self.assertTrue(harness.enter("EURUSD", "setup-1", "ORB", "Session-A"))
        harness.close("EURUSD", "safety_halt")
        self.assertFalse(harness.eligible("EURUSD", "setup-2"))

    def test_silver_bullet_keeps_its_own_session_attribution(self):
        row = dict(strategy="SilverBullet", direction="1", session_id="SilverBullet", setup="123",
                   symbol="EURUSD", status="shadow_eligible", qualification="Active", regime="Open")
        decision = journal_decision(row, datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(decision["session"], "SilverBullet")
        row["strategy"] = "FVG"
        with self.assertRaisesRegex(CollectionError, "attributable strategy"):
            journal_decision(row, None)


if __name__ == "__main__":
    unittest.main()
