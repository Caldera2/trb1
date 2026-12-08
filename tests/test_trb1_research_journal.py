import csv
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from trb1_research_journal import HOLDOUT_START, MIB, JournalError, health, ingest, iter_rows
from trb1_v41_history import TAPE

import numpy as np


STAMP = HOLDOUT_START - 7*86_400_000


def emit(path, records):
    with path.open("w",newline="",encoding="utf-8") as stream:
        output=csv.DictWriter(stream,records[0].keys())
        output.writeheader()
        output.writerows(records)


def signal(stamp=None, setup="12", native="shadow_eligible"):
    stamp = stamp or STAMP
    return dict(symbol="EURUSD",arm="independent",strategy="FVG",setup=setup,direction="1",
                session="0",origin=str(STAMP//1000-900),formation_closed=str(STAMP//1000-300),
                reference="1.10001",structural_stop="1.0999",decision_msc=str(stamp),
                native_reason=native,qualification="Shadow",bid="1.1",ask="1.10001",point="0.00001")


def make_segment(folder, signals=None, completed=True, heartbeat=False):
    folder.mkdir()
    if signals is None:
        signals=[signal()]
    count=2
    tape=np.array([(STAMP,1.1,1.10001),(STAMP+301_000,1.1,1.10001)],dtype=TAPE)
    tape.tofile(folder/"quotes.bin")
    emit(folder/"signals.csv",signals)
    emit(folder/"exposure.csv",[dict(decision=STAMP//1000,bar=STAMP//1000,symbol="EURUSD",
         strategy="FVG",direction=1,nominal_session=0,scheduled="true",available="true",reason="")])
    if completed:
        emit(folder/"complete.csv",[{"from":STAMP//1000,"until":STAMP//1000+600,"quote_count":count,
                                      "last_quote":STAMP+301_000,"signal_count":len(signals),"status":"closed"}])
    if heartbeat:
        emit(folder/"health.csv",[dict(state="closed_after_segment_limit",sequence="1",
             wall_time=STAMP//1000+301,quote_msc=STAMP+301_000,segment_bytes="200",spool_bytes="200",free_mib="900")])
    return folder


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.db=self.root/"evidence.sqlite"

    def load(self, folder, **kwargs):
        return ingest(self.db,folder,"EURUSD","independent","synthetic",min_free=0,**kwargs)

    def test_interrupted_segment_then_resume_and_repeat(self):
        source=make_segment(self.root/"initial",completed=False)
        with self.assertRaisesRegex(JournalError,"still open"):
            self.load(source)
        closed=make_segment(self.root/"closed")
        shutil.copy2(closed/"complete.csv",source/"complete.csv")
        self.assertEqual(self.load(source)["new_events"],2)
        self.assertEqual(self.load(closed)["status"],"already_imported")
        self.assertEqual(len(list(iter_rows(self.db,"signals"))),1)
        self.assertEqual(health(self.db,verify=True)["segments"][0]["observed_gaps"],1)
        self.assertEqual(health(self.db,verify=True)["segments"][0]["longest_gap_msc"],301_000)

    def test_distinct_segment_deduplicates_and_health_warns(self):
        self.load(make_segment(self.root/"normal"))
        later=make_segment(self.root/"budget",heartbeat=True)
        self.assertEqual(self.load(later)["duplicate_events"],2)
        details=health(self.db,verify=True)
        self.assertEqual(details["issues"],["collection_stopped_at_limit"])
        retained=list(iter_rows(self.db,"signals"))
        self.assertEqual(len(retained),1)
        self.assertEqual(retained[0]["activity_class"],"synthetic")
        self.assertEqual(len(retained[0]["signals_sha256"]),64)

    def test_conflict_rolls_back_prior_inserts_in_same_segment(self):
        self.load(make_segment(self.root/"first"))
        second=make_segment(self.root/"second", signals=[signal(setup="13"),signal(native="spread_to_stop")])
        with self.assertRaisesRegex(JournalError,"Conflicting"):
            self.load(second)
        self.assertEqual(len(health(self.db)["segments"]),1)
        self.assertEqual([row["setup"] for row in iter_rows(self.db,"signals")],["12"])

    def test_different_geometry_may_share_native_id(self):
        source=make_segment(self.root/"different", signals=[signal(),signal() | {"reference":"1.10002"}])
        self.load(source)
        self.assertEqual(len(list(iter_rows(self.db,"signals"))),2)

    def test_holdout_cutoff_is_checked_before_quotes(self):
        source=make_segment(self.root/"holdout")
        emit(source/"complete.csv",[{"from":HOLDOUT_START//1000,"until":HOLDOUT_START//1000+600,
             "quote_count":"2","last_quote":STAMP+301_000,"signal_count":"1","status":"closed"}])
        with patch("trb1_research_journal.match_quotes",side_effect=AssertionError("Holdout tape opened")):
            with self.assertRaisesRegex(JournalError,"allowed interval"):
                self.load(source)

    def test_quota_rolls_back_oversized_event(self):
        source=make_segment(self.root/"many",signals=[signal()|{"extra":"x"*(100*MIB//1024)}])
        with self.assertRaises((JournalError,sqlite3.Error)):
            self.load(source,database_limit=64*1024)
        self.assertEqual(list(iter_rows(self.db,"signals")),[])
        self.assertLess(self.db.stat().st_size,64*1024)

    def test_modified_source_is_reported(self):
        source=make_segment(self.root/"mutable")
        self.load(source)
        path=source/"quotes.bin"
        original=path.read_bytes()
        path.write_bytes(bytes([original[0]^1])+original[1:])
        self.assertEqual(health(self.db,verify=True)["issues"],["segment_source_integrity"])

    def test_live_spool_distinguishes_idle_feed_from_stale_writer(self):
        path=self.root/"TRB1_V42_test_EURUSD_quotes.bin"
        path.write_bytes(b"q")
        heartbeat=path.with_name("TRB1_V42_test_EURUSD_health.csv")
        heartbeat.write_text("heartbeat\n",encoding="utf-8")
        old=time.time()-60
        os.utime(path,(old,old))
        result=health(self.db,spool=self.root,stale_seconds=10)
        self.assertFalse(result["open_segments"][0]["stale"])
        self.assertGreaterEqual(result["open_segments"][0]["quote_idle_seconds"],59)
        os.utime(heartbeat,(old,old))
        self.assertIn("stale_unclosed_segment",health(self.db,spool=self.root,stale_seconds=10)["issues"])


if __name__=="__main__":
    unittest.main()
