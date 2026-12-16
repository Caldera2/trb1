from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import trb1_forward_control as control
from trb1_forward_plan import SYMBOLS, run_magics
from trb1_calendar import write_runtime_lease


def plan():
    return {
        "run_id": "restart-test-01", "demo_login": 123456,
        "terminal_data_path": r"C:\MT5\Data",
        "start_utc": "2026-12-09T22:00:00Z", "end_utc": "2027-04-14T21:00:00Z",
    }


def bound(plan,proof,token="7"*64):
    return plan | {"_lease_approval_sha256":token, "_final_approval_sha256":proof,
                   "artifact_generation_plan_sha256":token}


class ForwardSupervisorTest(unittest.TestCase):
    def test_headway_notice_poll_hashes_the_actual_official_page_and_caches(self):
        control._NOTICE_INDEX_CACHE.update(until=0.0, snapshot=None)
        result = {"verified":True, "page_sha256":control.sha256(b"<html>official notice index</html>").hexdigest()}
        with patch.object(control, "fetch_notices", return_value=result) as open_page:
            first=control.headway_notice_snapshot(force=True)
            second=control.headway_notice_snapshot()
        self.assertTrue(first["verified"])
        self.assertEqual(first["page_sha256"], control.sha256(b"<html>official notice index</html>").hexdigest())
        self.assertEqual(second, first)
        open_page.assert_called_once()

    def test_run_state_is_exactly_bound_and_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            p, proof = plan(), "a" * 64
            self.assertTrue(control.verify_or_create_run_state(directory, p, proof, create=True))
            self.assertFalse(control.verify_or_create_run_state(directory, p, proof))
            changed = dict(p, demo_login=123457)
            with self.assertRaisesRegex(ValueError, "does not match"):
                control.verify_or_create_run_state(directory, changed, proof)

    def test_restart_accepts_only_exact_run_owned_protected_position(self):
        magics = run_magics(plan()["run_id"])
        valid = SimpleNamespace(symbol=SYMBOLS[0], magic=magics[SYMBOLS[0]],
                                comment="ORB|V1234567", sl=1.0, tp=2.0)
        control.verify_owned_inventory([valid], [], magics)
        for mutation in (
            dict(magic=magics[SYMBOLS[0]] + 1),
            dict(comment="other-run"), dict(sl=0.0), dict(tp=0.0),
        ):
            altered = SimpleNamespace(**{**valid.__dict__, **mutation})
            with self.assertRaisesRegex(ValueError, "Foreign or unprotected"):
                control.verify_owned_inventory([altered], [], magics)

    def test_mixed_forex_and_metals_inventory_respects_symbol_and_shared_cash_caps(self):
        magics = run_magics(plan()["run_id"])
        losses = {"EURUSD": 0.50, "XAUUSD": 3.90, "XAGUSD": 0.25}
        fake = SimpleNamespace(
            ORDER_TYPE_BUY=0, ORDER_TYPE_SELL=1, POSITION_TYPE_BUY=0,
            ORDER_TYPE_BUY_LIMIT=2, ORDER_TYPE_BUY_STOP=4, ORDER_TYPE_BUY_STOP_LIMIT=6,
            symbol_info=lambda symbol: SimpleNamespace(point=0.01),
            symbol_info_tick=lambda symbol: SimpleNamespace(bid=100.0, ask=100.2),
            account_info=lambda: SimpleNamespace(currency="USD"),
            order_calc_profit=lambda side,symbol,volume,entry,stop: -losses[symbol])
        positions = [SimpleNamespace(symbol=symbol,magic=magics[symbol],comment="ORB|V1",sl=99.0,tp=102.0,
                                     type=0,volume=0.01,price_open=100.0)
                     for symbol in ("EURUSD","XAUUSD","XAGUSD")]
        with patch.object(control,"mt5",fake):
            control.verify_owned_inventory(positions,[],magics,equity=1000.0)
            risks=[control.buffered_inventory_risk(item.symbol,0,item.volume,item.price_open,item.sl)
                   for item in positions]
        self.assertAlmostEqual(risks[0],0.53)
        self.assertAlmostEqual(risks[1],3.93)
        self.assertAlmostEqual(sum(risks),4.74)
        excessive_metals=positions[1:]
        losses["XAGUSD"]=3.90
        with patch.object(control,"mt5",fake), self.assertRaisesRegex(ValueError,"0.50 percent"):
            control.verify_owned_inventory(excessive_metals,[],magics,equity=1000.0)

    def test_minimum_metal_volume_over_symbol_cap_is_rejected(self):
        magics = run_magics(plan()["run_id"])
        fake = SimpleNamespace(
            ORDER_TYPE_BUY=0, ORDER_TYPE_SELL=1, POSITION_TYPE_BUY=0,
            ORDER_TYPE_BUY_LIMIT=2, ORDER_TYPE_BUY_STOP=4, ORDER_TYPE_BUY_STOP_LIMIT=6,
            symbol_info=lambda symbol: SimpleNamespace(point=0.01),
            symbol_info_tick=lambda symbol: SimpleNamespace(bid=100.0, ask=100.2),
            account_info=lambda: SimpleNamespace(currency="USD"),
            order_calc_profit=lambda side,symbol,volume,entry,stop: -4.05)
        metal = SimpleNamespace(symbol="XAUUSD",magic=magics["XAUUSD"],comment="ORB|V1",sl=99.0,tp=102.0,
                                type=0,volume=0.01,price_open=100.0)
        with patch.object(control,"mt5",fake):
            self.assertGreater(control.buffered_inventory_risk("XAUUSD",0,0.01,100.0,99.0),4.0)
            with self.assertRaisesRegex(ValueError,"symbol-specific"):
                control.verify_owned_inventory([metal],[],magics,equity=1000.0)

    def test_duplicate_symbol_position_and_pending_order_are_rejected(self):
        magics = run_magics(plan()["run_id"])
        position = SimpleNamespace(symbol="EURUSD",magic=magics["EURUSD"],comment="ORB|V1",sl=1.0,tp=2.0)
        pending = SimpleNamespace(symbol="EURUSD",magic=magics["EURUSD"],comment="ORB|V2",sl=1.0,tp=2.0)
        with self.assertRaisesRegex(ValueError,"one position or pending"):
            control.verify_owned_inventory([position],[pending],magics)

    def test_same_approved_run_restarts_with_open_position_and_releases_stale_lease(self):
        p, proof = bound(plan(),"b"*64), "b" * 64
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "run"
            directory.mkdir()
            control.atomic(directory / "run_state.json", control.run_state(p, proof))
            control.atomic(directory / "risk_state.json", control.new_risk_state(p, proof, 1000.0))
            (directory / "lease.txt").write_text("stale", encoding="ascii")
            calls = []

            def isolated(received, require_flat):
                calls.append(require_flat)
                self.assertIs(received, p)
                return directory

            def stop_after_heartbeat(_):
                self.assertTrue((directory / "lease.txt").exists())
                control.stop(directory)

            with patch.object(control, "approval", return_value=(p, proof)), \
                 patch.object(control, "isolate", side_effect=isolated), \
                 patch.object(control, "update_risk_state", return_value=control.new_risk_state(p, proof, 1000.0)), \
                 patch.object(control,"refresh_calendar_leases",return_value={"EURUSD":"verified"}), \
                 patch.object(control.time, "sleep", side_effect=stop_after_heartbeat):
                control.supervise(Path("unused-approved-plan.json"))

            self.assertEqual(calls, [False, False, False])
            self.assertTrue((directory / "STOP").exists())
            self.assertFalse((directory / "lease.txt").exists())
            self.assertEqual(json.loads((directory / "run_state.json").read_text()),
                             control.run_state(p, proof))

    def test_two_stage_approval_binds_run_state_to_final_plan_and_lease_to_built_artifact(self):
        token, final_proof = "1"*64, "2"*64
        p = bound(plan(),final_proof,token)
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)/"run"
            directory.mkdir()
            control.atomic(directory/"run_state.json",control.run_state(p,final_proof))
            control.atomic(directory/"risk_state.json",control.new_risk_state(p,final_proof,1000.0))
            observed={}

            def isolated(received,require_flat):
                self.assertIs(received,p)
                return directory

            def stop_after_heartbeat(_):
                fields=(directory/"lease.txt").read_text(encoding="ascii").strip().split("|")
                observed["lease_token"]=fields[3]
                self.assertEqual(json.loads((directory/"run_state.json").read_text())["approval_sha256"],final_proof)
                control.stop(directory)

            def calendar_refresh(*args,**kwargs):
                observed["calendar_lease_token"]=kwargs.get("lease_proof")
                return {"EURUSD":"verified"}

            with patch.object(control,"approval",return_value=(p,final_proof)), \
                 patch.object(control,"isolate",side_effect=isolated), \
                 patch.object(control,"update_risk_state",return_value=control.new_risk_state(p,final_proof,1000.0)), \
                 patch.object(control,"refresh_calendar_leases",side_effect=calendar_refresh), \
                 patch.object(control.time,"sleep",side_effect=stop_after_heartbeat):
                control.supervise(Path("unused-final-approved-plan.json"))
            self.assertEqual(observed,{"lease_token":token,"calendar_lease_token":token})
            self.assertFalse((directory/"lease.txt").exists())

    def test_calendar_refresh_writes_generation_token_only_after_final_authorization(self):
        now=datetime(2026,12,10,12,tzinfo=timezone.utc)
        plan_data=plan()|{"calendar_policy_binding_sha256":"f"*64}
        final_proof,build_token="a"*64,"b"*64
        plan_data=bound(plan_data,final_proof,build_token)
        row={"notice_version":control.VERSION,"notice_content_sha256":"e"*64,"record_sha256":"c"*64,"run_id":plan_data["run_id"],
             "demo_login":plan_data["demo_login"],"server":"Headway-Demo",
             "approval_sha256":final_proof,"policy_sha256":"f"*64,
             "entry_allowed":True,"broker_date":"2026-12-10","offset_minutes":120,
             "notice_page_sha256":"d"*64,"notice_retrieved_utc":now.isoformat(),
             "source_url":control.HEADWAY_NEWS_INDEX,
             "ntp_last_successful_sync_utc":now.isoformat(),
             "session_spec_verified_utc":{symbol:now.isoformat() for symbol in SYMBOLS}}
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            (directory/"calendar_journal.jsonl").write_text("fixture\n",encoding="utf-8")
            control.atomic(directory/"calendar_authorization.json",row)
            magics=run_magics(plan_data["run_id"])
            utc_epoch=int(now.timestamp()); server_epoch=utc_epoch+7200
            for symbol in SYMBOLS:
                (directory/f"clock_{symbol}.txt").write_text("|".join((
                    plan_data["run_id"],str(plan_data["demo_login"]),"Headway-Demo",
                    str(utc_epoch),str(server_epoch),"2026.12.10",symbol,str(magics[symbol]),str(server_epoch)))+"\n",
                    encoding="ascii")
            with patch.object(control,"validate_journal",return_value=(row,)), \
                 patch.object(control,"headway_notice_snapshot",return_value={"verified":True,"retrieved_utc":now.isoformat(),"page_sha256":"0"*64,"content_sha256":"e"*64,"fingerprint_version":control.VERSION}), \
                 patch.object(control,"windows_time_sync",return_value={"verified":True}):
                result=control.refresh_calendar_leases(directory,plan_data,final_proof,now=now,lease_proof=build_token)
            self.assertEqual(set(result.values()),{"verified"})
            for symbol in SYMBOLS:
                line=(directory/f"calendar_{symbol}.txt").read_text(encoding="ascii")
                self.assertEqual(line.strip().split("|")[3],build_token)
                self.assertEqual(line.strip().split("|")[8],symbol)
                self.assertEqual(line.strip().split("|")[-1],row["record_sha256"])

    def test_new_enrollment_requires_flat_account_before_durable_state(self):
        p, proof = bound(plan(),"c"*64), "c" * 64
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "run"
            calls = []

            def isolated(received, require_flat):
                calls.append(require_flat)
                if require_flat and calls[-1]:
                    self.assertFalse((directory / "run_state.json").exists())
                directory.mkdir(parents=True, exist_ok=True)
                return directory

            def stop_after_heartbeat(_):
                control.stop(directory)

            def initialize_risk(received, received_proof, target):
                self.assertIs(received, p)
                self.assertEqual(received_proof, proof)
                control.verify_or_create_risk_state(target, p, proof, create=True, equity=1000.0)

            with patch.object(control, "approval", return_value=(p, proof)), \
                 patch.object(control, "isolate", side_effect=isolated), \
                 patch.object(control, "initialize_risk_state", side_effect=initialize_risk), \
                 patch.object(control, "update_risk_state", return_value=control.new_risk_state(p, proof, 1000.0)), \
                 patch.object(control,"refresh_calendar_leases",return_value={"EURUSD":"verified"}), \
                 patch.object(control.time, "sleep", side_effect=stop_after_heartbeat):
                control.supervise(Path("unused-approved-plan.json"))

            self.assertEqual(calls, [False, True, False])
            self.assertTrue((directory / "run_state.json").exists())
            self.assertTrue((directory / "risk_state.json").exists())

    def test_emergency_stop_is_a_latched_fail_closed_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "lease.txt").write_text("live", encoding="ascii")
            control.stop(directory)
            self.assertTrue((directory / "STOP").exists())
            self.assertFalse((directory / "lease.txt").exists())

    def test_peak_equity_drawdown_halt_persists_across_restart_and_recovery(self):
        p,proof=plan(),"e"*64
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)
            state=control.new_risk_state(p,proof,1000.0)
            state=control.advance_risk_state(state,1040.0,0,now=datetime(2026,12,10,tzinfo=timezone.utc))
            control.atomic(directory/"risk_state.json",state)
            recovered=control.verify_or_create_risk_state(directory,p,proof)
            self.assertEqual(recovered["equity_high_water"],1040.0)
            breached=control.advance_risk_state(recovered,988.0,0)
            self.assertTrue(breached["drawdown_halt"])
            self.assertAlmostEqual(breached["last_drawdown_percent"],5.0)
            control.atomic(directory/"risk_state.json",breached)
            recovered_again=control.verify_or_create_risk_state(directory,p,proof)
            self.assertTrue(control.advance_risk_state(recovered_again,1050.0,0)["drawdown_halt"])
            self.assertEqual(control.advance_risk_state(recovered_again,1050.0,0)["equity_high_water"],1050.0)

    def test_three_consecutive_losses_latch_and_missing_risk_state_fails_closed(self):
        p,proof=plan(),"f"*64
        state=control.new_risk_state(p,proof,1000.0)
        halted=control.advance_risk_state(state,990.0,3,"position-3")
        self.assertTrue(halted["consecutive_loss_halt"])
        self.assertTrue(control.advance_risk_state(halted,1000.0,0,"position-4")["consecutive_loss_halt"])
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError,"must not reset"):
                control.verify_or_create_risk_state(Path(temp),p,proof)

    def test_supervisor_withdraws_lease_and_latches_stop_on_persistent_drawdown_breach(self):
        p,proof=bound(plan(),"0"*64),"0"*64
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp)/"run"
            directory.mkdir()
            control.atomic(directory/"run_state.json",control.run_state(p,proof))
            state=control.new_risk_state(p,proof,1000.0)
            state=control.advance_risk_state(state,1000.0,0)
            control.atomic(directory/"risk_state.json",state)
            def isolated(received,require_flat):
                self.assertIs(received,p)
                self.assertFalse(require_flat)
                return directory
            def breached(received,received_proof,target):
                self.assertIs(received,p)
                self.assertEqual(received_proof,proof)
                observed=control.advance_risk_state(state,950.0,0)
                control.atomic(target/"risk_state.json",observed)
                return observed
            with patch.object(control,"approval",return_value=(p,proof)), \
                 patch.object(control,"isolate",side_effect=isolated), \
                 patch.object(control,"update_risk_state",side_effect=breached):
                control.supervise(Path("unused-plan.json"))
            self.assertTrue((directory/"STOP").exists())
            self.assertFalse((directory/"lease.txt").exists())
            self.assertTrue(json.loads((directory/"risk_state.json").read_text())["drawdown_halt"])

    def test_closed_deal_history_builds_run_wide_loss_streak_and_ignores_open_positions(self):
        p=plan()
        magics=set(run_magics(p["run_id"]).values())
        magic=next(iter(magics))
        def deal(position,entry,profit,commission,time):
            return SimpleNamespace(position_id=position,entry=entry,profit=profit,commission=commission,
                                   swap=0,fee=0,time_msc=time,magic=magic)
        deals=[deal(10,0,0,0,10),deal(10,1,-2,-.1,11),
               deal(11,0,0,0,20),deal(11,1,-3,-.1,21),
               deal(12,0,0,0,30),deal(12,1,4,-.1,31),
               deal(13,0,0,0,40),deal(13,1,-1,-.1,41),
               deal(14,0,0,0,50),deal(14,1,-2,-.1,51),
               deal(15,0,0,0,60),deal(15,1,-2,-.1,61)]
        streak,latest=control.consecutive_loss_streak_from_deals(deals,[],magics,0,1,2,3)
        self.assertEqual((streak,latest),(3,15))
        active=SimpleNamespace(identifier=15,ticket=15)
        streak,latest=control.consecutive_loss_streak_from_deals(deals,[active],magics,0,1,2,3)
        self.assertEqual((streak,latest),(2,14))

    def test_lease_contract_expires_after_fifteen_seconds_and_rejects_future_or_wrong_owner(self):
        p, proof = plan(), "d" * 64
        line = f"{p['run_id']}|{p['demo_login']}|Headway-Demo|{proof}|100\n"
        self.assertTrue(control.lease_is_fresh(line, p, proof, now=115))
        self.assertFalse(control.lease_is_fresh(line, p, proof, now=116))
        self.assertFalse(control.lease_is_fresh(line.replace("|100", "|116"), p, proof, now=115))
        self.assertFalse(control.lease_is_fresh(line.replace(p["run_id"], "other-run"), p, proof, now=100))
        self.assertFalse(control.lease_is_fresh("malformed", p, proof, now=100))

    def test_non_authorizing_calendar_lease_fixture_generates_renews_and_expires(self):
        p, proof = plan(), "e" * 64
        decision={"entry_allowed":True,"broker_date":"2026-12-09","offset_minutes":120,
                  "run_id":p["run_id"],"demo_login":p["demo_login"],
                  "approval_sha256":proof,"policy_sha256":"f"*64,"record_sha256":"a"*64}
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"calendar_EURUSD.txt"
            write_runtime_lease(path,run_id=p["run_id"],login=p["demo_login"],
                approval_sha256=proof,policy_sha256="f"*64,decision=decision,
                broker_date="2026-12-09",offset_minutes=120,now_epoch=100,symbol="EURUSD")
            first=path.read_text()
            write_runtime_lease(path,run_id=p["run_id"],login=p["demo_login"],
                approval_sha256=proof,policy_sha256="f"*64,decision=decision,
                broker_date="2026-12-09",offset_minutes=120,now_epoch=103,symbol="EURUSD")
            renewed=path.read_text()
            self.assertNotEqual(first,renewed)
            fields=renewed.strip().split("|")
            self.assertEqual(fields[7],"103")
            self.assertLessEqual(118-int(fields[7]),15)
            self.assertGreater(119-int(fields[7]),15)

    def test_os_supervisor_lock_releases_even_when_lock_file_remains(self):
        with tempfile.TemporaryDirectory() as temp:
            lock = Path(temp) / "supervisor.lock"
            lock.touch()  # a stale file must not prevent a safe restart
            with control.supervisor_lock(lock):
                with self.assertRaisesRegex(ValueError, "Another forward supervisor"):
                    with control.supervisor_lock(lock):
                        self.fail("a second supervisor acquired the live OS lock")
            self.assertTrue(lock.exists())
            with control.supervisor_lock(lock):
                pass

    def test_capital_margin_snapshot_separates_broker_usage_from_local_reservations(self):
        p = bound(plan(),"9"*64)
        account=SimpleNamespace(balance=1000.0,equity=1000.0,margin=50.0,margin_initial=20.0,margin_free=930.0)
        with tempfile.TemporaryDirectory() as temp, patch.object(control,"mt5",SimpleNamespace()):
            snapshot=control.capital_margin_snapshot(account,[],[],p,"9"*64,Path(temp))
        self.assertEqual(snapshot["allocated_trading_capital"],100.0)
        self.assertEqual(snapshot["used_margin_including_unresolved"],70.0)
        self.assertEqual(snapshot["available_margin_budget"],30.0)
        self.assertFalse(snapshot["over_allocated"])

    def test_existing_exposure_over_new_equity_cap_is_reported_without_liquidation(self):
        p=bound(plan(),"8"*64)
        account=SimpleNamespace(balance=500.0,equity=500.0,margin=52.0,margin_initial=0.0,margin_free=448.0)
        with tempfile.TemporaryDirectory() as temp, patch.object(control,"mt5",SimpleNamespace()):
            snapshot=control.capital_margin_snapshot(account,[],[],p,"8"*64,Path(temp))
        self.assertTrue(snapshot["over_allocated"])
        self.assertEqual(snapshot["available_margin_budget"],0.0)
        self.assertEqual(snapshot["used_margin_including_unresolved"],52.0)

    def test_windows_sync_parser_rejects_local_cmos_and_stale_sources(self):
        now=datetime(2026,12,9,17,tzinfo=timezone.utc)
        valid="Leap Indicator: 0(no warning)\nStratum: 3 (secondary reference - syncd by (S)NTP)\nSource: time.windows.com\nLast Successful Sync Time: 12/09/2026 10:00:00 AM\n"
        self.assertTrue(control.parse_w32tm_status(valid,now)["verified"])
        local="Leap Indicator: 3(not synchronized)\nStratum: 0 (unspecified)\nSource: Local CMOS Clock\nLast Successful Sync Time: 12/09/2026 10:00:00 AM\n"
        self.assertFalse(control.parse_w32tm_status(local,now)["verified"])
        stale="Leap Indicator: 0(no warning)\nStratum: 3 (secondary reference - syncd by (S)NTP)\nSource: time.windows.com\nLast Successful Sync Time: 12/01/2026 10:00:00 AM\n"
        self.assertFalse(control.parse_w32tm_status(stale,now)["verified"])

    def test_windows_sync_parser_rejects_recent_timestamp_when_service_is_unsynchronized(self):
        now=datetime(2026,12,9,17,tzinfo=timezone.utc)
        output="Leap Indicator: 3(not synchronized)\nStratum: 0 (unspecified)\nSource: time.windows.com,0x9\nLast Successful Sync Time: 12/09/2026 04:23:22 PM\n"
        result=control.parse_w32tm_status(output,now)
        self.assertFalse(result["verified"])
        self.assertEqual(result["reason"],"windows_time_service_unsynchronized")


if __name__ == "__main__":
    unittest.main()
