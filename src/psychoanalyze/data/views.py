"""Derived views of a column on alternative scales.

Plots offer *selectable scales* for their x axis. Rather than transforming
data inside each plot, this module derives normalized projections:

- `raw`: values as recorded,
- `log`: natural logarithm (positive values only),
- `z`: z-scores, $(x - \\bar{x}) / s$ with the population standard deviation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import numpy as np
import polars as pl

from psychoanalyze.schemas import INTENSITY, as_polars

if TYPE_CHECKING:
    from numpy.typing import ArrayLike

    from psychoanalyze.schemas import FrameLike

Scale = Literal["raw", "linear", "log", "z"]


def scale(
    values: ArrayLike,
    how: Scale = "raw",
    *,
    center: float | None = None,
    spread: float | None = None,
) -> np.ndarray:
    """Transform values onto a scale.

    Args:
        values: Array-like values.
        how: `raw`/`linear` (unchanged), `log` (natural log), or `z` (z-score).
        center: Mean to subtract for `z`; defaults to the values' mean.
        spread: Standard deviation to divide by for `z`; defaults to the values'
            population standard deviation.

    Returns:
        Transformed values; non-positive values become NaN on the log scale.
    """
    x = np.asarray(values, dtype=float)
    match how:
        case "raw" | "linear":
            return x
        case "log":
            with np.errstate(divide="ignore", invalid="ignore"):
                return np.where(x > 0, np.log(np.where(x > 0, x, 1.0)), np.nan)
        case "z":
            finite = x[np.isfinite(x)]
            mu = float(np.mean(finite)) if center is None else center
            sd = float(np.std(finite)) if spread is None else spread
            return (x - mu) / (sd if sd > 0 else 1.0)
        case _:
            msg = f"unknown scale {how!r}; use 'raw', 'log', or 'z'"
            raise ValueError(msg)


def add_views(df: FrameLike, column: str = INTENSITY) -> pl.DataFrame:
    """Add `{column}_raw`, `{column}_log`, and `{column}_z` views of a column.

    Examples:
        >>> import polars as pl
        >>> views = add_views(pl.DataFrame({"Intensity": [1.0, 2.0, 3.0]}))
        >>> views.columns
        ['Intensity', 'Intensity_raw', 'Intensity_log', 'Intensity_z']
    """
    frame = as_polars(df)
    values = frame.get_column(column).to_numpy()
    return frame.with_columns(
        pl.Series(f"{column}_raw", scale(values, "raw")),
        pl.Series(f"{column}_log", scale(values, "log")),
        pl.Series(f"{column}_z", scale(values, "z")),
    )
