"""Read-only verification of installed frozen files and all 228 preset comparisons."""
import csv
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def values(path):
    return dict(line.split("=",1) for line in Path(path).read_text(encoding="utf-16").splitlines()
                if line and not line.startswith(";"))


def main():
    manifest = json.loads((BASE/"build_manifest.json").read_text())
    failures = []
    for name, item in manifest["files"].items():
        for label in ("installed_path","workspace_path"):
            path = Path(item[label])
            if not path.exists():
                failures.append(f"{label} missing: {path}")
            elif sha(path) != item["sha256"] or path.stat().st_size != item["bytes"]:
                failures.append(f"{label} changed: {name}")
    with (BASE/"SETTINGS_DIFF.csv").open(encoding="utf-8",newline="") as handle:
        comparisons = list(csv.DictReader(handle))
    if len(comparisons) != 228:
        failures.append("Expected 228 input comparisons")
    for index, symbol in enumerate(("EURUSD","GBPUSD","USDJPY"),26021201):
        actual = values(BASE/f"settings/ORB_{symbol}_DEMO.set")
        validated = values(BASE/f"baseline/{symbol}/basket_{symbol}.set")
        changed = {key for key in actual if actual.get(key) != validated.get(key)}
        if len(actual) != 76 or set(actual) != set(validated) or changed != {"InpMagic"} or actual["InpMagic"] != str(index):
            failures.append(f"{symbol}: unexpected input differences")
        expected = (BASE/f"baseline/{symbol}/basket_{symbol}.set").read_bytes().replace(
            f"InpMagic={validated['InpMagic']}".encode("utf-16-le"),f"InpMagic={index}".encode("utf-16-le"))
        if expected != (BASE/f"settings/ORB_{symbol}_DEMO.set").read_bytes():
            failures.append(f"{symbol}: non-magic bytes differ")
        for row in [r for r in comparisons if r["symbol"] == symbol]:
            if row["demo"] != actual.get(row["input"]) or row["validated"] != validated.get(row["input"]):
                failures.append(f"{symbol}: diff report disagrees with preset")
    print(json.dumps({"status":"FAIL" if failures else "PASS", "frozen_files":len(manifest["files"]),
                      "input_comparisons":len(comparisons),"failures":failures},indent=2))
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
