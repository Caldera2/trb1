"""Build frozen and candidate no-order fixtures in disposable folders outside the EA tree."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess

from run_trb1_v3 import ROOT

FROZEN = "83859acf79a2ed78dba0dd2297f091ddfb73ad04"
CUSTOM_HEADERS = ("ORB_Common.mqh", "ORB_Sizing.mqh")


def build(output, arm, editor, mql5):
    checkout = subprocess.check_output(["git", "ls-tree", "--name-only", FROZEN], cwd=ROOT, text=True)
    for name in checkout.splitlines():
        if name == "ORB_EA.mq5" or re.fullmatch(r"ORB_.+\.mqh", name):
            source = subprocess.check_output(["git", "show", f"{FROZEN}:{name}"], cwd=ROOT)
            (output / name).write_bytes(source)
    test_dir = output / "tests"
    test_dir.mkdir()
    include = output / "MQL5" / "Include"
    shutil.copytree(mql5 / "Include" / "Trade", include / "Trade")
    for name in ("Object.mqh", "StdLibErr.mqh"):
        shutil.copy2(mql5 / "Include" / name, include / name)
    for name in CUSTOM_HEADERS:
        shutil.copy2(output / name, include / name)
    signals = output / "ORB_V3_Signals.mqh"
    code = signals.read_text(encoding="utf-8-sig")
    if arm == "sweep_candidate":
        function = code.index("void V3FollowUpSignals")
        start = code.index("   if(fvg)\n", function)
        end = code.index("   V3InversionSignals", start)
        change = (ROOT / "tests/ORB_V41_Sweep_Candidate.mqh").read_text(encoding="utf-8")
        signals.write_text(code[:start] + change + code[end:], encoding="utf-8")
    if arm == "funnel":
        marker = "   if(origin<=0 || entry<=0 || invalidation<=0) return;"
        if code.count(marker) != 1:
            raise ValueError("Frozen emission hook location was not unique.")
        signals.write_text(code.replace(marker, "   V41Formation(model,session,direction,origin,now);\n" + marker),
                           encoding="utf-8")
    fixture = test_dir / ("ORB_V41_Funnel_Research.mq5" if arm == "funnel" else "ORB_V41_Detector_Integrity.mq5")
    source = (ROOT / "tests" / fixture.name).read_text(encoding="utf-8")
    fixture.write_text(f'#define V41_ARM "{arm}"\n' + source, encoding="utf-8")
    log = output / "compile.log"
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    subprocess.run([str(editor), f"/compile:{fixture}", f"/include:{output / 'MQL5'}", f"/log:{log}"],
                   timeout=45, startupinfo=startup)
    report = log.read_text(encoding="utf-16")
    print(arm, report.splitlines()[-1])
    if not fixture.with_suffix(".ex5").is_file() or "0 errors, 0 warnings" not in report:
        print(report)
        raise RuntimeError(f"MetaEditor failed for {arm}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--editor", type=Path, required=True)
    parser.add_argument("--mql5", type=Path, required=True)
    parser.add_argument("--funnel-only", action="store_true")
    args = parser.parse_args()
    if os.name != "nt" or args.output.exists() or args.output == ROOT:
        parser.error("Choose a fresh Windows staging directory.")
    for arm in (("funnel",) if args.funnel_only else ("frozen", "sweep_candidate", "funnel")):
        folder = args.output / arm
        folder.mkdir(parents=True)
        build(folder, arm, args.editor, args.mql5)


if __name__ == "__main__":
    main()
