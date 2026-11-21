"""Read-only probe of the explicit portable research terminal; never use auto-discovery."""
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import MetaTrader5 as mt5

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parents[2]
RESEARCH = PROJECT / "checks/risk_study/research_terminal"


def main():
    if not mt5.initialize(str(RESEARCH / "terminal64.exe"), portable=True, timeout=15000):
        raise RuntimeError(f"Research initialization failed: {mt5.last_error()}")
    try:
        terminal = mt5.terminal_info()
        if Path(terminal.path).resolve() != RESEARCH.resolve() or Path(terminal.data_path).resolve() != RESEARCH.resolve():
            raise RuntimeError("Refused terminal: research paths do not match")
        if terminal.trade_allowed:
            raise RuntimeError("Research automated trading is enabled; refused further reads")
        for _ in range(20):
            account = mt5.account_info()
            if account and account.login == 5636781 and account.server == "Headway-Demo" and terminal.connected:
                break
            time.sleep(0.5)
            terminal = mt5.terminal_info()
        else:
            raise RuntimeError("Research account not connected")
        if account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError("Expected demo account")
        start = datetime(2026, 7, 27, 9, 5, tzinfo=timezone.utc)
        probes = []
        for label, when in [("report_wall_clock_label", start), ("UTC_subtract_summer_offset", start-timedelta(hours=3))]:
            ticks = mt5.copy_ticks_range("EURUSD", when, when+timedelta(seconds=1), mt5.COPY_TICKS_ALL)
            probes.append({"interpretation": label, "query": when.isoformat(), "count": None if ticks is None else len(ticks),
                           "error": mt5.last_error(), "entry_ask_1_14098_matches": 0 if ticks is None else int(sum(abs(ticks["ask"]-1.14098)<0.0000001)),
                           "first_quotes": [] if ticks is None else [{key: int(t[key]) if key.startswith("time") else float(t[key]) for key in ("time", "time_msc", "bid", "ask")} for t in ticks[:3]]})
        tick = mt5.symbol_info_tick("EURUSD")
        result = {"observed_utc": datetime.now(timezone.utc).isoformat(),
                  "research_path": terminal.path, "research_data_path": terminal.data_path,
                  "research_connected": terminal.connected, "research_trade_allowed": terminal.trade_allowed,
                  "account": {"login": account.login, "server": account.server, "trade_mode": account.trade_mode},
                  "current_tick_time_label": datetime.fromtimestamp(tick.time, timezone.utc).isoformat(),
                  "time_convention_probes": probes}
        (OUT / "research_probe.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        print(json.dumps(result, indent=2), flush=True)
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
