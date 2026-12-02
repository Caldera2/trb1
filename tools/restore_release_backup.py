"""Restore downloaded private release objects into a chosen local folder.

First download backup_manifest.json and trb1-objects-*.zip from the release.
This only restores files; it never starts MT5 or places trades.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.assets / "backup_manifest.json").read_text(encoding="utf-8"))
    destination = args.destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    files_by_object = {}
    for entry in manifest["files"]:
        relative = Path(entry["path"])
        target = (destination / relative).resolve()
        if relative.is_absolute() or not target.is_relative_to(destination):
            raise ValueError("Unsafe backup path")
        files_by_object.setdefault(entry["sha256"], []).append((target, entry))
    restored = 0
    for part in manifest["parts"]:
        path = args.assets / part["name"]
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""): digest.update(block)
        if digest.hexdigest() != part["sha256"]: raise ValueError("Archive checksum mismatch: " + path.name)
        with zipfile.ZipFile(path) as archive:
            for item in archive.infolist():
                sha = item.filename.removeprefix("objects/")
                if sha not in files_by_object: raise ValueError("Unknown backup object")
                targets = files_by_object[sha]
                target, entry = targets[0]
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    raise FileExistsError("Use an empty destination: " + str(target))
                digest = hashlib.sha256()
                with archive.open(item) as source, target.open("xb") as output:
                    for block in iter(lambda: source.read(1024 * 1024), b""): digest.update(block); output.write(block)
                if digest.hexdigest() != sha or target.stat().st_size != entry["size"]: raise ValueError("Restored object checksum mismatch")
                for duplicate, duplicate_entry in targets[1:]:
                    duplicate.parent.mkdir(parents=True, exist_ok=True)
                    if duplicate.exists(): raise FileExistsError("Use an empty destination: " + str(duplicate))
                    with target.open("rb") as source, duplicate.open("xb") as output: shutil.copyfileobj(source, output)
                    os.utime(duplicate, ns=(duplicate_entry["mtime_ns"], duplicate_entry["mtime_ns"]))
                os.utime(target, ns=(entry["mtime_ns"], entry["mtime_ns"]))
                restored += len(targets)
    if restored != len(manifest["files"]): raise ValueError("Incomplete restoration")
    print(f"Restored {restored} files with archive and content SHA-256 verification. MT5 was not started.")


if __name__ == "__main__": main()
