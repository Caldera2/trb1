"""Pure helpers for the forward-demo capital and margin policy.

Broker-priced inputs still come from MetaTrader's OrderCalcProfit,
OrderCalcMargin, and OrderCheck. These helpers budget those values without
double-counting the broker's position and pending-order margin fields.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
import math
from typing import Callable

from trb1_forward_plan import TRADE_RISK_PERCENT

CAPITAL_ALLOCATION_PERCENT = 10.0
MAX_MARGIN_UTILIZATION_PERCENT = 10.0
MAX_AGGREGATE_STOP_RISK_PERCENT = 0.50


def trading_capital(equity: float) -> float:
    if type(equity) not in (int, float) or not math.isfinite(equity) or equity <= 0:
        raise ValueError("Current account equity must be finite and positive.")
    return equity * CAPITAL_ALLOCATION_PERCENT / 100.0


def account_size_examples() -> tuple[dict[str, float], ...]:
    """Representative budget arithmetic; broker margin/risk must still be queried live."""
    return tuple({
        "equity": float(equity),
        "trading_capital": trading_capital(float(equity)),
        "aggregate_margin_cap": float(equity) * MAX_MARGIN_UTILIZATION_PERCENT / 100.0,
        "aggregate_stop_risk_cap": float(equity) * MAX_AGGREGATE_STOP_RISK_PERCENT / 100.0,
    } for equity in (100, 500, 1_000, 5_000, 10_000, 100_000))


@dataclass(frozen=True)
class MarginBudget:
    equity: float
    trading_capital: float
    margin_cap: float
    broker_open_margin: float
    broker_pending_margin: float
    unresolved_reservations: float
    used_margin: float
    free_margin: float
    available_margin_budget: float
    projected_margin: float
    utilization_percent: float
    over_allocated: bool
    approved: bool
    reason: str


def margin_budget(*, equity: float, broker_open_margin: float,
                  broker_pending_margin: float, broker_free_margin: float,
                  unresolved_reservations: float, proposed_margin: float = 0.0,
                  ordercheck_projected_margin: float | None = None) -> MarginBudget:
    """Return capacity using distinct broker position/pending fields plus local reservations.

    ``ACCOUNT_MARGIN`` covers currently used position margin and
    ``ACCOUNT_MARGIN_INITIAL`` covers pending-order reservations. They are
    added because the MQL5 account properties describe different components;
    per-order ``OrderCalcMargin`` values for already visible orders are only
    diagnostics and must never be added a second time.
    """
    raw = (equity, broker_open_margin, broker_pending_margin, broker_free_margin,
           unresolved_reservations, proposed_margin)
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
           for value in raw) or equity <= 0:
        raise ValueError("Equity and every broker/local margin input must be finite and nonnegative.")
    if ordercheck_projected_margin is not None and (
            type(ordercheck_projected_margin) not in (int, float) or
            not math.isfinite(ordercheck_projected_margin) or ordercheck_projected_margin < 0):
        raise ValueError("OrderCheck projected margin is invalid.")

    capital = trading_capital(equity)
    cap = equity * MAX_MARGIN_UTILIZATION_PERCENT / 100.0
    used = broker_open_margin + broker_pending_margin + unresolved_reservations
    projected_by_calc = used + proposed_margin
    # OrderCheck returns an account projection. Add only local uncertain
    # reservations, which the broker cannot know, then take the conservative
    # maximum instead of adding two representations of the same broker margin.
    projected = max(projected_by_calc,
                    (ordercheck_projected_margin + unresolved_reservations)
                    if ordercheck_projected_margin is not None else 0.0)
    available_cap = max(0.0, cap - used)
    available_free = max(0.0, broker_free_margin - unresolved_reservations)
    available = min(available_cap, available_free)
    utilization = used / equity * 100.0
    over = used > cap + 1e-9
    approved = (not over and proposed_margin <= available + 1e-9 and
                projected <= cap + 1e-9 and
                proposed_margin <= available_free + 1e-9)
    reason = ("approved" if approved else
              "existing_margin_over_allocation" if over else
              "aggregate_margin_cap" if projected > cap + 1e-9 else
              "broker_free_margin" if proposed_margin > available_free + 1e-9 else
              "available_margin_budget")
    return MarginBudget(equity, capital, cap, broker_open_margin,
                        broker_pending_margin, unresolved_reservations, used,
                        broker_free_margin, available, projected, utilization,
                        over, approved, reason)


@dataclass(frozen=True)
class VolumeDecision:
    volume: float
    risk_budget: float
    aggregate_risk_available: float
    margin_budget: MarginBudget | None
    accepted: bool
    reason: str


def _floor_volume(value: float, step: float) -> float:
    v, s = Decimal(str(value)), Decimal(str(step))
    return float((v / s).to_integral_value(rounding=ROUND_DOWN) * s)


def size_volume(*, symbol: str, equity: float, per_lot_risk: float,
                volume_min: float, volume_step: float, volume_max: float,
                margin_for_volume: Callable[[float], float | None],
                broker_open_margin: float, broker_pending_margin: float,
                broker_free_margin: float, unresolved_reservations: float = 0.0,
                aggregate_stop_risk_used: float = 0.0,
                ordercheck: Callable[[float], tuple[bool, float | None]] | None = None
                ) -> VolumeDecision:
    """Size downward to satisfy the instrument, portfolio, and margin budgets."""
    if symbol not in TRADE_RISK_PERCENT:
        raise ValueError("Unsupported instrument.")
    numbers = (equity, per_lot_risk, volume_min, volume_step, volume_max,
               aggregate_stop_risk_used)
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0
           for value in numbers) or equity <= 0 or per_lot_risk <= 0 or \
            volume_min <= 0 or volume_step <= 0 or volume_max < volume_min:
        raise ValueError("Broker sizing specifications and risk must be valid positive values.")
    if aggregate_stop_risk_used < 0:
        raise ValueError("Aggregate stop-risk usage cannot be negative.")
    risk_budget = equity * TRADE_RISK_PERCENT[symbol] / 100.0
    aggregate_available = max(0.0, equity * MAX_AGGREGATE_STOP_RISK_PERCENT / 100.0 -
                              aggregate_stop_risk_used)
    risk_available = min(risk_budget, aggregate_available)
    if risk_available <= 0:
        return VolumeDecision(0.0, risk_budget, aggregate_available, None, False,
                              "aggregate_stop_risk_capacity")

    raw = risk_available / per_lot_risk
    volume = _floor_volume(min(raw, volume_max), volume_step)
    if volume + 1e-10 < volume_min:
        return VolumeDecision(0.0, risk_budget, aggregate_available, None, False,
                              "minimum_volume_stop_risk")

    last_budget = None
    while volume + 1e-10 >= volume_min:
        margin = margin_for_volume(volume)
        if margin is None or type(margin) not in (int, float) or not math.isfinite(margin) or margin <= 0:
            return VolumeDecision(0.0, risk_budget, aggregate_available, None, False,
                                  "OrderCalcMargin_unavailable")
        check_ok, check_margin = (True, None) if ordercheck is None else ordercheck(volume)
        if not check_ok:
            return VolumeDecision(0.0, risk_budget, aggregate_available, None, False,
                                  "OrderCheck_rejected")
        last_budget = margin_budget(equity=equity,
            broker_open_margin=broker_open_margin,
            broker_pending_margin=broker_pending_margin,
            broker_free_margin=broker_free_margin,
            unresolved_reservations=unresolved_reservations,
            proposed_margin=float(margin),
            ordercheck_projected_margin=check_margin)
        if last_budget.approved and volume * per_lot_risk <= risk_available + 1e-8:
            return VolumeDecision(volume, risk_budget, aggregate_available,
                                  last_budget, True, "approved")
        volume = _floor_volume(volume - volume_step, volume_step)
    reason = (last_budget.reason if last_budget else "minimum_volume_margin")
    if risk_available / per_lot_risk + 1e-10 < volume_min:
        reason = "minimum_volume_stop_risk"
    return VolumeDecision(0.0, risk_budget, aggregate_available, last_budget,
                          False, reason)
