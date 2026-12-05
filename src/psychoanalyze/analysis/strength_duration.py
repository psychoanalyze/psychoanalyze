"""Strength-duration relationships for electrical stimulation.

Shorter pulses need more current to reach threshold. Two classic models
describe the trade-off between threshold current $I$ and pulse width $PW$:

* **Weiss** (hyperbolic): $I = I_{rh} + I_{rh}\\tau / PW$. The threshold is
  linear in $1/PW$, so the model is fitted by least squares on the measured
  current scale; equivalently the threshold charge $Q = I_{rh}(PW + \\tau)$ is
  linear in pulse width.
* **Lapicque** (exponential): $I = I_{rh} / (1 - e^{-PW/\\tau_m})$, with
  chronaxie $\\tau = \\tau_m \\ln 2$.

$I_{rh}$ is the *rheobase*, the threshold for infinitely long pulses, and the
*chronaxie* $\\tau$ is the pulse width at which the threshold doubles.

Amplitude-modulated blocks measure a threshold current at a fixed pulse width,
and width-modulated blocks a threshold pulse width at a fixed current: both
are points on the same curve, which
[`from_fits`][psychoanalyze.analysis.strength_duration.from_fits] combines.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import numpy as np
import polars as pl
from scipy import optimize, stats

from psychoanalyze.analysis._regression import ols
from psychoanalyze.schemas import as_polars, group_keys

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import ArrayLike, NDArray

    from psychoanalyze.schemas import FrameLike

Model = Literal["weiss", "lapicque"]

PULSE_WIDTH = "Pulse Width"
THRESHOLD = "threshold"
_LN2 = math.log(2)


@dataclass(frozen=True, slots=True)
class StrengthDurationFit:
    """A fitted strength-duration curve.

    Attributes:
        model: `weiss` or `lapicque`.
        rheobase: $I_{rh}$, the threshold current for very long pulses.
        chronaxie: $\\tau$, the pulse width at twice the rheobase.
        r2: Coefficient of determination on the threshold-current scale.
        n: Number of thresholds used.
        rheobase_ci_low: Lower confidence bound of the rheobase.
        rheobase_ci_high: Upper confidence bound of the rheobase.
        chronaxie_ci_low: Lower confidence bound of the chronaxie.
        chronaxie_ci_high: Upper confidence bound of the chronaxie.
        at_bound: Whether the unconstrained estimate was non-physical (a
            negative rheobase or chronaxie) and the fit was constrained to
            non-negative values; intervals are then unavailable.
    """

    model: Model
    rheobase: float
    chronaxie: float
    r2: float
    n: int
    rheobase_ci_low: float
    rheobase_ci_high: float
    chronaxie_ci_low: float
    chronaxie_ci_high: float
    at_bound: bool = False

    def predict(self, pulse_width: ArrayLike) -> NDArray[np.float64]:
        """Threshold current at each pulse width."""
        pw = np.asarray(pulse_width, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            if self.model == "weiss":
                return self.rheobase * (1 + self.chronaxie / pw)
            tau_m = self.chronaxie / _LN2
            return self.rheobase / -np.expm1(-pw / tau_m)

    def charge(self, pulse_width: ArrayLike) -> NDArray[np.float64]:
        """Threshold charge (current × pulse width) at each pulse width."""
        pw = np.asarray(pulse_width, dtype=float)
        return self.predict(pw) * pw

    @property
    def charge_threshold(self) -> float:
        """Minimum threshold charge, $I_{rh} \\tau$ (approached as $PW \\to 0$)."""
        if self.model == "weiss":
            return self.rheobase * self.chronaxie
        return self.rheobase * self.chronaxie / _LN2

    def to_dict(self) -> dict[str, float | int | str]:
        """Fit summary as a flat dict."""
        return {
            "model": self.model,
            "Irh": self.rheobase,
            "τ": self.chronaxie,
            "charge_threshold": self.charge_threshold,
            "R²": self.r2,
            "n": self.n,
            "Irh_ci_low": self.rheobase_ci_low,
            "Irh_ci_high": self.rheobase_ci_high,
            "τ_ci_low": self.chronaxie_ci_low,
            "τ_ci_high": self.chronaxie_ci_high,
            "at_bound": self.at_bound,
        }


def _r2(observed: NDArray[np.float64], predicted: NDArray[np.float64]) -> float:
    ss_tot = float(((observed - observed.mean()) ** 2).sum())
    if ss_tot <= 0:
        return math.nan
    return 1 - float(((observed - predicted) ** 2).sum()) / ss_tot


def _weiss(
    pw: NDArray[np.float64], current: NDArray[np.float64], level: float
) -> StrengthDurationFit:
    # I = Irh + (Irh * tau) / PW is a line in 1/PW: intercept Irh, slope Irh * tau.
    inverse = 1.0 / pw
    line = ols(inverse, current)
    rheobase, product = line.intercept, line.slope
    nan = math.nan
    if rheobase <= 0 or product <= 0:
        design = np.column_stack([np.ones_like(inverse), inverse])
        rheobase, product = optimize.lsq_linear(design, current, bounds=(0, np.inf)).x
        chronaxie = product / rheobase if rheobase > 0 else nan
        fitted = StrengthDurationFit(
            model="weiss",
            rheobase=float(rheobase),
            chronaxie=float(chronaxie),
            r2=nan,
            n=line.n,
            rheobase_ci_low=nan,
            rheobase_ci_high=nan,
            chronaxie_ci_low=nan,
            chronaxie_ci_high=nan,
            at_bound=True,
        )
        return _with_r2(fitted, pw, current)
    chronaxie = product / rheobase
    # Delta method for tau = slope / intercept.
    var = (
        line.slope_se**2 / rheobase**2
        + product**2 * line.intercept_se**2 / rheobase**4
        - 2 * product * line.covariance / rheobase**3
    )
    t = line.t_crit(level)
    tau_se = math.sqrt(var) if var > 0 else nan
    fitted = StrengthDurationFit(
        model="weiss",
        rheobase=rheobase,
        chronaxie=chronaxie,
        r2=nan,
        n=line.n,
        rheobase_ci_low=rheobase - t * line.intercept_se,
        rheobase_ci_high=rheobase + t * line.intercept_se,
        chronaxie_ci_low=chronaxie - t * tau_se,
        chronaxie_ci_high=chronaxie + t * tau_se,
    )
    return _with_r2(fitted, pw, current)


def _with_r2(
    fitted: StrengthDurationFit, pw: NDArray[np.float64], current: NDArray[np.float64]
) -> StrengthDurationFit:
    return StrengthDurationFit(
        model=fitted.model,
        rheobase=fitted.rheobase,
        chronaxie=fitted.chronaxie,
        r2=_r2(current, fitted.predict(pw)),
        n=fitted.n,
        rheobase_ci_low=fitted.rheobase_ci_low,
        rheobase_ci_high=fitted.rheobase_ci_high,
        chronaxie_ci_low=fitted.chronaxie_ci_low,
        chronaxie_ci_high=fitted.chronaxie_ci_high,
        at_bound=fitted.at_bound,
    )


def _lapicque(
    pw: NDArray[np.float64], current: NDArray[np.float64], level: float
) -> StrengthDurationFit:
    start = _weiss(pw, current, level)
    chronaxie0 = start.chronaxie if math.isfinite(start.chronaxie) else 0.0
    tau0 = max(chronaxie0, float(np.median(pw)) * 0.1) / _LN2
    rh0 = max(start.rheobase, float(current.min()) * 0.5)

    def model(
        x: NDArray[np.float64], rheobase: float, tau_m: float
    ) -> NDArray[np.float64]:
        return rheobase / -np.expm1(-x / tau_m)

    params, cov = optimize.curve_fit(
        model,
        pw,
        current,
        p0=[rh0, tau0],
        bounds=([0.0, 1e-12], [np.inf, np.inf]),
        maxfev=20_000,
    )
    rheobase, tau_m = (float(v) for v in params)
    dof = pw.size - 2
    t = float(stats.t.ppf(0.5 + level / 2, dof)) if dof > 0 else math.nan
    se = (
        np.sqrt(np.clip(np.diag(cov), 0, None))
        if np.all(np.isfinite(cov))
        else [math.nan] * 2
    )
    fitted = StrengthDurationFit(
        model="lapicque",
        rheobase=rheobase,
        chronaxie=tau_m * _LN2,
        r2=math.nan,
        n=int(pw.size),
        rheobase_ci_low=rheobase - t * float(se[0]),
        rheobase_ci_high=rheobase + t * float(se[0]),
        chronaxie_ci_low=(tau_m - t * float(se[1])) * _LN2,
        chronaxie_ci_high=(tau_m + t * float(se[1])) * _LN2,
    )
    return _with_r2(fitted, pw, current)


def fit(
    df: FrameLike,
    *,
    model: Model = "weiss",
    pulse_width: str = PULSE_WIDTH,
    threshold: str = THRESHOLD,
    level: float = 0.95,
) -> StrengthDurationFit:
    """Fit a strength-duration curve to thresholds measured at several pulse widths.

    Args:
        df: Table with pulse widths and threshold currents.
        model: `weiss` (hyperbolic, the default) or `lapicque` (exponential).
        pulse_width: Column of pulse widths.
        threshold: Column of threshold currents.
        level: Confidence level of the intervals.

    Returns:
        A [`StrengthDurationFit`][psychoanalyze.analysis.strength_duration.StrengthDurationFit].

    Examples:
        >>> import polars as pl
        >>> pw = [50.0, 100.0, 200.0, 400.0]
        >>> data = pl.DataFrame({"Pulse Width": pw, "threshold": [100 * (1 + 100 / w) for w in pw]})
        >>> result = fit(data)
        >>> round(result.rheobase, 6), round(result.chronaxie, 6)
        (100.0, 100.0)
    """  # noqa: E501
    frame = as_polars(df).filter(
        pl.col(pulse_width).is_finite()
        & pl.col(threshold).is_finite()
        & (pl.col(pulse_width) > 0)
        & (pl.col(threshold) > 0)
    )
    pw = frame.get_column(pulse_width).cast(pl.Float64).to_numpy()
    current = frame.get_column(threshold).cast(pl.Float64).to_numpy()
    if pw.size < 2 or np.unique(pw).size < 2:  # noqa: PLR2004
        msg = "a strength-duration fit needs thresholds at two or more pulse widths"
        raise ValueError(msg)
    if model == "weiss":
        return _weiss(pw, current, level)
    if model == "lapicque":
        return _lapicque(pw, current, level)
    msg = f"unknown model {model!r}; use 'weiss' or 'lapicque'"
    raise ValueError(msg)


def fit_groups(
    df: FrameLike,
    by: Sequence[str],
    *,
    model: Model = "weiss",
    pulse_width: str = PULSE_WIDTH,
    threshold: str = THRESHOLD,
    level: float = 0.95,
) -> pl.DataFrame:
    """Fit each group separately, skipping groups with fewer than two pulse widths."""
    frame = as_polars(df)
    rows = []
    for key, part in frame.partition_by(
        list(by), as_dict=True, maintain_order=True
    ).items():
        try:
            result = fit(
                part,
                model=model,
                pulse_width=pulse_width,
                threshold=threshold,
                level=level,
            )
        except (ValueError, RuntimeError):
            continue
        rows.append({**dict(zip(by, key, strict=True)), **result.to_dict()})
    return pl.DataFrame(rows)


def from_fits(
    params: FrameLike,
    *,
    dimension: str = "Dimension",
    fixed: str = "Fixed",
    threshold: str = THRESHOLD,
    amplitude: str = "Amp",
    width: str = "Width",
) -> pl.DataFrame:
    """Turn fitted detection blocks into (pulse width, threshold current) pairs.

    Amplitude-modulated blocks contribute (fixed pulse width, threshold
    amplitude); width-modulated blocks contribute (threshold pulse width, fixed
    amplitude).

    Args:
        params: Block table from a fit, with a dimension column and the fixed
            value of the other stimulus dimension.
        dimension: Column naming each block's modulated dimension.
        fixed: Column with the value of the dimension held fixed.
        threshold: Column with the fitted threshold.
        amplitude: Label of amplitude-modulated blocks.
        width: Label of width-modulated blocks.

    Returns:
        Hierarchy keys, `Dimension`, `Pulse Width`, and `threshold` (current).
    """
    frame = as_polars(params)
    keys = [k for k in group_keys(frame) if k != "Block"]
    extra = [
        c
        for c in ("Date", "Days", "Active Channels", "Return Channels")
        if c in frame.columns
    ]
    amp = frame.filter(pl.col(dimension) == amplitude).select(
        *keys,
        *extra,
        pl.col(dimension),
        pl.col(fixed).alias(PULSE_WIDTH),
        pl.col(threshold).alias(THRESHOLD),
    )
    wid = frame.filter(pl.col(dimension) == width).select(
        *keys,
        *extra,
        pl.col(dimension),
        pl.col(threshold).alias(PULSE_WIDTH),
        pl.col(fixed).alias(THRESHOLD),
    )
    return pl.concat([amp, wid], how="diagonal_relaxed")


def curves(
    result: StrengthDurationFit,
    pulse_width: ArrayLike | None = None,
    *,
    low: float | None = None,
    high: float | None = None,
    n: int = 200,
) -> pl.DataFrame:
    """Evaluate a fit on a grid of pulse widths for plotting.

    Returns:
        Columns `Pulse Width`, `threshold`, and `charge`.
    """
    if pulse_width is None:
        lo = result.chronaxie / 10 if low is None else low
        hi = result.chronaxie * 20 if high is None else high
        grid = np.geomspace(max(lo, 1e-9), max(hi, lo * 1.01), n)
    else:
        grid = np.asarray(pulse_width, dtype=float)
    return pl.DataFrame(
        {
            PULSE_WIDTH: grid,
            THRESHOLD: result.predict(grid),
            "charge": result.charge(grid),
        }
    )
