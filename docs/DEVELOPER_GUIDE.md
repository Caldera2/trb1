# Developer Guide

## Environment

Use Windows 10/11, Git with complete history, Python 3.11, PowerShell 7 (Windows PowerShell 5.1 is supported for existing operational scripts), MT5 MetaEditor for native work, and an isolated portable tester for native fixtures. Install pinned Python packages with `python -m pip install -r requirements-dev.txt`.

## Safe workflow

1. Create a branch from the relevant frozen development commit.
2. Read `AGENTS.md` and the applicable protocol before changing execution or research code.
3. Run offline checks before MetaEditor work. Keep generated files in `.validation/`.
4. Do not connect, suspend, attach, or submit from an operating account while testing source changes.
5. Record build inputs, source hashes, native compile output, test receipts and known limitations.
6. Commit small reviewable changes. Do not merge into `main` without separate approval.

From a clean clone, run `python -m compileall -q tools tests monitoring` and `python -m unittest discover -s tests`. Native setup is in [Build Guide](BUILD_GUIDE.md).
