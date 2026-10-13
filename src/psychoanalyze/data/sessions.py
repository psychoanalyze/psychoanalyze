"""Sessions: blocks placed in time, and longitudinal summaries.

A *session* is one day of experiments for one subject and may contain several
blocks. Joining fitted blocks to session dates gives the time axis of
threshold-versus-time plots, usually measured in days since an intervention
such as electrode implantation.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping
from typing import TYPE_CHECKING

import numpy as np
import polars as pl
from scipy import stats

from psychoanalyze.schemas import DATE, DAYS, SESSION, SUBJECT, as_polars

if TYPE_CHECKING:
    from collections.abc import Sequence

    from psychoanalyze.schemas import FrameLike

DateLike = dt.date | dt.datetime | str


def _as_date(value: DateLike) -> dt.date:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value))


def days_since(
    df: FrameLike,
    reference: Mapping[str, DateLike] | DateLike | FrameLike,
    *,
    subject: str = SUBJECT,
    date: str = DATE,
    name: str = DAYS,
) -> pl.DataFrame:
    """Add the number of days between each row's date and a reference date.

    Args:
        df: Table with a date column (and a subject column for per-subject
            references).
        reference: A single date for everyone, a mapping from subject to date,
            or a table with subject and reference-date columns.
        subject: Subject column name.
        date: Date column name.
        name: Name of the new column.

    Returns:
        `df` with an integer `Days` column.
    """
    frame = as_polars(df)
    if frame.get_column(date).dtype == pl.String:
        frame = frame.with_columns(pl.col(date).str.to_date())
    elif isinstance(frame.get_column(date).dtype, pl.Datetime):
        frame = frame.with_columns(pl.col(date).dt.date())
    if isinstance(reference, Mapping):
        ref = pl.DataFrame(
            {
                subject: [str(key) for key in reference],
                "_reference": [_as_date(value) for value in reference.values()],
            },
            schema={subject: pl.String, "_reference": pl.Date},
        )
        frame = frame.with_columns(pl.col(subject).cast(pl.String)).join(
            ref, on=subject, how="left"
        )
    elif isinstance(reference, dt.date | str):
        frame = frame.with_columns(pl.lit(_as_date(reference)).alias("_reference"))
    else:
        table = as_polars(reference)
        ref_col = next(c for c in table.columns if c != subject)
        table = table.select(
            pl.col(subject).cast(pl.String),
            pl.col(ref_col).alias("_reference"),
        )
        if table.get_column("_reference").dtype == pl.String:
            table = table.with_columns(pl.col("_reference").str.to_date())
        frame = frame.with_columns(pl.col(subject).cast(pl.String)).join(
            table, on=subject, how="left"
        )
    return frame.with_columns(
        (pl.col(date) - pl.col("_reference")).dt.total_days().cast(pl.Int64).alias(name)
    ).drop("_reference")


def from_trials(
    trials: FrameLike, *, subject: str = SUBJECT, date: str = DATE
) -> pl.DataFrame:
    """Derive a sessions table (one row per subject and date) from trials."""
    frame = as_polars(trials)
    keys = [c for c in (subject, date) if c in frame.columns]
    sessions = (
        frame.group_by(keys, maintain_order=True)
        .agg(pl.len().alias("n trials"))
        .sort(keys)
    )
    numbering = pl.int_range(pl.len(), dtype=pl.Int64)
    if subject in keys:
        numbering = numbering.over(subject)
    return sessions.with_columns(numbering.alias(SESSION))


def longitudinal(
    blocks: FrameLike,
    *,
    time: str = DAYS,
    value: str = "threshold",
    by: Sequence[str] = (SUBJECT,),
    level: float = 0.95,
) -> pl.DataFrame:
    """Summarize a block-level quantity over time.

    For each subject and time point, averages the per-block values and forms a
    confidence interval from the between-block spread (a t interval). With a
    single block, the block's own interval (`{value}_ci_low`/`_ci_high`) is used
    when available.

    Args:
        blocks: Block table with a time column and the value to summarize.
        time: Time column, typically `Days`.
        value: Quantity to summarize, typically `threshold`.
        by: Grouping columns besides time.
        level: Confidence level.

    Returns:
        Columns `{by}`, `{time}`, `{value}_mean`, `{value}_sd`, `n_blocks`,
        `{value}_ci_low`, and `{value}_ci_high`.
    """
    frame = as_polars(blocks)
    keys = [c for c in by if c in frame.columns]
    low_col, high_col = f"{value}_ci_low", f"{value}_ci_high"
    has_ci = low_col in frame.columns and high_col in frame.columns
    aggs = [
        pl.col(value).mean().alias(f"{value}_mean"),
        pl.col(value).std().alias(f"{value}_sd"),
        pl.col(value).count().alias("n_blocks"),
    ]
    if has_ci:
        aggs += [
            pl.col(low_col).mean().alias("_low"),
            pl.col(high_col).mean().alias("_high"),
        ]
    summary = (
        frame.group_by([*keys, time], maintain_order=True).agg(aggs).sort([*keys, time])
    )
    n = summary.get_column("n_blocks").to_numpy().astype(float)
    mean = summary.get_column(f"{value}_mean").to_numpy().astype(float)
    sd = summary.get_column(f"{value}_sd").fill_null(np.nan).to_numpy().astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        tcrit = np.where(
            n > 1, stats.t.ppf(0.5 + level / 2, np.maximum(n - 1, 1)), np.nan
        )
        half = tcrit * sd / np.sqrt(n)
    low, high = mean - half, mean + half
    if has_ci:
        single = n <= 1
        low = np.where(single, summary.get_column("_low").to_numpy(), low)
        high = np.where(single, summary.get_column("_high").to_numpy(), high)
        summary = summary.drop(["_low", "_high"])
    # Intervals that cannot be formed (one block without its own interval)
    # are missing, not NaN.
    return summary.with_columns(
        pl.Series(f"{value}_ci_low", low).fill_nan(None),
        pl.Series(f"{value}_ci_high", high).fill_nan(None),
    )
