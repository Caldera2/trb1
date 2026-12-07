"""Chronological Bid/Ask replay with fixed exit and execution constraints."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

import numpy as np


@dataclass(frozen=True)
class Market:
    point: float
    tick_size: float
    minimum_lot: float
    contract: float
    price_currency: str
    spread_points: float
    spread_reward_ratio: float
    spread_stop_ratio: float
    minimum_stop_distance: float
    max_chase_atr: float
    limit_distance_atr: float


@dataclass(frozen=True)
class Tape:
    time: np.ndarray
    bid: np.ndarray
    ask: np.ndarray

    def index(self, stamp, right=False):
        return int(self.time.searchsorted(stamp, side="right" if right else "left"))

    def contains_quote(self, stamp, bid, ask, tolerance):
        left, right = self.index(stamp), self.index(stamp, right=True)
        return bool(np.any((np.abs(self.bid[left:right]-bid)<=tolerance) &
                           (np.abs(self.ask[left:right]-ask)<=tolerance)))

    def truncate_at_gap(self, start, end, max_gap):
        gaps=np.flatnonzero(np.diff(self.time[start:end])>max_gap)
        return start+int(gaps[0])+1 if len(gaps) else end


def first_true(mask):
    indexes=np.flatnonzero(mask)
    return int(indexes[0]) if len(indexes) else len(mask)


def row_result(status, **values):
    row=dict(replay_status=status,opened_msc="",closed_msc="",simulated_entry="",simulated_stop="",
             risk_ticks="",spread_to_risk="",net_r="",stress_r="",mfe_r="",mae_r="",exit_reason="",
             fee_r="",modeled_extra_cost_r="",fill_delay_seconds="",exit_price="",initial_minimum_lot_risk_usd="")
    return row | values


def replay(proposal, tape, market, policy, matched_risk=None):
    if tape.time.size==0:
        return row_result("no_quotes")
    decided=int(proposal["decision_msc"])
    if decided<tape.time[0] or decided>=tape.time[-1]:
        return row_result("outside_quote_coverage")
    if proposal.get("strict_quote") and not tape.contains_quote(decided,float(proposal["decision_bid"]),
                                                                 float(proposal["decision_ask"]),market.point/10):
        return row_result("decision_quote_unmatched")
    requested=decided+policy["delay_ms"]
    placement=tape.index(requested)
    if placement>=len(tape.time) or tape.time[placement]-requested>policy["max_start_quote_gap_ms"]:
        return row_result("no_timely_quote")

    side=int(proposal["direction"])
    entry_quote=tape.ask if side>0 else tape.bid
    exit_quote=tape.bid if side>0 else tape.ask
    limit=proposal.get("method")=="V3_LIMIT"
    price=float(proposal["entry_reference"] if limit else entry_quote[placement])
    distance=float(matched_risk*market.tick_size if matched_risk is not None else side*(price-float(proposal["stop"])))
    ticks=round(distance/market.tick_size) if isfinite(distance) else 0
    if price<=0 or ticks<1 or abs(distance-ticks*market.tick_size)>market.tick_size*.02:
        return row_result("invalid_initial_stop")
    risk=ticks*market.tick_size
    stop=price-side*risk
    target=risk*policy["fixed_target_r"]
    min_distance=max(market.minimum_stop_distance,float(proposal.get("min_stop_distance",0)))
    if stop<=0 or min(risk,target)<min_distance-1e-10:
        return row_result("invalid_initial_stop")
    if matched_risk is not None and ticks!=matched_risk:
        raise ValueError("Matched initial risk changed during control replay")

    quote_ccy=market.price_currency
    if quote_ccy not in {"USD","JPY"}:
        return row_result("unsupported_account_conversion")
    conversion=price if quote_ccy=="JPY" else 1.0
    risk_per_lot=risk*market.contract/conversion
    minimum_risk=risk_per_lot*market.minimum_lot
    reference_budget=policy["account_reference_usd"]*policy["risk_pct"]/100
    if minimum_risk>reference_budget+1e-9:
        return row_result("minimum_lot_over_budget")
    max_spread=min(market.spread_points*market.point,market.spread_stop_ratio*risk,
                   market.spread_reward_ratio*target)
    if tape.ask[placement]-tape.bid[placement]>max_spread+1e-10:
        return row_result("spread_limit")

    expiry=int(proposal.get("expiry_msc") or proposal["session_end_msc"])
    if tape.time[placement]>=expiry:
        return row_result("expired_before_entry")
    atr=float(proposal.get("atr") or 0)
    trigger=float(proposal.get("trigger") or 0)
    if limit:
        clearance=side*(float(entry_quote[placement])-price)
        if clearance<=0 or clearance<min_distance-1e-10:
            return row_result("limit_marketable_or_too_close")
        if atr>0 and clearance>atr*market.limit_distance_atr:
            return row_result("limit_too_far")
        limit_bound=tape.index(expiry)
        end=tape.truncate_at_gap(placement,limit_bound,policy["max_sequence_gap_ms"])
        quotes=entry_quote[placement:end]
        offset=first_true(side*(quotes-price)<=1e-10)
        wide=first_true(tape.ask[placement:end]-tape.bid[placement:end]>max_spread+1e-10)
        if wide<len(quotes) and wide<=offset:
            return row_result("pending_spread_canceled")
        if offset==len(quotes):
            return row_result("pending_censored" if end<limit_bound or expiry>tape.time[-1] else "pending_expired")
        opened=placement+offset
    else:
        if trigger and side*(float(tape.bid[placement])-trigger)<=0:
            return row_result("trigger_invalidated")
        reference=float(proposal.get("entry_reference") or price)
        worst=max(side*(price-reference),side*(price-trigger) if proposal.get("method")=="V3_BREAKOUT" and trigger else 0)
        if atr>0 and worst>market.max_chase_atr*atr:
            return row_result("market_chase")
        if side*(float(exit_quote[placement])-stop)<min_distance-1e-10:
            return row_result("stop_too_close")
        opened=placement

    first_ms=int(tape.time[opened])
    horizon=min(first_ms+policy["horizon_ms"],int(proposal["session_end_msc"]))
    if horizon<=first_ms:
        return row_result("session_closed")
    full_end=tape.index(horizon,right=True)
    end=tape.truncate_at_gap(opened,full_end,policy["max_sequence_gap_ms"])
    moves=side*(exit_quote[opened:end]-price)/risk
    sl=first_true(moves<=-1+1e-8)
    tp=first_true(moves>=policy["fixed_target_r"]-1e-8)
    if sl<tp:
        last,reason=sl,"initial_stop"
    elif tp<len(moves):
        last,reason=tp,"fixed_target"
    elif (end<full_end or tape.time[-1]<horizon or
          horizon-int(tape.time[end-1])>policy["max_sequence_gap_ms"]):
        return row_result("outcome_censored",opened_msc=first_ms,risk_ticks=ticks,
                          simulated_entry=price,simulated_stop=stop)
    else:
        last,reason=len(moves)-1,"time_exit"
    actual=float(moves[last])
    # Conservative fills at a touched TP, executable quote on a stop or time exit.
    gross=min(actual,policy["fixed_target_r"]) if reason=="fixed_target" else actual
    fee=policy["base_commission_usd_per_lot"]/risk_per_lot
    extra=((policy["stress_additional_spread_points"]+2*policy["stress_slippage_points_per_side"])*market.point/risk
           +(policy["stress_commission_usd_per_lot"]-policy["base_commission_usd_per_lot"])/risk_per_lot)
    return row_result("filled",opened_msc=first_ms,
                      closed_msc=horizon if reason=="time_exit" else int(tape.time[opened+last]),
                      simulated_entry=price,simulated_stop=stop,risk_ticks=ticks,
                      spread_to_risk=round(float(tape.ask[opened]-tape.bid[opened])/risk,8),
                      net_r=round(gross-fee,8),stress_r=round(gross-fee-extra,8),
                      mfe_r=round(max(0,float(moves[:last+1].max())),8),
                      mae_r=round(min(0,float(moves[:last+1].min())),8),
                      exit_reason=reason,fee_r=round(fee,8),modeled_extra_cost_r=round(extra,8),
                      fill_delay_seconds=round((first_ms-decided)/1000,3),
                      exit_price=round(price+side*risk*gross,10),initial_minimum_lot_risk_usd=round(minimum_risk,6))
