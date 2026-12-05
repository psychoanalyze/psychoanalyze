"""Do conditions shift the threshold? A frequentist test.

[`threshold_test`][psychoanalyze.analysis.conditions.threshold_test] compares
two logistic models of one subject's data in two or more conditions: one
threshold shared by every condition, and one threshold per condition. Both
share one slope and hold the guess and lapse rates fixed. Twice the difference
of their log-likelihoods is calibrated by a parametric bootstrap: data
simulated from the fitted shared-threshold model, refitted with both models,
give the statistic's distribution when the conditions do not differ (as in
Palamedes' `PAL_PFLR_ModelComparison`).

For a Bayesian answer, with several subjects and estimated rates, see
[`psychoanalyze.bayes.conditions`][psychoanalyze.bayes.conditions].
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import polars as pl
from scipy.optimize import minimize
from scipy.special import expit, xlog1py, xlogy

from psychoanalyze.bayes.conditions import CONDITION, observations
from psychoanalyze.schemas import SUBJECT

if TYPE_CHECKING:
    from collections.abc import Callable

    from numpy.typing import NDArray

_LIMITS = (-40.0, 40.0)
_LOG_SLOPE_LIMITS = (-10.0, 8.0)


@dataclass(frozen=True)
class ThresholdTest:
    """A threshold test's statistic, p-value, and boundary diagnostics.

    Attributes:
        statistic: Twice the log-likelihood ratio of separate against shared
            thresholds.
        p_value: The share of bootstrap statistics at least as large, counting
            the observed one, $(1 + r)/(1 + n)$.
        simulations: Bootstrap simulations run.
        at_boundary: Whether a fit to the observed data ended at a parameter
            bound, which makes its likelihood less trustworthy.
        bootstrap_boundary_count: Bootstrap fits that ended at a bound.
    """

    statistic: float
    p_value: float
    simulations: int
    at_boundary: bool
    bootstrap_boundary_count: int


def _counts(data: pl.DataFrame) -> pl.DataFrame:
    """Hits and trials per condition and intensity, for one subject."""
    if CONDITION not in data.columns:
        msg = "The likelihood-ratio test needs a Condition column."
        raise ValueError(msg)
    if SUBJECT in data.columns and data.get_column(SUBJECT).n_unique() > 1:
        msg = "The likelihood-ratio test supports one subject at a time."
        raise ValueError(msg)
    labels = data.get_column(CONDITION).cast(pl.String)
    if labels.is_null().any() or labels.n_unique() < 2:  # noqa: PLR2004
        msg = "The likelihood-ratio test needs at least two labeled conditions."
        raise ValueError(msg)
    x, hits, trials = observations(data)
    counts = (
        pl.DataFrame({"label": labels, "x": x, "hits": hits, "n": trials})
        .group_by("label", "x")
        .agg(pl.sum("hits"), pl.sum("n"))
        .sort("label", "x")
    )
    if counts.get_column("x").n_unique() < 2:  # noqa: PLR2004
        msg = "The likelihood-ratio test needs more than one stimulus intensity."
        raise ValueError(msg)
    return counts.with_columns(
        (pl.col("label").rank("dense").cast(pl.Int64) - 1).alias("condition")
    )


def threshold_test(
    data: pl.DataFrame,
    *,
    guess: float = 0.5,
    lapse: float = 0.02,
    simulations: int = 999,
    seed: int | None = None,
) -> ThresholdTest:
    """Test whether one subject's conditions have different thresholds.

    Args:
        data: Trials (`Intensity`, binary `Result`) or counts (`Intensity`,
            `Hits`, `n trials`) with a `Condition` column, from one subject.
        guess: Fixed guess rate (0.5 for two-alternative forced choice).
        lapse: Fixed lapse rate.
        simulations: Bootstrap simulations; the smallest attainable p-value is
            `1 / (1 + simulations)`.
        seed: Random seed of the simulations.

    Returns:
        The statistic, its bootstrap p-value, and boundary diagnostics.

    Raises:
        ValueError: The rates, data, or number of simulations are invalid, or
            the data hold several subjects.
    """
    if not (0 <= guess < 1 and 0 <= lapse < 1 and guess + lapse < 1):
        msg = "Guess and lapse must be nonnegative and sum to less than 1."
        raise ValueError(msg)
    if simulations < 1:
        msg = "Use at least one bootstrap simulation."
        raise ValueError(msg)
    counts = _counts(data)
    condition = counts.get_column("condition").to_numpy()
    x = counts.get_column("x").to_numpy()
    hits = counts.get_column("hits").to_numpy()
    trials = counts.get_column("n").to_numpy()
    x = (x - x.mean()) / x.std()
    fit = _fitter(x, trials, guess, lapse)
    shared = np.zeros_like(condition)
    groups = int(condition.max()) + 1

    def compare(y: NDArray[np.int64]) -> tuple[float, NDArray[np.float64], bool]:
        null, null_loss, null_bound = fit(y, shared, np.zeros(2))
        start = np.r_[np.repeat(null[0], groups), null[1]]
        _, loss, bound = fit(y, condition, start)
        return max(0.0, 2 * (null_loss - loss)), null, null_bound or bound

    statistic, null, at_boundary = compare(hits)
    p_null = guess + (1 - guess - lapse) * expit(null[0] + np.exp(null[1]) * x)
    rng = np.random.default_rng(seed)
    exceed = boundaries = 0
    for _ in range(simulations):
        simulated, _, bound = compare(rng.binomial(trials, p_null))
        exceed += simulated >= statistic - 1e-10
        boundaries += bound
    return ThresholdTest(
        statistic=statistic,
        p_value=(1 + exceed) / (1 + simulations),
        simulations=simulations,
        at_boundary=at_boundary,
        bootstrap_boundary_count=boundaries,
    )


def _fitter(
    x: NDArray[np.float64],
    trials: NDArray[np.int64],
    guess: float,
    lapse: float,
) -> Callable[..., tuple[NDArray[np.float64], float, bool]]:
    """Maximum-likelihood fit of intercepts per group and one log slope."""
    scale = 1 - guess - lapse

    def fit(
        y: NDArray[np.int64], groups: NDArray[np.int64], start: NDArray[np.float64]
    ) -> tuple[NDArray[np.float64], float, bool]:
        def objective(params: NDArray[np.float64]) -> tuple[float, NDArray[np.float64]]:
            slope_term = np.exp(params[-1]) * x
            sigmoid = expit(params[groups] + slope_term)
            p = np.clip(guess + scale * sigmoid, 1e-12, 1 - 1e-12)
            loss = -np.sum(xlogy(y, p) + xlog1py(trials - y, -p))
            gradient = (trials * p - y) * scale * sigmoid * (1 - sigmoid)
            gradient /= p * (1 - p)
            return float(loss), np.r_[
                np.bincount(groups, weights=gradient, minlength=len(start) - 1),
                np.dot(gradient, slope_term),
            ]

        limits = [_LIMITS] * (len(start) - 1) + [_LOG_SLOPE_LIMITS]
        result = minimize(objective, start, jac=True, method="L-BFGS-B", bounds=limits)
        if not result.success:
            msg = f"Likelihood optimization failed: {result.message}"
            raise ValueError(msg)
        bound = any(
            np.isclose(value, low) or np.isclose(value, high)
            for value, (low, high) in zip(result.x, limits, strict=True)
        )
        return result.x, float(result.fun), bound

    return fit


__all__ = ["ThresholdTest", "threshold_test"]
