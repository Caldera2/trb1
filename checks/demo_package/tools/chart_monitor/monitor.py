"""Separate read-only MT5 observer. No trading or terminal-control interface."""
from __future__ import annotations

import argparse
import base64
import calendar
import html
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

HOME = Path(__file__).resolve().parent
UTC = timezone.utc
LAGOS = timezone(timedelta(hours=1))
READ_METHODS = frozenset({
    "initialize", "shutdown", "last_error", "terminal_info", "account_info",
    "positions_get", "orders_get", "symbol_info_tick", "copy_rates_from_pos",
    "history_orders_get", "history_deals_get",
})


def utc_now():
    return datetime.now(UTC)


def load(path, default):
    if not path.exists():
        return default
    # A corrupt persisted state is an error, not permission to replay old deals.
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    replace_retry(temp, path)


def replace_retry(source, target):
    # OneDrive/browser file readers can briefly hold an otherwise safe output.
    for attempt in range(20):
        try:
            source.replace(target)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(.1)


def append_log(runtime, prefix, value):
    path = runtime / (prefix + "-" + utc_now().strftime("%Y-%m") + ".jsonl")
    if path.exists() and path.stat().st_size > 5 * 1024 * 1024:
        path.replace(path.with_suffix(".jsonl.1"))
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(value, ensure_ascii=True, separators=(",", ":")) + "\n")


def broker_offset(now):
    def change(month):
        day = calendar.monthrange(now.year, month)[1]
        value = datetime(now.year, month, day, 1, tzinfo=UTC)
        return value - timedelta(days=(value.weekday() + 1) % 7)
    return 180 if change(3) <= now < change(10) else 120


def market_expected_open(symbol, now):
    if symbol in ("BTC", "ETH", "SOL"):
        return True
    hour = 24 - broker_offset(now) // 60
    return not (now.weekday() == 5 or (now.weekday() == 4 and now.hour >= hour)
                or (now.weekday() == 6 and now.hour < hour))


def account_matches(account, config):
    return account is not None and all(getattr(account, attr, None) == config[key]
        for attr, key in (("login", "account_login"), ("server", "account_server"),
                          ("trade_mode", "account_trade_mode"), ("currency", "account_currency")))


class ReadOnlyApi:
    """Fail closed if the observer tries any SDK method outside this allowlist."""
    def __init__(self, module):
        object.__setattr__(self, "_module", module)

    def __getattr__(self, name):
        if name not in READ_METHODS:
            raise RuntimeError("Not an allowed MT5 read operation: " + name)
        return getattr(self._module, name)


class Collector:
    def __init__(self, config):
        import MetaTrader5 as module
        import psutil
        self.api, self.constants, self.psutil = ReadOnlyApi(module), module, psutil
        self.config = config
        self.pid = None
        self.charts = {}
        self.chart_checked = None
        self.next_chart = 0.0

    def close(self):
        if self.pid is not None:
            self.api.shutdown()  # Disconnects only this Python IPC client.
        self.pid = None

    def matching_processes(self):
        wanted = os.path.normcase(os.path.abspath(self.config["terminal_path"]))
        matches = []
        for proc in self.psutil.process_iter(["name", "exe", "create_time"]):
            try:
                if ((proc.info["name"] or "").lower() == "terminal64.exe"
                    and proc.info["exe"]
                    and os.path.normcase(os.path.abspath(proc.info["exe"])) == wanted):
                    matches.append(proc)
            except (self.psutil.NoSuchProcess, self.psutil.AccessDenied):
                continue
        return matches

    def poll(self, state):
        now = utc_now()
        base = {"observed_UTC": now.isoformat(), "observed_Lagos": now.astimezone(LAGOS).isoformat(),
                "monitor_PID": os.getpid(), "read_only": True}
        processes = self.matching_processes()
        if len(processes) != 1:
            self.close()
            return {**base, "health": "TERMINAL_NOT_UNIQUE_OR_NOT_RUNNING", "matching_processes": len(processes)}
        proc = processes[0]
        if proc.pid != self.pid:
            self.close()
            if not proc.is_running():
                return {**base, "health": "TERMINAL_STOPPED_BEFORE_CONNECT"}
            # Never call initialize when no matching terminal is already running.
            # No credentials or account-switch call is used.
            if not self.api.initialize(path=self.config["terminal_path"], timeout=5000):
                return {**base, "health": "IPC_READ_CONNECTION_FAILED", "error": str(self.api.last_error())}
            self.pid = proc.pid
            self.charts, self.next_chart = {}, 0.0
        ti, ai = self.api.terminal_info(), self.api.account_info()
        base["terminal_PID"] = proc.pid
        if not account_matches(ai, self.config):
            self.charts = {}
            return {**base, "health": "ACCOUNT_MISMATCH_PAUSED", "expected_account": self.config["account_login"],
                    "observed_account": getattr(ai, "login", None)}
        base["account"] = {k: getattr(ai, k) for k in ("login", "server", "currency", "balance", "equity", "profit", "margin", "margin_free")}
        if ti is None or not ti.connected:
            return {**base, "health": "BROKER_DISCONNECTED"}
        positions, orders = self.api.positions_get(), self.api.orders_get()
        if positions is None or orders is None:
            return {**base, "health": "EXPOSURE_READ_FAILED", "error": str(self.api.last_error())}
        symbols = set(self.config["symbols"])
        orders = [o._asdict() for o in orders if o.symbol in symbols]
        positions = [p._asdict() for p in positions if p.symbol in symbols]
        tracked = {int(t) for t in state.get("tracked_orders", self.config["watched_order_tickets"])}
        tracked.update(o["ticket"] for o in orders)
        # Broad end boundary includes this broker's wall-label epochs. We retain
        # native broker timestamps; order-ticket lookups below need no clock guess.
        start = datetime.fromisoformat(self.config["history_start_broker_date"]).replace(tzinfo=UTC)
        deals = self.api.history_deals_get(start, now + timedelta(days=1))
        if deals is None:
            return {**base, "health": "DEAL_HISTORY_READ_FAILED", "error": str(self.api.last_error())}
        c = self.constants
        reason_names = {getattr(c, "DEAL_REASON_" + name): name
                        for name in ("CLIENT", "MOBILE", "WEB", "EXPERT", "SL", "TP", "SO")}
        entry_names = {getattr(c, "DEAL_ENTRY_" + name): name for name in ("IN", "OUT", "INOUT", "OUT_BY")}
        deal_rows = []
        for deal in deals:
            if deal.symbol in symbols and deal.type in (c.DEAL_TYPE_BUY, c.DEAL_TYPE_SELL):
                d = deal._asdict()
                d["reason_label"] = reason_names.get(deal.reason, "OTHER")
                d["entry_label"] = entry_names.get(deal.entry, "OTHER")
                deal_rows.append(d)
        history = []
        active = {o["ticket"] for o in orders}
        final = state.get("terminal_orders", {})
        states = {getattr(c, "ORDER_STATE_" + name): name for name in ("STARTED", "PLACED", "CANCELED", "PARTIAL", "FILLED", "REJECTED", "EXPIRED")}
        for ticket in sorted(tracked - active):
            if str(ticket) in final:
                continue
            result = self.api.history_orders_get(ticket=ticket)
            if result is None:
                return {**base, "health": "ORDER_HISTORY_READ_FAILED", "error": str(self.api.last_error())}
            for order in result:
                row = order._asdict()
                row["state_label"] = states.get(order.state, "OTHER")
                history.append(row)
        quotes = {}
        for symbol in self.config["symbols"]:
            tick = self.api.symbol_info_tick(symbol)
            quote_read_at = utc_now()
            quotes[symbol] = None if tick is None else {
                "bid": tick.bid, "ask": tick.ask, "native_broker_time": tick.time,
                "observed_UTC": quote_read_at.isoformat(),
                "age_seconds": max(0.0, quote_read_at.timestamp() + broker_offset(quote_read_at)*60 - tick.time),
                "market_hours_estimated_open": market_expected_open(symbol, now)}
        if time.monotonic() >= self.next_chart:
            fresh = {}
            for symbol in self.config["symbols"]:
                fresh[symbol] = {}
                for label in ("H1", "M15", "M5"):
                    bars = self.api.copy_rates_from_pos(symbol, getattr(c, "TIMEFRAME_"+label), 1, 3)
                    fresh[symbol][label] = None if bars is None else [
                        {k: int(b[k]) if k == "time" else float(b[k])
                         for k in ("time", "open", "high", "low", "close")} for b in bars]
            self.charts, self.chart_checked = fresh, utc_now().isoformat()
            self.next_chart = time.monotonic() + self.config["chart_seconds"]
        if not account_matches(self.api.account_info(), self.config):
            self.charts = {}
            return {**base, "health": "ACCOUNT_CHANGED_DURING_READ_PAUSED"}
        return {**base, "health": "OK", "algo_trading_enabled": ti.trade_allowed,
                "positions": positions, "orders": orders, "deals": deal_rows,
                "order_history": history, "tracked_orders": sorted(tracked), "quotes": quotes,
                "chart_checked_UTC": self.chart_checked, "charts": self.charts}


class Engine:
    def __init__(self, config, state=None):
        self.config, self.state = config, state if state is not None else {}
        for key, default in (("seen_deals", []), ("terminal_orders", {}), ("flags", {}),
                             ("pending_target_alerted", []), ("tracked_orders", config["watched_order_tickets"])):
            self.state.setdefault(key, default.copy())

    def process(self, snapshot):
        events = []
        def event(kind, title, message, **data):
            events.append({"UTC": snapshot["observed_UTC"], "kind": kind, "title": title, "message": message, **data})
        def flag(key, active, kind, title, message, **data):
            old = self.state["flags"].get(key, False)
            self.state["flags"][key] = active
            if active and not old:
                event(kind, title, message, **data)
        previous_health = self.state.get("health")
        self.state["health"] = snapshot["health"]
        if snapshot["health"] != "OK":
            if snapshot["health"] != previous_health:
                event("MONITOR_PAUSED", "MT5 monitor needs attention", snapshot["health"] + "; observation paused. No trading or account changes were made.")
            return events
        if previous_health and previous_health != "OK":
            event("MONITOR_RECOVERED", "MT5 monitoring restored", "Expected account is connected; read-only observation has resumed.")
        currency = snapshot["account"]["currency"]
        self.state["tracked_orders"] = snapshot["tracked_orders"]
        live_ids = {p["identifier"] for p in snapshot["positions"]}
        totals = {}
        for d in snapshot["deals"]:
            net = sum(d.get(k, 0.0) for k in ("profit", "commission", "swap", "fee"))
            totals[d["position_id"]] = totals.get(d["position_id"], 0.0) + net
        seen = set(self.state["seen_deals"])
        volumes = {}
        for d in sorted(snapshot["deals"], key=lambda row: (row.get("time_msc", row.get("time", 0)*1000), row["ticket"])):
            position = d["position_id"]
            if d["entry_label"] == "IN":
                volumes[position] = volumes.get(position, 0.0) + d["volume"]
            elif d["entry_label"] in ("OUT", "OUT_BY") and position in volumes:
                volumes[position] = max(0.0, volumes[position] - d["volume"])
            ticket = str(d["ticket"])
            if ticket in seen:
                continue
            seen.add(ticket)
            symbol, position = d["symbol"], d["position_id"]
            if d["entry_label"] == "IN":
                event("FILL", symbol + " position opened", f'{d["volume"]:g} lot filled at {d["price"]:g}; position {position}.', deal_ticket=d["ticket"], position_id=position)
            elif d["entry_label"] in ("OUT", "OUT_BY"):
                reason = d["reason_label"]
                kind = "EXIT_TP" if reason == "TP" else "EXIT_SL" if reason == "SL" else "EXIT_OTHER"
                partial = volumes[position] > 1e-8 if position in volumes else position in live_ids
                net = sum(d.get(k, 0.0) for k in ("profit", "commission", "swap", "fee"))
                label = "partial exit" if partial else "exit"
                event(kind, f'{symbol} {reason} {label}',
                      f'Broker reason {reason}; fill {d["price"]:g}. Deal net {net:+.2f} {currency}; position net to date {totals[position]:+.2f} {currency}.',
                      deal_ticket=d["ticket"], position_id=position, reason=reason,
                      partial=partial, deal_net=net, position_net_to_date=totals[position], currency=currency)
            elif d["entry_label"] == "INOUT":
                event("REVERSAL", symbol + " position reversed", f'Broker INOUT deal {d["ticket"]}; inspect position {position}.')
        self.state["seen_deals"] = sorted(seen)
        for order in snapshot["order_history"]:
            key, label = str(order["ticket"]), order["state_label"]
            if label in ("CANCELED", "EXPIRED", "REJECTED", "FILLED"):
                if key not in self.state["terminal_orders"] and label != "FILLED":
                    event("ORDER_"+label, order["symbol"]+" pending order "+label.lower(),
                          f'Order {key}: broker state {label}. No position profit is implied.', order_ticket=order["ticket"])
                self.state["terminal_orders"][key] = label
        current_position_ids = {str(p["ticket"]) for p in snapshot["positions"]}
        for key in list(self.state["flags"]):
            if key.startswith(("missing_sl:", "missing_tp:")) and key.split(":", 1)[1] not in current_position_ids:
                self.state["flags"][key] = False
        for p in snapshot["positions"]:
            for field in ("sl", "tp"):
                flag("missing_"+field+":"+str(p["ticket"]), p[field] <= 0,
                     "MISSING_"+field.upper(), "URGENT: "+p["symbol"]+" missing "+field.upper(),
                     f'Position {p["ticket"]} has no {field.upper()}. The read-only monitor cannot add protection.', position_id=p["identifier"])
        alerted = set(self.state["pending_target_alerted"])
        for o in snapshot["orders"]:
            q = snapshot["quotes"].get(o["symbol"])
            if not q or q["bid"] <= 0 or q["ask"] <= 0 or q["age_seconds"] > self.config["quote_stale_seconds"]:
                continue
            # BUY-family order types are even; SELL-family types are odd.
            sell = o["type"] % 2 == 1
            visited = o["tp"] > 0 and (q["ask"] <= o["tp"] if sell else q["bid"] >= o["tp"])
            key = str(o["ticket"])
            if visited and key not in alerted:
                alerted.add(key)
                event("PENDING_TARGET_VISITED", o["symbol"]+" target visited BEFORE entry",
                      f'Order {key} is still pending at {o["price_open"]:g}; target {o["tp"]:g} was visited without a fill. This is NOT a TP exit or profit. Order left unchanged.', order_ticket=o["ticket"])
        self.state["pending_target_alerted"] = sorted(alerted)
        for symbol, q in snapshot["quotes"].items():
            stale = not q or q["bid"] <= 0 or q["ask"] <= 0 or (q["market_hours_estimated_open"] and q["age_seconds"] > self.config["quote_stale_seconds"])
            flag("stale_quote:"+symbol, stale, "STALE_QUOTE", symbol+" quote unavailable/stale",
                 "Quote missing or older than 120 seconds during estimated market hours. Check connection and broker data.")
        flag("algo_off", not snapshot["algo_trading_enabled"], "ALGO_OFF", "MT5 Algo Trading is OFF",
             "EA management may be disabled. Existing broker-held pending orders and SL/TP remain with the broker. No switch was changed.")
        return events


def notify_sync(event):
    args = [r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-File", str(HOME/"notify.ps1")]
    for name, text in (("TitleBase64", event["title"]), ("MessageBase64", event["message"])):
        args += ["-"+name, base64.b64encode(text.encode("utf-8")).decode("ascii")]
    result = subprocess.run(args, capture_output=True, text=True, timeout=20,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {"UTC": utc_now().isoformat(), "kind": event["kind"], "returncode": result.returncode,
            "stdout": result.stdout[-2000:], "stderr": result.stderr[-2000:]}


class Notifications:
    def __init__(self, runtime, enabled):
        self.runtime, self.enabled = runtime, enabled
        self.tasks = queue.Queue()
        self.thread = threading.Thread(target=self.run, daemon=True, name="Windows-alerts")
        self.thread.start()

    def run(self):
        while True:
            event = self.tasks.get()
            try:
                if event is None:
                    return
                try:
                    result = notify_sync(event)
                except Exception as exc:
                    result = {"UTC": utc_now().isoformat(), "kind": event["kind"], "error": repr(exc)}
                append_log(self.runtime, "notification_delivery", result)
            finally:
                self.tasks.task_done()

    def publish(self, event):
        append_log(self.runtime, "events", event)
        if self.enabled:
            self.tasks.put(event)

    def close(self):
        self.tasks.put(None)
        self.thread.join(timeout=25)


def dashboard(runtime, snapshot):
    esc = lambda x: html.escape(str(x))
    def table(headers, rows):
        return '<table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>'
    account = snapshot.get("account", {})
    currency = account.get("currency", "USC")
    lines = ['<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="15"><title>MT5 read-only monitor</title>',
             '<style>body{font:16px Segoe UI,sans-serif;background:#101820;color:#edf3f8;max-width:1200px;margin:32px auto;padding:0 16px}table{width:100%;border-collapse:collapse;margin:16px 0 28px}td,th{text-align:left;padding:10px;border-bottom:1px solid #344857}th{color:#8ed7eb}small{color:#bccbd4}.status{font-size:22px}</style></head><body>',
             '<h1>MT5 read-only monitor</h1>', '<p class="status">'+esc(snapshot["health"])+'</p>',
             '<p>Last checked (Lagos): '+esc(snapshot["observed_Lagos"])+'. This page refreshes; an old timestamp means monitoring is not current.</p>',
             '<p>Account '+esc(account.get("login", "not verified"))+' | Balance '+esc(account.get("balance", "unknown"))+' '+esc(currency)+' | Equity '+esc(account.get("equity", "unknown"))+' | Floating P/L '+esc(account.get("profit", "unknown"))+'</p>']
    lines += ['<h2>Pending orders</h2>', table(["Symbol", "Ticket", "Type", "Lots", "Entry", "SL", "TP"],
        [(o["symbol"], o["ticket"], {2:"Buy limit",3:"Sell limit",4:"Buy stop",5:"Sell stop"}.get(o["type"],o["type"]), o["volume_current"], o["price_open"], o["sl"], o["tp"]) for o in snapshot.get("orders", [])]),
        '<h2>Open positions</h2>', table(["Symbol", "Ticket", "Lots", "Entry", "Current", "SL", "TP", "Floating "+currency],
        [(p["symbol"],p["ticket"],p["volume"],p["price_open"],p["price_current"],p["sl"],p["tp"],f'{p["profit"]:+.2f}') for p in snapshot.get("positions", [])]), '<h2>Six chart summaries</h2>']
    charts = snapshot.get("charts", {})
    rows = []
    for symbol, q in snapshot.get("quotes", {}).items():
        trend = []
        for tf in ("H1", "M15", "M5"):
            bars = charts.get(symbol, {}).get(tf)
            trend.append("No bars" if not bars else ("Up candle" if bars[-1]["close"]>bars[-1]["open"] else "Down candle" if bars[-1]["close"]<bars[-1]["open"] else "Flat candle"))
        rows.append((symbol, q["bid"] if q else "none", q["ask"] if q else "none", round(q["age_seconds"],1) if q else "unknown", *trend))
    lines += [table(["Symbol", "Bid", "Ask", "Quote age sec", "Last closed H1", "Last closed M15", "Last closed M5"], rows),
              '<p><small>Chart refresh UTC: '+esc(snapshot.get("chart_checked_UTC", "unknown"))+'. Candle directions are observations, not SMC entry signals. Broker deal reasons determine exit alerts; a pending target visit is not profit. No trading or automatic account switch is performed. Windows alerts are local, not chat/phone notifications.</small></p></body></html>']
    temp = runtime/"status.html.tmp"
    temp.write_text('\n'.join(lines), encoding="utf-8")
    replace_retry(temp, runtime/"status.html")


def acquire_lock(runtime):
    import msvcrt
    handle = (runtime/"monitor.lock").open("a+b")
    if handle.tell() == 0:
        handle.write(b"0"); handle.flush()
    handle.seek(0)
    try:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        handle.close()
        raise SystemExit("Another monitor already holds the lock.")
    return handle


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--notify-test", action="store_true")
    args = parser.parse_args()
    config = load(HOME/"config.json", None)
    runtime = (HOME/config["runtime_relative"]).resolve()
    runtime.mkdir(parents=True, exist_ok=True)
    if args.notify_test:
        result = notify_sync({"kind":"TEST", "title":"MT5 read-only monitor: test", "message":"Local alerts are configured for account 6533241. This is a test; no trade was opened, changed or closed."})
        append_log(runtime, "notification_delivery", result)
        print(json.dumps(result))
        return
    lock = acquire_lock(runtime)
    save(runtime/"process.json", {"PID":os.getpid(), "started_UTC":utc_now().isoformat(), "script":str(Path(__file__).resolve())})
    (runtime/"monitor.pid").write_text(str(os.getpid()), encoding="ascii")
    state = load(runtime/"state.json", {})
    engine, collector = Engine(config, state), Collector(config)
    notifications = Notifications(runtime, config["notifications"] and not args.once)
    last_cycle, last_minute = None, None
    if not args.once:
        notifications.publish({"UTC":utc_now().isoformat(), "kind":"STARTED", "title":"MT5 read-only monitoring started", "message":"Account 6533241; orders every 15 seconds, six charts every minute. Local notifications only. No trading commands."})
    try:
        while not (runtime/"stop.request").exists():
            cycle_start = time.monotonic()
            now = utc_now()
            prior_utc = state.get("last_check_UTC")
            if prior_utc and (now-datetime.fromisoformat(prior_utc)).total_seconds()>max(45,config["poll_seconds"]*3):
                notifications.publish({"UTC":now.isoformat(), "kind":"MONITOR_GAP", "title":"MT5 monitoring gap detected", "message":"No monitor sample since "+prior_utc+". Sleep, shutdown or a stopped monitor may have interrupted observation."})
            try:
                snapshot = collector.poll(state)
                events = engine.process(snapshot)
            except Exception as exc:
                snapshot = {"observed_UTC":now.isoformat(), "observed_Lagos":now.astimezone(LAGOS).isoformat(), "monitor_PID":os.getpid(), "read_only":True, "health":"READ_ERROR", "error":repr(exc)}
                events = engine.process(snapshot)
            state["last_check_UTC"] = snapshot["observed_UTC"]
            state["monitor_PID"] = os.getpid()
            save(runtime/"state.json", state)
            save(runtime/"latest.json", snapshot)
            dashboard(runtime, snapshot)
            for event in events:
                notifications.publish(event)
            minute = snapshot["observed_UTC"][:16]
            if minute != last_minute:
                append_log(runtime, "minute_samples", {k:v for k,v in snapshot.items() if k not in ("deals","order_history","charts")})
                last_minute = minute
            if args.once:
                print(json.dumps({"health":snapshot["health"], "observed_UTC":snapshot["observed_UTC"], "orders":len(snapshot.get("orders", [])), "positions":len(snapshot.get("positions", [])), "events":[e["kind"] for e in events]}))
                break
            delay = max(.1,config["poll_seconds"]-(time.monotonic()-cycle_start))
            deadline = time.monotonic()+delay
            while time.monotonic()<deadline and not (runtime/"stop.request").exists():
                time.sleep(min(.5,max(.01,deadline-time.monotonic())))
    finally:
        collector.close()
        notifications.close()
        save(runtime/"process.json", {"PID":os.getpid(), "stopped_UTC":utc_now().isoformat(), "script":str(Path(__file__).resolve())})
        lock.close()


if __name__ == "__main__":
    main()
