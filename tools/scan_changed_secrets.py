"""Scan changed source/document files without opening historical checks evidence."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{24,}|sk-[A-Za-z0-9]{24,})\b"),
    re.compile(r"(?i)\b(?:api[_-]?key|password|client_secret)\s*[:=]\s*['\"]?[A-Za-z0-9/+_.=-]{20,}"),
)


def scan(base: str) -> list[str]:
    changed = subprocess.check_output(["git", "diff", "--name-only", f"{base}...HEAD"], cwd=ROOT, text=True)
    findings = []
    for name in changed.splitlines():
        if not name or name.startswith("checks/") or Path(name).suffix.lower() in {".csv", ".set", ".log", ".hst", ".bin"}:
            continue
        path = ROOT / name
        if not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeError, OSError):
            continue
        for line_number, line in enumerate(lines, 1):
            if any(pattern.search(line) for pattern in PATTERNS):
                findings.append(f"{name}:{line_number}")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    findings = scan(parser.parse_args().base)
    if findings:
        print("Potential secret pattern in changed non-checks files: " + ", ".join(findings))
        return 1
    print("Changed-file secret scan: OK (checks/ evidence was excluded)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
