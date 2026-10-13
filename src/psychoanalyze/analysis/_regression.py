"""Small least-squares helpers shared by the analyses."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from scipy import stats

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True, slots=True)
class LinearFit:
    """Ordinary least-squares line `y = intercept + slope * x`."""

    slope: float
    intercept: float
    slope_se: float
    intercept_se: float
    covariance: float
    r2: float
    n: int
    dof: int

    def t_crit(self, level: float) -> float:
        """Two-sided t critical value for a confidence level."""
        if self.dof < 1:
            return math.nan
        return float(stats.t.ppf(0.5 + level / 2, self.dof))


def ols(x: ArrayLike, y: ArrayLike, *, through_origin: bool = False) -> LinearFit:
    """Fit a line by ordinary least squares.

    Args:
        x: Predictor values.
        y: Response values.
        through_origin: Force the intercept to zero.

    Returns:
        Coefficients, standard errors, and the coefficient of determination.
    """
    xs = np.asarray(x, dtype=float)
    ys = np.asarray(y, dtype=float)
    n = xs.size
    if through_origin:
        design: NDArray[np.float64] = xs[:, None]
    else:
        design = np.column_stack([np.ones(n), xs])
    p = design.shape[1]
    if n < p:
        msg = f"need at least {p} points, got {n}"
        raise ValueError(msg)
    coef, *_ = np.linalg.lstsq(design, ys, rcond=None)
    fitted = design @ coef
    resid = ys - fitted
    dof = n - p
    ss_res = float(resid @ resid)
    ss_tot = float(((ys - ys.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else math.nan
    if dof > 0:
        sigma2 = ss_res / dof
        cov = sigma2 * np.linalg.pinv(design.T @ design)
    else:
        cov = np.full((p, p), math.nan)
    if through_origin:
        return LinearFit(
            slope=float(coef[0]),
            intercept=0.0,
            slope_se=float(math.sqrt(cov[0, 0])) if cov[0, 0] >= 0 else math.nan,
            intercept_se=0.0,
            covariance=0.0,
            r2=r2,
            n=n,
            dof=dof,
        )
    return LinearFit(
        slope=float(coef[1]),
        intercept=float(coef[0]),
        slope_se=float(math.sqrt(cov[1, 1])) if cov[1, 1] >= 0 else math.nan,
        intercept_se=float(math.sqrt(cov[0, 0])) if cov[0, 0] >= 0 else math.nan,
        covariance=float(cov[0, 1]),
        r2=r2,
        n=n,
        dof=dof,
    )
