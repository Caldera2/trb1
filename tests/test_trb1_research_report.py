"""Regression checks for stage accounting and hypothetical evidence identity."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from trb1_research_report import stage_reports


class StrategyReportTests(unittest.TestCase):
    def setUp(self):
        self.signal=dict(symbol="EURUSD",arm="independent",strategy="FVG",setup="17",direction="1",
                         decision_msc="1820000000000",origin="1819999700",formation_closed="1820000000",
                         session="0",reference="1.101",entry="1.101",stop="1.1",structural_stop="1.1001",
                         target="1.1021",projected_target="1.104",point="0.00001",spread="0.0001",
                         structural_crossed="true",target_clipped="true",geometry_reason="",
                         bid="1.1012",ask="1.1013",native_reason="shadow_eligible",
                         qualification="Shadow")
        self.exposure=dict(symbol="EURUSD",arm="independent",strategy="FVG",bar="1820000000",
                           direction="1",scheduled="true",available="true",reason="")
        self.formation=dict(symbol="EURUSD",arm="independent",strategy="FVG",stage="before_independent_session_filter")

    def detector(self, rows):
        return next(r for r in rows if (r["symbol"],r["arm"],r["strategy"])==("EURUSD","independent","FVG"))

    def test_counts_stage_and_missing_replay(self):
        rows,reasons=stage_reports([self.signal],[self.exposure,self.exposure],[self.formation])
        self.assertEqual(len(rows),210)
        cell=self.detector(rows)
        self.assertEqual(cell["scheduled_directional_bars"],1)
        self.assertEqual(cell["formation_attempts"],1)
        self.assertEqual(cell["proposals"],1)
        self.assertEqual(cell["native_rejections"],0)
        self.assertEqual(cell["shadow_eligible"],1)
        self.assertEqual(cell["structural_boundary_crossings"],1)
        self.assertEqual(cell["clipped_targets"],1)
        self.assertEqual(cell["hypothetical_fills"],"")
        self.assertAlmostEqual(cell["mean_signal_spread_points"],10)
        self.assertAlmostEqual(cell["mean_projected_to_final_points"],190)
        self.assertEqual(len(reasons),2)

    def test_hypothetical_fill_costs(self):
        replay=self.signal | dict(replay_status="filled",fee_r="0.07",modeled_extra_cost_r="0.31",
                                  spread_to_risk="0.1")
        rows,_=stage_reports([self.signal],[],[],[replay])
        cell=self.detector(rows)
        self.assertEqual(cell["hypothetical_replays"],1)
        self.assertEqual(cell["hypothetical_fills"],1)
        self.assertAlmostEqual(cell["mean_hypothetical_base_fee_r"],0.07)
        self.assertAlmostEqual(cell["mean_hypothetical_stress_cost_r"],0.31)

    def test_changed_execution_input_is_rejected(self):
        replay=self.signal | dict(replay_status="filled",target="1.104")
        with self.assertRaisesRegex(ValueError,"execution inputs"):
            stage_reports([self.signal],[],[],[replay])

    def test_legitimate_formation_must_have_shadow_status(self):
        with self.assertRaisesRegex(ValueError,"qualification"):
            stage_reports([self.signal|{"qualification":"Active"}],[],[])


if __name__=="__main__":
    unittest.main()
