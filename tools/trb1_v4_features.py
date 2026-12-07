"""Exploratory V4 feature associations with chronological validation.

Each symbol and period contributes a deterministic first-opened nonoverlapping path
across all registered experiments. All cutoffs and model preprocessing are fitted
on development only. These outputs do not participate in promotion.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from math import exp, isfinite
import warnings

import numpy as np


FEATURES = (
    "opening_width_atr", "directional_trend_atr", "liquidity_distance_atr", "spread_to_risk",
    "displacement_atr", "stop_padding_atr", "setup_age_bars",
)
MODEL_FEATURES = ("opening_width_atr", "directional_trend_atr", "spread_to_risk", "displacement_atr")


def _number(value):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if isfinite(parsed) else None


def _observed_paths(protocol, setups):
    """Apply one symbol/period overlap filter before inspecting feature availability."""
    experiments = set(protocol["experiments"])
    symbols = set(protocol["symbols"])
    periods = set(protocol["periods"])
    groups = defaultdict(list)
    identities = set()
    for row in setups:
        symbol, period = row["symbol"], row["period"]
        if row["experiment"] not in experiments or symbol not in symbols or period not in periods:
            continue
        identity = symbol, period, row["identity"]
        if identity in identities:
            raise ValueError(f"Duplicate feature observation {identity}")
        identities.add(identity)
        opened, closed = int(row["opened_msc"]), int(row["closed_msc"])
        net_r = _number(row["stress_r"])
        if not row["date"] or opened <= 0 or closed < opened or net_r is None:
            raise ValueError(f"Invalid observed opportunity {identity}")
        groups[(symbol, period)].append(row | {"opened_msc": opened, "closed_msc": closed, "stress_r": net_r})

    selected = []
    population = []
    for (symbol, period), rows in sorted(groups.items()):
        last_open = last_close = 0
        before = len(selected)
        for row in sorted(rows, key=lambda item: (item["opened_msc"], item["experiment"], item["identity"])):
            if row["opened_msc"] < last_close or row["opened_msc"] == last_open:
                continue
            selected.append(row)
            last_open, last_close = row["opened_msc"], row["closed_msc"]
        kept = len(selected) - before
        population.append(dict(symbol=symbol, period=period, eligible=len(rows), retained=kept, overlap_removed=len(rows)-kept))
    return selected, population


def _risk_delta_interval(low, high, settings):
    """Resample broker dates, sharing the draw between both median-split groups."""
    minimum = settings["min_interval_dates"]
    if min(len({row["date"] for row in group}) for group in (low, high)) < minimum:
        return "", "", 0
    dates = sorted({row["date"] for group in (low, high) for row in group})
    position = {date: index for index, date in enumerate(dates)}
    sums = np.zeros((len(dates), 2), dtype=float)
    count = np.zeros((len(dates), 2), dtype=int)
    for side, group in enumerate((low, high)):
        for row in group:
            date = position[row["date"]]
            sums[date, side] += row["stress_r"]
            count[date, side] += 1
    rng = np.random.default_rng(settings["seed"])
    draws = rng.integers(len(dates), size=(settings["bootstrap_draws"], len(dates)))
    sample_count = count[draws].sum(axis=1)
    sample_sum = sums[draws].sum(axis=1)
    valid = (sample_count > 0).all(axis=1)
    if not valid.any():
        return "", "", 0
    sampled = sample_sum[valid] / sample_count[valid]
    bound = np.quantile(sampled[:, 1] - sampled[:, 0], [settings["alpha"]/2, 1-settings["alpha"]/2])
    return round(float(bound[0]), 6), round(float(bound[1]), 6), int(valid.sum())


def _direction(effect):
    if effect == "":
        return "unavailable"
    if abs(effect) <= 1e-12:
        return "flat"
    return "positive" if effect > 0 else "negative"


def _association(symbol, period, feature, rows, cutoff, settings):
    observed = [(value, row) for row in rows if (value := _number(row.get(feature))) is not None]
    n = len(observed)
    pct = np.quantile([value for value, _ in observed], [.10, .50, .90]) if n else ("", "", "")
    result = dict(symbol=symbol, period=period, feature=feature, status="missing_development_cutoff",
                  retained_paths=len(rows), observed=n, broker_dates=len({row["date"] for _, row in observed}),
                  p10=float(pct[0]) if n else "", p50=float(pct[1]) if n else "", p90=float(pct[2]) if n else "",
                  development_median=cutoff if cutoff is not None else "", n_below="", n_at_or_above="",
                  dates_below="", dates_at_or_above="", mean_r_below="", mean_r_at_or_above="",
                  mean_r_difference="", risk_delta_ci_low="", risk_delta_ci_high="", valid_bootstrap_draws=0,
                  positive_rate_below="", positive_rate_at_or_above="", positive_rate_difference="",
                  association_direction="unavailable", development_direction="unavailable",
                  chronology_status="unavailable")
    if cutoff is None:
        return result

    low = [row for value, row in observed if value < cutoff]
    high = [row for value, row in observed if value >= cutoff]
    low_r = float(np.mean([row["stress_r"] for row in low])) if low else ""
    high_r = float(np.mean([row["stress_r"] for row in high])) if high else ""
    low_rate = sum(row["stress_r"] > 0 for row in low)/len(low) if low else ""
    high_rate = sum(row["stress_r"] > 0 for row in high)/len(high) if high else ""
    split = bool(low and high)
    effect = round(high_r-low_r,6) if split else ""
    ci_low, ci_high, draws = _risk_delta_interval(low, high, settings)
    result.update(status="observed" if split else ("no_observations" if not n else "one_sided_split"),
                  n_below=len(low), n_at_or_above=len(high),
                  dates_below=len({row["date"] for row in low}), dates_at_or_above=len({row["date"] for row in high}),
                  mean_r_below=round(low_r,6) if low else "", mean_r_at_or_above=round(high_r,6) if high else "",
                  mean_r_difference=effect, risk_delta_ci_low=ci_low,
                  risk_delta_ci_high=ci_high, valid_bootstrap_draws=draws,
                  positive_rate_below=round(low_rate,6) if low else "",
                  positive_rate_at_or_above=round(high_rate,6) if high else "",
                  positive_rate_difference=round(high_rate-low_rate,6) if split else "",
                  association_direction=_direction(effect))
    return result


def _chronology(rows, eval_periods):
    by_period = {row["period"]: row for row in rows}
    development = by_period["development"]["association_direction"]
    evaluation = [by_period[period]["association_direction"] for period in eval_periods]
    if "unavailable" in [development, *evaluation]:
        status = "unavailable"
    elif development == "flat" or "flat" in evaluation:
        status = "includes_flat_effect"
    elif all(direction == development for direction in evaluation):
        status = "same_direction"
    else:
        status = "direction_changed"
    for row in rows:
        row.update(development_direction=development, chronology_status=status)


def _complete_arrays(rows):
    data, target = [], []
    for row in rows:
        values = [_number(row.get(feature)) for feature in MODEL_FEATURES]
        if None not in values:
            data.append(values)
            target.append(int(row["stress_r"] > 0))
    return np.asarray(data, dtype=float).reshape(-1, len(MODEL_FEATURES)), np.asarray(target, dtype=int)


def _scores(y, probability):
    clipped = np.clip(probability, 1e-15, 1-1e-15)
    return (round(float(np.mean((y-probability)**2)), 6),
            round(float(-np.mean(y*np.log(clipped) + (1-y)*np.log1p(-clipped))), 6))


def _model_row(period, kind, n, positive, status, **details):
    row = dict(symbol="pooled", method="fixed_L2_logistic", kind=kind, period=period, status=status,
               complete_cases=n, positive_cases=positive, nonpositive_cases=n-positive, feature="",
               coefficient="", odds_ratio_per_development_sd="", development_mean="", development_std="",
               intercept="", brier="", development_rate_brier="", log_loss="", development_rate_log_loss="",
               roc_auc="", development_positive_rate="")
    row.update(details)
    return row


def _logistic(protocol, by_period):
    gates = protocol["features"]
    names = ("development", *protocol["evaluation_periods"])
    arrays = {period: _complete_arrays(by_period.get(period, ())) for period in names}
    x, y = arrays["development"]
    n, positives = len(y), int(y.sum())
    if n < gates["training_min"] or min(positives, n-positives) < 40:
        status = "insufficient_development_cases"
    elif any(len(arrays[period][1]) < gates["eval_min_per_window"] for period in names[1:]):
        status = "insufficient_evaluation_cases"
    else:
        status = "fit"
    if status == "fit":
        center, scale = x.mean(axis=0), x.std(axis=0)
        if min(scale) <= 0 or np.linalg.matrix_rank((x-center)/scale) < len(MODEL_FEATURES):
            status = "rank_deficient_development_features"
    if status == "fit":
        try:
            from sklearn.exceptions import ConvergenceWarning
            from sklearn.linear_model import LogisticRegression
            from sklearn.metrics import roc_auc_score
        except ImportError:
            status = "logistic_dependency_unavailable"
    if status == "fit":
        with warnings.catch_warnings(record=True) as recorded:
            warnings.simplefilter("always", ConvergenceWarning)
            model = LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, tol=1e-8)
            model.fit((x-center)/scale, y)
        if any(issubclass(warning.category, ConvergenceWarning) for warning in recorded):
            status = "nonconvergent_fit"
    rows = [_model_row(period,"sample_gate",len(target),int(target.sum()),status)
            for period,(_,target) in arrays.items()]
    if status != "fit":
        return rows, status

    baseline = float(y.mean())
    for index, feature in enumerate(MODEL_FEATURES):
        coefficient = float(model.coef_[0][index])
        rows.append(_model_row("development","coefficient",n,positives,"fit", feature=feature,
                               coefficient=round(coefficient,6), odds_ratio_per_development_sd=round(exp(coefficient),6),
                               development_mean=round(float(center[index]),6),
                               development_std=round(float(scale[index]),6), intercept=round(float(model.intercept_[0]),6),
                               development_positive_rate=round(baseline,6)))
    for period in names[1:]:
        eval_x, target = arrays[period]
        probability = model.predict_proba((eval_x-center)/scale)[:, 1]
        brier, loss = _scores(target, probability)
        reference_brier, reference_loss = _scores(target, np.full(len(target), baseline))
        auc = round(float(roc_auc_score(target,probability)),6) if len(np.unique(target)) == 2 else ""
        rows.append(_model_row(period,"out_of_time",len(target),int(target.sum()),"observed",
                               brier=brier, development_rate_brier=reference_brier,
                               log_loss=loss, development_rate_log_loss=reference_loss,
                               roc_auc=auc, development_positive_rate=round(baseline,6)))
    return rows, status


def analyze_features(protocol, setups):
    """Return period associations and one gated pooled logistic comparison."""
    paths, population = _observed_paths(protocol, setups)
    by_period = defaultdict(list)
    by_symbol_period = defaultdict(list)
    for row in paths:
        by_period[row["period"]].append(row)
        by_symbol_period[(row["symbol"],row["period"])].append(row)

    associations = []
    periods = protocol["periods"]
    for symbol in ("pooled", *protocol["symbols"]):
        samples = {period: by_period[period] if symbol == "pooled" else by_symbol_period[(symbol,period)]
                   for period in periods}
        for feature in FEATURES:
            training = [value for row in samples["development"] if (value := _number(row.get(feature))) is not None]
            cutoff = float(np.median(training)) if training else None
            by_feature = [_association(symbol,period,feature,rows,cutoff,protocol["statistics"])
                          for period,rows in samples.items()]
            _chronology(by_feature,protocol["evaluation_periods"])
            associations.extend(by_feature)
    models, status = _logistic(protocol, by_period)
    counts = Counter(row["period"] for row in paths)
    return dict(
        feature_associations=associations, feature_models=models,
        feature_summary=dict(
            overlap_rule="First open per symbol and period, lexical experiment and identity break timestamp ties",
            target="strictly positive stressed net R", retained_by_period={period:counts[period] for period in periods},
            eligible=sum(item["eligible"] for item in population), retained=len(paths),
            overlap_removed=sum(item["overlap_removed"] for item in population), population=population,
            features=list(FEATURES), fixed_model_features=list(MODEL_FEATURES), logistic_status=status,
            inference="Descriptive only. Median group intervals resample broker dates and require the minimum date count in each half.",
        ),
    )
