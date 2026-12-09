"""Check repository-relative links in selected current documentation."""

from __future__ import annotations

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def check(paths: list[str]) -> list[str]:
    errors = []
    files = []
    for item in paths:
        p = Path(item)
        resolved = p if p.is_absolute() else ROOT / p
        files.extend([resolved] if resolved.is_file() else resolved.rglob("*.md"))
    for file in sorted(set(files)):
        if not file.is_file():
            continue
        if "project_history" in file.relative_to(ROOT).parts:
            continue
        for line_number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            for target in LINK.findall(line):
                target = target.strip().split("#", 1)[0].strip()
                if not target or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith("//"):
                    continue
                path = (file.parent / target).resolve()
                if not path.exists():
                    errors.append(f"{file.relative_to(ROOT).as_posix()}:{line_number}: missing {target}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["README.md", "docs", "AGENTS.md", "CONTRIBUTING.md", "SECURITY.md"])
    errors = check(parser.parse_args().paths)
    if errors:
        print("\n".join(errors))
        return 1
    print("Documentation links: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
