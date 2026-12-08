"""Offline assertions for resumable quote acquisition."""

from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from trb1_research_archive import MIB, PROVIDER, Slice, acquire, dataset_lock, month_bounds, read_terms
from trb1_v41_history import digest


SYMBOL = "XAGUSD"
MONTH = "2026-02"
CHUNK = 1024


def archive_data():
    source = '"Exness","Symbol","Timestamp","Bid","Ask"\n'
    start = datetime(2026, 2, 2, 7, tzinfo=timezone.utc)
    for index in range(80):
        stamp = start + timedelta(seconds=index + (900 if index >= 40 else 0))
        source += f'"exness","XAGUSD_Raw_Spread","{stamp.isoformat()}",24.990,25.000\n'
    target = BytesIO()
    with zipfile.ZipFile(target, mode="w", compression=zipfile.ZIP_STORED) as package:
        package.writestr("Exness_XAGUSD_Raw_Spread_2026_02.csv", source)
    return target.getvalue()


class Source:
    def __init__(self, data):
        self.data = data
        self.fail_once = None
        self.etag = '"original"'
        self.call_offsets = []

    def get(self, _url, start, end, revision, timeout):
        self.call_offsets.append(start)
        if start == self.fail_once:
            self.fail_once = None
            raise OSError("simulated connection interruption")
        return Slice(self.data[start:end+1], len(self.data), self.etag)


class ResumableArchiveTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "exness_raw_spread" / SYMBOL / MONTH
        self.source = Source(archive_data())

    def run_archive(self, limit=20):
        return acquire(self.root, SYMBOL, MONTH, CHUNK, limit, 20, 1, MIB, 0, 300_000,
                       read_terms(None,SYMBOL,MONTH), self.source.get)

    def test_interruption_resume_and_corrupt_chunk_replacement(self):
        self.source.fail_once = CHUNK * 2
        with self.assertRaisesRegex(OSError, "simulated"):
            self.run_archive()
        self.assertEqual(self.source.call_offsets, [0, CHUNK, CHUNK * 2])
        ledger_path = self.folder / "range_ledger.json"
        old = json.loads(ledger_path.read_text())
        self.assertEqual(set(old["chunks"]), {"0", str(CHUNK)})
        previous = self.folder / "chunks" / f"{0:012d}.bin"
        self.assertEqual(digest(previous), old["chunks"]["0"]["sha256"])
        damage = self.folder / "chunks" / f"{CHUNK:012d}.bin"
        damage.write_bytes(b"\x00" * CHUNK)
        self.source.call_offsets.clear()
        result = self.run_archive()
        self.assertEqual(self.source.call_offsets[0:2], [CHUNK, CHUNK*2])
        self.assertNotIn(0, self.source.call_offsets)
        self.assertEqual(result["status"], "verified")
        manifest = result["manifest"]
        self.assertEqual(manifest["provider"], PROVIDER)
        self.assertEqual(manifest["ticks"], 80)
        self.assertEqual(manifest["coverage"]["observed_gap_count"], 1)
        self.assertEqual(manifest["coverage"]["largest_observed_gap_msc"], 901_000)
        self.assertFalse(manifest["native_headway_execution_evidence"])
        self.assertTrue(manifest["zip_crc_verified"])
        self.assertEqual(digest(self.folder / manifest["tape"]), manifest["normalized_sha256"])
        self.source.call_offsets.clear()
        self.assertEqual(self.run_archive()["status"], "verified")
        self.assertEqual(self.source.call_offsets, [])
        (self.folder / manifest["tape"]).write_bytes(b"wrong")
        verified = self.run_archive()["manifest"]
        self.assertEqual(verified["normalized_sha256"], manifest["normalized_sha256"])
        self.assertEqual(self.source.call_offsets, [])

    def test_intentional_pause_and_changed_source_revision(self):
        paused = self.run_archive(limit=1)
        self.assertEqual(paused["status"], "paused")
        self.assertEqual(paused["verified_ranges"], 1)
        self.assertFalse((self.folder / "manifest.json").exists())
        self.source.etag = '"different"'
        with self.assertRaisesRegex(ValueError, "pinned revision"):
            self.run_archive()
        self.assertEqual(self.source.call_offsets, [0, CHUNK])

    def test_bad_member_crc_prevents_publication(self):
        altered = bytearray(self.source.data)
        index = altered.find(b"24.990")
        self.assertGreater(index, 100)
        altered[index] = ord("1")
        self.source.data = bytes(altered)
        with self.assertRaisesRegex(ValueError, "CRC"):
            self.run_archive()
        self.assertFalse((self.folder / "manifest.json").exists())

    def test_holdout_and_active_writer(self):
        with self.assertRaisesRegex(ValueError, "holdout"):
            month_bounds("2026-12")
        lock = self.root / "guard.lock"
        with dataset_lock(lock):
            with self.assertRaisesRegex(ValueError, "active writer"):
                with dataset_lock(lock):
                    self.fail("a second process could write")
        with dataset_lock(lock):
            pass


if __name__ == "__main__":
    unittest.main()
