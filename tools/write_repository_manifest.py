"""Write a path-only relocation inventory from Git tree metadata."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

from trb1_source_locations import EXPERIMENT_SOURCE_MAP, MQL_SOURCE_MAP, ROOT


MOVED = {
    **MQL_SOURCE_MAP,
    **EXPERIMENT_SOURCE_MAP,
    "tools/build_trb1_forward_demo.py": "tools/build/build_trb1_forward_demo.py",
    "tools/build_trb1_v41_fixtures.py": "tools/build/build_trb1_v41_fixtures.py",
    "tools/build_trb1_v42.py": "tools/build/build_trb1_v42.py",
    "tools/build_trb1_research_observer.py": "tools/build/build_trb1_research_observer.py",
    "tools/trb1_forward_control.py": "monitoring/supervisor/trb1_forward_control.py",
    "tools/trb1_forward_collect.py": "monitoring/collectors/trb1_forward_collect.py",
    "tools/trb1_forward_report.py": "monitoring/reports/trb1_forward_report.py",
}


def category(path: str) -> str:
    if path in MQL_SOURCE_MAP:
        return "core MQL5 trading engine"
    if path in EXPERIMENT_SOURCE_MAP:
        return "experimental forward-demo adapter"
    if path.startswith("checks/"):
        return "historical research or validation evidence"
    if path.startswith("tests/"):
        return "native or offline tests and fixtures"
    if path.startswith("tools/"):
        return "build, operations, research or developer tooling"
    if path.startswith("forward_demo/"):
        return "historical include-path compatibility"
    if path.startswith("README") or path.endswith(".md"):
        return "project documentation"
    return "configuration or repository support"


def write(baseline: str, output: Path) -> dict:
    raw = subprocess.check_output(["git", "ls-tree", "-r", "-l", "-z", baseline], cwd=ROOT)
    entries = []
    for record in raw.split(b"\0"):
        if not record:
            continue
        header, raw_path = record.split(b"\t", 1)
        fields = header.decode("ascii").split()
        mode, object_type, oid = fields[:3]
        original = raw_path.decode("utf-8", "surrogateescape")
        proposed = MOVED.get(original, original)
        moved = original in MOVED
        immutable = original.startswith("checks/")
        entries.append({
            "original_path": original,
            "proposed_destination": proposed,
            "purpose_category": category(original),
            "dependencies": "See REPOSITORY_AUDIT.md; paths in checks/ remain an intact evidence boundary.",
            "original_content_hash": {"algorithm": "git-blob-sha1", "value": oid},
            "verification_requirements": (["preserve path and Git object identity", "do not open sealed outcome contents"]
                                          if immutable else
                                          (["normalized frozen-source comparison", "native MetaEditor compile"]
                                           if original in MQL_SOURCE_MAP else
                                           (["historical path shim and builder test"] if moved else
                                            ["path-specific offline regression and link validation"]))),
            "migration_status": ("moved with compatibility entry point" if moved else
                                 ("preserved in place; contents not opened" if immutable else
                                  "retained in place for compatibility")),
            "compatibility_exception": ("Historical evidence path is immutable; Git tree metadata only was read."
                                        if immutable else
                                        ("Original CLI/include path remains as a thin shim." if moved else "")),
            "git_mode": mode,
            "git_object_type": object_type,
        })
    manifest = {
        "schema_version": 1,
        "inventory_commit": baseline,
        "tracked_file_count": len(entries),
        "hash_note": "Git blob SHA-1 values come from tree metadata; no checks/ blob was opened.",
        "entries": entries,
    }
    output.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "FILE_RELOCATION_MANIFEST.json")
    args = parser.parse_args()
    manifest = write(args.baseline, args.output.resolve())
    print(f"Wrote {manifest['tracked_file_count']} Git-tree entries; checks/ contents were not opened.")


if __name__ == "__main__":
    main()
