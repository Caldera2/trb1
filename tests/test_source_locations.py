from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from trb1_source_locations import MQL_SOURCE_MAP, normalize_to_historical, repository_root, source_path


class SourceLocationTest(unittest.TestCase):
    def test_root_resolves_from_nested_canonical_source(self):
        self.assertEqual(repository_root(source_path("ORB_EA.mq5")), ROOT.resolve())

    def test_historical_root_paths_still_exist_as_thin_shims(self):
        for historical, canonical in MQL_SOURCE_MAP.items():
            with self.subTest(historical=historical):
                shim = (ROOT / historical).read_text(encoding="utf-8")
                self.assertIn(canonical.replace("\\", "/"), shim.replace("\\", "/"))
                self.assertLess(len(shim), 256)

    def test_canonical_sources_match_both_frozen_baselines_except_include_paths(self):
        for revision in ("5852791155e9cce8bacf000d6c4400b8589b5fe5",
                         "036fc6ca9c54915ea3eb4f2812acb15688c53d0b"):
            for historical in MQL_SOURCE_MAP:
                with self.subTest(revision=revision[:7], historical=historical):
                    frozen = subprocess.check_output(
                        ["git", "show", f"{revision}:{historical}"], cwd=ROOT)
                    canonical = normalize_to_historical(
                        historical, source_path(historical, ROOT).read_bytes())
                    self.assertEqual(canonical.replace(b"\r\n", b"\n"),
                                     frozen.replace(b"\r\n", b"\n"))
                    self.assertTrue(hashlib.sha256(source_path(historical, ROOT).read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
