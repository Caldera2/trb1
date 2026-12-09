"""Stage the canonical MQL5 tree and compatibility entry points for MetaEditor."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from trb1_source_locations import MQL_SOURCE_MAP, ROOT


def stage(output: Path, mql5: Path) -> dict:
    output = output.resolve()
    validation_root = (ROOT / ".validation").resolve()
    if not output.is_relative_to(validation_root) or output.exists():
        raise ValueError("Use a fresh output directory inside repository .validation.")
    output.mkdir(parents=True)
    for historical, canonical in MQL_SOURCE_MAP.items():
        shutil.copy2(ROOT / historical, output / historical)
        destination = output / canonical
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / canonical, destination)
    tests_out = output / "tests"
    tests_out.mkdir()
    for path in (ROOT / "tests").glob("ORB_*.mq*"):
        shutil.copy2(path, tests_out / path.name)
    forward_out = output / "forward_demo"
    forward_out.mkdir()
    for path in (ROOT / "forward_demo").glob("*.mqh"):
        shutil.copy2(path, forward_out / path.name)
    include = output / "MQL5" / "Include"
    include.mkdir(parents=True)
    shutil.copytree(mql5 / "Include" / "Trade", include / "Trade")
    for name in ("Object.mqh", "StdLibErr.mqh"):
        shutil.copy2(mql5 / "Include" / name, include / name)
    manifest = {
        "schema_version": 1,
        "layout": "canonical source tree plus historical root compatibility entry points",
        "source_map": MQL_SOURCE_MAP,
        "files_sha256": {},
        "never_installed": True,
    }
    for path in sorted(p for p in output.rglob("*") if p.is_file()):
        manifest["files_sha256"][path.relative_to(output).as_posix()] = sha256(path.read_bytes()).hexdigest()
    (output / "stage-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mql5", type=Path, required=True, help="MT5 MQL5 directory used only for standard headers")
    args = parser.parse_args()
    manifest = stage(args.output, args.mql5.resolve())
    print(f"Staged {len(manifest['files_sha256'])} files; never installed or attached.")


if __name__ == "__main__":
    main()
