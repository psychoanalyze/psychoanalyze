"""Weber's law: how discrimination thresholds scale with stimulus intensity.

Weber's law states that the just-noticeable difference $\\Delta I$ grows in
proportion to the standard intensity $I$:

$$
\\Delta I = k \\, I,
$$

where $k$ is the *Weber fraction*. Real data often follow the "near miss to
Weber's law", a power law with an exponent slightly below one:

$$
\\Delta I = k \\, I^{\\beta} \\quad\\Longleftrightarrow\\quad
\\log \\Delta I = \\log k + \\beta \\log I .
$$

A third form, the generalized Weber's law $\\Delta I = k I + c$, allows a
constant floor near threshold.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import numpy as np
import polars as pl

from psychoanalyze.analysis._regression import ols
from psychoanalyze.schemas import as_polars

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import ArrayLike, NDArray

    from psychoanalyze.schemas import FrameLike

Model = Literal["power", "linear", "affine"]

STANDARD = "Standard"
JND = "threshold"


@dataclass(frozen=True, slots=True)
class WeberFit:
    """A fitted Weber relation $\\Delta I = k I^{\\beta} + c$.

    Attributes:
        model: `power` ($\\Delta I = k I^\\beta$), `linear` ($\\Delta I = kI$),
            or `affine` ($\\Delta I = kI + c$).
        k: Weber fraction (or power-law coefficient).
        beta: Exponent; exactly 1 for the linear and affine models.
        c: Additive constant of the affine model; 0 otherwise.
        r2: Coefficient of determination (on log axes for the power law).
        n: Number of standards used.
        k_ci_low: Lower confidence bound of `k`.
        k_ci_high: Upper confidence bound of `k`.
        beta_ci_low: Lower confidence bound of `beta` (power law only).
        beta_ci_high: Upper confidence bound of `beta` (power law only).
        dropped: Rows excluded because the power law needs positive values.
    """

    model: Model
    k: float
    beta: float
    c: float
    r2: float
    n: int
    k_ci_low: float
    k_ci_high: float
    beta_ci_low: float
    beta_ci_high: float
    dropped: int = 0

    def predict(self, standard: ArrayLike) -> NDArray[np.float64]:
        """Predicted just-noticeable difference at each standard intensity."""
        x = np.asarray(standard, dtype=float)
        with np.errstate(invalid="ignore", divide="ignore"):
            return self.k * np.power(x, self.beta) + self.c

    def to_dict(self) -> dict[str, float | int | str]:
        """Fit summary as a flat dict."""
        return {
            "model": self.model,
            "k": self.k,
            "β": self.beta,
            "c": self.c,
            "R²": self.r2,
            "n": self.n,
            "k_ci_low": self.k_ci_low,
            "k_ci_high": self.k_ci_high,
            "β_ci_low": self.beta_ci_low,
            "β_ci_high": self.beta_ci_high,
            "dropped": self.dropped,
        }


def weber_fraction(
    df: FrameLike, *, standard: str = STANDARD, jnd: str = JND
) -> pl.DataFrame:
    """Add a `Weber fraction` column, the JND divided by its standard."""
    frame = as_polars(df)
    return frame.with_columns((pl.col(jnd) / pl.col(standard)).alias("Weber fraction"))


def _fit_arrays(
    standard: NDArray[np.float64],
    jnd: NDArray[np.float64],
    model: Model,
    level: float,
) -> WeberFit:
    finite = np.isfinite(standard) & np.isfinite(jnd)
    standard, jnd = standard[finite], jnd[finite]
    nan = math.nan
    if model == "power":
        positive = (standard > 0) & (jnd > 0)
        dropped = int((~positive).sum())
        if dropped:
            warnings.warn(
                f"power-law fit dropped {dropped} non-positive values",
                stacklevel=3,
            )
        line = ols(np.log(standard[positive]), np.log(jnd[positive]))
        t = line.t_crit(level)
        return WeberFit(
            model="power",
            k=math.exp(line.intercept),
            beta=line.slope,
            c=0.0,
            r2=line.r2,
            n=line.n,
            k_ci_low=math.exp(line.intercept - t * line.intercept_se),
            k_ci_high=math.exp(line.intercept + t * line.intercept_se),
            beta_ci_low=line.slope - t * line.slope_se,
            beta_ci_high=line.slope + t * line.slope_se,
            dropped=dropped,
        )
    line = ols(standard, jnd, through_origin=model == "linear")
    t = line.t_crit(level)
    return WeberFit(
        model=model,
        k=line.slope,
        beta=1.0,
        c=line.intercept,
        r2=line.r2,
        n=line.n,
        k_ci_low=line.slope - t * line.slope_se,
        k_ci_high=line.slope + t * line.slope_se,
        beta_ci_low=nan,
        beta_ci_high=nan,
    )


def fit(
    df: FrameLike,
    *,
    model: Model = "power",
    standard: str = STANDARD,
    jnd: str = JND,
    level: float = 0.95,
) -> WeberFit:
    """Fit Weber's law (or its near-miss power law) to JND estimates.

    Args:
        df: Table with standard intensities and just-noticeable differences.
        model: `power` fits $\\log \\Delta I = \\log k + \\beta \\log I$ (rows with
            non-positive values are dropped); `linear` fits $\\Delta I = kI$
            through the origin; `affine` fits $\\Delta I = kI + c$.
        standard: Column of standard intensities.
        jnd: Column of just-noticeable differences.
        level: Confidence level of the intervals.

    Returns:
        A [`WeberFit`][psychoanalyze.analysis.weber.WeberFit].

    Examples:
        >>> import polars as pl
        >>> data = pl.DataFrame({"Standard": [10.0, 20.0, 40.0], "threshold": [1.0, 2.0, 4.0]})
        >>> round(fit(data, model="linear").k, 3)
        0.1
    """  # noqa: E501
    frame = as_polars(df)
    return _fit_arrays(
        frame.get_column(standard).cast(pl.Float64).to_numpy(),
        frame.get_column(jnd).cast(pl.Float64).to_numpy(),
        model,
        level,
    )


def fit_groups(
    df: FrameLike,
    by: Sequence[str],
    *,
    model: Model = "power",
    standard: str = STANDARD,
    jnd: str = JND,
    level: float = 0.95,
    min_points: int = 3,
) -> pl.DataFrame:
    """Fit each group separately (for example per subject and dimension).

    Groups with fewer than `min_points` usable rows are skipped.

    Returns:
        One row per group with the columns of
        [`WeberFit.to_dict`][psychoanalyze.analysis.weber.WeberFit.to_dict].
    """
    frame = as_polars(df)
    rows = []
    for key, part in frame.partition_by(
        list(by), as_dict=True, maintain_order=True
    ).items():
        usable = part.filter(pl.col(standard).is_finite() & pl.col(jnd).is_finite())
        if model == "power":
            usable = usable.filter((pl.col(standard) > 0) & (pl.col(jnd) > 0))
        if usable.height < min_points:
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            result = fit(part, model=model, standard=standard, jnd=jnd, level=level)
        rows.append({**dict(zip(by, key, strict=True)), **result.to_dict()})
    return pl.DataFrame(rows)


def curves(
    result: WeberFit,
    standard: ArrayLike | None = None,
    *,
    low: float | None = None,
    high: float | None = None,
    n: int = 100,
) -> pl.DataFrame:
    """Evaluate a fit on a grid of standards for plotting.

    Returns:
        Columns `Standard` and `threshold`.
    """
    if standard is None:
        lo = 1e-3 if low is None else low
        hi = 1.0 if high is None else high
        grid = (
            np.geomspace(max(lo, 1e-9), hi, n)
            if result.model == "power"
            else np.linspace(lo, hi, n)
        )
    else:
        grid = np.asarray(standard, dtype=float)
    return pl.DataFrame({STANDARD: grid, JND: result.predict(grid)})
