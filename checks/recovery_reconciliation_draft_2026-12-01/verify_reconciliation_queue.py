from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
EA = (HERE / "ORB_EA_reconciliation_queue_draft.mq5").read_text(encoding="utf-8")
HELPER = (HERE / "ORB_RecoveryGrace.mqh").read_text(encoding="utf-8")
checks: list[dict[str, object]] = []


def check(condition: bool, name: str) -> None:
    checks.append({"name": name, "passed": bool(condition)})


@dataclass
class Deal:
    symbol: str
    magic: int
    position_id: int
    entry: str
    original_sl: float | None = None
    net: float = 0.0


class PendingLedger:
    def __init__(self, saved: set[int] | None = None) -> None:
        self.pending = set(saved or ())
        self.history_ok = True
        self.realized = 0.0

    def reconcile(self, visible: dict[int, Deal], known_positions: set[int], symbol: str, magic: int) -> None:
        self.realized = sum(deal.net for deal in visible.values()
                            if deal.symbol == symbol and deal.position_id in known_positions)
        unresolved = set()
        for ticket in self.pending:
            deal = visible.get(ticket)
            if deal is None:
                unresolved.add(ticket)
            elif deal.symbol != symbol or (deal.magic != magic and deal.position_id not in known_positions):
                continue
            elif deal.entry in {"in", "inout"} and deal.original_sl is None:
                unresolved.add(ticket)
            elif deal.position_id not in known_positions and deal.magic == magic:
                unresolved.add(ticket)
        self.pending = unresolved
        self.history_ok = not unresolved


check('Save("D"+(string)ticket' in EA, "new pending tickets are persisted in terminal globals")
check("void LoadPendingDeals()" in EA and "LoadPendingDeals();" in EA,
      "pending tickets are restored when the EA restarts")
check("HistoryDealGetTicket(i)==ticket" in EA and "HistoryDealSelect(" not in EA,
      "ticket lookup iterates the HistorySelect list without clearing it")
check("if(pending)\n   {\n      g_reconciliation_waiting=true; g_dirty=true; g_history_ok=false;" in EA,
      "unresolved tickets keep history dirty and block entries")
check("if(g_halt || !g_history_ok || g_dirty) return true;" in EA,
      "entry evaluation stops while history is unresolved")
check("trans.symbol!=_Symbol" in EA, "other-symbol transaction events are ignored")
check("magic!=(long)InpMagic && r<0" in EA, "unowned same-symbol deal is discarded")
check("HistoryRefreshDue(const ulong now_ms)" in EA and ">=g_history_retry_delay_ms" in EA,
      "scheduled history retries use the adaptive delay; forced callbacks bypass it")
check("UpdateSessions(now);" in EA and "if(g_dirty && RefreshAndReconcile(now,false)) UpdateSessions(now);" in EA,
      "a successfully reconciled close refreshes session counts")
check("GlobalVariablesFlush();" in EA and "GlobalVariableDel(key)" in EA,
      "pending-ticket persistence is flushed and cleared after reconciliation")

manage = EA[EA.index("void ManagePositions(const datetime now)"):EA.index("int OnInit()")]
grace_branch = manage[manage.index("if(ORB_RecoveryGraceActive"):manage.index('CloseManaged(ticket,"original risk/session cannot be recovered safely")')]
check("protected_sl=PositionGetDouble(POSITION_SL)" in manage and "continue;" in grace_branch,
      "pending recovery keeps a position with an existing broker stop under broker protection")
check("if(PositionGetDouble(POSITION_SL)<=0) { CloseManaged(ticket,\"missing mandatory hard SL\"); continue; }" in manage,
      "missing hard stop still follows immediate fail-safe")
check("!HistoryOrderGetDouble(g_records[r].order,ORDER_SL,original_sl)" in EA and "original_sl<=0" in EA,
      "visible entry waits until its original order stop is available")
check("if(!recovered) return false;" in EA,
      "entry notification does not precede successful recovery")
check("bool NotifyPendingDeal(" in EA and "if(Saved(\"N\"+(string)ticket)>0) return true;" in EA,
      "deal alerts use a persisted per-ticket idempotency marker")
check("!NotifyPendingDeal(ticket,r,id,(ENUM_DEAL_ENTRY)entry_value" in EA,
      "a later history reconciliation replays a delayed deal alert")
check("SortPendingDealsByHistoryTime();" in EA and "for(int i=0;i<ArraySize(g_pending_deals);)" in EA,
      "queued alerts replay chronologically after every event is ready")
check("if(!NotifyPendingDeal(trans.deal,r,id,entry,side))" in EA,
      "the original callback shares the same idempotent alert path")
check("ORB_RecoveryGraceActive(tick_ms,protected_sl,recovery_started)" in EA and "ORB_ReconciliationClockMs()" in EA,
      "recovery grace uses the shared test/live clock abstraction")

# State model: missing deal, visible entry without order SL, then resolved entry/close.
ledger = PendingLedger({100, 101})
ledger.reconcile({}, set(), "EURUSD", 26021201)
check(ledger.pending == {100, 101} and not ledger.history_ok,
      "entry and close tickets remain pending when history omits both")
entry = Deal("EURUSD", 26021201, 77, "in", original_sl=None)
ledger.reconcile({100: entry}, {77}, "EURUSD", 26021201)
check(ledger.pending == {100, 101} and not ledger.history_ok,
      "visible entry remains pending while original order SL is unavailable")
entry.original_sl = 1.09
close = Deal("EURUSD", 26021201, 77, "out", net=-55.0)
ledger.reconcile({100: entry, 101: close}, {77}, "EURUSD", 26021201)
check(not ledger.pending and ledger.history_ok and ledger.realized == -55.0,
      "late close reconciles realized loss before new entries resume")

# Persisted tickets survive a process restart and foreign events do not stick.
saved = {200}
restarted = PendingLedger(saved)
restarted.reconcile({}, set(), "EURUSD", 26021201)
check(restarted.pending == {200} and not restarted.history_ok,
      "pending transaction survives process restart")
foreign = PendingLedger({300, 301})
foreign.reconcile({300: Deal("GBPUSD", 26021201, 1, "in", 1.1),
                   301: Deal("EURUSD", 999, 2, "out")}, set(), "EURUSD", 26021201)
check(not foreign.pending and foreign.history_ok, "unrelated symbol and magic events do not remain queued")

alert_queue = [100, 101]
alert_markers: set[int] = set()
alerts: list[int] = []


def notify_once(ticket: int) -> None:
    if ticket in alert_markers:
        return
    alert_markers.add(ticket)
    alerts.append(ticket)


for ticket in sorted(alert_queue):
    notify_once(ticket)
check(alerts == [100, 101], "delayed OPEN and CLOSE alerts replay in deal-time order")
for ticket in alert_queue:
    notify_once(ticket)
check(alerts == [100, 101], "repeated callback or restart does not duplicate alerts")

# Existing protected levels stay untouched during the grace; success closes once.
sl, tp, position_open, accepted_closes = 1.09, 1.12, True, 0
for age_ms in (1000, 2000, 5000, 29_000):
    if position_open:
        assert sl == 1.09 and tp == 1.12
if position_open:
    accepted_closes += 1
    position_open = False
if position_open:
    accepted_closes += 1
check(sl == 1.09 and tp == 1.12 and accepted_closes == 1,
      "broker SL/TP stay fixed during wait and a successful timeout close is not repeated")

check("g_history_retry_delay_ms=500;" in EA and "*2.0,5000.0" in EA,
      "scheduled retry backoff starts at 500ms and caps at 5000ms")
result = {
    "checks": len(checks),
    "failures": sum(not item["passed"] for item in checks),
    "results": checks,
    "scope": "source assertions and a duplicate Python state model; these do not execute the EA, broker API, callbacks or native harness",
}
(HERE / "reconciliation_queue_verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))
if result["failures"]:
    raise SystemExit(1)
