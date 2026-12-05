"""Points: trial counts aggregated by stimulus intensity.

A *point* summarizes all trials of one block at one stimulus level, as used
by the method of constant stimuli: `n trials`, `Hits`, the observed
`Hit Rate`, and a binomial confidence interval (`ci_low`, `ci_high`).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import numpy as np
import polars as pl
from scipy import special, stats

from psychoanalyze.schemas import (
    CI_HIGH,
    CI_LOW,
    HIT_RATE,
    HITS,
    INTENSITY,
    N_TRIALS,
    POINTS,
    RESULT,
    as_polars,
    group_keys,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import ArrayLike

    from psychoanalyze.schemas import FrameLike

CIMethod = Literal["wilson", "jeffreys", "clopper-pearson", "agresti-coull", "wald"]


def binomial_ci(
    hits: ArrayLike,
    n: ArrayLike,
    *,
    method: CIMethod = "wilson",
    level: float = 0.95,
) -> tuple[np.ndarray, np.ndarray]:
    """Confidence interval for a binomial proportion.

    Args:
        hits: Number of successes (array-like).
        n: Number of trials (array-like).
        method: `wilson` (default), `jeffreys`, `clopper-pearson` (exact),
            `agresti-coull`, or `wald`.
        level: Confidence level.

    Returns:
        Lower and upper bounds, clipped to `[0, 1]`.

    Examples:
        >>> low, high = binomial_ci(5, 10)
        >>> round(float(low), 3), round(float(high), 3)
        (0.237, 0.763)
    """
    h = np.asarray(hits, dtype=float)
    n_ = np.asarray(n, dtype=float)
    alpha = 1.0 - level
    z = special.ndtri(1 - alpha / 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = h / n_
        match method:
            case "wilson":
                denom = 1 + z**2 / n_
                center = (p + z**2 / (2 * n_)) / denom
                half = z * np.sqrt(p * (1 - p) / n_ + z**2 / (4 * n_**2)) / denom
                low, high = center - half, center + half
            case "jeffreys":
                low = np.where(
                    h > 0, stats.beta.ppf(alpha / 2, h + 0.5, n_ - h + 0.5), 0
                )
                high = np.where(
                    h < n_, stats.beta.ppf(1 - alpha / 2, h + 0.5, n_ - h + 0.5), 1
                )
            case "clopper-pearson":
                low = np.where(h > 0, stats.beta.ppf(alpha / 2, h, n_ - h + 1), 0)
                high = np.where(h < n_, stats.beta.ppf(1 - alpha / 2, h + 1, n_ - h), 1)
            case "agresti-coull":
                n_tilde = n_ + z**2
                p_tilde = (h + z**2 / 2) / n_tilde
                half = z * np.sqrt(p_tilde * (1 - p_tilde) / n_tilde)
                low, high = p_tilde - half, p_tilde + half
            case "wald":
                half = z * np.sqrt(p * (1 - p) / n_)
                low, high = p - half, p + half
            case _:
                msg = f"unknown confidence-interval method {method!r}"
                raise ValueError(msg)
    return np.clip(low, 0, 1), np.clip(high, 0, 1)


def _with_rates(df: pl.DataFrame, *, ci: CIMethod | None, level: float) -> pl.DataFrame:
    df = df.with_columns((pl.col(HITS) / pl.col(N_TRIALS)).alias(HIT_RATE))
    if ci is None:
        return df
    low, high = binomial_ci(
        df.get_column(HITS).to_numpy(),
        df.get_column(N_TRIALS).to_numpy(),
        method=ci,
        level=level,
    )
    return df.with_columns(pl.Series(CI_LOW, low), pl.Series(CI_HIGH, high))


def from_trials(
    trials: FrameLike,
    by: Sequence[str] | None = None,
    *,
    ci: CIMethod | None = "wilson",
    level: float = 0.95,
) -> pl.DataFrame:
    """Aggregate trials into points.

    Args:
        trials: Trial table with `Intensity` and binary `Result`.
        by: Grouping columns in addition to `Intensity`. Defaults to the
            hierarchy keys present (`Subject`, `Session`, `Block`).
        ci: Binomial interval method for `ci_low`/`ci_high`, or `None`.
        level: Confidence level of the interval.

    Returns:
        One row per group and intensity, sorted, with `n trials`, `Hits`,
        `Hit Rate`, and (unless `ci=None`) `ci_low` and `ci_high`.

    Examples:
        >>> import polars as pl
        >>> trials = pl.DataFrame({"Intensity": [1.0, 1.0, 2.0], "Result": [0, 1, 1]})
        >>> from_trials(trials, ci=None).to_dicts()
        [{'Intensity': 1.0, 'n trials': 2, 'Hits': 1, 'Hit Rate': 0.5}, {'Intensity': 2.0, 'n trials': 1, 'Hits': 1, 'Hit Rate': 1.0}]
    """  # noqa: E501
    from psychoanalyze.data.trials import validate as validate_trials  # noqa: PLC0415

    df = validate_trials(trials)
    keys = list(by) if by is not None else group_keys(df)
    grouped = (
        df.group_by([*keys, INTENSITY], maintain_order=True)
        .agg(
            pl.len().cast(pl.Int64).alias(N_TRIALS),
            pl.col(RESULT).sum().cast(pl.Int64).alias(HITS),
        )
        .sort([*keys, INTENSITY])
    )
    return _with_rates(grouped, ci=ci, level=level)


def validate(
    points: FrameLike,
    *,
    ci: CIMethod | None = "wilson",
    level: float = 0.95,
) -> pl.DataFrame:
    """Validate a points table, filling in `Hit Rate` and intervals if absent."""
    df = POINTS.validate(points)
    hits = df.get_column(HITS)
    if (hits > df.get_column(N_TRIALS)).any():
        msg = "Invalid points data:\n  • 'Hits' exceeds 'n trials' in some rows"
        raise ValueError(msg)
    if HIT_RATE in df.columns and CI_LOW in df.columns and CI_HIGH in df.columns:
        return df
    return _with_rates(
        df.drop([HIT_RATE, CI_LOW, CI_HIGH], strict=False), ci=ci, level=level
    )


def is_points(data: FrameLike) -> bool:
    """Whether a table looks like points (has hit counts) rather than trials."""
    df = as_polars(data)
    renamed = POINTS.rename_aliases(df)
    return {HITS, N_TRIALS} <= set(renamed.columns)


def ensure(
    data: FrameLike,
    by: Sequence[str] | None = None,
    *,
    ci: CIMethod | None = "wilson",
    level: float = 0.95,
) -> pl.DataFrame:
    """Return points for either a points table or a trial table."""
    if is_points(data):
        return validate(data, ci=ci, level=level)
    return from_trials(data, by=by, ci=ci, level=level)
