# Contributing

1. Read `AGENTS.md`, relevant protocol docs, and the frozen baseline before editing.
2. Use a short-lived topic branch and keep strategy, operational, and documentation changes separate.
3. Never edit historical evidence in `checks/` to make a report match new code. Add a separately named artifact instead.
4. Run Python compileall, unittest discovery, relevant native fixtures and the applicable frozen-source builders.
5. Put generated output in ignored `.validation/`. Never copy a candidate to an active MT5 profile.
6. Record exact sources, effective settings, environment, hashes, pass/fail counts and limitations in a report.
7. Keep demo-order activation and live trading disabled unless a separate approval covers the exact build and account.

Pull requests should target the approved development branch, not `main`, and remain unmerged pending review.
