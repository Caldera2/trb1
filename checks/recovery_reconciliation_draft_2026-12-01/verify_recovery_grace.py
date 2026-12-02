from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EA = (HERE / "ORB_EA_recovery_grace_draft.mq5").read_text(encoding="utf-8")
HELPER = (HERE / "ORB_RecoveryGrace.mqh").read_text(encoding="utf-8")

checks: list[dict[str, object]] = []


def check(condition: bool, name: str) -> None:
    checks.append({"name": name, "passed": bool(condition)})


def grace_active(now_ms: int, stop_loss: float, started_ms: list[int]) -> bool:
    if stop_loss <= 0:
        return False
    if started_ms[0] == 0 or now_ms < started_ms[0]:
        started_ms[0] = now_ms
    return now_ms >= started_ms[0] and now_ms - started_ms[0] < 30_000


check("ORB_RECOVERY_GRACE_SECONDS=30" in HELPER, "shared MQL helper sets 30-second bound")
check("GetTickCount64()" in EA, "grace uses a monotonic system clock rather than broker time")
check("now_ms-started_ms<(ulong)ORB_RECOVERY_GRACE_SECONDS*1000" in HELPER,
      "MQL helper measures elapsed milliseconds")
check("ORB_RecoveryGraceActive(tick_ms,protected_sl,recovery_started)" in EA,
      "EA calls the shared recovery-grace helper")
check("g_dirty=true;\n            g_recovery_waiting=true;" in EA,
      "unresolved recent position requests another history refresh")
check("if(g_dirty && !g_recovery_waiting)" in EA,
      "OnTick preserves retry state while history is pending")
check("if(!recovered) { g_dirty=true; return; }" in EA,
      "entry notification waits for successful position recovery")

start = [0]
check(grace_active(1000, 1.09, start) and start[0] == 1000, "protected position starts monotonic grace")
check(grace_active(2000, 1.09, start), "grace persists across multiple ticks")
check(grace_active(30_000, 1.09, start), "recovery remains pending through 29 seconds")
check(not grace_active(31_000, 1.09, start), "recovery grace ends at 30 seconds")
check(not grace_active(32_000, 1.09, start), "expired position remains fail-safe eligible")
check(not grace_active(33_000, 0, start), "missing broker stop does not receive grace")
reset_start = [50_000]
check(grace_active(1000, 1.09, reset_start) and reset_start[0] == 1000,
      "system counter reset restarts bounded grace")

# Model OnTick's dirty refresh, position management, and guarded end refresh.
dirty = True
waiting = False
visible = False
recovered = False
closed = False
for tick in (1000, 2000, 3000):
    if dirty:
        dirty = False
    waiting = False
    if visible:
        recovered = True
    elif grace_active(tick, 1.09, start):
        dirty = True
        waiting = True
    else:
        closed = True
    if dirty and not waiting:
        dirty = False
check(dirty and waiting and not closed,
      "dirty reconciliation survives three ticks with unavailable history")

visible = True
tick = 4000
if dirty:
    dirty = False
waiting = False
if visible:
    recovered = True
elif grace_active(tick, 1.09, start):
    dirty = True
    waiting = True
else:
    closed = True
if dirty and not waiting:
    dirty = False
check(recovered and not closed, "late history recovers before fail-safe close")

fail_safe_start = [0]
grace_active(1000, 1.09, fail_safe_start)
fail_safe = grace_active(31_000, 1.09, fail_safe_start)
check(not fail_safe, "unresolved position reaches fail-safe after bound")

result = {
    "checks": len(checks),
    "failures": sum(not item["passed"] for item in checks),
    "results": checks,
    "scope": "static source checks and a no-send state simulation; not a native MT5 or live-account test",
}
(HERE / "recovery_grace_verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
if result["failures"]:
    raise SystemExit(1)
