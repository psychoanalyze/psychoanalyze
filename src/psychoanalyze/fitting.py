"""Maximum-likelihood fitting of psychometric functions.

[`fit`][psychoanalyze.fitting.fit] fits one psychometric function per block by
maximizing the binomial likelihood of the observed hit counts:

$$
\\log L = \\sum_i \\log \\binom{n_i}{h_i} + h_i \\log \\psi(x_i)
    + (n_i - h_i) \\log\\big(1 - \\psi(x_i)\\big)
$$

The guess rate $\\gamma$ and lapse rate $\\lambda$ can each be fixed (the
default, at 0) or estimated within bounds. Freeing the lapse rate with an upper
bound around 0.06 guards thresholds and slopes against occasional lapses
(Wichmann & Hill, 2001).

Confidence intervals come from the observed Fisher information (`"wald"`) or a
parametric bootstrap (`"bootstrap"`). Goodness of fit is assessed with the
deviance against the saturated model.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
import polars as pl
from scipy import optimize, special, stats

from psychoanalyze.data import points as pa_points
from psychoanalyze.data.blocks import key_columns
from psychoanalyze.links import Link, get_link
from psychoanalyze.psychometric import Psychometric
from psychoanalyze.schemas import HITS, INTENSITY, N_TRIALS, group_keys

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    import altair as alt
    from numpy.typing import ArrayLike, NDArray

    from psychoanalyze.schemas import FrameLike

ParamSpec = float | Literal["free"] | tuple[float, float]
CIMethod = Literal["wald", "bootstrap"]

DEFAULT_BOUNDS: dict[str, tuple[float, float]] = {
    "gamma": (0.0, 0.5),
    "lam": (0.0, 0.06),
}
"""Bounds used when a rate is passed as `"free"`."""

_EPS = 1e-10


@dataclass(frozen=True, slots=True)
class _Spec:
    """Fixed value or bounds for one rate parameter."""

    name: str
    value: float
    bounds: tuple[float, float] | None

    @property
    def free(self) -> bool:
        return self.bounds is not None

    @classmethod
    def parse(cls, name: str, spec: ParamSpec) -> _Spec:
        if isinstance(spec, str):
            if spec != "free":
                msg = f"{name} must be a number, 'free', or (low, high) bounds"
                raise ValueError(msg)
            low, high = DEFAULT_BOUNDS[name]
            return cls(name, min(max(0.02, low), high), (low, high))
        if isinstance(spec, tuple | list):
            low, high = (float(v) for v in spec)
            if not 0 <= low < high < 1:
                msg = f"{name} bounds must satisfy 0 <= low < high < 1"
                raise ValueError(msg)
            return cls(name, (low + high) / 2, (low, high))
        value = float(spec)
        if not 0 <= value < 1:
            msg = f"{name} must lie in [0, 1)"
            raise ValueError(msg)
        return cls(name, value, None)


@dataclass(frozen=True)
class _Problem:
    """One block's data and settings, with a parameter vector transform."""

    x: NDArray[np.float64]
    n: NDArray[np.float64]
    h: NDArray[np.float64]
    link: Link
    gamma: _Spec
    lam: _Spec

    @property
    def free_names(self) -> list[str]:
        return ["x0", "k"] + [s.name for s in (self.gamma, self.lam) if s.free]

    def unpack(self, theta: NDArray[np.float64]) -> tuple[float, float, float, float]:
        t0, log_k = float(theta[0]), float(theta[1])
        rest = list(theta[2:])
        gamma = float(rest.pop(0)) if self.gamma.free else self.gamma.value
        lam = float(rest.pop(0)) if self.lam.free else self.lam.value
        x0 = float(self.link.untransform(t0))
        return x0, math.exp(log_k), gamma, lam

    def psi(
        self, theta: NDArray[np.float64], x: NDArray[np.float64] | None = None
    ) -> NDArray[np.float64]:
        t0, log_k = theta[0], theta[1]
        rest = list(theta[2:])
        gamma = rest.pop(0) if self.gamma.free else self.gamma.value
        lam = rest.pop(0) if self.lam.free else self.lam.value
        xs = self.x if x is None else x
        z = math.exp(log_k) * (self.link.transform(xs) - t0) + self.link.offset
        return gamma + (1 - gamma - lam) * self.link.cdf(z)

    def nll(self, theta: NDArray[np.float64]) -> float:
        p = np.clip(self.psi(theta), _EPS, 1 - _EPS)
        return float(-np.sum(self.h * np.log(p) + (self.n - self.h) * np.log1p(-p)))

    def bounds(self) -> list[tuple[float, float]]:
        t = self.link.transform(self.x)
        finite = t[np.isfinite(t)]
        lo, hi = float(finite.min()), float(finite.max())
        span = max(hi - lo, 1e-6)
        out = [
            (lo - 2 * span, hi + 2 * span),
            (math.log(1e-3 / span), math.log(1e3 / span)),
        ]
        out += [s.bounds for s in (self.gamma, self.lam) if s.bounds is not None]
        return out

    def start(self) -> NDArray[np.float64]:
        """Coarse grid search for a robust starting point."""
        bounds = self.bounds()
        t = self.link.transform(self.x)
        finite = t[np.isfinite(t)]
        lo, hi = float(finite.min()), float(finite.max())
        span = max(hi - lo, 1e-6)
        t0_grid = np.linspace(lo - 0.25 * span, hi + 0.25 * span, 25)
        logk_grid = np.linspace(math.log(0.5 / span), math.log(50 / span), 15)
        rates = [s.value for s in (self.gamma, self.lam) if s.free]
        best, best_val = None, math.inf
        for t0 in t0_grid:
            for lk in logk_grid:
                theta = np.array([t0, lk, *rates])
                val = self.nll(theta)
                if val < best_val:
                    best, best_val = theta, val
        assert best is not None  # noqa: S101
        return np.array(
            [min(max(v, b[0]), b[1]) for v, b in zip(best, bounds, strict=True)]
        )

    def deviance(self, theta: NDArray[np.float64]) -> float:
        p = np.clip(self.psi(theta), _EPS, 1 - _EPS)
        h, n = self.h, self.n
        with np.errstate(divide="ignore", invalid="ignore"):
            term1 = np.where(h > 0, h * np.log(h / (n * p)), 0.0)
            term2 = np.where(n - h > 0, (n - h) * np.log((n - h) / (n * (1 - p))), 0.0)
        return float(2 * np.sum(term1 + term2))

    def log_likelihood(self, theta: NDArray[np.float64]) -> float:
        log_binom = (
            special.gammaln(self.n + 1)
            - special.gammaln(self.h + 1)
            - special.gammaln(self.n - self.h + 1)
        )
        return float(np.sum(log_binom) - self.nll(theta))


def _optimize(
    problem: _Problem, start: NDArray[np.float64] | None = None
) -> optimize.OptimizeResult:
    x0 = problem.start() if start is None else start
    return optimize.minimize(
        problem.nll,
        x0,
        method="L-BFGS-B",
        bounds=problem.bounds(),
        options={"maxiter": 2000},
    )


def _hessian(
    func: Callable[[NDArray[np.float64]], float],
    theta: NDArray[np.float64],
    steps: NDArray[np.float64],
) -> NDArray[np.float64]:
    """Central-difference Hessian."""
    k = theta.size
    hess = np.empty((k, k))
    f0 = func(theta)
    for i in range(k):
        ei = np.zeros(k)
        ei[i] = steps[i]
        hess[i, i] = (func(theta + ei) - 2 * f0 + func(theta - ei)) / steps[i] ** 2
        for j in range(i + 1, k):
            ej = np.zeros(k)
            ej[j] = steps[j]
            val = (
                func(theta + ei + ej)
                - func(theta + ei - ej)
                - func(theta - ei + ej)
                + func(theta - ei - ej)
            ) / (4 * steps[i] * steps[j])
            hess[i, j] = hess[j, i] = val
    return hess


def _safe_exp(value: float) -> float:
    """Exponential that returns NaN instead of overflowing for unbounded intervals."""
    if not math.isfinite(value) or abs(value) > 700:  # noqa: PLR2004
        return math.nan
    return math.exp(value)


def _wald(
    problem: _Problem, theta: NDArray[np.float64], level: float
) -> dict[str, float]:
    """Wald intervals from the observed information, via the delta method."""
    names = problem.free_names
    bounds = problem.bounds()
    interior = [
        i
        for i, (v, (lo, hi)) in enumerate(zip(theta, bounds, strict=True))
        if i < 2 or (v - lo > 1e-6 and hi - v > 1e-6)  # noqa: PLR2004
    ]
    # Step sizes follow each parameter's natural scale: thresholds vary on the
    # scale of 1/k, log slopes and rates on a unit scale.
    steps = np.array([1e-3 / math.exp(theta[1]), 1e-3] + [1e-4] * (theta.size - 2))
    sub = theta[interior]

    def func(values: NDArray[np.float64]) -> float:
        full = theta.copy()
        full[interior] = values
        return problem.nll(full)

    out: dict[str, float] = {}
    try:
        cov = np.linalg.inv(_hessian(func, sub, steps[interior]))
        variances = np.diag(cov)
    except np.linalg.LinAlgError:
        variances = np.full(len(interior), np.nan)
    z = special.ndtri(0.5 + level / 2)
    se_theta = dict.fromkeys(names, math.nan)
    for idx, var in zip(interior, variances, strict=True):
        se_theta[names[idx]] = math.sqrt(var) if var > 0 else math.nan
    x0, k, gamma, lam = problem.unpack(theta)
    t0_se, logk_se = se_theta["x0"], se_theta["k"]
    if problem.link.log_x:
        out["x0_se"] = x0 * t0_se
        out["x0_ci_low"] = x0 * _safe_exp(-z * t0_se)
        out["x0_ci_high"] = x0 * _safe_exp(z * t0_se)
    else:
        out["x0_se"] = t0_se
        out["x0_ci_low"], out["x0_ci_high"] = x0 - z * t0_se, x0 + z * t0_se
    out["k_se"] = k * logk_se
    out["k_ci_low"], out["k_ci_high"] = (
        k * _safe_exp(-z * logk_se),
        k * _safe_exp(z * logk_se),
    )
    for spec, value in ((problem.gamma, gamma), (problem.lam, lam)):
        col = "lambda" if spec.name == "lam" else spec.name
        se = se_theta.get(spec.name, math.nan) if spec.free else math.nan
        out[f"{col}_se"] = se
        if spec.free and spec.bounds is not None:
            lo, hi = spec.bounds
            low = value - z * se if math.isfinite(se) else math.nan
            high = value + z * se if math.isfinite(se) else math.nan
            out[f"{col}_ci_low"] = max(low, lo) if math.isfinite(low) else math.nan
            out[f"{col}_ci_high"] = min(high, hi) if math.isfinite(high) else math.nan
        else:
            out[f"{col}_ci_low"] = out[f"{col}_ci_high"] = value
    return out


def _bootstrap(
    problem: _Problem,
    theta: NDArray[np.float64],
    level: float,
    n_boot: int,
    rng: np.random.Generator,
) -> tuple[dict[str, float], float]:
    """Parametric bootstrap intervals and Monte Carlo goodness-of-fit p-value."""
    p_hat = np.clip(problem.psi(theta), _EPS, 1 - _EPS)
    observed_dev = problem.deviance(theta)
    draws: list[tuple[float, float, float, float]] = []
    deviances: list[float] = []
    n_int = problem.n.astype(np.int64)
    for _ in range(n_boot):
        h_star = rng.binomial(n_int, p_hat).astype(float)
        sim = _Problem(
            problem.x, problem.n, h_star, problem.link, problem.gamma, problem.lam
        )
        res = _optimize(sim, start=theta)
        draws.append(sim.unpack(res.x))
        deviances.append(sim.deviance(res.x))
    arr = np.asarray(draws)
    alpha = (1 - level) / 2
    out: dict[str, float] = {}
    for i, col in enumerate(("x0", "k", "gamma", "lambda")):
        values = arr[:, i]
        out[f"{col}_se"] = float(np.std(values, ddof=1))
        out[f"{col}_ci_low"] = float(np.quantile(values, alpha))
        out[f"{col}_ci_high"] = float(np.quantile(values, 1 - alpha))
    p_value = float((1 + np.sum(np.asarray(deviances) >= observed_dev)) / (1 + n_boot))
    return out, p_value


def _fit_block(
    x: NDArray[np.float64],
    n: NDArray[np.float64],
    h: NDArray[np.float64],
    *,
    link: Link,
    gamma: _Spec,
    lam: _Spec,
    ci: CIMethod | None,
    level: float,
    n_boot: int,
    rng: np.random.Generator,
) -> dict[str, Any]:
    if link.log_x and np.any(x <= 0):
        msg = f"the {link.label} family needs positive intensities"
        raise ValueError(msg)
    problem = _Problem(x, n, h, link, gamma, lam)
    res = _optimize(problem)
    theta = res.x
    x0, k, g, lm = problem.unpack(theta)
    psi = Psychometric(x0=x0, k=k, gamma=g, lam=lm, link=link.name)
    n_free = len(problem.free_names)
    n_levels = int(x.size)
    total = float(n.sum())
    ll = problem.log_likelihood(theta)
    dev = problem.deviance(theta)
    dof = n_levels - n_free
    bounds = problem.bounds()
    at_bound = [
        name
        for name, v, (lo, hi) in zip(
            problem.free_names[:2], theta[:2], bounds[:2], strict=True
        )
        if min(v - lo, hi - v) < 0.01 * (hi - lo)
    ]
    # Without both yes and no responses the curve's location is not identified.
    uninformative = bool(np.all(h == 0) or np.all(h == n))
    row: dict[str, Any] = {
        "x0": x0,
        "k": k,
        "gamma": g,
        "lambda": lm,
        "threshold": x0,
        "intercept": psi.intercept,
        "slope": psi.slope,
        "n trials": int(total),
        "n levels": n_levels,
        "log_lik": ll,
        "deviance": dev,
        "dof": dof,
        "p_gof": float(stats.chi2.sf(dev, dof)) if dof > 0 else math.nan,
        "aic": 2 * n_free - 2 * ll,
        "bic": n_free * math.log(max(total, 1.0)) - 2 * ll,
        "n_params": n_free,
        "converged": bool(res.success) and not at_bound and not uninformative,
        "link": link.name,
    }
    if ci == "wald":
        row.update(_wald(problem, theta, level))
    elif ci == "bootstrap":
        intervals, p_boot = _bootstrap(problem, theta, level, n_boot, rng)
        row.update(intervals)
        row["p_gof_boot"] = p_boot
    elif ci is not None:
        msg = f"unknown interval method {ci!r}; use 'wald', 'bootstrap', or None"
        raise ValueError(msg)
    return row


@dataclass(frozen=True)
class FitResult:
    """Result of [`fit`][psychoanalyze.fitting.fit].

    Attributes:
        params: One row per block: hierarchy keys, `x0`, `k`, `gamma`,
            `lambda`, `threshold`, `intercept`, `slope`, fit statistics, and
            interval columns (`{param}_se`, `{param}_ci_low`, `{param}_ci_high`).
        points: The fitted points with the predicted `psi` and deviance
            residuals.
        keys: Hierarchy keys identifying a block.
        link: Sigmoid family name.
        settings: Fit settings, for provenance.
    """

    params: pl.DataFrame
    points: pl.DataFrame
    keys: list[str]
    link: str
    settings: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        """Short summary."""
        return (
            f"FitResult(link={self.link!r}, blocks={self.params.height}, "
            f"keys={self.keys})"
        )

    def _rows(self, selector: Mapping[str, Any]) -> pl.DataFrame:
        frame = self.params
        for key, value in selector.items():
            frame = frame.filter(pl.col(key) == value)
        return frame

    def psychometric(self, **keys: Any) -> Psychometric:
        """The fitted function of one block, selected by key values.

        Examples:
            `result.psychometric(Subject="A", Block=2)`
        """
        rows = self._rows(keys)
        if rows.height != 1:
            msg = f"selector {keys!r} matches {rows.height} blocks; add more keys"
            raise KeyError(msg)
        return Psychometric.from_dict(rows.row(0, named=True))

    def psychometrics(self) -> dict[tuple[Any, ...], Psychometric]:
        """Fitted functions keyed by tuples of hierarchy-key values."""
        out: dict[tuple[Any, ...], Psychometric] = {}
        for row in self.params.iter_rows(named=True):
            out[tuple(row[k] for k in self.keys)] = Psychometric.from_dict(row)
        return out

    def curves(
        self,
        x: ArrayLike | None = None,
        *,
        n: int = 200,
        pad: float = 0.05,
    ) -> pl.DataFrame:
        """Fitted curves evaluated on a grid, in long format.

        Args:
            x: Intensities; defaults to `n` points spanning the data range
                (geometrically for log-axis families), padded by `pad`.
            n: Number of grid points when `x` is omitted.
            pad: Fraction of the range to extend on each side.

        Returns:
            Hierarchy keys, `Intensity`, and `psi`.
        """
        if x is None:
            xs = self.points.get_column(INTENSITY).to_numpy()
            lo, hi = float(xs.min()), float(xs.max())
            if get_link(self.link).log_x and lo > 0:
                ratio = (hi / lo) ** pad
                grid = np.geomspace(lo / ratio, hi * ratio, n)
            else:
                span = hi - lo if hi > lo else 1.0
                grid = np.linspace(lo - pad * span, hi + pad * span, n)
        else:
            grid = np.asarray(x, dtype=float)
        frames = []
        for key, psi in self.psychometrics().items():
            frame = pl.DataFrame({INTENSITY: grid, "psi": psi(grid)})
            frames.append(
                frame.with_columns(key_columns(self.keys, key, self.params.schema))
            )
        if not frames:
            return pl.DataFrame({INTENSITY: [], "psi": []})
        return pl.concat(frames, how="diagonal_relaxed").select(
            [*self.keys, INTENSITY, "psi"]
        )

    def predict(self, x: ArrayLike, **keys: Any) -> NDArray[np.float64]:
        """Evaluate the fitted function of one block at `x`."""
        return self.psychometric(**keys)(x)

    def plot(self, **kwargs: Any) -> alt.LayerChart:
        """Psychometric plot of the data and fitted curves."""
        from psychoanalyze import plot  # noqa: PLC0415

        return plot.psychometric(self.points, self, **kwargs)


def fit(
    data: FrameLike,
    *,
    link: str | Link = "logistic",
    gamma: ParamSpec = 0.0,
    lam: ParamSpec = 0.0,
    by: Sequence[str] | None = None,
    ci: CIMethod | None = "wald",
    level: float = 0.95,
    n_boot: int = 200,
    seed: int | np.random.Generator | None = None,
) -> FitResult:
    """Fit a psychometric function to every block by maximum likelihood.

    Args:
        data: Trials (`Intensity`, `Result`) or points (`Intensity`, `Hits`,
            `n trials`), with optional `Subject`/`Session`/`Block` keys.
        link: Sigmoid family (`"logit"`, `"probit"`, `"weibull"`, ...).
        gamma: Guess rate: a fixed value, `"free"` (bounded to `[0, 0.5]`), or
            `(low, high)` bounds. Use 0.5 for two-alternative forced choice.
        lam: Lapse rate: a fixed value, `"free"` (bounded to `[0, 0.06]`), or
            `(low, high)` bounds.
        by: Columns identifying a block; defaults to the hierarchy keys
            present.
        ci: `"wald"` (fast), `"bootstrap"` (parametric), or `None`.
        level: Confidence level of the intervals.
        n_boot: Bootstrap replicates when `ci="bootstrap"`.
        seed: Seed for the bootstrap.

    Returns:
        A [`FitResult`][psychoanalyze.fitting.FitResult].

    Examples:
        >>> import psychoanalyze as pa
        >>> sim = pa.simulate({"x0": 1.0, "k": 3.0}, trials_per_level=200, seed=0)
        >>> result = pa.fit(sim.trials)
        >>> round(result.params["threshold"][0], 1)
        1.0
    """
    resolved = get_link(link)
    gamma_spec = _Spec.parse("gamma", gamma)
    lam_spec = _Spec.parse("lam", lam)
    gamma_max = gamma_spec.bounds[1] if gamma_spec.bounds else gamma_spec.value
    lam_max = lam_spec.bounds[1] if lam_spec.bounds else lam_spec.value
    if gamma_max + lam_max >= 1:
        msg = "the guess and lapse rates must leave room for the sigmoid (sum < 1)"
        raise ValueError(msg)
    pts = pa_points.ensure(data, by=by)
    keys = list(by) if by is not None else group_keys(pts)
    rng = np.random.default_rng(seed)
    groups = (
        pts.partition_by(keys, maintain_order=True, as_dict=True) if keys else {(): pts}
    )
    rows = []
    fitted = []
    for key, frame in groups.items():
        key_tuple = key if isinstance(key, tuple) else (key,)
        x = frame.get_column(INTENSITY).to_numpy().astype(float)
        n = frame.get_column(N_TRIALS).to_numpy().astype(float)
        h = frame.get_column(HITS).to_numpy().astype(float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            row = _fit_block(
                x,
                n,
                h,
                link=resolved,
                gamma=gamma_spec,
                lam=lam_spec,
                ci=ci,
                level=level,
                n_boot=n_boot,
                rng=rng,
            )
        rows.append({**dict(zip(keys, key_tuple, strict=True)), **row})
        psi = Psychometric.from_dict(row)
        p = np.clip(psi(x), _EPS, 1 - _EPS)
        with np.errstate(divide="ignore", invalid="ignore"):
            dev_terms = 2 * (
                np.where(h > 0, h * np.log(h / (n * p)), 0.0)
                + np.where(n - h > 0, (n - h) * np.log((n - h) / (n * (1 - p))), 0.0)
            )
        resid = np.sign(h / n - p) * np.sqrt(np.maximum(dev_terms, 0))
        fitted.append(
            frame.with_columns(pl.Series("psi", psi(x)), pl.Series("residual", resid))
        )
    params = pl.DataFrame(rows)
    settings = {
        "link": resolved.name,
        "gamma": gamma,
        "lambda": lam,
        "ci": ci,
        "level": level,
        "n_boot": n_boot,
    }
    return FitResult(
        params=params,
        points=pl.concat(fitted, how="diagonal_relaxed"),
        keys=keys,
        link=resolved.name,
        settings=settings,
    )


def compare_links(
    data: FrameLike,
    links: Sequence[str] = ("logistic", "normal", "gumbel", "weibull"),
    **kwargs: Any,
) -> pl.DataFrame:
    """Compare sigmoid families by summed AIC and BIC across blocks.

    Families that cannot be fitted (such as Weibull with non-positive
    intensities) are skipped with a warning.

    Args:
        data: Trials or points.
        links: Families to compare.
        **kwargs: Passed to [`fit`][psychoanalyze.fitting.fit] (for example
            `lam="free"`). Intervals are skipped for speed.

    Returns:
        One row per family sorted by AIC, with `log_lik`, `n_params`, `aic`,
        `bic`, `delta_aic`, and Akaike `weight`.
    """
    kwargs.setdefault("ci", None)
    rows = []
    for name in links:
        try:
            result = fit(data, link=name, **kwargs)
        except ValueError as exc:
            warnings.warn(f"skipping {name}: {exc}", stacklevel=2)
            continue
        p = result.params
        rows.append(
            {
                "link": get_link(name).name,
                "log_lik": float(p.get_column("log_lik").sum()),
                "n_params": int(p.get_column("n_params").sum()),
                "aic": float(p.get_column("aic").sum()),
                "bic": float(p.get_column("bic").sum()),
                "converged": bool(p.get_column("converged").all()),
            }
        )
    table = pl.DataFrame(rows).sort("aic")
    aic = table.get_column("aic").to_numpy()
    delta = aic - aic.min()
    weights = np.exp(-0.5 * delta)
    return table.with_columns(
        pl.Series("delta_aic", delta),
        pl.Series("weight", weights / weights.sum()),
    )
