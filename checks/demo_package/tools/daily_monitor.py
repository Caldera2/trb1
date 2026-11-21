"""Temporary read-only MT5 evidence recorder and conservative daily reviewer.

Writes only below checks/demo_package. Never trades, controls charts, starts MT5,
changes settings, or installs a service/task. --watch stops at 16:05 Lagos.
"""
from pathlib import Path
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from collections import Counter
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import time

import MetaTrader5 as mt5
import psutil

BASE = Path(__file__).resolve().parent.parent
DATA = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
TERMINAL = r"C:\Program Files\MetaTrader 5\terminal64.exe"
MAGICS = {"EURUSD": 26021201, "GBPUSD": 26021202, "USDJPY": 26021203}
UTC = timezone.utc
LAGOS = timezone(timedelta(hours=1))
BROKER = timezone(timedelta(hours=2))  # Frozen October post-EU-change observation window.
LINKED_PID = None


def now():
    return datetime.now(UTC)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, default=str) + "\n", encoding="utf-8")
    temp.replace(path)


def load(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def parse(value):
    return datetime.strptime(value, "%Y.%m.%d %H:%M:%S").replace(tzinfo=UTC)


def wall(value):
    # MT5 API epochs encode broker wall labels on this terminal; not actual UTC.
    return datetime.fromtimestamp(value, UTC).strftime("%Y-%m-%d %H:%M:%S")


def powershell(code, timeout=30):
    try:
        result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", code],
                                capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"error": "Windows readback timed out; evidence unavailable", "timeout_seconds": timeout}
    except OSError as error:
        return {"error": "Windows readback could not run: " + str(error)}
    if result.returncode:
        return {"error": result.stderr or result.stdout}
    try:
        return json.loads(result.stdout)
    except ValueError:
        return {"error": "Readback not JSON", "output": result.stdout}


def system(day):
    return powershell("$r=[ordered]@{At=(Get-Date).ToString('o');"
        "Power=Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus | Select-Object PowerOnline,Charging,Discharging;"
        "Battery=Get-CimInstance Win32_Battery | Select-Object EstimatedChargeRemaining,BatteryStatus;"
        "TimeStatus=(& w32tm /query /status /verbose 2>&1 | Out-String);"
        "FreeBytes=(Get-PSDrive C).Free}; $r | ConvertTo-Json -Depth 4")


def events(day):
    # Provider filters distinguish OS boots from unrelated events sharing ID 12.
    next_day = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
    result = powershell("$e=Get-WinEvent -FilterHashtable @{LogName='System';"
        f"StartTime=[datetime]'{day}T00:00:00';EndTime=[datetime]'{next_day}T00:00:00';Id=1074,41,42,12,13,6005,6006,6008}} "
        "-ErrorAction SilentlyContinue | Where-Object {"
        "$_.ProviderName -in @('User32','Microsoft-Windows-Kernel-Power','Microsoft-Windows-Kernel-General','EventLog')};"
        "ConvertTo-Json -InputObject @($e | Select-Object @{n='time';e={$_.TimeCreated.ToString('o')}},Id,ProviderName,Message) -Depth 3")
    return result if isinstance(result, list) else [result] if result and "error" not in result else result


def snapshot(day, out):
    global LINKED_PID
    value = {"observed_UTC": now().isoformat(), "recorder_PID": os.getpid()}
    active = [p for p in psutil.process_iter(["name", "create_time"]) if (p.info["name"] or "").lower() == "terminal64.exe"]
    if len(active) != 1:
        return {**value, "error": "Expected one already-running terminal; no launch attempted", "process_count": len(active)}
    value.update(MT5_PID=active[0].pid, MT5_started_UTC=datetime.fromtimestamp(active[0].create_time(), UTC).isoformat())
    if LINKED_PID != active[0].pid:
        if LINKED_PID is not None:
            mt5.shutdown()
        if not mt5.initialize(path=TERMINAL):
            return {**value, "error": str(mt5.last_error())}
        LINKED_PID = active[0].pid
    a, t = mt5.account_info(), mt5.terminal_info()
    if a is None or t is None:
        return {**value, "error": str(mt5.last_error())}
    if a.login != 5636781 or a.server != "Headway-Demo" or a.trade_mode != 0:
        return {**value, "error": "Unexpected account; no account change or trade attempted"}
    first = datetime.fromisoformat(day).replace(tzinfo=UTC)
    positions, orders = mt5.positions_get(), mt5.orders_get()
    deals = mt5.history_deals_get(first, first + timedelta(days=1))
    history = mt5.history_orders_get(first, first + timedelta(days=1))
    if any(v is None for v in (positions, orders, deals, history)):
        return {**value, "error": str(mt5.last_error())}
    value.update(account={k: getattr(a, k) for k in ("login", "server", "currency", "balance", "equity", "margin")},
                 terminal={"connected": t.connected, "algo_trading": t.trade_allowed},
                 positions=[p._asdict() for p in positions], orders=[p._asdict() for p in orders],
                 deals=[d._asdict() for d in deals], history_orders=[o._asdict() for o in history],
                 symbols={s: mt5.symbol_info(s)._asdict() for s in MAGICS},
                 last_ticks={s: mt5.symbol_info_tick(s)._asdict() for s in MAGICS})
    value["foreign_exposure"] = [p for p in value["positions"] + value["orders"]
                                 if p["symbol"] in MAGICS and p["magic"] != MAGICS[p["symbol"]]]
    value["missing_SL"] = [p for p in value["positions"] if p["symbol"] in MAGICS and p["sl"] <= 0]
    if value["missing_SL"]:
        save(out / "URGENT_MISSING_SL.json", value)
    save(out / "raw" / ("observation_" + now().strftime("%H%M%S") + "UTC.json"), value)
    return value


def continuity(data, first, until):
    """Keep real bracketing samples; never hide boundary outages with clipping."""
    samples = sorted(((parse(r["utc_time"]), r) for r in data), key=lambda p: p[0])
    before = [p for p in samples if p[0] <= first]
    after = [p for p in samples if p[0] >= until]
    selected = [p for p in samples if first <= p[0] <= until]
    if before and (not selected or before[-1][0] != selected[0][0]):
        selected.insert(0, before[-1])
    if after and (not selected or after[0][0] != selected[-1][0]):
        selected.append(after[0])
    pairs = [(l, r, (r[0] - l[0]).total_seconds()) for l, r in zip(selected, selected[1:])
             if l[0] < until and r[0] > first]
    gaps = [{"from_UTC": l[0].isoformat(), "to_UTC": r[0].isoformat(), "seconds": n}
            for l, r, n in pairs if n > 120]
    # A missing last row can be an ongoing outage, even without a following row.
    if selected and selected[-1][0] < until and (until - selected[-1][0]).total_seconds() > 120:
        gaps.append({"from_UTC": selected[-1][0].isoformat(), "to_UTC": until.isoformat(),
                     "seconds": (until - selected[-1][0]).total_seconds(), "open_ended": True})
    return {"first_boundary_sample_UTC": before[-1][0].isoformat() if before else None,
            "last_boundary_sample_UTC": after[0][0].isoformat() if after else None,
            "boundaries_observed": bool(before and after), "gaps_over_120s": gaps,
            "max_gap_seconds": max([n for _, _, n in pairs] + [g["seconds"] for g in gaps], default=None),
            "disconnected_rows": [r for t, r in selected if first <= t <= until and r["connected"] != "1"],
            "sample_count_in_window": sum(first <= t <= until for t, _ in samples)}


def equity(day, out, final):
    source = DATA / "MQL5/Files/equity_log_2026-10.csv"
    raw = source.read_bytes()
    (out / "raw" / "equity_month_latest.csv").write_bytes(raw)
    data = [r for r in rows(out / "raw" / "equity_month_latest.csv")
            if r["account"] == "5636781" and r["server"] == "Headway-Demo"]
    first = datetime.fromisoformat(day).replace(hour=6, tzinfo=UTC)
    end = first + timedelta(hours=9)
    measured_until = end if final else min(end, now())
    session = continuity(data, first, measured_until) if measured_until > first else {"status": "NOT STARTED", "gaps_over_120s": [], "disconnected_rows": [], "boundaries_observed": False}
    overnight = continuity(data, first - timedelta(hours=15), min(first, now()))
    current, excluded = [], []
    phase = []
    for r in data:
        utc = parse(r["utc_time"])
        reasons = []
        if r["connected"] != "1": reasons.append("disconnected")
        if Decimal(r["equity"]) <= 0: reasons.append("uninitialized/nonpositive equity")
        if (parse(r["broker_time"]) - utc).total_seconds() != 7200: reasons.append("broker timestamp not UTC+2")
        if r["broker_time"].startswith(day.replace("-", ".")):
            (excluded if reasons else current).append({"row": r, "reasons": reasons} if reasons else r)
        if utc >= datetime(2026, 10, 25, 22, tzinfo=UTC) and not reasons:
            phase.append(r)
    peak, maxdd = Decimal(0), Decimal(0)
    for r in phase:
        e = Decimal(r["equity"]); peak = max(peak, e)
        if peak: maxdd = max(maxdd, (peak - e) / peak * 100)
    latest = data[-1]
    return {"session": session, "overnight_since_yesterday_1600_Lagos": overnight,
            "latest_row": latest, "latest_age_seconds": (now() - parse(latest["utc_time"])).total_seconds(),
            "valid_day_samples": len(current), "excluded_day_rows": excluded,
            "day_start_sample": current[0] if current else None, "day_end_sample": current[-1] if current else None,
            "day_high_sampled_equity": max((float(r["equity"]) for r in current), default=None),
            "day_low_sampled_equity": min((float(r["equity"]) for r in current), default=None),
            "phase_peak": str(peak), "phase_max_sampled_drawdown_pct": str(maxdd),
            "phase_current_sampled_drawdown_pct": str((peak - Decimal(current[-1]["equity"])) / peak * 100) if peak and current else None,
            "sample_limit": "Minute samples do not prove absence of between-sample excursions; excluded raw rows are retained"}


def logs(day, out):
    records, networks, init, lifecycle = [], [], [], []
    # Include prior load and broker midnight baseline written to yesterday's PC-date log.
    days = [(datetime.fromisoformat(day) - timedelta(days=d)).strftime("%Y%m%d") for d in (1, 0)]
    for key in days:
        for directory, label in ((DATA / "MQL5/Logs", "experts"), (DATA / "Logs", "terminal")):
            source = directory / (key + ".log")
            if not source.exists(): continue
            raw = source.read_bytes(); (out / "raw" / (label + "_" + key + ".log")).write_bytes(raw)
            for number, line in enumerate(raw.decode("utf-16", errors="replace").splitlines(), 1):
                clock = re.search(r"\t(\d\d:\d\d:\d\d(?:\.\d+)?)\t", line)
                if not clock: continue
                local = datetime.strptime(key + " " + clock[1], "%Y%m%d %H:%M:%S.%f" if "." in clock[1] else "%Y%m%d %H:%M:%S").replace(tzinfo=LAGOS)
                entry = {"Lagos": local.isoformat(), "line": line, "source": str(source), "line_number": number}
                if label == "terminal" and "Network\t" in line and ("connection to Headway-Demo lost" in line or "authorized on Headway-Demo" in line):
                    networks.append(entry)
                m = re.search(r"ORB \[(EURUSD|GBPUSD|USDJPY) / (\d+)\] (.*)", line)
                if m:
                    entry.update(symbol=m[1], magic=int(m[2]), message=m[3]); records.append(entry)
                if "Initialized: explicit broker offset" in line or "EQUITY_LOGGER init" in line or "EQUITY_LOGGER ready" in line:
                    init.append(entry)
                if any(name in line for name in ("ORB_EA", "Equity_Logger")) and any(word in line.lower() for word in ("removed", "initialization failed", "unloaded", "expert stopped")):
                    lifecycle.append(entry)
    return {"records": records, "network": networks, "initializations": init, "lifecycle_warnings": lifecycle}


def bars(day, out, snapshot_value, log):
    result = {}
    first = datetime.fromisoformat(day).replace(hour=8, tzinfo=UTC)
    due = datetime.fromisoformat(day).replace(hour=6, minute=30, tzinfo=UTC)
    if now() < due or "error" in snapshot_value: return result
    for symbol in MAGICS:
        item = {}
        for label, tf, count in (("M1", mt5.TIMEFRAME_M1, 30), ("M5", mt5.TIMEFRAME_M5, 6)):
            a = mt5.copy_rates_range(symbol, tf, first, first + timedelta(minutes=30) - timedelta(seconds=1))
            rr = [{k: v.item() for k, v in zip(a.dtype.names, row)} for row in a] if a is not None else []
            step = 60 if label == "M1" else 300
            expected = list(range(int(first.timestamp()), int(first.timestamp()) + 1800, step))
            item[label] = {"count": len(rr), "complete": [r["time"] for r in rr] == expected,
                           "high": max((r["high"] for r in rr), default=None), "low": min((r["low"] for r in rr), default=None)}
            save(out / "raw" / f"{symbol}_{label}_range.json", rr)
        messages = [r for r in log["records"] if r["symbol"] == symbol and f"ORB|0|{day.replace('-', '')} range high=" in r["message"]]
        match = re.search(r"range high=([\d.]+) low=([\d.]+)", messages[-1]["message"]) if messages else None
        item["EA_range_line"] = messages[-1] if messages else None
        item["logged_high_low"] = [float(match[1]), float(match[2])] if match else None
        point = snapshot_value["symbols"][symbol]["point"]
        item["differences_points"] = {k: [(item[k]["high"] - float(match[1])) / point,
                                                (item[k]["low"] - float(match[2])) / point]
                                      for k in ("M1", "M5") if match and item[k]["complete"]}
        item["matches"] = len(item["differences_points"]) == 2 and all(abs(v) < .01 for a in item["differences_points"].values() for v in a)
        session_bars = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M5, first + timedelta(minutes=25), first.replace(hour=12))
        rr = [{k: v.item() for k, v in zip(session_bars.dtype.names, row)} for row in session_bars] if session_bars is not None else []
        save(out / "raw" / f"{symbol}_M5_entry_window.json", rr)
        item["crossings"] = []
        if match:
            high, low = float(match[1]) + 10 * point, float(match[2]) - 10 * point
            for previous, closed in zip(rr, rr[1:]):
                confirmation = closed["time"] + 300
                if not int(first.timestamp()) + 1800 <= closed["time"] or confirmation >= int(first.replace(hour=12).timestamp()): continue
                direction = "BUY" if closed["close"] > high and previous["close"] <= high else "SELL" if closed["close"] < low and previous["close"] >= low else None
                if direction: item["crossings"].append({"confirmation_broker": wall(confirmation), "side": direction, "closed": closed, "previous": previous})
        item["entry_bars_complete"] = len(rr) == 44 and all(r["time"] - l["time"] == 300 for l, r in zip(rr, rr[1:]))
        result[symbol] = item
    return result


def trade_analysis(day, out, snap, log):
    trades = []
    for d in snap.get("deals", []):
        if d["symbol"] not in MAGICS or d["entry"] != 0: continue
        symbol, pid = d["symbol"], d["position_id"]
        original = next((o for o in snap["history_orders"] if o["ticket"] == d["order"]), None)
        linked = [x for x in snap["deals"] if x["position_id"] == pid]
        exits = [x for x in linked if x["entry"] in (1, 2, 3)]
        candidates = []
        for r in log["records"]:
            if r["symbol"] != symbol: continue
            m = re.search(r"SIZING budget=([\d.]+) final_volume=([\d.]+) native_SL_loss=([\d.]+) entry=([\d.]+) SL=([\d.]+)", r["message"])
            if not m: continue
            broker_label = datetime.fromisoformat(r["Lagos"]).replace(tzinfo=None) + timedelta(hours=1)
            dt = abs((datetime.fromtimestamp(d["time"], UTC).replace(tzinfo=None) - broker_label).total_seconds())
            if dt <= 30 and abs(float(m[2]) - d["volume"]) < 1e-8:
                candidates.append((dt, r, m))
        match = min(candidates, key=lambda c: c[0]) if candidates else None
        sizing = {k: float(match[2][i]) for k, i in (("budget", 1), ("volume", 2), ("native_loss", 3), ("quote", 4), ("SL", 5))} if match else None
        point = snap["symbols"][symbol]["point"]
        direction = 1 if d["type"] == 0 else -1
        modifications = []
        for r in log["records"]:
            if r["symbol"] != symbol or "SL improved to" not in r["message"]: continue
            label = datetime.fromisoformat(r["Lagos"]).replace(tzinfo=None) + timedelta(hours=1)
            epoch = label.replace(tzinfo=UTC).timestamp()
            if d["time"] <= epoch <= (exits[-1]["time"] + 10 if exits else float("inf")):
                modifications.append({**r, "SL": float(r["message"].split("SL improved to ")[1]), "broker_label_epoch": epoch})
        price_profit = sum(x["profit"] for x in linked)
        commission = sum(x["commission"] for x in linked)
        swap, fee = sum(x["swap"] for x in linked), sum(x["fee"] for x in linked)
        # Preserve raw ticks around the first 1R trigger; use actual-fill R.
        be = {"status": "NOT MEASURED"}
        if original and original["sl"] > 0:
            risk = abs(d["price"] - original["sl"])
            threshold = d["price"] + direction * risk
            cursor = datetime.fromtimestamp(d["time"], UTC)
            end_epoch = exits[-1]["time"] if exits else max(t["time"] for t in snap["last_ticks"].values())
            last = datetime.fromtimestamp(end_epoch, UTC)
            found, error, total = None, None, 0
            while cursor <= last:
                until = min(last, cursor + timedelta(minutes=10))
                ticks = mt5.copy_ticks_range(symbol, cursor, until, mt5.COPY_TICKS_ALL)
                if ticks is None:
                    error = str(mt5.last_error()); break
                total += len(ticks)
                for tick in ticks:
                    if tick["time_msc"] < d["time_msc"]: continue
                    market = float(tick["bid"] if direction > 0 else tick["ask"])
                    if market > 0 and direction * (market - threshold) >= -point * .01:
                        found = {k: v.item() for k, v in zip(ticks.dtype.names, tick)}; break
                if found or until == last: break
                cursor = until + timedelta(milliseconds=1)
            be = {"threshold": threshold, "first_qualifying_tick": found, "ticks_read": total, "error": error,
                  "status": "TRIGGER OBSERVED" if found else "HISTORY ERROR" if error else "NO TRIGGER IN AVAILABLE HISTORY"}
            save(out / "raw" / f"BE_{pid}.json", be)
        latest = exits[-1] if exits else None
        reason = "OPEN" if not latest else "TP" if latest["reason"] == mt5.DEAL_REASON_TP else "SL" if latest["reason"] == mt5.DEAL_REASON_SL else "OTHER"
        effective_exit_reference = (modifications[-1]["SL"] if modifications else original["sl"]) if reason == "SL" and original else original["tp"] if reason == "TP" and original else None
        entry_slippage = direction * (d["price"] - sizing["quote"]) if sizing else None
        exit_slippage = direction * (effective_exit_reference - latest["price"]) if latest and effective_exit_reference else None
        usd_unit_value = snap["symbols"][symbol]["trade_contract_size"] * d["volume"] if symbol.endswith("USD") else None
        trades.append({"symbol": symbol, "position_id": pid, "opening": d, "original_order": original, "linked_deals": linked,
                       "exits": exits, "exit_reason": reason, "sizing": sizing, "sizing_log": match[1] if match else None,
                       "BE_modifications": modifications, "BE_tick_evidence": be,
                       "price_profit": price_profit, "commission": commission, "swap": swap, "fee": fee,
                       "all_in": price_profit + commission + swap + fee,
                       "planned_loss_minus_budget": sizing["native_loss"] - sizing["budget"] if sizing else None,
                       "entry_slippage_adverse_price": entry_slippage,
                       "exit_slippage_adverse_price": exit_slippage, "effective_exit_reference": effective_exit_reference,
                       "entry_slippage_adverse_USD": entry_slippage * usd_unit_value if entry_slippage is not None and usd_unit_value else None,
                       "exit_slippage_adverse_USD": exit_slippage * usd_unit_value if exit_slippage is not None and usd_unit_value else None,
                       "slippage_limit": "USD-quoted pairs: monetary components use contract size and final volume. USDJPY: price components retained; contemporaneous JPY-to-USD conversion not reconstructed, dollar components unknown. A BE stop improvement is separate from original planned SL loss."})
    return trades


def upsert(path, new, key):
    old = rows(path)
    with path.open(encoding="utf-8-sig", newline="") as h: fields = next(csv.reader(h))
    keys = {key(r) for r in new}
    retained = [r for r in old if key(r) not in keys]
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=fields); w.writeheader(); w.writerows(retained + new)
    temp.replace(path)


def export_trades(day, out, trades):
    with (BASE / "templates/daily_trades.csv").open(encoding="utf-8-sig", newline="") as h:
        fields = next(csv.reader(h))
    ledger = []
    for symbol, magic in MAGICS.items():
        owned = [t for t in trades if t["symbol"] == symbol]
        if not owned:
            ledger.append({**{k: "" for k in fields}, "date": day, "symbol": symbol, "magic": magic,
                           "session": 0, "side": "NONE", "evidence_status": "AS_OF_EXPORT_NO_ENTRY", "evidence_ref": "review_final.json or review_latest.json"})
        for tr in owned:
            d, order, sizing = tr["opening"], tr["original_order"], tr["sizing"]
            last = tr["exits"][-1] if tr["exits"] else None
            r = {k: "" for k in fields}
            values = dict(date=day, symbol=symbol, magic=d["magic"], session=0, position_id=tr["position_id"], side="BUY" if d["type"] == 0 else "SELL",
                          entry_time=wall(d["time"]), entry=d["price"], SL=order["sl"] if order else "", TP=order["tp"] if order else "", lots=d["volume"],
                          intended_entry_quote=sizing["quote"] if sizing else "", intended_risk_USD=sizing["budget"] if sizing else "", native_loss_at_SL_USD=sizing["native_loss"] if sizing else "",
                          exit_time=wall(last["time"]) if last else "", exit_price=last["price"] if last else "", exit_reason=tr["exit_reason"],
                          entry_slippage=tr["entry_slippage_adverse_price"], exit_slippage=tr["exit_slippage_adverse_price"], net_profit_USD=tr["all_in"] if last else "",
                          BE_count=len(tr["BE_modifications"]), evidence_status="READ_ONLY_RECONCILIATION_WITH_REVIEW_LIMITS", evidence_ref="trade_mechanics.json; raw/")
            r.update({k: v for k, v in values.items() if k in fields}); ledger.append(r)
    with (out / "daily_trades.csv").open("w", encoding="utf-8", newline="") as h:
        writer = csv.DictWriter(h, fieldnames=fields); writer.writeheader(); writer.writerows(ledger)


def review(day, out, snap, final):
    eq, log, ev = equity(day, out, final), logs(day, out), events(day)
    rb = bars(day, out, snap, log)
    trades = trade_analysis(day, out, snap, log) if "error" not in snap else []
    export_trades(day, out, trades)
    start = datetime.fromisoformat(day).replace(hour=7, tzinfo=LAGOS)
    end = start.replace(hour=16)
    losses = [r for r in log["network"] if start <= datetime.fromisoformat(r["Lagos"]) <= end and "connection to Headway-Demo lost" in r["line"]]
    session_inits = [r for r in log["initializations"] if start <= datetime.fromisoformat(r["Lagos"]) <= end and "ready" not in r["line"]]
    lifecycle_warnings = [r for r in log["lifecycle_warnings"] if start <= datetime.fromisoformat(r["Lagos"]) <= end]
    restart_events = [e for e in ev if e.get("ProviderName") == "User32" and e.get("Id") == 1074 or
                      e.get("ProviderName") == "Microsoft-Windows-Kernel-General" and e.get("Id") == 12 or
                      e.get("ProviderName") == "Microsoft-Windows-Kernel-Power" and e.get("Id") in (41, 42)] if isinstance(ev, list) else []
    observations = [load(p, {}) for p in sorted((out / "raw").glob("observation_*.json"))]
    during = [r for r in observations if start <= datetime.fromisoformat(r["observed_UTC"]).astimezone(LAGOS) <= end]
    bad_observations = [r for r in during if r.get("error") or not r.get("terminal", {}).get("connected", False)]
    manifest = load(BASE / "build_manifest.json", {})
    expected_files = {**manifest.get("files", {}), **manifest.get("equity_logger", {}).get("files", {})}
    integrity = []
    for name, item in expected_files.items():
        path = Path(item["installed_path"])
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        integrity.append({"name": name, "expected": item["sha256"], "actual": actual, "matches": actual == item["sha256"]})
    failures, unknown = [], []
    if not expected_files or not all(r["matches"] for r in integrity): unknown.append("frozen installed file integrity failed or unavailable")
    if snap.get("foreign_exposure"): unknown.append("foreign-magic exposure on a strategy symbol")
    if "error" in snap: unknown.append("native account observation failed: " + snap["error"])
    if not snap.get("terminal", {}).get("algo_trading", False): unknown.append("Algo Trading not verified enabled")
    if eq["session"].get("gaps_over_120s"): failures.append("logger gap >120 seconds in session")
    if eq["session"].get("disconnected_rows") or losses or bad_observations: failures.append("session disconnect or unavailable terminal")
    if restart_events or len({r.get("MT5_PID") for r in during if r.get("MT5_PID")}) > 1:
        unknown.append("restart/sleep event requires classification; no automatic intent inference")
    if not isinstance(ev, list): unknown.append("Windows event evidence unavailable")
    if session_inits: unknown.append("reinitialization during session")
    if lifecycle_warnings: unknown.append("expert removal, stop or initialization failure in session")
    if final and not eq["session"].get("boundaries_observed"): unknown.append("session boundary samples missing")
    clean = "NOT CLEAN" if failures else "INVESTIGATE" if unknown else "CLEAN" if final else "PENDING"
    rule_rows, pending = [], []
    for symbol, magic in MAGICS.items():
        owned = [t for t in trades if t["symbol"] == symbol]
        r = {f"P{i}": ("NOT EXERCISED", "No corresponding natural event observed") for i in range(1, 13)}
        if final or len(owned) > 1:
            r["P6"] = ("PASS" if len(owned) <= 1 else "FAIL", f"{len(owned)} opening deal(s), retained individually")
        if final or owned:
            late = any(datetime.fromtimestamp(t["opening"]["time"], UTC).hour >= 12 for t in owned)
            r["P7"] = ("FAIL" if late else "PASS", "Native opening times checked against 12:00 broker cutoff")
        r["P9"] = ("INVESTIGATE", "Unexpected restart/reinitialization requires review") if restart_events or session_inits else ("NOT EXERCISED", "No actual restart case tested; Wednesday test pending")
        symbol_records = [x for x in log["records"] if x["symbol"] == symbol and x["magic"] == magic]
        active_init = any("Initialized: explicit broker offset 120 minutes, ORB_DST_EU" in x["message"] for x in symbol_records)
        range_ok = rb.get(symbol, {}).get("matches", False)
        if final and not range_ok: pending.append(symbol + " native/logged range evidence missing or mismatched")
        if final and rb.get(symbol, {}).get("differences_points") and not range_ok:
            if any(abs(v) > .01 for a in rb[symbol]["differences_points"].values() for v in a):
                r["P10"] = ("FAIL", "Native range differs from logged range; halt and review")
        if not owned and final:
            skips = [x for x in symbol_records if datetime.fromisoformat(x["Lagos"]).date().isoformat() == day and ("BLOCK " in x["message"] or "DIAG " in x["message"])]
            unexplained_crossings = []
            for crossing in rb.get(symbol, {}).get("crossings", []):
                confirmation = datetime.fromisoformat(crossing["confirmation_broker"])
                covered = []
                for x in skips:
                    explicit = re.search(r"broker_time=(\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})", x["message"])
                    label = datetime.strptime(explicit[1], "%Y.%m.%d %H:%M:%S") if explicit else datetime.fromisoformat(x["Lagos"]).replace(tzinfo=None) + timedelta(hours=1)
                    if -2 <= (label - confirmation).total_seconds() <= 65:
                        covered.append(x)
                if not covered: unexplained_crossings.append(crossing)
            rb.get(symbol, {})["unexplained_crossings"] = unexplained_crossings
            quiet = active_init and range_ok and rb.get(symbol, {}).get("entry_bars_complete") and not rb.get(symbol, {}).get("crossings") and clean == "CLEAN"
            explained_skips = active_init and range_ok and rb.get(symbol, {}).get("entry_bars_complete") and skips and not unexplained_crossings
            r["P11"] = ("PASS", "Active-load init, daily range, complete M5 no-crossing evidence and uninterrupted connection") if quiet else ("NOT EXERCISED", "Named skips explain crossings; not a no-trade/no-skip quiet-day case") if explained_skips and clean == "CLEAN" else ("INVESTIGATE", "Quiet-day evidence incomplete or crossing requires explanation")
            if r["P10"][0] != "FAIL": r["P10"] = ("PASS", "Complete observed session; each crossing explained by named rejection or evidenced no-crossing day") if clean == "CLEAN" and (explained_skips or quiet) else ("INVESTIGATE", "Complete skip/crossing explanation not established")
        for tr in owned:
            d, order, sizing = tr["opening"], tr["original_order"], tr["sizing"]
            side = 1 if d["type"] == 0 else -1
            protected = order and order["sl"] > 0 and order["tp"] > 0 and side * (d["price"] - order["sl"]) > 0 and side * (order["tp"] - d["price"]) > 0
            samples = [p for obs in observations for p in obs.get("positions", []) if p["identifier"] == tr["position_id"]]
            r["P1"] = ("PASS" if protected and all(p["sl"] > 0 and p["tp"] > 0 for p in samples) else "FAIL", "Original native opening protection and available position samples checked; snapshots do not resolve every interval")
            r["P12"] = ("PASS" if d["magic"] == magic else "FAIL", f"Native magic {d['magic']}; expected {magic}")
            if sizing and order:
                quote, sl = Decimal(str(sizing["quote"])), Decimal(str(order["sl"]))
                tick = Decimal(str(snap["symbols"][symbol]["trade_tick_size"]))
                target = quote + side * 2 * abs(quote - sl)
                target = (target / tick).to_integral_value(rounding=ROUND_CEILING if side > 0 else ROUND_FLOOR) * tick
                r["P2"] = ("PASS" if abs(Decimal(str(order["tp"])) - target) < tick / 10 else "FAIL", f"Expected outward-rounded quote-based 2R TP {target}; native {order['tp']}")
                r["P4"] = ("PASS" if sizing["native_loss"] <= sizing["budget"] and abs(sizing["volume"] - d["volume"]) < 1e-8 else "FAIL", f"Native SL loss {sizing['native_loss']:.8f} / budget {sizing['budget']:.8f}; sized/fill lots {sizing['volume']}/{d['volume']}")
            else:
                r["P2"] = r["P4"] = ("INVESTIGATE", "SIZING attempt could not be uniquely reconciled to opening")
            mods, be = tr["BE_modifications"], tr["BE_tick_evidence"]
            if mods:
                correct = len(mods) == 1 and abs(mods[0]["SL"] - d["price"]) < snap["symbols"][symbol]["point"] / 10
                first_tick = be.get("first_qualifying_tick")
                after = first_tick and first_tick["time_msc"] <= mods[0]["broker_label_epoch"] * 1000 + 1000
                monotonic = all(side * (b["sl"] - a["sl"]) >= -1e-9 for a, b in zip(samples, samples[1:]))
                r["P3"] = ("PASS" if correct and after and monotonic else "INVESTIGATE", f"Successful BE lines={len(mods)}; first 1R tick={first_tick}; available SL samples monotonic={monotonic}; PC/broker timestamp uncertainty retained")
            elif be.get("first_qualifying_tick"):
                r["P3"] = ("INVESTIGATE", "1R tick observed, no successful BE line; reconcile closing tick and available management opportunity")
            elif be.get("error") or not be.get("ticks_read"): r["P3"] = ("INVESTIGATE", "BE tick history unavailable or empty")
            if tr["exit_reason"] == "SL" and sizing:
                ratio = max(0, -tr["all_in"]) / sizing["budget"]
                r["P5"] = ("FAIL" if ratio > 1.15 else "PASS", f"All-in loss/budget={ratio:.8f}; commission/swap/fees included")
            boundary = datetime.fromisoformat(day).replace(hour=17, tzinfo=UTC).timestamp()
            surviving = not tr["exits"] or tr["exits"][-1]["time"] >= boundary
            if final and surviving:
                named = [x for x in symbol_records if f"position={tr['position_id']}" in x["message"] and "Close: session hard time exit" in x["message"]]
                if named and tr["exits"]: r["P8"] = ("INVESTIGATE", "Named time-exit close observed; first available tick timing still requires review")
                elif not tr["exits"] and snap.get("last_ticks", {}).get(symbol, {}).get("time", 0) >= boundary and snap.get("terminal", {}).get("connected"):
                    r["P8"] = ("FAIL", "Position remains after exit boundary with fresh broker ticks")
                else: r["P8"] = ("INVESTIGATE", "Exit-boundary coverage or close cause unresolved")
            if final and r["P10"][0] != "FAIL":
                explained = tr["exit_reason"] in ("SL", "TP") or any(f"position={tr['position_id']}" in x["message"] and "Close: " in x["message"] for x in symbol_records)
                r["P10"] = ("PASS", "Native close reason or named EA action; native deal ledger retained") if explained and clean == "CLEAN" else ("INVESTIGATE", "Close/skip evidence or session coverage not complete")
            r["P11"] = ("NOT EXERCISED", "A natural opening occurred")
        for rule, (status, observation) in r.items():
            rule_rows.append({"broker_date": day, "phase": "PRE_START", "symbol": symbol, "check_id": rule, "status": status,
                              "observed": observation, "expected": "Frozen PASS_FAIL.md", "broker_time": now().astimezone(BROKER).strftime("%Y-%m-%d %H:%M:%S"),
                              "position_id": ";".join(str(t["position_id"]) for t in owned), "evidence_ref": f"daily/{day}/review_final.json; trade_mechanics.json; raw/", "reviewer": "Read-only daily monitor"})
    halt = any(r["status"] == "FAIL" for r in rule_rows) or Decimal(eq["phase_max_sampled_drawdown_pct"]) > 12 or bool(snap.get("missing_SL"))
    investigations = failures + unknown + pending
    if any(r["status"] == "INVESTIGATE" for r in rule_rows): investigations.append("mechanics evidence needs review")
    verdict = "STOP RULE TRIGGERED" if halt else "INVESTIGATE" if investigations or "error" in snap else "ALL CLEAR" if final else "PENDING"
    skip_counts = {}
    for symbol in MAGICS:
        causes = []
        for r in log["records"]:
            if r["symbol"] != symbol or datetime.fromisoformat(r["Lagos"]).date().isoformat() != day: continue
            diag = re.search(r"DIAG (L\d) cause=(.*?) broker_time=", r["message"])
            if "BLOCK " in r["message"]: causes.append(r["message"].split("BLOCK ", 1)[1])
            elif diag: causes.append(diag[1] + ":" + diag[2])
        skip_counts[symbol] = dict(Counter(causes))
    result = {"broker_date": day, "stage": "AFTER_SESSION" if final else "PRE_SESSION" if now().astimezone(LAGOS) < start else "INTERIM",
              "observed_UTC": now().isoformat(), "verdict": verdict, "host_clean_status": clean,
              "host_findings": investigations, "equity": eq, "network_session_losses": losses, "Windows_events": ev,
              "restart_events_requiring_classification": restart_events, "session_reinitializations": session_inits, "session_lifecycle_warnings": lifecycle_warnings,
              "snapshot": snap, "range_comparison": rb, "trades": trades, "rules": rule_rows, "skip_counts": skip_counts, "frozen_integrity": integrity,
              "session_decisions": load(out / "SESSION_STATUS.json", {}), "no_trade_or_setting_actions": True,
              "four_instances_inspection": load(out / "raw/four_instances_current.json", {}),
              "later_report_due_Lagos": None if final else day + " 16:05"}
    save(out / ("review_final.json" if final else "review_latest.json"), result)
    save(out / "equity_review.json", eq); save(out / "trade_mechanics.json", trades)
    save(out / "range_bar_comparison.json", rb); save(out / "skip_reason_counts.json", skip_counts)
    save(out / ("system_final.json" if final else "system_preflight.json"), system(day))
    clock = load(BASE / "logs/clock_checks" / (day + "_time_is.json"), {})
    clock_description = f"time.is showed {clock.get('clock_status')}, accuracy ±{clock.get('reported_accuracy_seconds')} seconds; resync attempted={clock.get('resync_attempted')}" if clock else "time.is NOT MEASURED for this date"
    text = [f"{verdict} — " + ("; ".join(investigations) if investigations else "session not complete" if not final else "recorded mechanics and sampled host checks complete"), "",
            f"{day}, {result['stage']}, PRE_START. Captured {now().astimezone(LAGOS).strftime('%H:%M:%S')} Lagos.", "",
            f"Host clean-day result: **{clean}**. Window 07:00–16:00 Lagos / 08:00–17:00 server (UTC+2). A future or incomplete session cannot PASS.", "",
            "The 26 October baseline question is closed: the six 08:48/09:00 lines all show **994.04**, none zero. User confirmed the Sunday shutdown and Monday morning restart were intentional. See [exact lines](2026-10-27/yesterday_baseline_lines.txt).", "",
            f"Morning clock: {clock_description}. Windows Time service status is retained separately in system_preflight.json/system_final.json. Phone charging/auto-off settings require user confirmation.", "",
            f"Logger latest sample age: {eq['latest_age_seconds']:.1f} s. Session gaps >120 s: {len(eq['session'].get('gaps_over_120s', []))}; disconnected samples: {len(eq['session'].get('disconnected_rows', []))}; native journal connection-loss lines: {len(losses)}.",
            f"Overnight since yesterday 16:00 Lagos: gaps >120 s={len(eq['overnight_since_yesterday_1600_Lagos']['gaps_over_120s'])}; disconnected samples={len(eq['overnight_since_yesterday_1600_Lagos']['disconnected_rows'])}. Exact intervals are retained in equity_review.json, separately from the later qualification window.", "",
            f"Native open positions: {len(snap.get('positions', []))}; pending orders: {len(snap.get('orders', []))}. No position was opened, closed or modified by this recorder.", ""]
    for symbol in MAGICS:
        range_item = rb.get(symbol)
        text.append(f"- {symbol}: range " + (json.dumps(range_item.get('logged_high_low')) + f"; matches={range_item['matches']}" if range_item else "not due or unavailable") + f"; skip counts {skip_counts[symbol]}.")
        for tr in trades:
            if tr["symbol"] == symbol:
                text.append(f"  Position {tr['position_id']}: magic {tr['opening']['magic']}, {tr['opening']['volume']} lots; sizing {tr['sizing']}; exit {tr['exit_reason']}; native commission {tr['commission']}, swap {tr['swap']}, fee {tr['fee']}.")
    text += ["", f"Valid day samples={eq['valid_day_samples']}; sampled high/low={eq['day_high_sampled_equity']}/{eq['day_low_sampled_equity']}; phase peak={eq['phase_peak']}; maximum sampled phase DD={eq['phase_max_sampled_drawdown_pct']}%. Disconnected/uninitialized rows excluded from equity metrics and retained raw.", "",
             "[Evidence and all mechanics rows](" + day + "/" + ("review_final.json" if final else "review_latest.json") + "). Unknown/unexercised cases are retained. Minute samples cannot exclude brief excursions between samples.", "",
             "Wednesday 28 October's deliberate reboot test remains NOT EXERCISED: after 16:00 Lagos, with no position or pending order, verify the four frozen programs and final magics after login. No reboot has been scheduled or performed here.", "",
             "The earliest official count is 2 November, conditional on all four 27–30 October days meeting the recorded clean-host gate. No source, binary, preset, input, global variable or Algo Trading change was made."]
    report = "\n".join(text) + "\n"
    (out.parent / (day + ".md")).write_text(report, encoding="utf-8")
    (out / ("AFTER_SESSION.md" if final else "PREFLIGHT.md")).write_text(report, encoding="utf-8")
    if final:
        upsert(BASE / "logs/DAILY_MECHANICS_REVIEW.csv", rule_rows, lambda r: (r["broker_date"], r["symbol"], r["check_id"], r["reviewer"]))
        h = rows(BASE / "logs/HOST_QUALIFICATION.csv")
        target = next(r for r in h if r["date"] == day)
        s = eq["session"]
        target.update(first_boundary_sample_UTC=s.get("first_boundary_sample_UTC") or "", last_boundary_sample_UTC=s.get("last_boundary_sample_UTC") or "",
                      max_gap_seconds=s.get("max_gap_seconds") or "", gaps_over_120s=str(len(s.get("gaps_over_120s", []))),
                      disconnected_samples=str(len(s.get("disconnected_rows", []))), unplanned_restart_status="REQUIRES CLASSIFICATION" if restart_events else "No Windows restart events observed through review", result=clean,
                      evidence_ref=f"daily/{day}/review_final.json", notes="; ".join(investigations) or "Full session observed; journal and logger connection evidence checked")
        upsert(BASE / "logs/HOST_QUALIFICATION.csv", [target], lambda r: r["date"])
        p = BASE / "logs/PRE_START_2026-10-26_to_2026-11-01.csv"
        with p.open(encoding="utf-8-sig", newline="") as h: fields = next(csv.reader(h))
        item = {k: "" for k in fields}
        item.update(broker_date=day, broker_time=now().astimezone(BROKER).strftime("%Y.%m.%d %H:%M:%S"), phase="PRE_START", symbol="ACCOUNT", case="host_clean_day", status=clean,
                    action="Read-only after-session host and mechanics review", evidence_ref=f"daily/{day}.md", notes="Verdict " + verdict + "; " + "; ".join(investigations))
        upsert(p, [item], lambda r: (r["broker_date"], r["symbol"], r["case"]))
    print(json.dumps({"stage": result["stage"], "verdict": verdict, "host": clean, "report": str(out.parent / (day + ".md"))}), flush=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date", required=True); p.add_argument("--watch", action="store_true")
    args = p.parse_args()
    if args.date not in ("2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30"):
        p.error("This frozen observation tool is restricted to the four approved qualification dates")
    out = BASE / "logs/daily" / args.date; (out / "raw").mkdir(parents=True, exist_ok=True)
    deadline = datetime.fromisoformat(args.date).replace(hour=15, minute=5, tzinfo=UTC)
    state = out / "observer_state.json"
    prior = load(state, {})
    if args.watch and prior.get("running") and psutil.pid_exists(prior.get("PID", -1)):
        raise RuntimeError("Recorder already running; do not duplicate")
    try:
        snap = snapshot(args.date, out)
        review(args.date, out, snap, now() >= deadline)
        if not args.watch or now() >= deadline: return
        save(state, {"PID": os.getpid(), "running": True, "started_UTC": now().isoformat(), "deadline_UTC": deadline.isoformat(),
                     "deadline_Lagos": args.date + " 16:05", "read_only_MT5": True, "automatic_protective_actions": False, "no_scheduled_task_or_startup_entry": True})
        last_review = time.monotonic()
        while now() < deadline:
            time.sleep(min(60, max(0, (deadline - now()).total_seconds())))
            snap = snapshot(args.date, out)
            save(out / "observer_heartbeat.json", {"UTC": now().isoformat(), "PID": os.getpid(), "MT5_PID": snap.get("MT5_PID"),
                 "error": snap.get("error"), "connected": snap.get("terminal", {}).get("connected"), "positions": len(snap.get("positions", [])), "missing_SL": snap.get("missing_SL", [])})
            if snap.get("missing_SL") or snap.get("foreign_exposure"):
                save(out / "URGENT_REVIEW.json", snap)
                print("URGENT: protection/ownership issue; recorder never intervenes in trading", flush=True)
            if time.monotonic() - last_review >= 900:
                review(args.date, out, snap, False); last_review = time.monotonic()
        review(args.date, out, snapshot(args.date, out), True)
    except Exception as error:
        save(out / "observer_failure.json", {"UTC": now().isoformat(), "error": repr(error), "no_trade_actions": True})
        raise
    finally:
        mt5.shutdown()
        if args.watch:
            save(state, {"PID": os.getpid(), "running": False, "finished_UTC": now().isoformat(), "no_trade_actions": True})


if __name__ == "__main__":
    main()
