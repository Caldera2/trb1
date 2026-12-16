from datetime import datetime, timedelta, timezone
import json
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trb1_forward_plan import (EXECUTION_COST_RESERVE, PORTFOLIO_RISK_PERCENT,
                               DAILY_LOSS_PERCENT, SYMBOLS, TRADE_RISK_PERCENT,
                               CAPITAL_ALLOCATION_PERCENT, MAX_MARGIN_UTILIZATION_PERCENT,
                               CALENDAR_POLICY, approval, disarmed_candidate,
                               artifact_generation_candidate, policy_bindings, run_magics, utc)
from trb1_forward_collect import CollectionError, aggregate, require_collection_date
from build_trb1_forward_demo import inputs_for, stage


def approved_plan():
    start = datetime(2026, 12, 10, 0, tzinfo=timezone.utc)
    end = start + timedelta(days=180)
    calendar_binding, risk_hash = policy_bindings()
    return {
        "schema_version": 3, "status": "approved", "authorize_demo_orders": True,
        "authorize_outcome_access": True, "exclusive_account_confirmed": True,
        "server": "Headway-Demo", "demo_login": 123456, "terminal_data_path": r"C:\MT5\Data",
        "approval_reference": "test-only", "run_id": "test-forward-01",
        "start_utc": start.isoformat().replace("+00:00", "Z"),
        "end_utc": end.isoformat().replace("+00:00", "Z"),
        "absolute_deadline_utc": end.isoformat().replace("+00:00", "Z"),
        "calendar_policy": CALENDAR_POLICY,
        "calendar_policy_binding_sha256": calendar_binding["binding_sha256"],
        "capital_risk_config_sha256": risk_hash,
        "calendar_verified": False, "calendar_status": "rolling_evidence_required",
        "symbols": list(SYMBOLS),
        "risk_limits": {"per_trade_percent_by_symbol": dict(TRADE_RISK_PERCENT),
                        "aggregate_open_percent": PORTFOLIO_RISK_PERCENT,
                        "daily_loss_percent": DAILY_LOSS_PERCENT,
                        "capital_allocation_percent": CAPITAL_ALLOCATION_PERCENT,
                        "maximum_aggregate_margin_percent": MAX_MARGIN_UTILIZATION_PERCENT},
        "execution_cost_reserve": EXECUTION_COST_RESERVE,
        "safety_limits": {"max_drawdown_percent": 5.0, "max_consecutive_losses": 3},
    }


def generation_plan():
    plan=approved_plan()
    plan.update(status="artifact_generation_approved",authorize_demo_orders=False,
        authorize_outcome_access=False,exclusive_account_confirmed=False,
        artifact_generation_reference="test-generation-only-approval",
        artifact_generation_approval_sha256="a"*64,
        artifact_generation_scope="compile_and_isolated_validation_only",
        calendar_verified=False,calendar_status="rolling_evidence_required",
        broker_dates=[],broker_utc_offsets_minutes={})
    return plan


def bind_generation_approval(plan,directory):
    approval_path=directory/"generation-approval.txt"
    approval_path.write_text("fixture-only artifact generation approval; no order authority\n",encoding="utf-8")
    plan["artifact_generation_approval_path"]=str(approval_path)
    plan["artifact_generation_approval_sha256"]=hashlib.sha256(approval_path.read_bytes()).hexdigest()
    return plan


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
            with self.assertRaisesRegex(ValueError, "symbol-specific 0.10/0.40"):
                approval(path)

    def test_disarmed_candidate_binds_exact_demo_without_authorizing_orders(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.json"
            plan = approved_plan()
            plan.update(status="prepared_not_approved", authorize_demo_orders=False,
                        authorize_outcome_access=False, exclusive_account_confirmed=False,
                        candidate_reference="candidate-only", calendar_verified=False,
                        calendar_status="rolling_evidence_required")
            path.write_text(json.dumps(plan), encoding="utf-8")
            candidate, digest = disarmed_candidate(path)
            self.assertEqual(candidate["demo_login"], 123456)
            self.assertEqual(len(digest), 64)
            plan["authorize_demo_orders"] = True
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-authorizing"):
                disarmed_candidate(path)

    def test_generation_only_approval_cannot_authorize_orders_or_outcomes(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"generation.json"
            plan=approved_plan()
            plan.update(status="artifact_generation_approved",authorize_demo_orders=False,
                authorize_outcome_access=False,exclusive_account_confirmed=False,
                artifact_generation_reference="test-generation-only-approval",
                artifact_generation_scope="compile_and_isolated_validation_only",
                calendar_verified=False,calendar_status="rolling_evidence_required",
                broker_dates=[],broker_utc_offsets_minutes={})
            bind_generation_approval(plan,Path(temp))
            path.write_text(json.dumps(plan),encoding="utf-8")
            accepted,digest=artifact_generation_candidate(path)
            self.assertEqual(accepted["status"],"artifact_generation_approved")
            self.assertFalse(accepted["authorize_demo_orders"])
            self.assertFalse(accepted["authorize_outcome_access"])
            self.assertEqual(len(digest),64)
            plan["authorize_demo_orders"]=True
            path.write_text(json.dumps(plan),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"cannot authorize orders or outcomes"):
                artifact_generation_candidate(path)

    def test_artifact_generation_build_enables_only_the_code_path_not_runtime_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            plan=generation_plan()
            plan.update(artifact_generation_reference="generation-only",
                artifact_generation_scope="compile_and_isolated_validation_only",
                broker_dates=[],broker_utc_offsets_minutes={})
            bind_generation_approval(plan,root)
            plan_path=root/"generation.json"
            plan_path.write_text(json.dumps(plan),encoding="utf-8")
            library=root/"library"
            (library/"Include/Trade").mkdir(parents=True)
            (library/"Include/Object.mqh").write_text("// fixture\n",encoding="ascii")
            (library/"Include/StdLibErr.mqh").write_text("// fixture\n",encoding="ascii")
            output=root/"build"
            output.mkdir()
            expert,manifest=stage(output,library,artifact_generation_plan=plan_path)
            self.assertTrue(manifest["execution_authorized"])
            self.assertFalse(manifest["runtime_activation_authorized"])
            self.assertFalse(manifest["armed"])
            self.assertTrue(manifest["final_activation_required"])
            self.assertEqual(manifest["artifact_generation_plan_sha256"],hashlib.sha256(plan_path.read_bytes()).hexdigest())
            source=(output/"TRB1_ForwardSettings.mqh").read_text(encoding="utf-8")
            self.assertIn("FD_EXECUTION_AUTHORIZED=true",source)
            for symbol in SYMBOLS:
                preset=(output/"presets"/f"{symbol}.set").read_text(encoding="utf-8")
                self.assertIn("InpForwardEnabled=true",preset)
                self.assertIn("InpV3AllowDemo=true",preset)
                self.assertIn("InpV32RestrictedMask=0",preset)

    def test_final_activation_approval_binds_generation_plan_manifest_binary_and_presets(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            generation=approved_plan()
            generation.update(status="artifact_generation_approved",authorize_demo_orders=False,
                authorize_outcome_access=False,exclusive_account_confirmed=False,
                artifact_generation_reference="test-generation-only-approval",
                artifact_generation_scope="compile_and_isolated_validation_only",
                calendar_verified=False,calendar_status="rolling_evidence_required",
                broker_dates=[],broker_utc_offsets_minutes={})
            bind_generation_approval(generation,root)
            generation_path=root/"artifact_generation_plan.json"
            generation_path.write_text(json.dumps(generation),encoding="utf-8")
            generation_hash=hashlib.sha256(generation_path.read_bytes()).hexdigest()
            binary=root/"ORB_TRB1_Forward_Demo.ex5"
            binary.write_bytes(b"execution-capable-test-binary")
            file_hashes={"artifact_generation_plan.json":generation_hash,
                         "ORB_TRB1_Forward_Demo.ex5":hashlib.sha256(binary.read_bytes()).hexdigest()}
            preset_hashes={}
            for name in ("trb1_forward_control.py","trb1_forward_plan.py","trb1_forward_collect.py",
                         "trb1_forward_report.py","trb1_calendar.py","trb1_notices.py"):
                file_hashes["tools/"+name]=hashlib.sha256((Path(__file__).resolve().parents[1]/"tools"/name).read_bytes()).hexdigest()
            (root/"presets").mkdir()
            for symbol in SYMBOLS:
                preset=root/"presets"/f"{symbol}.set"
                preset.write_text(f"{symbol}=isolated-test\n",encoding="ascii")
                digest=hashlib.sha256(preset.read_bytes()).hexdigest()
                preset_hashes[symbol]=digest
                file_hashes[f"presets/{symbol}.set"]=digest
            manifest={"armed":False,"runtime_activation_authorized":False,"approval_sha256":generation_hash,"no_send_diagnostics":False,
                "execution_authorized":True,"profile":"execution_capable_pending_final_activation",
                "artifact_generation_authorized":True,"final_activation_required":True,
                "artifact_generation_plan_sha256":generation_hash,
                "artifact_generation_approval_sha256":generation["artifact_generation_approval_sha256"],
                "run_id":generation["run_id"],"start_utc":generation["start_utc"],
                "end_utc":generation["end_utc"],"symbols":list(SYMBOLS),
                "eligible_broker_days":90,"maximum_duration_calendar_days":180,
                "calendar_policy":generation["calendar_policy"],
                "calendar_policy_binding":{"binding_sha256":generation["calendar_policy_binding_sha256"]},
                "capital_risk_config_sha256":generation["capital_risk_config_sha256"],
                "execution_cost_reserve":generation["execution_cost_reserve"],
                "safety_limits":{"per_trade_percent_by_symbol":TRADE_RISK_PERCENT,
                    "dynamic_trading_capital_percent":CAPITAL_ALLOCATION_PERCENT,
                    "maximum_aggregate_margin_percent":MAX_MARGIN_UTILIZATION_PERCENT,
                    "aggregate_open_percent":PORTFOLIO_RISK_PERCENT,
                    "daily_loss_percent":DAILY_LOSS_PERCENT,
                    "maximum_peak_equity_drawdown_percent":5.0,
                    "maximum_consecutive_losses":3,"broker_expiration":"ORDER_TIME_DAY"},
                "opportunity_cadence":{"max_trades_per_session":0,"signal_timeframe":"M5",
                    "max_simultaneous_positions_or_pending":3},
                "routing_treatment":{"enabled":True,"independent_models":["FVG","OTE","BPR","SilverBullet"]},
                "sha256":file_hashes}
            manifest_path=root/"manifest.json"
            manifest_path.write_text(json.dumps(manifest),encoding="utf-8")
            manifest_hash=hashlib.sha256(manifest_path.read_bytes()).hexdigest()
            (root/"manifest.sha256").write_text(f"{manifest_hash}  manifest.json\n",encoding="ascii")
            plan=approved_plan() | {
                "artifact_generation_plan_path":str(generation_path),
                "artifact_generation_plan_sha256":generation_hash,
                "artifact_manifest_path":str(manifest_path),
                "artifact_manifest_sha256":manifest_hash,
                "artifact_binary_path":str(binary),
                "artifact_binary_sha256":file_hashes["ORB_TRB1_Forward_Demo.ex5"],
                "artifact_preset_sha256s":preset_hashes,
            }
            approval_path=root/"final-approval.json"
            approval_path.write_text(json.dumps(plan),encoding="utf-8")
            accepted,final_hash=approval(approval_path)
            self.assertEqual(accepted["_lease_approval_sha256"],generation_hash)
            self.assertNotEqual(final_hash,generation_hash)
            binary.write_bytes(b"changed-after-review")
            with self.assertRaisesRegex(ValueError,"binary differs"):
                approval(approval_path)

    def test_candidate_must_keep_unverified_calendar_status_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.json"
            plan = approved_plan()
            plan.update(status="prepared_not_approved", authorize_demo_orders=False,
                        authorize_outcome_access=False, exclusive_account_confirmed=False,
                        candidate_reference="candidate-only", calendar_verified=True,
                        calendar_status="verified")
            path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "rolling-calendar evidence gate"):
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
            with self.assertRaisesRegex(ValueError, "replacement sealed holdout"):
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
            dataset = aggregate(Path(temp), plan | {"_final_approval_sha256":"a"*64,
                                "_lease_approval_sha256":"b"*64,"artifact_generation_plan_sha256":"b"*64},
                                SimpleNamespace(positions_get=lambda: [], orders_get=lambda: []),
                                SimpleNamespace(currency="USD", equity=10000.0, balance=10000.0,
                                                 margin_free=10000.0, margin=0.0, margin_initial=0.0),
                                datetime(2027, 1, 4, tzinfo=timezone.utc), "a" * 64)
        self.assertEqual(dataset["approval_sha256"], "a" * 64)
        self.assertEqual(dataset["source"], "headway_demo")
        self.assertEqual(dataset["trades"], [])


if __name__ == "__main__":
    unittest.main()
