"""Trial-level data: validation, outcome decoding, block ids, and SDT measures.

A trial table has one row per stimulus presentation with at least an
`Intensity` and a binary `Result` (1 for a yes/correct response). Optional
`Subject`, `Session`, and `Block` columns place each trial in the hierarchy.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import polars as pl
from scipy import special

from psychoanalyze.schemas import (
    BLOCK,
    INTENSITY,
    RESULT,
    TRIALS,
    as_polars,
    group_keys,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from psychoanalyze.schemas import FrameLike

OUTCOME_CODES: dict[int, str] = {
    0: "Miss",
    1: "Hit",
    2: "False Alarm",
    3: "Correct Rejection",
}
"""Outcome codes used by many yes/no detection tasks with catch trials."""

YES_OUTCOMES = ("Hit", "False Alarm")
CATCH_OUTCOMES = ("False Alarm", "Correct Rejection")


def validate(trials: FrameLike) -> pl.DataFrame:
    """Validate and coerce a trial table against the trials schema."""
    return TRIALS.validate(trials)


def decode_results(
    trials: FrameLike,
    column: str = RESULT,
    *,
    codes: Mapping[int, str] = OUTCOME_CODES,
    yes: Sequence[str] = YES_OUTCOMES,
    catch: Sequence[str] = CATCH_OUTCOMES,
    catch_intensity: float | None = 0.0,
) -> pl.DataFrame:
    """Decode multi-code trial outcomes into binary yes/no responses.

    Yes/no detection tasks often log one code per outcome: hits and misses on
    stimulus trials, false alarms and correct rejections on catch trials. The
    psychometric function needs the subject's *response*, so this adds:

    - `Outcome`: the outcome label,
    - `Catch`: whether no stimulus was delivered,
    - `Result`: 1 if the subject responded "yes" (a hit or a false alarm).

    Catch trials often log the scheduled stimulus even though none was
    delivered, so their `Intensity` is replaced with `catch_intensity`. Their
    yes-rate (the false-alarm rate) then anchors the guess rate.

    Args:
        trials: Trial table with an integer outcome column.
        column: Name of the outcome-code column.
        codes: Map from outcome code to label.
        yes: Labels counted as a "yes" response.
        catch: Labels that mark catch (stimulus-absent) trials.
        catch_intensity: Intensity assigned to catch trials, or `None` to keep
            the logged value.

    Returns:
        The table with `Outcome`, `Catch`, and a binary `Result` column. The
        original codes are kept in `Code`.

    Raises:
        ValueError: If the column contains codes missing from `codes`.
    """
    df = as_polars(trials)
    observed = set(df.get_column(column).drop_nulls().unique().to_list())
    unknown = sorted(observed - set(codes))
    if unknown:
        msg = f"unknown outcome codes in {column!r}: {unknown}; pass `codes=`"
        raise ValueError(msg)
    keys = list(codes)
    labels = [codes[key] for key in keys]
    outcome = pl.col(column).replace_strict(keys, labels, return_dtype=pl.String)
    df = df.with_columns(pl.col(column).alias("Code"), outcome.alias("Outcome"))
    df = df.with_columns(
        pl.col("Outcome").is_in(list(catch)).alias("Catch"),
        pl.col("Outcome").is_in(list(yes)).cast(pl.Int64).alias(RESULT),
    )
    if catch_intensity is not None and INTENSITY in df.columns:
        df = df.with_columns(
            pl.when(pl.col("Catch"))
            .then(pl.lit(float(catch_intensity)))
            .otherwise(pl.col(INTENSITY).cast(pl.Float64))
            .alias(INTENSITY)
        )
    return df


def assign_blocks(
    trials: FrameLike,
    by: Sequence[str],
    *,
    name: str = BLOCK,
) -> pl.DataFrame:
    """Number blocks by each unique combination of the `by` columns.

    Ids are dense integers starting at 0, ordered by the sorted keys, so the
    same data always gets the same ids.
    """
    df = as_polars(trials)
    combos = (
        df.select(list(by))
        .unique()
        .sort(list(by), nulls_last=True)
        .with_row_index(name)
        .with_columns(pl.col(name).cast(pl.Int64))
    )
    if name in df.columns:
        df = df.drop(name)
    return df.join(combos, on=list(by), how="left", nulls_equal=True)


def summarize(trials: FrameLike, by: Sequence[str] | None = None) -> pl.DataFrame:
    """Per-block counts: trials, stimulus levels, intensity range, yes-rate."""
    df = validate(trials)
    keys = list(by) if by is not None else group_keys(df)
    aggs = [
        pl.len().alias("n trials"),
        pl.col(INTENSITY).n_unique().alias("n levels"),
        pl.col(INTENSITY).min().alias("Intensity min"),
        pl.col(INTENSITY).max().alias("Intensity max"),
        pl.col(RESULT).mean().alias("p(yes)"),
    ]
    if not keys:
        return df.select(aggs)
    return df.group_by(keys, maintain_order=True).agg(aggs).sort(keys)


def signal_detection(
    trials: FrameLike,
    by: Sequence[str] | None = None,
    *,
    correction: str = "loglinear",
) -> pl.DataFrame:
    """Signal-detection measures for yes/no tasks with catch trials.

    Requires a boolean `Catch` column (see
    [`decode_results`][psychoanalyze.data.trials.decode_results]).

    Args:
        trials: Decoded trial table.
        by: Grouping columns; defaults to the hierarchy keys present.
        correction: `"loglinear"` adds 0.5 to counts and 1 to totals
            (Hautus, 1995) so rates of 0 or 1 give finite d′; `"none"` uses raw
            rates.

    Returns:
        One row per group with hit and false-alarm counts and rates, sensitivity
        `d_prime` and criterion `c`.
    """
    df = as_polars(trials)
    if "Catch" not in df.columns:
        msg = "signal_detection needs a boolean 'Catch' column; see decode_results"
        raise ValueError(msg)
    keys = list(by) if by is not None else group_keys(df)
    signal = ~pl.col("Catch")
    aggs = [
        (pl.col(RESULT) * signal.cast(pl.Int64)).sum().alias("hits"),
        signal.cast(pl.Int64).sum().alias("n_signal"),
        (pl.col(RESULT) * pl.col("Catch").cast(pl.Int64)).sum().alias("false_alarms"),
        pl.col("Catch").cast(pl.Int64).sum().alias("n_catch"),
    ]
    counts = (
        df.group_by(keys, maintain_order=True).agg(aggs).sort(keys)
        if keys
        else df.select(aggs)
    )
    hits = counts.get_column("hits").to_numpy().astype(float)
    n_signal = counts.get_column("n_signal").to_numpy().astype(float)
    fas = counts.get_column("false_alarms").to_numpy().astype(float)
    n_catch = counts.get_column("n_catch").to_numpy().astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        hit_rate = hits / n_signal
        fa_rate = fas / n_catch
        if correction == "loglinear":
            h, f = (hits + 0.5) / (n_signal + 1), (fas + 0.5) / (n_catch + 1)
        elif correction == "none":
            h, f = hit_rate, fa_rate
        else:
            msg = f"unknown correction {correction!r}; use 'loglinear' or 'none'"
            raise ValueError(msg)
        zh, zf = special.ndtri(h), special.ndtri(f)
    return counts.with_columns(
        pl.Series("hit_rate", hit_rate),
        pl.Series("fa_rate", fa_rate),
        pl.Series("d_prime", zh - zf),
        pl.Series("criterion", -0.5 * (zh + zf)),
    )


def from_points(points: FrameLike) -> pl.DataFrame:
    """Expand aggregated points (`Hits` of `n trials`) back into trials."""
    from psychoanalyze.data.points import validate as validate_points  # noqa: PLC0415

    df = validate_points(points)
    keys = [c for c in group_keys(df) if c in df.columns]
    n = df.get_column("n trials").to_numpy()
    hits = df.get_column("Hits").to_numpy()
    rows = np.repeat(np.arange(len(df)), n)
    within = np.arange(len(rows)) - np.repeat(np.cumsum(n) - n, n)
    result = (within < np.repeat(hits, n)).astype(np.int64)
    expanded = df.select([*keys, INTENSITY])[rows.tolist()]
    return expanded.with_columns(pl.Series(RESULT, result))
