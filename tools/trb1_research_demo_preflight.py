"""Inspect operational isolation without sending orders, reading deals, or restarting MT5."""

from datetime import datetime, timezone
import argparse
import json
from pathlib import Path

import psutil


def report(path):
    path = path.resolve()
    matching = []
    for process in psutil.process_iter(["name", "exe", "pid"]):
        try:
            if (process.info["name"] or "").lower() == "terminal64.exe" and process.info["exe"]:
                if Path(process.info["exe"]).resolve() == path:
                    matching.append(process.info["pid"])
        except (OSError, psutil.AccessDenied, psutil.NoSuchProcess):
            continue
    if len(matching) != 1:
        raise ValueError("The expected operating terminal must already be running exactly once.")
    import MetaTrader5 as mt5

    if not mt5.initialize(path=str(path), timeout=3500):
        raise ValueError("Read-only access to the existing terminal was unavailable.")
    try:
        terminal, account = mt5.terminal_info(), mt5.account_info()
        if not terminal or not account or Path(terminal.path).resolve() != path.parent:
            raise ValueError("Read-only connection did not match the expected running terminal.")
        open_positions, pending_orders = mt5.positions_total(), mt5.orders_total()
        if open_positions is None or pending_orders is None:
            raise ValueError("Could not verify the open position and pending order counts.")
        return dict(
            inspected_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            terminal="operating_installation", pid=matching[0], connected=terminal.connected,
            headway_demo=account.server=="Headway-Demo" and account.trade_mode==mt5.ACCOUNT_TRADE_MODE_DEMO,
            terminal_algo_enabled=terminal.trade_allowed, account_expert_enabled=account.trade_expert,
            open_positions=open_positions, pending_orders=pending_orders,
            verified_separate_demo_account=False, actual_demo_fixture_executed=False,
            restart_performed=False, decision="shared_operating_environment_requires_isolation")
    finally:
        mt5.shutdown()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--running-terminal",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    evidence=report(args.running_terminal)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(evidence,indent=2))


if __name__=="__main__":
    main()
