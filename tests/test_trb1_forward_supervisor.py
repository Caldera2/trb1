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


def plan():
    return {
        "run_id": "restart-test-01", "demo_login": 123456,
        "terminal_data_path": r"C:\MT5\Data",
        "start_utc": "2027-06-01T00:00:00Z", "end_utc": "2027-09-01T00:00:00Z",
    }


class ForwardSupervisorTest(unittest.TestCase):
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

    def test_same_approved_run_restarts_with_open_position_and_releases_stale_lease(self):
        p, proof = plan(), "b" * 64
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "run"
            directory.mkdir()
            control.atomic(directory / "run_state.json", control.run_state(p, proof))
            (directory / "lease.txt").write_text("stale", encoding="ascii")
            calls = []

            def isolated(received, require_flat):
                calls.append(require_flat)
                self.assertIs(received, p)
                return directory

            def stop_after_heartbeat(_):
                self.assertTrue((directory / "lease.txt").exists())
                control.stop(directory)

            with patch.object(control, "HOLDOUT_END", datetime(2026, 1, 1, tzinfo=timezone.utc)), \
                 patch.object(control, "approval", return_value=(p, proof)), \
                 patch.object(control, "isolate", side_effect=isolated), \
                 patch.object(control.time, "sleep", side_effect=stop_after_heartbeat):
                control.supervise(Path("unused-approved-plan.json"))

            self.assertEqual(calls, [False, False, False])
            self.assertTrue((directory / "STOP").exists())
            self.assertFalse((directory / "lease.txt").exists())
            self.assertEqual(json.loads((directory / "run_state.json").read_text()),
                             control.run_state(p, proof))

    def test_new_enrollment_requires_flat_account_before_durable_state(self):
        p, proof = plan(), "c" * 64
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

            with patch.object(control, "HOLDOUT_END", datetime(2026, 1, 1, tzinfo=timezone.utc)), \
                 patch.object(control, "approval", return_value=(p, proof)), \
                 patch.object(control, "isolate", side_effect=isolated), \
                 patch.object(control.time, "sleep", side_effect=stop_after_heartbeat):
                control.supervise(Path("unused-approved-plan.json"))

            self.assertEqual(calls, [False, True, False])
            self.assertTrue((directory / "run_state.json").exists())

    def test_emergency_stop_is_a_latched_fail_closed_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "lease.txt").write_text("live", encoding="ascii")
            control.stop(directory)
            self.assertTrue((directory / "STOP").exists())
            self.assertFalse((directory / "lease.txt").exists())

    def test_lease_contract_expires_after_fifteen_seconds_and_rejects_future_or_wrong_owner(self):
        p, proof = plan(), "d" * 64
        line = f"{p['run_id']}|{p['demo_login']}|Headway-Demo|{proof}|100\n"
        self.assertTrue(control.lease_is_fresh(line, p, proof, now=115))
        self.assertFalse(control.lease_is_fresh(line, p, proof, now=116))
        self.assertFalse(control.lease_is_fresh(line.replace("|100", "|116"), p, proof, now=115))
        self.assertFalse(control.lease_is_fresh(line.replace(p["run_id"], "other-run"), p, proof, now=100))
        self.assertFalse(control.lease_is_fresh("malformed", p, proof, now=100))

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


if __name__ == "__main__":
    unittest.main()
