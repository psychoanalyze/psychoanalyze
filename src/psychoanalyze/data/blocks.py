"""Blocks: sets of trials that share one psychometric function.

Blocks are the analytical unit of PsychoAnalyze: each corresponds to a single
fit of the psychometric function. This module labels blocks, joins estimates
to known (simulated) parameters, and reshapes block tables.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl

from psychoanalyze.schemas import as_polars, group_keys

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence

    from psychoanalyze.schemas import FrameLike

PARAMETERS = ("x0", "k", "gamma", "lambda")


def label(
    df: pl.DataFrame, keys: Sequence[str] | None = None, sep: str = " · "
) -> pl.Expr:
    """Expression that renders the hierarchy keys as one readable label.

    Args:
        df: Table whose key columns are labeled.
        keys: Key columns; defaults to the hierarchy keys present.
        sep: Separator between key values.

    Returns:
        A string expression named `Series`, e.g. `"A · 2"` for subject A,
        block 2. Tables without keys get the label `"all"`.
    """
    cols = list(keys) if keys is not None else group_keys(df)
    if not cols:
        return pl.lit("all").alias("Series")
    return pl.concat_str(
        [pl.col(c).cast(pl.String) for c in cols], separator=sep
    ).alias("Series")


def key_columns(
    keys: Sequence[str], values: Sequence[object], schema: pl.Schema | None = None
) -> list[pl.Expr]:
    """Literal columns for one block's key values, keeping the source dtypes.

    Polars infers `Int32` for small Python integers, which would not join with
    the `Int64` keys of other tables, so dtypes come from `schema` when given.
    """
    exprs = []
    for key, value in zip(keys, values, strict=True):
        dtype = schema.get(key) if schema is not None else None
        if dtype is None and isinstance(value, int) and not isinstance(value, bool):
            dtype = pl.Int64
        exprs.append(pl.lit(value, dtype=dtype).alias(key))
    return exprs


def with_label(df: FrameLike, keys: Sequence[str] | None = None) -> pl.DataFrame:
    """Add a `Series` label column (see [`label`][psychoanalyze.data.blocks.label])."""
    frame = as_polars(df)
    return frame.with_columns(label(frame, keys))


def recovery(
    estimates: FrameLike,
    truth: FrameLike,
    parameters: Sequence[str] = PARAMETERS,
    keys: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Long table comparing estimated parameters with their true values.

    Args:
        estimates: Block table from a fit (`x0`, `k`, ... and optional
            `{param}_ci_low`/`{param}_ci_high`).
        truth: Block table of generating parameters (e.g. `Simulation.truth`).
        parameters: Parameters to compare.
        keys: Join keys; defaults to the hierarchy keys shared by both tables.

    Returns:
        One row per block and parameter with `true`, `estimate`, `error`, and
        `covered` (whether the interval contains the true value) when intervals
        are available.
    """
    est = as_polars(estimates)
    tru = as_polars(truth)
    join_keys = (
        list(keys)
        if keys is not None
        else [k for k in group_keys(est) if k in tru.columns]
    )
    frames = []
    for param in parameters:
        if param not in est.columns or param not in tru.columns:
            continue
        cols = [*join_keys, pl.col(param).alias("estimate")]
        has_ci = f"{param}_ci_low" in est.columns and f"{param}_ci_high" in est.columns
        if has_ci:
            cols += [
                pl.col(f"{param}_ci_low").alias("ci_low"),
                pl.col(f"{param}_ci_high").alias("ci_high"),
            ]
        left = est.select(cols)
        right = tru.select([*join_keys, pl.col(param).alias("true")])
        joined = (
            left.join(right, on=join_keys, how="inner")
            if join_keys
            else pl.concat([left, right], how="horizontal")
        )
        joined = joined.with_columns(
            pl.lit(param).alias("parameter"),
            (pl.col("estimate") - pl.col("true")).alias("error"),
        )
        if has_ci:
            joined = joined.with_columns(
                (
                    (pl.col("ci_low") <= pl.col("true"))
                    & (pl.col("true") <= pl.col("ci_high"))
                ).alias("covered")
            )
        frames.append(joined)
    if not frames:
        return pl.DataFrame()
    return pl.concat(frames, how="diagonal_relaxed").select(
        [*join_keys, "parameter", "true", "estimate", "error"]
        + [
            c
            for c in ("ci_low", "ci_high", "covered")
            if any(c in f.columns for f in frames)
        ]
    )


def select(
    df: FrameLike, blocks: Sequence[Hashable] | None, column: str = "Series"
) -> pl.DataFrame:
    """Keep rows whose label (or `column`) is in `blocks`; no-op when empty."""
    frame = as_polars(df)
    if not blocks:
        return frame
    if column not in frame.columns:
        frame = with_label(frame)
    values = pl.Series(list(blocks)).cast(frame.get_column(column).dtype, strict=False)
    return frame.filter(pl.col(column).is_in(values.drop_nulls().to_list()))
