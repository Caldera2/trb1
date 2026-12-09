"""Offline evidence checks for the app-scoped Headway demo interruption."""

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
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
class DemoConnectivityTest(unittest.TestCase):
    def test_terminal_startup_wait_allows_authentication_delay(self):
        self.assertGreaterEqual(maintenance.TERMINAL_STARTUP_TIMEOUT_SECONDS, 60)

    def test_maintenance_profile_is_persisted_for_terminal_restart(self):
        with TemporaryDirectory() as temp:
            data = Path(temp)
            config = data / "config"
            config.mkdir()
            common = config / "common.ini"
            common.write_text("[Charts]\nProfileLast=old_profile\n[Experts]\nEnabled=1\n", encoding="utf-16")
            maintenance.set_profile_name(data, "maintenance_run")
            self.assertEqual(maintenance.profile_name(data), "maintenance_run")

    def test_prepare_isolation_leaves_disarmed_and_submits_no_order(self):
        proof = {"tests": {}}
        with (TemporaryDirectory() as temp,
              patch.object(maintenance, "suspend") as suspend,
              patch.object(maintenance, "maintenance_profile") as profile,
              patch.object(maintenance, "launch", return_value={"connected": True, "algo": False}) as launch,
              patch.object(maintenance, "guard_isolated") as guard,
              patch.object(maintenance, "all_empty") as empty,
              patch.object(maintenance, "atomic"),
              patch.object(maintenance.mt5, "order_send") as order_send):
            directory = Path(temp)
            (directory / "config").mkdir()
            (directory / "config" / "common.ini").write_text(
                "[Charts]\nProfileLast=old_profile\n", encoding="utf-16")
            run = {"terminal_changed": False, "data": str(directory), "maintenance": "maintenance_run"}
            maintenance.prepare_disarmed_isolation(run, directory, directory / "maintenance.json", proof)
        suspend.assert_called_once()
        profile.assert_called_once_with(run)
        launch.assert_called_once_with(run, directory, "prepare_disarmed", arm=False, verify_algo=False)
        guard.assert_called_once_with(run)
        empty.assert_called_once_with(run)
        order_send.assert_not_called()
        self.assertTrue(run["terminal_changed"])
        self.assertTrue(proof["maintenance_started"])
        self.assertEqual(proof["status"], "maintenance_profile_ready_waiting_for_global_switch_off")
        self.assertFalse(proof["global_switch_off_verified"])
        self.assertEqual(proof["order_submission"], "not_called")

    def test_confirmed_network_fault_requires_disconnect_and_same_protected_position(self):
        original = SimpleNamespace(identifier=1, symbol="EURUSD", magic=9, volume=.01, sl=1.085, tp=1.090)
        changed = SimpleNamespace(**(vars(original) | {"sl": 1.084}))
        pid = 42

        def signal(directory, name, timeout):
            if name == "block-ready.json":
                (directory / name).touch()
                return dict(event="active", target_pid=pid, controller_pid=os.getpid())
            self.assertTrue((directory / "block-release.request").is_file())
            return dict(event="released", target_pid=pid, controller_pid=os.getpid())

        for final, confirmed in ((original, True), (changed, False)):
            proof = {}
            with (TemporaryDirectory() as temp,
                  patch.object(maintenance, "guard_isolated"), patch.object(maintenance, "all_empty"),
                  patch.object(maintenance, "native_run",
                               side_effect=[[{"status": state}] for state in (
                                   "OPEN_CONFIRMED", "RECOVERED", "DUPLICATE_ENTRY_BLOCKED", "CLOSE_CONFIRMED",
                                   "DUPLICATE_EXIT_BLOCKED")]) as native,
                  patch.object(maintenance, "terminals", return_value=[(pid, maintenance.TERMINAL)]),
                  patch.object(maintenance, "connect", side_effect=lambda *_, **__: nullcontext()),
                  patch.object(maintenance, "positions_protected", side_effect=[([original], []), ([final], [])]),
                  patch.object(maintenance, "snapshot_link", side_effect=[True, False, None, False, False, False, True]),
                  patch.object(maintenance, "terminal_network_cursor"),
                  patch.object(maintenance, "terminal_network_events", return_value={}),
                  patch.object(maintenance, "wait_network_signal", side_effect=signal),
                  patch.object(maintenance.time, "sleep")):
                directory = Path(temp)
                maintenance.connectivity_broker({}, directory, Path("fixture.ex5"), directory, proof)
                self.assertEqual(native.call_count, 5 if confirmed else 1)
            self.assertEqual(proof["same_position_and_protection"], confirmed)
            self.assertEqual(proof["disconnected_samples"], 3)
            self.assertEqual(proof["local_ipc_unavailable_samples"], 1)
            self.assertEqual(proof["outcome"] == "isolated_outage_and_recovery_confirmed", confirmed)

    def test_snapshot_distinguishes_local_ipc_failure_from_broker_disconnect(self):
        run = dict(data=str(Path.cwd()), login=1234)
        offline = SimpleNamespace(data_path=run["data"], connected=False)
        online = SimpleNamespace(data_path=run["data"], connected=True)
        with (patch.object(maintenance, "terminals", return_value=[(42, maintenance.TERMINAL.resolve())]),
              patch.object(maintenance.mt5, "terminal_info", side_effect=[None, offline, online]),
              patch.object(maintenance.mt5, "account_info", return_value=None),
              patch.object(maintenance.mt5, "initialize") as initialize):
            self.assertIsNone(maintenance.snapshot_link(run, 42))
            self.assertIs(maintenance.snapshot_link(run, 42), False)
            self.assertIsNone(maintenance.snapshot_link(run, 42))
            initialize.assert_not_called()

    def test_journal_filters_new_same_account_lines_by_fault_interval(self):
        stamp = datetime.now().replace(hour=12,minute=0,second=0,microsecond=0)
        start=stamp.astimezone(timezone.utc)
        release=start+timedelta(seconds=3)

        def row(delta, message):
            at=(stamp+timedelta(seconds=delta)).strftime("%H:%M:%S.%f")[:-3]
            return f"KW\t1\t{at}\tNetwork\t{message}\n"

        with TemporaryDirectory() as temp:
            run=dict(data=temp, login=1234)
            log=Path(temp)/"logs"/stamp.strftime("%Y%m%d.log")
            log.parent.mkdir()
            log.write_bytes(row(1,"'1234': connection to Headway-Demo lost").encode("utf-16"))
            cursor=maintenance.terminal_network_cursor(run)
            with log.open("ab") as stream:
                stream.write((row(-1,"'1234': connection to Headway-Demo lost")+
                              row(1,"'4321': connection to Headway-Demo lost")+
                              row(2,"'1234': connection to Headway-Demo lost")+
                              row(2.5,"'1234': authorized on Headway-Demo through example")+
                              row(4,"'1234': authorized on Headway-Demo through example")).encode("utf-16-le"))
            with patch.object(maintenance, "terminals",return_value=[(42,maintenance.TERMINAL.resolve())]):
                evidence=maintenance.terminal_network_events(run,42,cursor,start,release)
        self.assertEqual(evidence,dict(disconnect_utc=(start+timedelta(seconds=2)).isoformat(),
                                       reconnect_utc=(start+timedelta(seconds=4)).isoformat()))


if __name__ == "__main__":
    unittest.main()
