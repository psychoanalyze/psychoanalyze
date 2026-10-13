"""Thresholds over time.

Implanted interfaces change: thresholds drift as tissue encapsulates an
electrode or as subjects learn. This module places fitted thresholds on a time
axis (days since a reference date such as implantation), summarizes them per
day, and estimates per-subject trends.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import polars as pl
from scipy import stats

from psychoanalyze.analysis._regression import ols
from psychoanalyze.data.sessions import days_since, longitudinal
from psychoanalyze.schemas import DATE, DAYS, SUBJECT, as_polars

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from psychoanalyze.data.sessions import DateLike
    from psychoanalyze.schemas import FrameLike


def thresholds_over_time(
    fits: FrameLike,
    *,
    reference: Mapping[str, DateLike] | DateLike | FrameLike | None = None,
    value: str = "threshold",
    by: Sequence[str] = (SUBJECT,),
    level: float = 0.95,
) -> pl.DataFrame:
    """Summarize block thresholds per subject and day.

    Args:
        fits: Block table with a `threshold` (or `value`) column and either a
            `Days` column or a `Date` column plus `reference` dates.
        reference: Reference dates (e.g. implantation) used to compute `Days`
            when the table has only dates.
        value: Column to summarize.
        by: Grouping columns besides time.
        level: Confidence level.

    Returns:
        The output of [`longitudinal`][psychoanalyze.data.sessions.longitudinal]:
        `Days`, `{value}_mean`, `{value}_sd`, `n_blocks`, and the interval.
    """
    frame = as_polars(fits)
    if DAYS not in frame.columns:
        if reference is None or DATE not in frame.columns:
            msg = "pass a table with 'Days', or 'Date' together with reference dates"
            raise ValueError(msg)
        frame = days_since(frame, reference)
    # Fitted thresholds are the location x0, whose interval columns serve as
    # the threshold's own interval for days with a single block. Intervals a
    # fit could not compute (NaN) become missing rather than NaN bounds.
    borrow = value == "threshold" and "threshold_ci_low" not in frame.columns
    if borrow and {"x0_ci_low", "x0_ci_high"} <= set(frame.columns):
        frame = frame.with_columns(
            pl.col("x0_ci_low").fill_nan(None).alias("threshold_ci_low"),
            pl.col("x0_ci_high").fill_nan(None).alias("threshold_ci_high"),
        )
    frame = frame.filter(pl.col(DAYS).is_not_null() & pl.col(value).is_finite())
    return longitudinal(frame, value=value, by=by, level=level)


def trend(
    df: FrameLike,
    *,
    x: str = DAYS,
    y: str = "threshold_mean",
    by: Sequence[str] = (SUBJECT,),
    level: float = 0.95,
) -> pl.DataFrame:
    """Linear trend of a quantity over time, per group.

    Returns:
        One row per group with `slope` (change per unit of `x`), its interval,
        `intercept`, `p_value` (two-sided test of zero slope), `R²`, and `n`.
    """
    frame = as_polars(df).filter(pl.col(x).is_not_null() & pl.col(y).is_finite())
    keys = [k for k in by if k in frame.columns]
    groups = (
        frame.partition_by(keys, as_dict=True, maintain_order=True).items()
        if keys
        else [((), frame)]
    )
    rows = []
    for key, part in groups:
        if part.height < 3:  # noqa: PLR2004
            continue
        line = ols(part.get_column(x).to_numpy(), part.get_column(y).to_numpy())
        t = line.t_crit(level)
        statistic = line.slope / line.slope_se if line.slope_se > 0 else math.nan
        p_value = (
            float(2 * stats.t.sf(abs(statistic), line.dof))
            if math.isfinite(statistic)
            else math.nan
        )
        rows.append(
            {
                **dict(zip(keys, key, strict=True)),
                "slope": line.slope,
                "slope_ci_low": line.slope - t * line.slope_se,
                "slope_ci_high": line.slope + t * line.slope_se,
                "intercept": line.intercept,
                "p_value": p_value,
                "R²": line.r2,
                "n": line.n,
            }
        )
    return pl.DataFrame(rows)
