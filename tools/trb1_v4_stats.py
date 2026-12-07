"""Prespecified V4 matching, broker-date inference and qualification.

All inputs and outputs describe offline counterfactual trades.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
import hashlib
from itertools import product
import math
from statistics import fmean
from typing import Iterable, Mapping

import numpy as np


EVALUATION = "evaluation_pooled"
MATCH_FIELDS = ("symbol", "session", "direction", "volatility", "risk_ticks", "date", "period")


@dataclass(frozen=True)
class Observation:
    identity: str
    symbol: str
    period: str
    date: str
    session: str
    direction: int
    volatility: str
    risk_ticks: int
    opened_msc: int
    closed_msc: int
    net_r: float
    stress_r: float

    def overlap_end(self) -> int:
        # A gap can fill and stop a limit on one quote. It still occupies that timestamp.
        return max(self.closed_msc, self.opened_msc + 1)

    @classmethod
    def from_row(cls, row: Mapping) -> Observation:
        for field in ("identity", "symbol", "period", "date", "session", "volatility"):
            if row[field] is None or str(row[field]).strip() == "":
                raise ValueError(f"Empty {field} on observation")
        item = cls(
            identity=str(row["identity"]), symbol=str(row["symbol"]), period=str(row["period"]),
            date=date.fromisoformat(str(row["date"]).replace(".", "-")).isoformat(), session=str(row["session"]),
            direction=int(row["direction"]), volatility=str(row["volatility"]), risk_ticks=int(row["risk_ticks"]),
            opened_msc=int(row["opened_msc"]), closed_msc=int(row["closed_msc"]),
            net_r=float(row["net_r"]), stress_r=float(row["stress_r"]),
        )
        if (
            item.direction not in {-1, 1} or item.risk_ticks <= 0
            or float(row["risk_ticks"]) != item.risk_ticks
            or item.opened_msc < 0 or item.closed_msc < item.opened_msc
            or not all(map(math.isfinite, (item.net_r, item.stress_r)))
        ):
            raise ValueError(f"Invalid trade geometry or outcome for {item.identity}")
        return item


@dataclass(frozen=True)
class Settings:
    seed: int
    alpha: float
    min_total_matches: int
    min_period_matches: int
    min_period_dates: int
    min_interval_dates: int
    bootstrap_draws: int
    sign_flip_draws: int
    family_size: int | None = None
    alternative: str = "greater"

    @classmethod
    def from_protocol(cls, protocol: Mapping) -> Settings:
        settings = cls(**protocol["statistics"])
        if settings.alternative != "greater" or not 0 < settings.alpha < 1 or settings.min_interval_dates < 2 or min(
            settings.min_total_matches, settings.min_period_matches, settings.min_period_dates,
            settings.bootstrap_draws, settings.sign_flip_draws,
        ) <= 0:
            raise ValueError("Invalid inferential settings")
        return settings


def registered_names(protocol: Mapping, key: str) -> tuple[str, ...]:
    names = tuple(protocol[key])
    if not names or len(set(names)) != len(names):
        raise ValueError(f"Missing or duplicate registered names for {key}")
    return names


def random_stream(seed: int, *parts: str) -> np.random.Generator:
    payload = "\x00".join((str(seed), *parts)).encode("utf-8")
    integer = int.from_bytes(hashlib.blake2b(payload, digest_size=8).digest(), "big")
    return np.random.default_rng(integer)


def date_totals(values: Iterable[tuple[str, float]]) -> tuple[np.ndarray, np.ndarray]:
    totals: dict[str, list[float]] = defaultdict(list)
    for day, value in values:
        totals[day].append(value)
    dates = sorted(totals)
    return np.array([math.fsum(totals[day]) for day in dates]), np.array([len(totals[day]) for day in dates])


def mean_interval(
    values: Iterable[tuple[str, float]], settings: Settings, key: tuple[str, ...]
) -> tuple[float | str, float | str]:
    """Percentile interval for a mean over trades, resampling whole broker dates."""
    sums, counts = date_totals(values)
    if len(sums) < settings.min_interval_dates:
        return "", ""
    rng = random_stream(settings.seed, "bootstrap", *key)
    estimates = []
    for offset in range(0, settings.bootstrap_draws, 512):
        size = min(512, settings.bootstrap_draws - offset)
        draw = rng.integers(0, len(sums), size=(size, len(sums)))
        estimates.extend(sums[draw].sum(axis=1) / counts[draw].sum(axis=1))
    lower, upper = np.quantile(estimates, [settings.alpha / 2, 1 - settings.alpha / 2])
    return float(lower), float(upper)


def sign_flip_p(values: Iterable[tuple[str, float]], settings: Settings, key: tuple[str, ...]) -> float:
    """One-sided paired test, flipping every trade on each date as one block."""
    sums, _ = date_totals(values)
    sums = sums[sums != 0]
    if len(sums) == 0:
        return 1.0
    observed = math.fsum(sums)
    threshold = observed - 1e-12 * max(1.0, math.fsum(abs(sums)))
    block_count = len(sums)
    if block_count <= 15:
        offsets = np.arange(block_count, dtype=np.uint64)
        draws = 1 << block_count
        extreme = 0
        for offset in range(0, draws, 512):
            enumeration = np.arange(offset, min(draws, offset + 512), dtype=np.uint64)[:, None]
            signs = ((enumeration >> offsets) & 1).astype(np.int8) * 2 - 1
            extreme += int(np.count_nonzero((signs * sums).sum(axis=1) >= threshold))
        return extreme / draws
    rng = random_stream(settings.seed, "sign-flip", *key)
    extreme = 0
    for offset in range(0, settings.sign_flip_draws, 512):
        size = min(512, settings.sign_flip_draws - offset)
        signs = rng.integers(0, 2, size=(size, block_count), dtype=np.int8) * 2 - 1
        extreme += int(np.count_nonzero((signs * sums).sum(axis=1) >= threshold))
    return (extreme + 1) / (settings.sign_flip_draws + 1)


def holm_adjust(pvalues: list[float]) -> list[float]:
    """Holm step-down adjustment over the entire registered family."""
    corrected = [1.0] * len(pvalues)
    previous = 0.0
    for rank, index in enumerate(sorted(range(len(pvalues)), key=pvalues.__getitem__)):
        previous = min(1.0, max(previous, (len(pvalues) - rank) * pvalues[index]))
        corrected[index] = previous
    return corrected


def select_disjoint(items: list[Observation]) -> list[Observation]:
    selected = []
    latest_end = -1
    for item in sorted(items, key=lambda entry: (entry.opened_msc, entry.identity)):
        if item.opened_msc >= latest_end:
            selected.append(item)
            latest_end = item.overlap_end()
    return selected


def register_control_interval(intervals: list[tuple[int, int]], item: Observation) -> bool:
    start, end = item.opened_msc, item.overlap_end()
    index = bisect_left(intervals, (start, end))
    if (
        (index > 0 and intervals[index - 1][1] > start)
        or (index < len(intervals) and intervals[index][0] < end)
    ):
        return False
    intervals.insert(index, (start, end))
    return True


def average(values: list[float]) -> float | str:
    return fmean(values) if values else ""


def risk_path(values: list[float]) -> tuple[float | str, float | str]:
    positive = math.fsum(value for value in values if value > 0)
    losses = -math.fsum(value for value in values if value < 0)
    profit_factor = positive / losses if losses else "Infinity" if positive else ""
    equity = peak = drawdown = 0.0
    for value in values:
        equity += value
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return profit_factor, drawdown if values else ""


def performance_row(
    experiment: str, symbol: str, period: str, seen: int,
    selected: list[Observation], settings: Settings,
) -> dict:
    key = (experiment, symbol, period)
    base = [item.net_r for item in selected]
    stressed = [item.stress_r for item in selected]
    stress_lower, stress_upper = mean_interval(((item.date, item.stress_r) for item in selected), settings, (*key, "stress"))
    base_lower, base_upper = mean_interval(((item.date, item.net_r) for item in selected), settings, (*key, "base"))
    profit_factor, drawdown = risk_path(base)
    stressed_profit_factor, stressed_drawdown = risk_path(stressed)
    return dict(
        experiment=experiment, symbol=symbol, period=period, source_fills=seen,
        independent_fills=len(selected), source_overlap_excluded=seen - len(selected),
        broker_dates=len({item.date for item in selected}),
        mean_net_r=average(base), net_r_lower=base_lower, net_r_upper=base_upper,
        cumulative_net_r=math.fsum(base) if base else "",
        net_profit_factor_r=profit_factor, drawdown_r=drawdown,
        mean_stress_r=average(stressed), stress_r_lower=stress_lower, stress_r_upper=stress_upper,
        cumulative_stress_r=math.fsum(stressed) if stressed else "",
        stress_profit_factor_r=stressed_profit_factor, stress_drawdown_r=stressed_drawdown,
    )


def comparison_row(
    experiment: str, symbol: str, control: str, period: str,
    pairs: list[tuple[Observation, Observation]], settings: Settings,
) -> dict:
    key = (experiment, symbol, control, period)
    base = [source.net_r - reference.net_r for source, reference in pairs]
    stressed = [source.stress_r - reference.stress_r for source, reference in pairs]
    base_low, base_high = mean_interval(((pair[0].date, delta) for pair, delta in zip(pairs, base)), settings, (*key, "base"))
    stress_low, stress_high = mean_interval(
        ((pair[0].date, delta) for pair, delta in zip(pairs, stressed)), settings, (*key, "stress")
    )
    return dict(
        experiment=experiment, symbol=symbol, control=control, period=period,
        matches=len(pairs), broker_dates=len({source.date for source, _ in pairs}),
        matched_source_net_r=average([source.net_r for source, _ in pairs]),
        matched_control_net_r=average([reference.net_r for _, reference in pairs]),
        matched_source_stress_r=average([source.stress_r for source, _ in pairs]),
        matched_control_stress_r=average([reference.stress_r for _, reference in pairs]),
        mean_paired_net_delta_r=average(base), net_delta_lower=base_low, net_delta_upper=base_high,
        mean_paired_stress_delta_r=average(stressed), stress_delta_lower=stress_low, stress_delta_upper=stress_high,
        primary_test=False, primary_p="", holm_p="", sufficient_period_samples=False,
        positive_period_deltas=False,
    )


def pair_evidence(experiment: str, control: str, source: Observation, reference: Observation) -> dict:
    return dict(
        experiment=experiment, symbol=source.symbol, control=control, period=source.period, date=source.date,
        session=source.session, direction=source.direction, volatility=source.volatility,
        risk_ticks=source.risk_ticks, source_identity=source.identity, control_identity=reference.identity,
        source_opened_msc=source.opened_msc, source_closed_msc=source.closed_msc,
        control_opened_msc=reference.opened_msc, control_closed_msc=reference.closed_msc,
        source_net_r=source.net_r, control_net_r=reference.net_r, source_stress_r=source.stress_r,
        control_stress_r=reference.stress_r, paired_net_delta_r=source.net_r - reference.net_r,
        paired_stress_delta_r=source.stress_r - reference.stress_r,
    )


def prepare_observations(
    setups: Iterable[Mapping], baselines: Iterable[Mapping], experiments: tuple[str, ...],
    symbols: tuple[str, ...], controls: tuple[str, ...], periods: tuple[str, ...],
) -> tuple[dict, dict, int]:
    groups: dict[tuple[str, str], list[Observation]] = defaultdict(list)
    identities = set()
    for row in setups:
        item = Observation.from_row(row)
        experiment = row["experiment"]
        if experiment not in experiments or item.symbol not in symbols or item.period not in periods:
            raise ValueError(f"Out-of-protocol setup {item.identity}")
        if item.identity in identities:
            raise ValueError(f"Duplicate source identity {item.identity}")
        identities.add(item.identity)
        groups[experiment, item.symbol].append(item)
    assigned = {}
    orphans = 0
    for row in baselines:
        item = Observation.from_row(row)
        control, source = row["control"], str(row["matched_to"])
        if control not in controls or item.symbol not in symbols or item.period not in periods:
            raise ValueError(f"Out-of-protocol control {item.identity}")
        if source not in identities:
            orphans += 1
            continue
        key = (source, control)
        if key in assigned:
            raise ValueError(f"Multiple {control} controls for {source}")
        assigned[key] = item
    return groups, assigned, orphans


def match_control(
    selected: list[Observation], assigned: dict, control: str,
) -> tuple[dict[str, list[tuple[Observation, Observation]]], Counter]:
    pairs: dict[str, list[tuple[Observation, Observation]]] = defaultdict(list)
    rejected = Counter()
    intervals: list[tuple[int, int]] = []
    used = set()
    for source in selected:
        reference = assigned.get((source.identity, control))
        if reference is None:
            rejected[source.period, "missing_control"] += 1
        elif any(getattr(source, field) != getattr(reference, field) for field in MATCH_FIELDS):
            rejected[source.period, "stratum_mismatch"] += 1
        elif reference.identity in used:
            rejected[source.period, "reused_control"] += 1
        elif not register_control_interval(intervals, reference):
            rejected[source.period, "overlapping_control"] += 1
        else:
            used.add(reference.identity)
            pairs[source.period].append((source, reference))
    return pairs, rejected


def compare_evaluation(
    key: tuple[str, str, str], evaluation: tuple[str, ...], pairs_by_period: dict[str, list],
    comparisons_by_period: dict[str, dict], settings: Settings,
) -> dict:
    pooled = [pair for period in evaluation for pair in pairs_by_period[period]]
    row = comparison_row(*key, EVALUATION, pooled, settings)
    row["sufficient_period_samples"] = all(
        comparisons_by_period[period]["matches"] >= settings.min_period_matches
        and comparisons_by_period[period]["broker_dates"] >= settings.min_period_dates for period in evaluation
    )
    row["positive_period_deltas"] = all(
        comparisons_by_period[period]["mean_paired_stress_delta_r"] != ""
        and comparisons_by_period[period]["mean_paired_stress_delta_r"] > 0 for period in evaluation
    )
    row["primary_test"] = row["sufficient_period_samples"] and len(pooled) >= settings.min_total_matches
    row["primary_p"] = sign_flip_p(
        ((source.date, source.stress_r - reference.stress_r) for source, reference in pooled), settings, key
    ) if row["primary_test"] else 1.0
    return row


def analyze_experiments(protocol: Mapping, setups: Iterable[Mapping], baselines: Iterable[Mapping]) -> dict:
    """Build exact pairs, comparisons, all-source performance and research qualification."""
    settings = Settings.from_protocol(protocol)
    experiments = registered_names(protocol, "experiments")
    symbols = registered_names(protocol, "symbols")
    controls = registered_names(protocol, "controls")
    periods = registered_names(protocol, "periods")
    evaluation = registered_names(protocol, "evaluation_periods")
    if EVALUATION in periods or not set(evaluation).issubset(periods):
        raise ValueError("Invalid evaluation periods")
    if settings.family_size is not None and settings.family_size != len(experiments) * len(symbols) * len(controls):
        raise ValueError("Registered family size does not match the protocol grid")
    groups, assigned, orphans = prepare_observations(setups, baselines, experiments, symbols, controls, periods)
    performance, comparisons, exclusions, evidence, tests = [], [], [], [], []
    performance_lookup = {}
    for experiment, symbol in product(experiments, symbols):
        items = groups[experiment, symbol]
        selected = select_disjoint(items)
        counts = Counter(item.period for item in items)
        selected_by_period: dict[str, list[Observation]] = defaultdict(list)
        for item in selected:
            selected_by_period[item.period].append(item)
        selected_eval = [item for item in selected if item.period in evaluation]
        for period in (*periods, EVALUATION):
            seen = sum(counts[p] for p in evaluation) if period == EVALUATION else counts[period]
            cohort = selected_eval if period == EVALUATION else selected_by_period[period]
            row = performance_row(experiment, symbol, period, seen, cohort, settings)
            performance.append(row)
            performance_lookup[experiment, symbol, period] = row
        for control in controls:
            key = (experiment, symbol, control)
            pairs_by_period, rejected = match_control(selected, assigned, control)
            by_period = {}
            for period in periods:
                pairs = pairs_by_period[period]
                by_period[period] = comparison_row(*key, period, pairs, settings)
                comparisons.append(by_period[period])
                evidence.extend(pair_evidence(experiment, control, source, reference) for source, reference in pairs)
                exclusions.append(dict(
                    experiment=experiment, symbol=symbol, control=control, period=period,
                    source_fills=counts[period], selected_fills=len(selected_by_period[period]),
                    source_overlap_excluded=counts[period] - len(selected_by_period[period]),
                    missing_control=rejected[period, "missing_control"], stratum_mismatch=rejected[period, "stratum_mismatch"],
                    reused_control=rejected[period, "reused_control"], overlapping_control=rejected[period, "overlapping_control"],
                    matched=len(pairs),
                ))
            row = compare_evaluation(key, evaluation, pairs_by_period, by_period, settings)
            comparisons.append(row)
            tests.append(row)

    for row, pvalue in zip(tests, holm_adjust([row["primary_p"] for row in tests])):
        row["holm_p"] = pvalue
    qualification = []
    test_lookup = {(row["experiment"], row["symbol"], row["control"]): row for row in tests}
    for experiment, symbol in product(experiments, symbols):
        overall = performance_lookup[experiment, symbol, EVALUATION]
        positive_absolute = overall["stress_r_lower"] != "" and overall["stress_r_lower"] > 0
        period_estimates = [performance_lookup[experiment, symbol, period]["mean_stress_r"] for period in evaluation]
        stable = all(value != "" and value > 0 for value in period_estimates)
        failures = []
        for control in controls:
            test = test_lookup[experiment, symbol, control]
            if not (test["primary_test"] and test["positive_period_deltas"] and test["holm_p"] <= settings.alpha):
                failures.append(control)
        qualifies = positive_absolute and stable and not failures
        qualification.append(dict(
            experiment=experiment, symbol=symbol, independent_evaluation_fills=overall["independent_fills"],
            evaluation_stress_r=overall["mean_stress_r"], evaluation_stress_r_lower=overall["stress_r_lower"],
            positive_stress_lower_bound=positive_absolute, positive_stress_each_evaluation_period=stable,
            failed_controls=",".join(failures), meets_research_gate=qualifies,
            disposition="qualified_for_further_research" if qualifies else "shadow",
        ))
    return dict(
        matched_pairs=evidence, comparisons=comparisons, qualification=qualification,
        exclusions=exclusions, performance=performance,
        audit=dict(registered_primary_tests=len(tests), performed_primary_tests=sum(row["primary_test"] for row in tests),
                   controls_without_source=orphans),
    )
