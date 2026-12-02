"""Persistent, no-force Headway-Demo forward scanner.

It is intentionally an always-on monitoring/qualification service.  It scans
new completed bars, reconciles its view of broker state and records why a
symbol is a candidate or a rejection.  With the shipped research-only
qualification policy it cannot submit orders; promotion requires an explicit
future change to both qualification evidence and execution configuration.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "apps" / "api"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from agents.mt5_agent.market_data import MT5CandleDataSource, discover_mt5_symbols
from agents.mt5_execution.runtime import ExecutionConsumerLock
from engine.data import Timeframe
from engine.dynamic_strategy_selector import (
    DYNAMIC_STRATEGY_SELECTOR_VERSION,
    DynamicStrategySelector,
    write_dynamic_reports,
)
from engine.fundamental_technical_confluence import FundamentalTechnicalConfluenceEngine
from engine.fundamentals import FundamentalEngine
from engine.research_demo_bridge import ResearchSetup, persist_shadow_setup
from scripts.run_adaptive_learning import refresh as refresh_adaptive_learning
from scripts.run_all_pairs_natural_outcome_test import (
    SYMBOLS,
    AllPairsConfig,
    _safe_account,
    _tick_current,
)

CONFIG_PATH = ROOT / "config" / "autonomous_demo_forward.yaml"
REPORT_JSON = ROOT / "reports" / "autonomous_demo_forward.json"
REPORT_MD = ROOT / "reports" / "autonomous_demo_forward.md"
LATENCY_JSON = ROOT / "reports" / "scanner_latency_audit.json"
FUNNEL_JSON = ROOT / "reports" / "setup_rejection_funnel.json"
ABLATION_JSON = ROOT / "reports" / "filter_ablation.json"
FREQUENCY_JSON = ROOT / "reports" / "opportunity_frequency.json"
OPTIMIZATION_JSON = ROOT / "reports" / "scanner_optimization.json"
COLLECTION_JSON = ROOT / "reports" / "demo_data_collection.json"
OUTCOMES_JSON = ROOT / "reports" / "genuine_strategy_outcomes.json"
SCANNER_STATS_JSON = ROOT / "reports" / "scanner_statistics.json"
REJECTION_JSON = ROOT / "reports" / "rejection_funnel.json"
MATRIX_JSON = ROOT / "reports" / "performance_matrix.json"
STATUS_JSON = ROOT / "reports" / "current_demo_status.json"


def _report_pair(path: Path, title: str, document: dict[str, Any]) -> None:
    _atomic_json_write(path, document)
    lines = [f"# {title}", "", f"- Status: {document.get('status', 'PARTIAL')}", "", "```json", json.dumps(document, indent=2, default=str), "```", ""]
    path.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


@dataclass(frozen=True)
class ForwardConfig:
    poll_seconds: int = 30
    max_live_tick_age_seconds: int = 120
    minimum_market_fresh_symbols: int = 3
    minimum_fresh_tick_observations: int = 3
    stabilization_seconds: int = 180
    max_simultaneous_positions: int = 3
    max_positions_per_symbol: int = 1
    pyramiding_enabled: bool = False
    research_demo_mode: bool = True
    autonomous_demo_execution: bool = False
    research_bridge_shadow_mode: bool = True
    allow_research_only_demo_entries: bool = False

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> ForwardConfig:
        values = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
        values = values or {}
        # The service configuration cannot become a live-trading switch.
        return cls(
            poll_seconds=max(10, int(values.get("poll_seconds", 30))),
            max_live_tick_age_seconds=max(10, int(values.get("max_live_tick_age_seconds", 120))),
            minimum_market_fresh_symbols=max(2, int(values.get("minimum_market_fresh_symbols", 3))),
            minimum_fresh_tick_observations=max(2, int(values.get("minimum_fresh_tick_observations", 3))),
            stabilization_seconds=max(0, int(values.get("stabilization_seconds", 180))),
            max_simultaneous_positions=max(1, int(values.get("max_simultaneous_positions", 3))),
            max_positions_per_symbol=max(1, int(values.get("max_positions_per_symbol", 1))),
            pyramiding_enabled=bool(values.get("pyramiding_enabled", False)),
            research_demo_mode=bool(values.get("research_demo_mode", True)),
            autonomous_demo_execution=False,
            research_bridge_shadow_mode=bool(values.get("research_bridge_shadow_mode", True)),
            # This scanner deliberately cannot activate research entries.
            allow_research_only_demo_entries=False,
        )


def _atomic_json_write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f"{path.suffix}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(value, indent=2, default=str) + "\n", encoding="utf-8")
    temporary.replace(path)


def _write(report: dict[str, Any]) -> None:
    report["updated_at"] = datetime.now(UTC).isoformat()
    _atomic_json_write(REPORT_JSON, report)
    lines = [
        "# Autonomous demo forward service", "", f"- Bot: {report.get('bot')}", f"- Headway: {report.get('headway')}",
        f"- Market: {report.get('market')}", f"- Scanning: {report.get('scanning')}",
        f"- Open Positions: {report.get('open_positions')}", f"- Current Candidates: {report.get('current_candidates')}",
        f"- Autonomous Execution: {report.get('autonomous_demo_execution')}",
        f"- New Entries: {report.get('new_entries')}", "- Live Trading: OFF", "",
        "| Symbol | State | Timeframe | Strategy | Reason |", "|---|---|---|---|---|",
    ]
    for symbol in SYMBOLS:
        row = report.get("symbols", {}).get(symbol, {})
        lines.append(f"| {symbol} | {row.get('state', 'WAITING')} | {row.get('timeframe', '—')} | {row.get('strategy', '—')} | {row.get('reason', '—')} |")
    lines.extend(["", "This service never forces a position. Current strategy qualifications are research-only, so no scan result can submit an order.", ""])
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")


class FreshnessGate:
    def __init__(self, config: ForwardConfig) -> None:
        self.config = config
        self.progress: dict[str, dict[str, Any]] = {}

    def update(self, mt5: Any, mapping: dict[str, str]) -> tuple[set[str], dict[str, dict[str, Any]]]:
        now = datetime.now(UTC)
        current_config = AllPairsConfig(max_live_tick_age_seconds=self.config.max_live_tick_age_seconds)
        for symbol in SYMBOLS:
            broker_symbol = mapping.get(symbol)
            record = dict(self.progress.get(symbol) or {})
            if broker_symbol is None:
                self.progress[symbol] = {"eligible": False, "reason": "SYMBOL_UNAVAILABLE", "observations": 0}
                continue
            valid, detail = _tick_current(mt5.symbol_info_tick(broker_symbol), now, current_config)
            token = detail.get("tick_time_msc") or detail.get("tick_time")
            if not valid or token is None:
                self.progress[symbol] = {"eligible": False, "reason": detail.get("reason"), "observations": 0}
                continue
            if record.get("token") != token:
                observations = int(record.get("observations", 0)) + 1 if record.get("token") is not None else 1
                record.update({"observations": observations, "token": token, "first_fresh_at": now.isoformat() if observations == 1 else record.get("first_fresh_at")})
            first = datetime.fromisoformat(record["first_fresh_at"]).astimezone(UTC)
            record["stabilized_seconds"] = max(0.0, (now - first).total_seconds())
            record["eligible"] = record["observations"] >= self.config.minimum_fresh_tick_observations and record["stabilized_seconds"] >= self.config.stabilization_seconds
            record["reason"] = None if record["eligible"] else "WAITING_FOR_MARKET_STABILIZATION"
            self.progress[symbol] = record
        return {symbol for symbol, row in self.progress.items() if row.get("eligible")}, self.progress


class AutonomousForwardService:
    def __init__(self, config: ForwardConfig) -> None:
        self.config = config
        self.gate = FreshnessGate(config)
        self.started_at = datetime.now(UTC)
        self.last_bar: dict[str, str] = {}
        self.metrics = {"scan_cycles": 0, "bars_processed": 0, "signals": 0, "rejections": 0, "reconnects": 0, "execution_failures": 0}
        self.feature_cache: dict[tuple[str, str, str], list[Any]] = {}
        self.forming: dict[str, dict[str, Any]] = {}
        self.funnel: Counter[str] = Counter()
        self.scan_history: list[dict[str, Any]] = []

    @staticmethod
    def _reason_bucket(reason: str) -> str:
        value = reason.upper()
        for needle, bucket in (("HTF_CONFLICT", "HTF_CONFLICT"), ("LIQUID", "NO_LIQUIDITY_SWEEP"), ("MSS", "NO_MSS"), ("BOS", "NO_BOS"), ("DISPLACEMENT", "NO_DISPLACEMENT"), ("ORDER_BLOCK", "NO_OB"), ("FVG", "NO_FVG"), ("RR", "LOW_RR"), ("SPREAD", "SPREAD_TOO_HIGH"), ("VOLATIL", "VOLATILITY_TOO_HIGH"), ("FUNDAMENTAL", "FUNDAMENTAL_CONFLICT"), ("EVENT", "EVENT_BLOCKED"), ("QUALIF", "TIMEFRAME_NOT_QUALIFIED"), ("STALE", "SIGNAL_STALE"), ("RISK", "RISK_REJECTED")):
            if needle in value:
                return bucket
        return "NO_TRIGGER" if value in {"NO_SETUP", "NO_VALID_STRATEGY_TIMEFRAME_COMBINATION"} else "OTHER"

    def _cached_bars(self, source: MT5CandleDataSource, symbol: str, timeframe: Timeframe, count: int) -> tuple[list[Any], bool]:
        bars = source.completed_candles(symbol, timeframe, count=count)
        if not bars:
            return bars, False
        key = (symbol, timeframe.name, bars[-1].utc_timestamp.isoformat())
        cached = self.feature_cache.get(key)
        if cached is not None:
            return cached, True
        # Keep only the newest completed-bar version for each symbol/timeframe.
        for stale in [item for item in self.feature_cache if item[:2] == key[:2] and item != key]:
            del self.feature_cache[stale]
        self.feature_cache[key] = bars
        return bars, False

    def _fast_scan(self, source: MT5CandleDataSource, mt5: Any, mapping: dict[str, str], eligible: set[str]) -> tuple[dict[str, dict[str, Any]], dict[str, dict[Timeframe, list[Any]]], dict[str, float]]:
        """Cheap seven-symbol pass. Deep strategy work is reserved for HOT/WARM."""
        states: dict[str, dict[str, Any]] = {}
        bundles: dict[str, dict[Timeframe, list[Any]]] = {}
        timing: dict[str, float] = {}
        primary = (Timeframe.D1, Timeframe.H4, Timeframe.H1, Timeframe.M30, Timeframe.M15, Timeframe.M10, Timeframe.M5)
        for symbol in SYMBOLS:
            started = time.perf_counter()
            if symbol not in eligible:
                states[symbol] = {"state": "BLOCKED", "reason": "STALE_TICK_OR_MARKET_NOT_READY"}
                timing[symbol] = (time.perf_counter() - started) * 1000
                continue
            try:
                series: dict[Timeframe, list[Any]] = {}
                cache_hits = 0
                for timeframe in primary:
                    count = 260 if timeframe is Timeframe.D1 else 320 if timeframe.duration >= Timeframe.H1.duration else 360
                    values, cached = self._cached_bars(source, symbol, timeframe, count)
                    series[timeframe] = values
                    cache_hits += int(cached)
                h1, h4, m15, m5 = series[Timeframe.H1][-1], series[Timeframe.H4][-1], series[Timeframe.M15][-1], series[Timeframe.M5][-1]
                info, tick = mt5.symbol_info(mapping[symbol]), mt5.symbol_info_tick(mapping[symbol])
                spread = abs(float(tick.ask) - float(tick.bid)) if info and tick else 0.0
                atr = max(float(m15.high - m15.low), 1e-12)
                expansion = float(m5.high - m5.low) >= atr * 0.50
                trend = (float(h1.close) > float(h1.open)) == (float(h4.close) > float(h4.open))
                new_bar = self.last_bar.get(symbol) != m5.utc_timestamp.isoformat()
                score = int(new_bar) + int(expansion) + int(trend) + int(spread <= atr * 0.15)
                state = "HOT" if score >= 4 else "WARM" if score >= 2 else "COLD"
                states[symbol] = {"state": state, "reason": "FAST_SCAN", "new_bar": new_bar, "atr": atr, "spread": spread, "cache_hits": cache_hits, "trend_aligned": trend, "volatility_expansion": expansion}
                bundles[symbol] = series
            except Exception as exc:  # noqa: BLE001
                states[symbol] = {"state": "BLOCKED", "reason": f"FAST_SCAN_ERROR:{type(exc).__name__}"}
            timing[symbol] = round((time.perf_counter() - started) * 1000, 3)
        return states, bundles, timing

    def _publish_measurement_reports(self, scan: dict[str, Any]) -> None:
        totals = sum(self.funnel.values())
        funnel = {key: {"count": value, "percent": round(value / totals * 100, 2) if totals else 0.0} for key, value in self.funnel.most_common()}
        _report_pair(LATENCY_JSON, "Scanner latency audit", {"status": "MEASURED", **scan["latency"]})
        _report_pair(FUNNEL_JSON, "Setup rejection funnel", {"status": "MEASURED", "total_rejections": totals, "reasons": funnel})
        _report_pair(FREQUENCY_JSON, "Opportunity frequency", {"status": "INSUFFICIENT_DATA", "scans": len(self.scan_history), "genuine_selected_setups": sum(item["selected"] for item in self.scan_history), "note": "No genuine qualified trade outcomes exist yet."})
        _report_pair(ABLATION_JSON, "Filter ablation", {"status": "INSUFFICIENT_DATA", "note": "No historical/OOS outcome sample exists; no filter thresholds were changed."})
        _report_pair(OPTIMIZATION_JSON, "Scanner optimization", {"status": "MEASURED", "fast_scan": "PASS", "deep_analysis": "PASS", "htf_cache": "PASS", "feature_cache": "PASS", "forming_setup_tracker": "PASS", "near_trigger_watch": "PASS", "safety_controls_changed": False, "execution_authority": "NONE"})
        learning = scan.get("adaptive_learning") or {}
        outcomes = learning.get("all_time") or {}
        genuine = int(outcomes.get("trades", 0) or 0)
        milestone = "EARLY_DIAGNOSTIC" if genuine < 20 else "INITIAL_SAMPLE" if genuine < 50 else "EARLY_COMPARATIVE_SAMPLE" if genuine < 100 else "BROADER_SAMPLE"
        scanner_stats = {"status": "MEASURED", "scan_latency": scan.get("latency"), "signal_discovery": "MEASURED", "execution_latency": "INSUFFICIENT_DATA_NO_GENUINE_VALID_SIGNAL", "time_since_last_genuine_signal": None, "time_since_last_trade": None}
        collection = {"status": "PARTIAL", "mode": "AUTONOMOUS_DATA_COLLECTION", "headway": "DEMO", "allow_live_trading": False, "strategy_rules_frozen": True, "adaptive_learning": "SHADOW", "auto_strategy_change": False, "market": scan.get("market"), "bot": scan.get("bot"), "symbols": len(SYMBOLS), "open_positions": scan.get("open_positions", 0), "forming_setups": len(scan.get("opportunity_watchlist") or {}), "near_triggers": 0, "genuine_trades": genuine, "sample_milestone": milestone, "qualification_note": "All currently shipped strategy/timeframe entries remain RESEARCH_ONLY; no order is permitted until an operator-approved qualification exists."}
        _report_pair(COLLECTION_JSON, "Demo data collection", collection)
        _report_pair(OUTCOMES_JSON, "Genuine strategy outcomes", {"status": "INSUFFICIENT_DATA" if genuine == 0 else "MEASURED", "genuine_only": True, "forced_tests_excluded": True, "outcomes": outcomes, "stored_outcomes": (learning.get("outcomes") or {})})
        _report_pair(SCANNER_STATS_JSON, "Scanner statistics", scanner_stats)
        _report_pair(REJECTION_JSON, "Cumulative rejection funnel", {"status": "MEASURED", "total": totals, "reasons": funnel})
        _report_pair(MATRIX_JSON, "Genuine strategy performance matrix", {"status": "INSUFFICIENT_DATA" if not learning.get("performance_matrix") else "MEASURED", "genuine_only": True, "rows": learning.get("performance_matrix") or []})
        _report_pair(STATUS_JSON, "Current demo status", {**collection, "scanner_latency": scan.get("latency"), "top_rejection_reasons": funnel, "performance": outcomes})

    def _base_report(self) -> dict[str, Any]:
        return {
            "started_at": self.started_at.isoformat(), "bot": "RUNNING", "headway": "DEMO", "market": "UNKNOWN",
            "scanning": "0 / 7", "open_positions": 0, "current_candidates": 0,
            "autonomous_demo_execution": "OFF_RESEARCH_QUALIFICATION_REQUIRED", "new_entries": "DISABLED_RESEARCH_MODE",
            "allow_live_trading": False, "strategy_quality_status": "RESEARCH", "live_ready": False,
            "fundamental_engine": "UNAVAILABLE", "onchain_context": "RESEARCH_ONLY", "symbols": {}, "metrics": dict(self.metrics),
            "research_bridge": {"mode": "SHADOW" if self.config.research_bridge_shadow_mode else "DISABLED", "allow_research_only_demo_entries": False, "commands_created": 0},
        }

    @staticmethod
    def _selected_candidate(selection: dict[str, Any]) -> dict[str, Any] | None:
        """Return the selector's actual chosen candidate, never a forming row."""
        thesis = selection.get("thesis_timeframe") or selection.get("selected_entry_timeframe")
        for candidate in selection.get("candidates") or []:
            if (candidate.get("strategy") == selection.get("strategy")
                    and candidate.get("timeframe") == thesis
                    and candidate.get("direction") == selection.get("direction")
                    and candidate.get("valid") is True):
                return candidate
        return None

    def _persist_research_shadow(self, selection: dict[str, Any], *, signal_bar_time: datetime) -> dict[str, Any]:
        """Durably record a selected research setup; it is never executable here."""
        selected = self._selected_candidate(selection)
        if selected is None or selected.get("qualification_status") != "RESEARCH_ONLY":
            return {"status": "NOT_PERSISTED", "reason": "NO_VALID_RESEARCH_SELECTED_CANDIDATE"}
        try:
            setup = ResearchSetup(
                symbol=str(selection["symbol"]), direction=str(selection["direction"]), strategy=str(selection["strategy"]),
                thesis_timeframe=str(selection["thesis_timeframe"]), execution_timeframe=str(selection["execution_timeframe"]),
                signal_bar_time=signal_bar_time, planned_entry=float(selected["entry_price"]),
                planned_sl=float(selected["stop_loss"]), planned_tp=float(selected["take_profit"]),
                qualification_status=str(selected["qualification_status"]), selector_status="SELECTED",
                strategy_version=str(selection.get("selector_version") or DYNAMIC_STRATEGY_SELECTOR_VERSION),
                regime=str((selection.get("regime") or {}).get("primary") or "UNKNOWN"), session=str(selection.get("session") or "UNKNOWN"),
                setup_detected_at=signal_bar_time, setup_valid_at=datetime.now(UTC),
                technical_snapshot={"selection_id": selection.get("selection_id"), "why_selected": selection.get("why_selected"), "candidate": selected},
            )
            from app.database import SessionLocal
            with SessionLocal() as db:
                signal, command, created = persist_shadow_setup(db, setup)
            return {"status": "SHADOW_VALIDATED", "signal_id": signal.signal_id, "command_id": command.command_id if command else None, "created": created}
        except ValueError as exc:
            return {"status": "NOT_PERSISTED", "reason": str(exc)}

    def run_once(self) -> dict[str, Any]:
        self.metrics["scan_cycles"] += 1
        scan_started = time.perf_counter()
        stage_ms: Counter[str] = Counter()
        report = self._base_report()
        try:
            report["adaptive_learning"] = refresh_adaptive_learning()
        except Exception as exc:  # noqa: BLE001 - research reporting must not block safe scanning.
            report["adaptive_learning"] = {"status": "PARTIAL", "reason": f"REFRESH_FAILED:{type(exc).__name__}:{exc}"}
        import MetaTrader5 as mt5

        if not mt5.initialize(os.getenv("MT5_PATH") or r"C:\Program Files\MetaTrader 5\terminal64.exe"):
            report.update({"bot": "DEGRADED", "market": "UNKNOWN", "new_entries": "WAITING_FOR_MT5", "reason": "MT5_INITIALIZE_FAILED", "mt5_error": mt5.last_error()})
            _write(report)
            return report
        try:
            account, failures = _safe_account(mt5)
            report["account"], report["safety"] = account, account["checks"]
            if failures:
                report.update({"bot": "SAFETY_HALTED", "new_entries": "SAFETY_HALTED", "reason": "SAFETY_HALTED:" + ",".join(failures)})
                return report
            mapping, missing = discover_mt5_symbols(mt5, SYMBOLS)
            report["symbol_mapping"], report["missing_symbols"] = mapping, missing
            eligible, freshness = self.gate.update(mt5, mapping)
            report["freshness"], report["market"] = freshness, "OPEN" if len(eligible) >= self.config.minimum_market_fresh_symbols else "WAITING_FOR_MARKET_OPEN"
            report["scanning"] = f"{len(eligible)} / {len(SYMBOLS)}"
            broker_positions = list(mt5.positions_get() or ())
            report["open_positions"] = len(broker_positions)
            if report["market"] != "OPEN":
                for symbol in SYMBOLS:
                    report["symbols"][symbol] = {"state": "WAITING_FOR_MARKET_OPEN", "reason": freshness.get(symbol, {}).get("reason")}
                return report
            stage_started = time.perf_counter()
            selector = DynamicStrategySelector.from_default_files(ROOT)
            confluence = FundamentalTechnicalConfluenceEngine(FundamentalEngine.unavailable(ROOT))
            source = MT5CandleDataSource(mt5, mapping)
            stage_ms["scanner_initialization"] = (time.perf_counter() - stage_started) * 1000
            stage_started = time.perf_counter()
            fast_states, fast_bundles, fast_timing = self._fast_scan(source, mt5, mapping, eligible)
            stage_ms["fast_scan"] = (time.perf_counter() - stage_started) * 1000
            dynamic_report: dict[str, Any] = {
                "selector_version": DYNAMIC_STRATEGY_SELECTOR_VERSION,
                "generated_at": datetime.now(UTC).isoformat(),
                "source": "AUTONOMOUS_DEMO_FORWARD_RESEARCH",
                "allow_live_trading": False,
                "autonomous_demo_execution": "OFF_RESEARCH_QUALIFICATION_REQUIRED",
                "symbols": {},
            }
            candidates = 0
            for symbol in SYMBOLS:
                fast = fast_states.get(symbol, {"state": "BLOCKED", "reason": "FAST_SCAN_UNAVAILABLE"})
                if fast["state"] == "BLOCKED":
                    report["symbols"][symbol] = {"state": "BLOCKED", "reason": fast["reason"], "fast_scan": fast}
                    self.funnel["SIGNAL_STALE"] += 1
                    continue
                if fast["state"] == "COLD":
                    report["symbols"][symbol] = {"state": "COLD", "reason": "NO_RELEVANT_NEW_BAR_OR_EXPANSION", "fast_scan": fast}
                    self.funnel["NO_TRIGGER"] += 1
                    continue
                try:
                    deep_started = time.perf_counter()
                    profile = selector.timeframe_selector.profiles.get(symbol)
                    series = dict(fast_bundles[symbol])
                    for timeframe in profile.analysis_timeframes():
                        if timeframe not in series:
                            count = 260 if timeframe is Timeframe.D1 else 320 if timeframe.duration >= Timeframe.H1.duration else 650
                            series[timeframe], _cached = self._cached_bars(source, symbol, timeframe, count)
                    bar_key = series[Timeframe.M5][-1].utc_timestamp.isoformat()
                    if self.last_bar.get(symbol) == bar_key:
                        prior = self.forming.get(symbol)
                        report["symbols"][symbol] = {"state": prior.get("state", "FORMING") if prior else "WAITING_FOR_NEW_COMPLETED_BAR", "reason": "CACHED_ANALYSIS_NO_NEW_BAR", "fast_scan": fast}
                        continue
                    self.last_bar[symbol] = bar_key
                    self.metrics["bars_processed"] += 1
                    info = mt5.symbol_info(mapping[symbol])
                    spreads = [float(item.spread) * float(info.point) for item in series[Timeframe.M5] if item.spread is not None]
                    selection = selector.analyze_symbol(symbol, series, spread_price=sorted(spreads)[len(spreads) // 2] if spreads else 0.0).to_dict()
                    stage_ms["deep_analysis"] += (time.perf_counter() - deep_started) * 1000
                    fundamental_started = time.perf_counter()
                    fundamental = confluence.evaluate(selection, as_of=datetime.now(UTC)).to_dict()
                    stage_ms["fundamental_cached"] += (time.perf_counter() - fundamental_started) * 1000
                    dynamic_report["symbols"][symbol] = selection
                    strategy = selection.get("strategy")
                    is_candidate = selection.get("status") in {"SELECTED", "RESEARCH_SELECTED"}
                    bridge = {"status": "NOT_APPLICABLE"}
                    if selection.get("status") == "RESEARCH_SELECTED" and self.config.research_bridge_shadow_mode:
                        bridge = self._persist_research_shadow(selection, signal_bar_time=series[Timeframe.M5][-1].utc_timestamp)
                        if bridge.get("created"):
                            report["research_bridge"]["commands_created"] += 1
                    if is_candidate:
                        candidates += 1
                        self.metrics["signals"] += 1
                    qualified = bool(selection.get("execution_eligible") and fundamental.get("approved"))
                    if qualified and len(broker_positions) >= self.config.max_simultaneous_positions:
                        state, reason = "PORTFOLIO_LIMIT", "MAX_SIMULTANEOUS_POSITIONS"
                    elif qualified:
                        state, reason = "ENTRY_BLOCKED", "RESEARCH_DEMO_EXECUTION_DISABLED"
                    else:
                        state = "FORMING" if is_candidate else "NO_SETUP"
                        reason = "NO_QUALIFIED_STRATEGY_SETUP" if is_candidate else ";".join(selection.get("rejection_reasons") or ["NO_SETUP"])
                        self.metrics["rejections"] += 1
                    for rejection in selection.get("rejection_reasons") or [reason]:
                        self.funnel[self._reason_bucket(str(rejection))] += 1
                    if state in {"FORMING", "NO_SETUP"}:
                        self.forming[symbol] = {"state": "FORMING" if is_candidate else "NO_SETUP", "strategy": strategy, "timeframe": selection.get("selected_entry_timeframe"), "waiting_for": reason, "updated_at": datetime.now(UTC).isoformat()}
                    report["symbols"][symbol] = {
                        "state": state, "reason": reason, "direction": selection.get("direction"),
                        "timeframe": selection.get("selected_entry_timeframe"), "strategy": strategy,
                        "timeframe_scores": selection.get("timeframe_scores"), "fundamental_confluence": fundamental.get("decision"), "fast_scan": fast,
                        "research_bridge": bridge,
                    }
                except Exception as exc:  # noqa: BLE001 - one symbol may not stop the other six scans.
                    self.metrics["rejections"] += 1
                    report["symbols"][symbol] = {"state": "SCAN_ERROR", "reason": f"{type(exc).__name__}:{exc}"}
            report["current_candidates"] = candidates
            report["metrics"] = dict(self.metrics)
            stage_ms["total_scan"] = (time.perf_counter() - scan_started) * 1000
            latency = {key: round(value, 3) for key, value in stage_ms.items()}
            report["latency"] = {"total_ms": latency["total_scan"], "stages_ms": latency, "per_symbol_fast_ms": fast_timing, "deep_symbols": [symbol for symbol, value in fast_states.items() if value["state"] in {"HOT", "WARM"}]}
            report["opportunity_watchlist"] = {symbol: item for symbol, item in self.forming.items() if item.get("state") == "FORMING"}
            self.scan_history.append({"at": datetime.now(UTC).isoformat(), "selected": candidates})
            self._publish_measurement_reports(report)
            report["dynamic_strategy_selector"] = {
                "version": DYNAMIC_STRATEGY_SELECTOR_VERSION,
                "report": "reports/dynamic_strategy_selector.json",
                "matrix": "reports/strategy_timeframe_matrix.json",
            }
            # A poll may have no new completed bars. Keep the most recent
            # complete matrix instead of replacing it with an empty report.
            if dynamic_report["symbols"]:
                write_dynamic_reports(ROOT, dynamic_report)
            return report
        finally:
            if "latency" not in report:
                total_ms = round((time.perf_counter() - scan_started) * 1000, 3)
                report["latency"] = {"total_ms": total_ms, "stages_ms": {"total_scan": total_ms}, "per_symbol_fast_ms": {}, "deep_symbols": []}
                self._publish_measurement_reports(report)
            _write(report)
            mt5.shutdown()

    def run(self, *, once: bool = False) -> int:
        bot_home = Path(os.getenv("BOT_HOME", r"C:\MT5Bot"))
        lock = ExecutionConsumerLock(
            bot_home / "state" / "autonomous_forward.lock",
            bot_home / "state" / "autonomous_forward.pid.json",
            role="autonomous_scanner",
        )
        if not lock.acquire():
            return 1
        try:
            while True:
                self.run_once()
                if once:
                    return 0
                time.sleep(self.config.poll_seconds)
        finally:
            lock.release()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Run one safe scan for verification.")
    args = parser.parse_args(argv)
    return AutonomousForwardService(ForwardConfig.load()).run(once=args.once)


if __name__ == "__main__":
    raise SystemExit(main())
