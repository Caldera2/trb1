"""Closed-bar V4 variants and controls. This module only emits offline proposals."""

from __future__ import annotations

from bisect import bisect_left
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

import numpy as np

BAR_MSC = 300_000
VARIANTS = ("immediate_breakout", "breakout_retest", "displacement_retracement", "sweep_reversal")
CONTROLS = ("orb_control", "trend_control")


@dataclass(frozen=True, slots=True)
class Bar:
    start_msc: int
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True, slots=True)
class Session:
    name: str
    start_msc: int
    range_end_msc: int
    cutoff_msc: int
    end_msc: int


@dataclass(frozen=True, slots=True)
class _Context:
    atr: float
    ema: float | None
    slope_atr: float | None
    channel_high: float
    channel_low: float
    structure_high: float
    structure_low: float


@dataclass(frozen=True, slots=True)
class _Pending:
    origin: int
    expires: int
    trigger: float
    shallow: float
    deep: float
    invalidation: float | None
    displacement_atr: float


def bars_from_quotes(time_msc: Sequence[int], bid: Sequence[float]) -> list[Bar]:
    """Aggregate Bid quotes by broker-clock M5 bucket, omitting the final unclosed bucket."""
    time = np.asarray(time_msc)
    price = np.asarray(bid, dtype=float)
    if time.ndim != 1 or time.shape != price.shape:
        raise ValueError("Tick and Bid vectors must be one-dimensional and have equal lengths")
    if not len(time):
        return []
    if time.dtype.kind not in ("i", "u") or np.any(time <= 0) or np.any(time[1:] < time[:-1]):
        raise ValueError("Expected positive nondecreasing millisecond tick timestamps")
    if not np.all(np.isfinite(price) & (price > 0)):
        raise ValueError("Bid must be positive and finite on every quote")
    bucket = time // BAR_MSC * BAR_MSC
    starts = np.r_[0, np.flatnonzero(bucket[1:] != bucket[:-1]) + 1]
    highs = np.maximum.reduceat(price, starts)
    lows = np.minimum.reduceat(price, starts)
    return [Bar(int(bucket[start]), float(price[start]), float(high), float(low), float(price[following - 1]))
            for start, following, high, low in zip(starts[:-1], starts[1:], highs, lows)]


def _context(bars: Sequence[Bar]) -> list[_Context | None]:
    features = []
    ranges: deque[float] = deque(maxlen=14)
    recent: deque[Bar] = deque(maxlen=20)
    ema_tail: deque[float] = deque(maxlen=4)
    ema = None
    previous = None
    for bar in bars:
        if bar.start_msc % BAR_MSC or not all(isfinite(value) and value > 0
                                             for value in (bar.open, bar.high, bar.low, bar.close)):
            raise ValueError("Bars must be M5-aligned with positive finite OHLC values")
        if not bar.low <= min(bar.open, bar.close) <= max(bar.open, bar.close) <= bar.high:
            raise ValueError("Invalid M5 OHLC geometry")
        if previous and bar.start_msc <= previous.start_msc:
            raise ValueError("Bar starts must be strictly increasing")
        if previous and bar.start_msc - previous.start_msc != BAR_MSC:
            ranges.clear()
            recent.clear()
            ema_tail.clear()
            ema = previous = None

        atr = sum(ranges) / len(ranges) if len(ranges) == 14 else 0.0
        if atr > 0:
            history = list(recent)[-8:]
            channel = history[-5:]
            slope = (ema_tail[-1] - ema_tail[0]) / atr if len(ema_tail) == 4 else None
            features.append(_Context(atr, ema, slope, max(item.high for item in channel),
                                     min(item.low for item in channel), max(item.high for item in history),
                                     min(item.low for item in history)))
        else:
            features.append(None)
        if previous:
            ranges.append(max(bar.high - bar.low, abs(bar.high - previous.close), abs(bar.low - previous.close)))
        recent.append(bar)
        if ema is not None:
            ema += (2.0 / 21.0) * (bar.close - ema)
        elif len(recent) == 20:
            ema = sum(item.close for item in recent) / len(recent)
        if ema is not None:
            ema_tail.append(ema)
        previous = bar
    return features


def _edge(bar: Bar, direction: int) -> float:
    return bar.high if direction > 0 else bar.low


def _pending_decision(arm: str, state: _Pending, bar: Bar, direction: int) -> tuple[bool, float | None]:
    """Return whether to discard the setup, and an invalidation when it confirms."""
    adverse = _edge(bar, -direction)
    clear = direction * (bar.close - state.trigger) > 0
    if direction * (adverse - state.deep) < 0:
        return True, None
    if arm == "sweep_reversal":
        return (True, state.invalidation) if clear else (False, None)
    if arm == "breakout_retest" and not clear:
        return True, None
    if direction * (adverse - state.shallow) <= 0 and clear:
        invalidation = adverse if state.invalidation is None else state.invalidation
        return True, invalidation
    return False, None


def generate_candidates(symbol: str, bars: Sequence[Bar], sessions: Sequence[Session]) -> list[dict]:
    """Emit the first proposal per arm, side and complete opening-range session."""
    context = _context(bars)
    times = [bar.start_msc for bar in bars]
    proposals: list[dict] = []
    for session in sorted(sessions, key=lambda item: (item.start_msc, item.name)):
        bounds = (session.start_msc, session.range_end_msc, session.cutoff_msc, session.end_msc)
        if any(boundary % BAR_MSC for boundary in bounds) or not (
            session.start_msc < session.range_end_msc < session.cutoff_msc <= session.end_msc
        ):
            raise ValueError("Session boundaries must be ordered and aligned to M5")
        first = bisect_left(times, session.start_msc)
        ready = bisect_left(times, session.range_end_msc)
        if times[first:ready] != list(range(session.start_msc, session.range_end_msc, BAR_MSC)):
            continue
        opening = bars[first:ready]
        high = max(bar.high for bar in opening)
        low = min(bar.low for bar in opening)
        if high <= low:
            continue
        emitted: set[tuple[str, int]] = set()
        pending: dict[tuple[str, int], _Pending] = {}

        def emit(arm: str, side: int, bar: Bar, frame: _Context, origin: int,
                 trigger: float, invalidation: float, displacement: float) -> None:
            key = arm, side
            stop = invalidation - side * 0.05 * frame.atr
            if key in emitted or stop <= 0 or side * (bar.close - stop) <= 0:
                return
            decision = bar.start_msc + BAR_MSC
            own_edge = high if side > 0 else low
            liquidity = side * (own_edge - bar.close)
            setup = f"{symbol}/{session.name}/{session.start_msc}/{arm}/{side}/{origin}/{decision}"
            proposals.append(dict(
                setup=setup, setup_id=setup, strategy=arm, symbol=symbol, direction=side, session=session.name,
                decision_msc=decision, origin_msc=origin, session_start_msc=session.start_msc,
                session_end_msc=session.end_msc, expiry_msc=min(session.cutoff_msc, decision + 60_000),
                method="market", entry_reference=bar.close, trigger=trigger, structural_stop=invalidation,
                stop=stop, initial_risk_price=side * (bar.close - stop), atr=frame.atr,
                opening_high=high, opening_low=low, opening_width=high-low, opening_width_atr=(high-low)/frame.atr,
                trend_strength_atr=frame.slope_atr, displacement_atr=displacement,
                liquidity_distance_atr=liquidity/frame.atr if liquidity > 0 else None,
                trigger_distance_atr=side * (bar.close-trigger)/frame.atr,
                setup_age_bars=(bar.start_msc-origin)//BAR_MSC,
            ))
            emitted.add(key)

        last = bisect_left(times, session.cutoff_msc - BAR_MSC)
        for index in range(ready, last):
            bar = bars[index]
            frame = context[index]
            if frame is None:
                pending.clear()
                continue
            previous = bars[index - 1]
            for side in (1, -1):
                body = side * (bar.close - bar.open) / frame.atr
                for arm in ("breakout_retest", "displacement_retracement", "sweep_reversal"):
                    key = arm, side
                    state = pending.get(key)
                    if state is None:
                        continue
                    if bar.start_msc > state.expires:
                        pending.pop(key)
                        continue
                    finished, invalidation = _pending_decision(arm, state, bar, side)
                    if finished:
                        pending.pop(key)
                    if invalidation is not None:
                        emit(arm, side, bar, frame, state.origin, state.trigger, invalidation, state.displacement_atr)

                own_edge, opposite = (high, low) if side > 0 else (low, high)
                buffered = own_edge + side * 0.10 * frame.atr
                if side * (bar.close - own_edge) > 0 >= side * (previous.close - own_edge):
                    emit("orb_control", side, bar, frame, bar.start_msc, own_edge, opposite, body)
                if side * (bar.close - buffered) > 0 >= side * (previous.close - buffered):
                    emit("immediate_breakout", side, bar, frame, bar.start_msc, buffered, opposite, body)
                    key = "breakout_retest", side
                    if key not in emitted and key not in pending:
                        tolerance = 0.10 * side * frame.atr
                        pending[key] = _Pending(bar.start_msc, bar.start_msc + 6 * BAR_MSC, buffered,
                                                buffered+tolerance, buffered-tolerance, None, body)

                channel = frame.channel_high if side > 0 else frame.channel_low
                channel_stop = frame.channel_low if side > 0 else frame.channel_high
                if frame.ema is not None and frame.slope_atr is not None and side * frame.slope_atr > 0 and (
                    side * (bar.close-frame.ema) > 0 and side * (bar.close-channel) > 0
                ):
                    emit("trend_control", side, bar, frame, bar.start_msc, channel, channel_stop, body)

                key = "displacement_retracement", side
                structure = frame.structure_high if side > 0 else frame.structure_low
                if key not in emitted and key not in pending and body >= 1.0 and side * (bar.close-structure) > 0:
                    tip = _edge(bar, side)
                    leg = tip - bar.open
                    shallow, deep = tip-0.382*leg, tip-0.618*leg
                    pending[key] = _Pending(bar.start_msc, bar.start_msc + 6 * BAR_MSC, shallow, shallow, deep,
                                            _edge(bar, -side), body)

                key = "sweep_reversal", side
                extreme = _edge(bar, -side)
                if key not in emitted and key not in pending and (
                    side * (previous.close-opposite) >= 0 and side * (opposite-extreme) >= 0.10 * frame.atr
                    and side * (bar.close-opposite) > 0
                ):
                    tip = _edge(bar, side)
                    pending[key] = _Pending(bar.start_msc, bar.start_msc + 3 * BAR_MSC, tip, tip, extreme,
                                            extreme, body)
    return sorted(proposals, key=lambda row: (row["decision_msc"], row["session"], row["strategy"], row["direction"]))
