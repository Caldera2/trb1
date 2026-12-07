"""Compile V4.2 research experts against a read-only Git snapshot of the EA."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess

from build_trb1_v41_fixtures import CUSTOM_HEADERS
from run_trb1_v3 import ROOT

BASE = "00d5697a77c7dff7758b91bde4b52a94c9b8333b"
TARGETS = {
    "reliability": "ORB_V42_Detector_Reliability.mq5",
    "routing": "ORB_V42_Routing_Test.mq5",
    "monitor": "ORB_V42_Shadow_Monitor.mq5",
}


def replace_once(path, old, new):
    code = path.read_text(encoding="utf-8-sig")
    if code.count(old) != 1:
        raise ValueError(f"Could not uniquely locate a frozen insertion point in {path.name}.")
    path.write_text(code.replace(old, new, 1), encoding="utf-8")


def stage(directory, target, library):
    names = subprocess.check_output(["git", "ls-tree", "--name-only", BASE], cwd=ROOT, text=True)
    for name in names.splitlines():
        if name == "ORB_EA.mq5" or re.fullmatch(r"ORB_.+\.mqh", name):
            version = f"{BASE}:{name}"
            bytes_at_base = subprocess.check_output(["git", "show", version], cwd=ROOT)
            (directory / name).write_bytes(bytes_at_base)
    tests = directory / "tests"
    tests.mkdir()
    standard = library / "Include"
    include = directory / "MQL5" / "Include"
    shutil.copytree(standard / "Trade", include / "Trade")
    for name in ("Object.mqh", "StdLibErr.mqh"):
        shutil.copy2(standard / name, include / name)
    for name in CUSTOM_HEADERS:
        shutil.copy2(directory / name, include / name)
    if target != "reliability":
        shutil.copy2(ROOT / "tests/ORB_V42_Routing.mqh", tests)
        replace_once(directory / "ORB_V3.mqh", "bool V3Better(",
                     '#include "tests/ORB_V42_Routing.mqh"\n\nbool V3Better(')
        # Reports retain V3Quality/Protect, while the research binary has a
        # rejecting stub even if a future caller accidentally invokes V3Submit.
        source = directory / "ORB_V3_Execution.mqh"
        code = source.read_text(encoding="utf-8-sig")
        start = code.index("string V3Submit(")
        body = code.index("\n{", start)
        depth = 0
        for end in range(body + 1, len(code)):
            depth += (code[end] == "{") - (code[end] == "}")
            if depth == 0:
                break
        if depth or end <= body:
            raise ValueError("Frozen broker submission function could not be disabled.")
        source.write_text(code[:body] + '\n{ return "research_orders_disabled"; }' + code[end+1:],
                          encoding="utf-8")
        for header in ("ORB_V42_Diagnostics.mqh", "ORB_V42_Routing_Fixtures.mqh"):
            origin = ROOT / "tests" / header
            if origin.is_file():
                shutil.copy2(origin, tests)
    return Path(shutil.copy2(ROOT / "tests" / TARGETS[target], tests))


def compile_expert(directory, target, editor, library):
    fixture = stage(directory, target, library)
    log = directory / "compile.log"
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    subprocess.run([str(editor), f"/compile:{fixture}", f"/include:{directory / 'MQL5'}", f"/log:{log}"],
                   timeout=60, startupinfo=startup, check=False)
    report = log.read_text(encoding="utf-16")
    print(f"{target} {report.splitlines()[-1]}", flush=True)
    if not fixture.with_suffix(".ex5").is_file() or "0 errors, 0 warnings" not in report:
        print(report)
        raise ValueError(f"MetaEditor failed for {target}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--editor", type=Path, required=True)
    parser.add_argument("--mql5", type=Path, required=True)
    parser.add_argument("--targets", nargs="+", choices=TARGETS, default=list(TARGETS))
    args = parser.parse_args()
    if os.name != "nt" or args.output.exists():
        parser.error("Use a fresh Windows build directory.")
    for target in args.targets:
        directory = args.output.resolve() / target
        directory.mkdir(parents=True)
        compile_expert(directory, target, args.editor.resolve(), args.mql5.resolve())


if __name__ == "__main__":
    main()
