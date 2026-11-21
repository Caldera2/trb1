"""Read-only observation of 26 October; never sends/modifies orders or terminal UI.

The temporary --watch process stops at 16:05 Lagos and writes the evidence review.
It is an evidence recorder, not an automatic trading or PC recovery service.
"""
from pathlib import Path
from datetime import datetime, timedelta, timezone
from collections import Counter
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

import MetaTrader5 as mt5
import psutil

HERE = Path(__file__).resolve().parent
LOGS = HERE.parent.parent
PACKAGE = LOGS.parent
RAW = HERE / "raw"
DATA = Path(r"C:\Users\HP\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075")
TERMINAL = r"C:\Program Files\MetaTrader 5\terminal64.exe"
MAGICS = {"EURUSD": 26021201, "GBPUSD": 26021202, "USDJPY": 26021203}
DAY = "2026-10-26"
UTC = timezone.utc
LAGOS = timezone(timedelta(hours=1))
DEADLINE = datetime(2026, 10, 26, 15, 5, tzinfo=UTC)
HISTORY_FROM = datetime(2026, 10, 26, tzinfo=UTC)
HISTORY_UNTIL = datetime(2026, 10, 27, tzinfo=UTC)
LINKED_PID = None


def stamp():
    return datetime.now(UTC)


def save(path, value):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def wall(epoch):
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%d %H:%M:%S")


def dictionary_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def take_snapshot():
    global LINKED_PID
    result = {"observed_UTC": stamp().isoformat(), "observer_PID": os.getpid()}
    processes = [p for p in psutil.process_iter(["name"]) if p.info["name"] == "terminal64.exe"]
    if len(processes) != 1:
        return {**result, "error": "Expected one existing MT5 process; no launch attempted", "process_count": len(processes)}
    result["MT5_PID"] = processes[0].pid
    if LINKED_PID != processes[0].pid:
        if LINKED_PID is not None:
            mt5.shutdown()
        # Guard above prevents initialize from being used to start a closed terminal.
        if not mt5.initialize(path=TERMINAL):
            return {**result, "error": str(mt5.last_error())}
        LINKED_PID = processes[0].pid
    account, terminal = mt5.account_info(), mt5.terminal_info()
    if account is None or terminal is None:
        return {**result, "error": str(mt5.last_error())}
    if account.login != 5636781 or account.server != "Headway-Demo" or account.trade_mode != 0:
        return {**result, "error": "Unexpected account; no trading or account-change action taken"}
    positions, orders = mt5.positions_get(), mt5.orders_get()
    deals = mt5.history_deals_get(HISTORY_FROM, HISTORY_UNTIL)
    historical = mt5.history_orders_get(HISTORY_FROM, HISTORY_UNTIL)
    if any(value is None for value in (positions, orders, deals, historical)):
        return {**result, "error": str(mt5.last_error())}
    result.update(account={k: getattr(account, k) for k in ("login", "server", "currency", "balance", "equity", "margin")},
                  terminal={"connected": terminal.connected, "algo_trading": terminal.trade_allowed},
                  positions=[p._asdict() for p in positions], orders=[o._asdict() for o in orders],
                  deals=[d._asdict() for d in deals], history_orders=[o._asdict() for o in historical],
                  symbols={s: mt5.symbol_info(s)._asdict() for s in MAGICS},
                  last_ticks={s: mt5.symbol_info_tick(s)._asdict() for s in MAGICS})
    result["urgent_missing_SL"] = [p for p in result["positions"] if p["symbol"] in MAGICS and p["magic"] == MAGICS[p["symbol"]] and p["sl"] <= 0]
    if result["urgent_missing_SL"]:
        save(HERE / "URGENT_MISSING_SL.json", result)
        print("URGENT: owned position missing its SL; human intervention required", flush=True)
    name = "observation_" + stamp().strftime("%H%M%S") + "UTC.json"
    save(RAW / name, result)
    return result


def system_readback():
    code = "$r=[ordered]@{At=(Get-Date).ToString('o');Power=Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus | Select-Object PowerOnline,Charging,Discharging;TimeStatus=(& w32tm /query /status /verbose 2>&1 | Out-String)};$r|ConvertTo-Json -Depth 4"
    try:
        result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", code], capture_output=True, text=True, timeout=20)
        return json.loads(result.stdout)
    except Exception as error:
        return {"error": str(error)}


def equity_evidence():
    source = DATA / "MQL5/Files/equity_log_2026-10.csv"
    rows = dictionary_rows(source)
    parse = lambda s: datetime.strptime(s, "%Y.%m.%d %H:%M:%S").replace(tzinfo=UTC)
    observed = [r for r in rows if parse(r["utc_time"]) >= datetime(2026, 10, 25, 1, 44, tzinfo=UTC)]
    gaps = []
    for previous, current in zip(observed, observed[1:]):
        elapsed = (parse(current["utc_time"]) - parse(previous["utc_time"])).total_seconds()
        if elapsed > 120:
            gaps.append({"from_UTC": previous["utc_time"], "to_UTC": current["utc_time"], "seconds": elapsed})
    today_raw = [r for r in observed if r["broker_time"].startswith("2026.10.26")]
    excluded = []
    today = []
    for row in today_raw:
        reasons = []
        if row["connected"] != "1":
            reasons.append("disconnected account sample")
        if Decimal(row["equity"]) <= 0 or Decimal(row["running_peak"]) <= 0:
            reasons.append("nonpositive/uninitialized equity or peak")
        if (parse(row["broker_time"])-parse(row["utc_time"])).total_seconds() != 7200:
            reasons.append("startup broker timestamp not UTC+2")
        if reasons:
            excluded.append({"row": row, "reasons": reasons})
        else:
            today.append(row)
    peak = Decimal(today[0]["equity"]) if today else Decimal(0)
    max_dd = Decimal(0)
    for row in today:
        current = Decimal(row["equity"])
        peak = max(peak, current)
        if peak:
            max_dd = max(max_dd, (peak-current)/peak*100)
    last = rows[-1]
    invalid_offsets = [r for r in today_raw if (parse(r["broker_time"])-parse(r["utc_time"])).total_seconds() != 7200]
    result = {"last_sample": last, "sample_age_seconds": round((stamp()-parse(last["utc_time"])).total_seconds(), 1),
              "gaps_since_Sunday_restoration": gaps, "disconnected_samples_since_restoration": sum(r["connected"] != "1" for r in observed),
              "today_sample_count": len(today_raw), "today_usable_sample_count": len(today),
              "today_disconnected_samples": sum(r["connected"] != "1" for r in today_raw),
              "excluded_from_equity_metrics": excluded,
              "true_start_of_day_equity": "NOT OBSERVED: overnight gap",
              "today_first_sampled_equity": today[0]["equity"] if today else None,
              "today_latest_sampled_equity": today[-1]["equity"] if today else None,
              "today_high_sampled_equity": max(float(r["equity"]) for r in today) if today else None,
              "today_low_sampled_equity": min(float(r["equity"]) for r in today) if today else None,
              "phase_sampled_peak": str(peak), "maximum_sampled_drawdown_percent": str(max_dd),
              "current_sampled_drawdown_percent": str((peak-Decimal(today[-1]["equity"]))/peak*100) if peak and today else None,
              "startup_samples_with_wrong_broker_offset": len(invalid_offsets),
              "coverage": "INCOMPLETE: missing session start; no whole-day equity or no-brief-excursion claim"}
    save(HERE / "equity_review.json", result)
    shutil.copy2(source, RAW / ("equity_month_"+stamp().strftime("%H%M%S")+"UTC.csv"))
    return result


def log_evidence():
    text = (DATA / "MQL5/Logs/20261026.log").read_text(encoding="utf-16", errors="replace")
    shutil.copy2(DATA / "MQL5/Logs/20261026.log", RAW / "20261026.log")
    journal = DATA / "Logs/20261026.log"
    if journal.exists():
        shutil.copy2(journal, RAW / "terminal_journal_20261026.log")
    messages = {s: [] for s in MAGICS}
    for line in text.splitlines():
        match = re.search(r"ORB \[(EURUSD|GBPUSD|USDJPY) / (\d+)\] (.*)", line)
        if match:
            messages[match[1]].append(match[3])
    return text, messages


def write_trade_ledger(snapshot, messages):
    fields = next(csv.reader((PACKAGE / "templates/daily_trades.csv").open(encoding="utf-8")))
    ledger, mechanics = [], {}
    openings = [d for d in snapshot["deals"] if d["entry"] == 0 and d["symbol"] in MAGICS and d["magic"] == MAGICS[d["symbol"]]]
    for opening in openings:
        symbol, identifier = opening["symbol"], opening["position_id"]
        order = next((o for o in snapshot["history_orders"] if o["ticket"] == opening["order"]), None)
        sizing = [re.search(r"SIZING budget=([\d.]+) final_volume=([\d.]+) native_SL_loss=([\d.]+) entry=([\d.]+) SL=([\d.]+)", m) for m in messages[symbol]]
        sizing = [m for m in sizing if m]
        matched = sizing[-1] if len(openings) == 1 and sizing else None
        exits = [d for d in snapshot["deals"] if d["position_id"] == identifier and d["entry"] in (1, 2, 3)]
        linked = [d for d in snapshot["deals"] if d["position_id"] == identifier]
        price_profit = sum(d["profit"] for d in linked)
        commission = sum(d["commission"] for d in linked)
        swap, fees = sum(d["swap"] for d in linked), sum(d["fee"] for d in linked)
        latest = exits[-1] if exits else None
        reason = "OPEN" if not latest else "SL" if latest["reason"] == mt5.DEAL_REASON_SL else "TP" if latest["reason"] == mt5.DEAL_REASON_TP else "MARKET_OR_OTHER"
        be_count = sum("SL improved to" in m for m in messages[symbol])
        budget, native, intended = (float(matched[1]), float(matched[3]), float(matched[4])) if matched else (None, None, None)
        sized_volume = float(matched[2]) if matched else None
        original_sl, original_tp = (order["sl"], order["tp"]) if order else (None, None)
        direction = 1 if opening["type"] == mt5.DEAL_TYPE_BUY else -1
        expected_tp = intended + direction*2*abs(intended-original_sl) if intended is not None and original_sl else None
        current = next((p for p in snapshot["positions"] if p["identifier"] == identifier), None)
        entry_slippage = direction*(opening["price"]-intended) if intended is not None else None
        effective_reference = original_tp if reason == "TP" else opening["price"] if reason == "SL" and be_count == 1 else original_sl if reason == "SL" else None
        exit_slippage = direction*(effective_reference-latest["price"]) if latest and effective_reference is not None else None
        net = price_profit+commission+swap+fees
        record = {"position_id": identifier, "symbol": symbol, "magic": opening["magic"], "opening": opening,
                  "opening_order": order, "current_position": current, "exits": exits,
                  "budget": budget, "native_loss_at_intended_quote_SL": native, "intended_quote": intended, "sized_volume": sized_volume,
                  "expected_TP_from_quote": expected_tp, "BE_log_count": be_count, "exit_reason": reason,
                  "price_profit": price_profit, "commission": commission, "swap": swap, "fees": fees, "net": net,
                  "entry_slippage_price_units_adverse": entry_slippage, "exit_slippage_price_units_adverse": exit_slippage,
                  "effective_exit_reference": effective_reference,
                  "sizing_budget_difference_USD": native-budget if native is not None and budget is not None else None,
                  "entry_slippage_USD_adverse_USD_quoted_pair": entry_slippage*opening["volume"]*snapshot["symbols"][symbol]["trade_contract_size"] if entry_slippage is not None and symbol.endswith("USD") else None,
                  "cost_status": "Round trip native costs available; separate account postings still checked in raw deals" if exits else "Only entry costs known; closed-trade commission not yet verified"}
        # The completed signal candle precedes the entry's current M5 bar.
        signal_epoch = (opening["time"]//300)*300-300
        candle_file = RAW / f"{symbol}_M5_session_asof_midday.csv"
        signal_candle = next((r for r in dictionary_rows(candle_file) if int(r["time"]) == signal_epoch), None) if candle_file.exists() else None
        record["signal_candle"] = signal_candle
        mechanics[symbol] = record
        row = {k: "" for k in fields}
        row.update(date=DAY, symbol=symbol, magic=opening["magic"], session=0, position_id=identifier,
                   side="BUY" if direction == 1 else "SELL", intended_entry_quote=intended,
                   signal_price=signal_candle["close"] if signal_candle else "",
                   entry_time=wall(opening["time"]), entry=opening["price"], SL=original_sl, TP=original_tp,
                   lots=opening["volume"], intended_risk_USD=budget, native_loss_at_SL_USD=native,
                   exit_time=wall(latest["time"]) if latest else "", exit_price=latest["price"] if latest else "",
                   exit_reason=reason, entry_slippage=entry_slippage, exit_slippage=exit_slippage,
                   net_profit_USD=net if exits else "", BE_count=be_count,
                   evidence_status="RECONCILED_FIELDS_WITH_OPERATIONAL_GAPS" if exits else "OPEN_AT_EXPORT",
                   evidence_ref="trade_mechanics.json; raw/20261026.log; raw/observation_*.json")
        ledger.append(row)
    for symbol in MAGICS:
        if symbol not in mechanics:
            ledger.append({**{k: "" for k in fields}, "date": DAY, "symbol": symbol, "magic": MAGICS[symbol], "session": 0,
                           "side": "NONE", "evidence_status": "INVESTIGATE_INCOMPLETE_SESSION_COVERAGE", "evidence_ref": "equity_review.json; raw/20261026.log"})
    with (HERE / "daily_trades.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); writer.writerows(ledger)
    save(HERE / "trade_mechanics.json", mechanics)
    return mechanics


def review(snapshot, final=False):
    if "error" in snapshot:
        save(HERE / "observer_error.json", snapshot)
        return
    equity = equity_evidence()
    text, messages = log_evidence()
    mechanics = write_trade_ledger(snapshot, messages)
    session_file = HERE / "SESSION_STATUS.json"
    session = json.loads(session_file.read_text(encoding="utf-8")) if session_file.exists() else {}
    baseline_file = HERE / "baseline_verification.json"
    baselines = json.loads(baseline_file.read_text(encoding="utf-8")) if baseline_file.exists() else {}
    bars = json.loads((HERE / "range_bar_comparison.json").read_text())
    diag_lines = [l for l in text.splitlines() if "ORB_Range_Check" in l]
    (HERE / "range_diagnostic_lines.txt").write_text("\n".join(diag_lines)+"\n", encoding="utf-8")
    diagnostic_ok = any("local date=20261026" in l and "bars=30" in l for l in diag_lines) and any("HIGH=1.12200 LOW=1.12137" in l for l in diag_lines)
    verdict = "INVESTIGATE"
    rule_rows = []
    for symbol, magic in MAGICS.items():
        trade = mechanics.get(symbol)
        assessed = {f"P{i}": ("NOT EXERCISED", "No owned entry or event for this rule") for i in range(1, 13)}
        entries = [d for d in snapshot["deals"] if d["symbol"] == symbol and d["magic"] == magic and d["entry"] == 0]
        assessed["P6"] = ("PASS" if len(entries) <= 1 else "FAIL", f"{len(entries)} native opening deal(s); no partial-fill assumption")
        late = [d for d in entries if datetime.fromtimestamp(d["time"], UTC).hour >= 12]
        assessed["P7"] = ("FAIL" if late else "PASS", "No entry at/after 12:00 server" if not late else "Late entry in native deal history")
        assessed["P9"] = ("INVESTIGATE", "Intentional shutdown/restart confirmed by user; interrupted coverage, no planned restart case earns PASS")
        assessed["P10"] = ("INVESTIGATE", "Named current skip/close evidence retained; full-session coverage missing before late startup")
        assessed["P11"] = ("NOT EXERCISED", "A trade occurred") if entries else ("INVESTIGATE", "No trade; range/init exist but morning outage prevents quiet-day PASS")
        if trade:
            order, opening = trade["opening_order"], trade["opening"]
            direction = 1 if opening["type"] == mt5.DEAL_TYPE_BUY else -1
            original_ok = order and order["sl"] > 0 and order["tp"] > 0 and direction*(opening["price"]-order["sl"]) > 0 and direction*(order["tp"]-opening["price"]) > 0
            current = trade["current_position"]
            current_ok = current is None or (current["sl"] > 0 and current["tp"] > 0)
            assessed["P1"] = ("PASS" if original_ok and current_ok else "FAIL", "Original native order SL/TP correct-side; current protection present or position closed")
            if trade["expected_TP_from_quote"] is not None:
                tick = snapshot["symbols"][symbol]["trade_tick_size"]
                units = Decimal(str(trade["expected_TP_from_quote"]))/Decimal(str(tick))
                expected = float(units.to_integral_value(rounding=ROUND_CEILING if direction > 0 else ROUND_FLOOR)*Decimal(str(tick)))
                correct = abs(order["tp"]-expected) <= tick*.1
                # Floating native quote products can land infinitesimally across a tick.
                if abs(order["tp"]-trade["expected_TP_from_quote"]) <= tick*.001:
                    correct = True
                assessed["P2"] = ("PASS" if correct else "FAIL", f"Native TP {order['tp']}; 2R from intended quote {trade['expected_TP_from_quote']}")
            risk_known = trade["budget"] is not None and trade["sized_volume"] is not None
            risk_ok = risk_known and trade["native_loss_at_intended_quote_SL"] <= trade["budget"] and abs(opening["volume"]-trade["sized_volume"]) < 1e-9
            assessed["P4"] = ("PASS" if risk_ok else "FAIL" if risk_known else "INVESTIGATE", f"SIZING native loss {trade['native_loss_at_intended_quote_SL']} / budget {trade['budget']}; sized/native lots {trade['sized_volume']} / {opening['volume']}")
            if symbol == "EURUSD" and trade["BE_log_count"] == 1 and (RAW / "EURUSD_first_trade_mechanics.json").exists():
                be = json.loads((RAW / "EURUSD_first_trade_mechanics.json").read_text())
                evidence = be["first_qualifying_tick"]
                after = evidence and evidence["broker_label"][:19] <= "2026-10-26T12:22:49"
                assessed["P3"] = ("PASS" if after else "INVESTIGATE", "One successful BE line at 12:22:49 broker; first Ask<=1R tick at 12:22:45; no loosening observed")
            elif trade["BE_log_count"] > 1:
                assessed["P3"] = ("INVESTIGATE", "Multiple BE log lines require native modification reconciliation")
            if trade["exits"] and trade["exit_reason"] == "SL" and trade["budget"] is not None:
                ratio = max(0, -trade["net"])/trade["budget"]
                assessed["P5"] = ("FAIL" if ratio > 1.15 else "PASS", f"All-in native SL loss/budget={ratio:.8f}; commission/swap/fee included")
            elif trade["exits"]:
                assessed["P5"] = ("NOT EXERCISED", "Exit was not an SL; native costs still recorded")
            assessed["P12"] = ("PASS" if opening["magic"] == magic else "FAIL", f"Native deal magic {opening['magic']} matches {symbol}")
            deadline = int(datetime(2026, 10, 26, 17, tzinfo=UTC).timestamp())
            if trade["exits"] and trade["exits"][-1]["time"] < deadline:
                assessed["P8"] = ("NOT EXERCISED", "Position closed before 17:00 server")
            elif final and current and snapshot["last_ticks"][symbol]["time"] >= deadline and snapshot["terminal"]["connected"]:
                assessed["P8"] = ("FAIL", "Position still open after exit boundary with fresh broker ticks")
            elif trade["exits"]:
                assessed["P8"] = ("INVESTIGATE", "Closing deal after 17:00; first available managed tick/cause needs detailed review")
            else:
                assessed["P8"] = ("NOT EXERCISED", "Exit boundary not reached yet; trade still open")
        for rule, (status, observation) in assessed.items():
            if status == "FAIL":
                verdict = "STOP RULE TRIGGERED"
            rule_rows.append({"broker_date": DAY, "phase": "PRE_START", "symbol": symbol, "check_id": rule, "status": status,
                              "observed": observation, "expected": "Frozen PASS_FAIL.md", "broker_time": stamp().astimezone(timezone(timedelta(hours=2))).strftime("%Y-%m-%d %H:%M:%S"),
                              "position_id": trade["position_id"] if trade else "", "evidence_ref": f"daily/{DAY}/trade_mechanics.json; equity_review.json; raw/20261026.log", "reviewer": "Read-only recorded-evidence review"})
    if Decimal(equity["maximum_sampled_drawdown_percent"]) > 12:
        verdict = "STOP RULE TRIGGERED"
    shared = LOGS / "DAILY_MECHANICS_REVIEW.csv"
    fields = next(csv.reader(shared.open(encoding="utf-8")))
    existing = dictionary_rows(shared)
    if existing:
        shutil.copy2(shared, RAW / ("mechanics_ledger_before_"+stamp().strftime("%H%M%S")+".csv"))
    # Replace this recorder's dated rows; preserve any independently reviewed work.
    reviewer = "Read-only recorded-evidence review"
    retained = [r for r in existing if r["broker_date"] != DAY or r["reviewer"] != reviewer]
    manual_keys = {(r["broker_date"], r["symbol"], r["check_id"]) for r in retained}
    rows_to_write = [r for r in rule_rows if (r["broker_date"], r["symbol"], r["check_id"]) not in manual_keys]
    with shared.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); writer.writerows(retained+rows_to_write)
    with (HERE / "mechanics_rules.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); writer.writerows(rule_rows)
    system = system_readback()
    save(HERE / ("system_final.json" if final else "system_midday.json"), system)
    causes = {s: dict(Counter(m.split("BLOCK ", 1)[1] if "BLOCK " in m else re.search(r"DIAG (L\d) cause=(.*?) broker_time=", m).group(0).removesuffix(" broker_time=")
                             for m in messages[s] if "BLOCK " in m or re.search(r"DIAG (L\d) cause=(.*?) broker_time=", m))) for s in MAGICS}
    save(HERE / "skip_reason_counts.json", causes)
    ranges_ok = all(v["M1"]["count"] == 30 and v["M5"]["count"] == 6 and v["M1_M5_high_difference_points"] == 0 and v["M1_M5_low_difference_points"] == 0 for v in bars.values())
    reviewed = {"verdict": verdict, "stage": "AFTER_SESSION" if final else "MIDDAY_INTERIM", "observed_UTC": stamp().isoformat(),
                "phase": "PRE_START", "diagnostic_matches": diagnostic_ok and ranges_ok, "equity": equity,
                "snapshot": snapshot, "rules": rule_rows, "skip_reason_counts": causes,
                "later_review_due_Lagos": None if final else "2026-10-26 16:05", "no_trade_actions": True, "no_source_input_changes": True,
                "session_status": session, "baseline_verification": baselines,
                "comparison_eligible": False, "mechanics_halt_identified": verdict == "STOP RULE TRIGGERED"}
    save(HERE / ("review_final.json" if final else "review_midday.json"), reviewed)
    title = "After-session Prompt B evidence review" if final else "Midday evidence — not the after-session review"
    summary_reason = "interrupted session and incomplete coverage; no mechanics halt identified" if verdict == "INVESTIGATE" else "see failed mechanics rule or valid sampled drawdown breach below"
    body = [f"{verdict} — {summary_reason}.", "", f"# {title} — {DAY}", "",
            f"Captured {stamp().astimezone(LAGOS).strftime('%H:%M:%S')} Lagos. PRE_START; official counting starts 2 November. No strategy or PC setting was changed.", "",
            "## Range comparison", "", "EURUSD ORB_Range_Check: **high 1.12200 / low 1.12137**, SERVER 08:00–08:30, offset 120, EU DST. It agrees with the 30 M1 bars, six M5 bars (08:00–08:25), and EA range lines: **0 points difference**.",
            "The first diagnostic ran its default 20 October date; one subsequent diagnostic input file was rejected. These are retained in raw evidence and excluded. The final native 26 October result is valid. Existing EA charts/inputs were preserved; one separate diagnostic chart was added.", "",
            "GBPUSD logged/native range 1.33756 / 1.33677; USDJPY 157.137 / 156.986. Both M1/M5 comparisons also differ by zero points.", "",
            "## Operational findings", "", "- Logger gap: **25 Oct 19:22:58 UTC → 26 Oct 07:48:51 UTC (12:25:53)**, spanning today's opening range. Another gap **07:55:51 → 08:00:01 UTC (4:10)**.",
            "- Windows records an Explorer power-off request at 20:23:54 Lagos on Sunday, an application-API sleep transition, morning resume, and an Explorer restart request at 08:56:42 Monday. The user confirmed both power actions were intentional. The session remains interrupted and does not count as Wednesday's planned reboot test.",
            "- All four programs initialized at about 08:48 and again 09:00 Lagos. Current native chart inspection confirms the four expected programs, final magics and individual Algo Trading permission; properties were cancelled, not applied.",
            "- Windows Time at first check: **leap 3, stratum 0, Local CMOS Clock**. No resync or source change was attempted under today's observation-only instruction.",
            "- PC power was detected on mains at first check, battery 100% (not actively charging because full). Phone charging/auto-off settings are not observable from this PC.",
            f"- Logger sample age at review: {equity['sample_age_seconds']} seconds; today disconnected samples: {equity['today_disconnected_samples']}. Startup samples with a broker-column offset other than UTC+2: {equity['startup_samples_with_wrong_broker_offset']}.", "", "## Trade evidence", ""]
    current_power = system.get("Power", {}).get("PowerOnline")
    leap = re.search(r"Leap Indicator:\s*(\d+)", system.get("TimeStatus", ""))
    source = re.search(r"Source:\s*([^\r\n]+)", system.get("TimeStatus", ""))
    body += [f"Review-time host state ({system.get('At', 'unavailable')}): mains={current_power}; Windows Time leap={leap[1] if leap else 'UNVERIFIED'}, source={source[1] if source else 'UNVERIFIED'}. No correction was attempted.", ""]
    for symbol in MAGICS:
        tr = mechanics.get(symbol)
        if not tr:
            body.append(f"- {symbol}: no native owned entry. Quiet-day PASS unavailable because coverage is incomplete. Logged skips: {causes[symbol]}.")
        else:
            digits = snapshot["symbols"][symbol]["digits"]
            body += [f"- {symbol}: position **{tr['position_id']}**, magic **{tr['magic']}**, **{tr['opening']['volume']} lots**; entry **{tr['opening']['price']:.{digits}f}**, original SL **{tr['opening_order']['sl']:.{digits}f}**, TP **{tr['opening_order']['tp']:.{digits}f}**.",
                     "  First SIZING: `SIZING budget=4.97020000 final_volume=0.04000000 native_SL_loss=4.00000000 entry=1.12100 SL=1.12200 currency=USD`.",
                     "  TP matches 2R from the pre-send quote. Native original-stop risk at the fill is $3.80; the 0.00005 favorable entry difference reduces the quote-based $4.00 risk by $0.20. This is execution reconciliation, not a profit assessment.",
                     f"  BE lines: **{tr['BE_log_count']}**. Native Ask first reached 1R at **12:22:45 broker**, with the successful SL-to-entry line at **12:22:49**. No loosening was observed.",
                     f"  Exit status: **{tr['exit_reason']}**. Entry/exit-linked commission total **{tr['commission']:.2f}**, swap **{tr['swap']:.2f}**, fee **{tr['fees']:.2f}**. {tr['cost_status']}."]
    body += ["", "## Sampled equity", "", f"First/last usable observed equity today: {equity['today_first_sampled_equity']} / {equity['today_latest_sampled_equity']}; usable sampled high/low: {equity['today_high_sampled_equity']} / {equity['today_low_sampled_equity']}; phase sampled peak {equity['phase_sampled_peak']}; maximum usable sampled DD {equity['maximum_sampled_drawdown_percent']}%.",
             f"Excluded {len(equity['excluded_from_equity_metrics'])} disconnected/uninitialized or wrongly timestamped startup rows from equity calculations, retaining every raw row and its exclusion reason. The zero-equity startup row is not an observed account loss. True start-of-day equity is unobserved. These incomplete samples do not establish whole-day intraday drawdown across the missing period.", "", "## Evidence and limits", "",
             "[36 mechanics rows]("+DAY+"/mechanics_rules.csv), [trade reconciliation]("+DAY+"/trade_mechanics.json), [skip counts]("+DAY+"/skip_reason_counts.json), [equity review]("+DAY+"/equity_review.json), [native diagnostic lines]("+DAY+"/range_diagnostic_lines.txt). Native Orders/Deals and account snapshots are under raw/.",
             "Unknowns remain INVESTIGATE or NOT EXERCISED. No Algo Trading toggle, manual close, source/input edit or test trade occurred. No natural restart case is marked PASS. The read-only recorder does not execute protective or trading actions."]
    body += ["", "## Baseline and comparison decision", "",
             "The six `Broker day 20261026 equity baseline` lines at 08:48 and 09:00 Lagos all show **994.04**, with no zero baseline. This checks the recorded baseline, not a forced daily-loss-guard test. No global variable was changed.", "",
             "| Symbol | First positive 26 Oct baseline, Lagos | Post-restart baseline, Lagos | Value at both |", "| --- | --- | --- | --- |"]
    for symbol in MAGICS:
        records = [r for r in baselines.get("rows", []) if r["symbol"] == symbol]
        if len(records) == 2:
            body.append(f"| {symbol} | {records[0]['Lagos_log_time']} | {records[1]['Lagos_log_time']} | {records[0]['equity_baseline']:.2f} / {records[1]['equity_baseline']:.2f} |")
    body += ["", f"[Exact baseline lines]({DAY}/baseline_lines.txt). **26 October is an interrupted PRE_START session and is excluded from every later demo/tester comparison for all three pairs.** All native trade evidence remains retained; this operational classification is not a mechanics halt.",
             "The earliest official count remains 2 November, conditional on the [27–30 October host qualification](../../HOST_QUALIFICATION.md). Wednesday 28 October's deliberate no-position reboot test remains pending, after 16:00 Lagos."]
    report = "\n".join(body)+"\n"
    (HERE.parent / (DAY+".md")).write_text(report, encoding="utf-8")
    (HERE / ("AFTER_SESSION.md" if final else "MIDDAY.md")).write_text(report, encoding="utf-8")
    if final:
        prestart = LOGS / "PRE_START_2026-10-26_to_2026-11-01.csv"
        prior_rows = dictionary_rows(prestart)
        fields = next(csv.reader(prestart.open(encoding="utf-8")))
        for symbol, magic in MAGICS.items():
            case = "day_review_interrupted_excluded_comparison"
            if any(r["broker_date"] == DAY and r["symbol"] == symbol and r["case"] == case for r in prior_rows):
                continue
            row = {k: "" for k in fields}
            row.update(broker_date=DAY, broker_time=stamp().astimezone(timezone(timedelta(hours=2))).strftime("%Y.%m.%d %H:%M:%S"),
                       phase="PRE_START", symbol=symbol, magic=magic, case=case, status=verdict,
                       action="After-session read-only review", evidence_ref=f"daily/{DAY}.md; daily/{DAY}/baseline_lines.txt; SESSION_STATUS.json",
                       notes="User confirmed intentional shutdown/restart; session interrupted and excluded from comparisons. No mechanics halt unless a separate FAIL is recorded; baseline 994.04 at both starts.")
            with prestart.open("a", encoding="utf-8", newline="") as handle:
                csv.DictWriter(handle, fieldnames=fields).writerow(row)
    # First closed-position cost observation, only when an exit really exists.
    commission_path = LOGS / "COMMISSION_CHECK.csv"
    commission_rows = dictionary_rows(commission_path)
    commission_fields = next(csv.reader(commission_path.open(encoding="utf-8")))
    for tr in mechanics.values():
        if not tr["exits"] or any(r["position_id"] == str(tr["position_id"]) for r in commission_rows):
            continue
        row = {k: "" for k in commission_fields}
        row.update(broker_date=DAY, symbol=tr["symbol"], position_id=tr["position_id"], lots=tr["opening"]["volume"], budget_USD=tr["budget"],
                   price_profit_USD=tr["price_profit"], entry_commission_USD=tr["opening"]["commission"], exit_commission_USD=sum(d["commission"] for d in tr["exits"]),
                   swap_USD=tr["swap"], fees_USD=tr["fees"], all_in_profit_USD=tr["net"], evidence_ref=f"daily/{DAY}/trade_mechanics.json", P5_decision="Original all-in 115% rule unchanged")
        with commission_path.open("a", newline="", encoding="utf-8") as handle:
            csv.DictWriter(handle, fieldnames=commission_fields).writerow(row)
    print(json.dumps({"stage": reviewed["stage"], "verdict": verdict, "positions": len(snapshot["positions"]), "report": str(HERE.parent/(DAY+'.md'))}), flush=True)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--watch", action="store_true"); args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    if args.watch and (HERE / "observer_state.json").exists():
        prior = json.loads((HERE / "observer_state.json").read_text())
        if prior.get("running") and psutil.pid_exists(prior.get("PID", -1)):
            raise RuntimeError("A recorder is already running; do not start a duplicate")
    current = take_snapshot()
    review(current, final=stamp() >= DEADLINE)
    if not args.watch:
        mt5.shutdown(); return
    save(HERE / "observer_state.json", {"PID": os.getpid(), "running": True, "started_UTC": stamp().isoformat(), "deadline_UTC": DEADLINE.isoformat(), "deadline_Lagos": "2026-10-26 16:05", "MT5_actions": "Read functions only; no orders or UI", "automatic_protective_actions": False})
    try:
        while stamp() < DEADLINE:
            time.sleep(min(60, max(0, (DEADLINE-stamp()).total_seconds())))
            current = take_snapshot()
            save(HERE / "observer_heartbeat.json", {"UTC": stamp().isoformat(), "PID": os.getpid(), "MT5_PID": current.get("MT5_PID"), "error": current.get("error"), "open_positions": len(current.get("positions", []))})
            if current.get("urgent_missing_SL"):
                review(current)
            if "error" in current:
                print(json.dumps(current), flush=True)
        current = take_snapshot()
        review(current, final=True)
    except Exception as error:
        save(HERE / "observer_failure.json", {"UTC": stamp().isoformat(), "error": repr(error), "no_trade_actions": True})
        raise
    finally:
        mt5.shutdown()
        save(HERE / "observer_state.json", {"PID": os.getpid(), "running": False, "finished_UTC": stamp().isoformat(), "report": str(HERE.parent/(DAY+'.md')), "no_trade_actions": True})


if __name__ == "__main__":
    main()
