"""Exact grid posteriors for single blocks, in NumPy alone.

A grid posterior evaluates prior × likelihood on a grid over the threshold,
the slope (on a log grid), and any free guess or lapse rate. With up to four
parameters this is exact up to grid resolution, fast, and needs no PyMC, so
Bayesian fits and credible bands also work where PyMC cannot run (such as the
browser dashboard).

Each block is fitted independently (no pooling); use
[`psychoanalyze.bayes.fit`][psychoanalyze.bayes.workflow.fit] for hierarchical
models.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
import polars as pl
from scipy import special

from psychoanalyze.bayes.priors import Beta
from psychoanalyze.bayes.spec import Priors, required
from psychoanalyze.data import points as pa_points
from psychoanalyze.data.blocks import key_columns
from psychoanalyze.data.blocks import label as block_label
from psychoanalyze.links import Link, get_link
from psychoanalyze.schemas import HITS, INTENSITY, N_TRIALS, group_keys

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

    from psychoanalyze.schemas import FrameLike

RESOLUTION = {"coarse": (41, 25, 7), "normal": (81, 41, 11), "fine": (161, 81, 21)}
"""Grid sizes (threshold, slope, each rate) by resolution name."""

AXES = ("t0", "log_k", "gamma", "lam")
TAIL = 1e-4
"""Posterior mass allowed outside a refined grid on each side of each axis."""

Bounds = dict[str, tuple[float, float]]
"""Range of each gridded axis; fixed rates have no entry."""


def _rate_axis(
    value: Beta | float, bounds: tuple[float, float] | None, n: int
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Cell centers and log-prior cell masses for a rate (one point when fixed)."""
    if not isinstance(value, Beta):
        return np.array([float(value)]), np.zeros(1)
    low, high = bounds if bounds is not None else _rate_bounds(value)
    edges = np.linspace(low, high, n + 1)
    centers = (edges[:-1] + edges[1:]) / 2
    return centers, value.logpdf(centers) + np.log(np.diff(edges))


def _rate_bounds(value: Beta) -> tuple[float, float]:
    return 0.0, min(value.interval(0.998)[1], 0.5)


class GridPosterior:
    """Posterior of one block's psychometric parameters on a grid.

    The first pass spans the prior's plausible range. Unless `refine` is off,
    a second pass zooms each axis onto the region holding all but a tiny tail
    of the posterior mass, so informative data are resolved as finely as vague
    data.

    Args:
        x: Intensities of the block's points.
        n: Trials at each intensity.
        hits: Hits at each intensity.
        link: Sigmoid family.
        priors: Priors; unset ones get data-scaled defaults.
        resolution: `coarse`, `normal`, or `fine`.
        refine: Re-evaluate on a grid fitted to the first pass's posterior.
    """

    def __init__(
        self,
        x: ArrayLike,
        n: ArrayLike,
        hits: ArrayLike,
        *,
        link: str | Link = "logistic",
        priors: Priors | None = None,
        resolution: str = "normal",
        refine: bool = True,
    ) -> None:
        """Evaluate the posterior on the grid."""
        self.link = get_link(link)
        self.x = np.asarray(x, dtype=float)
        self.n = np.asarray(n, dtype=float)
        self.hits = np.asarray(hits, dtype=float)
        if self.link.log_x and np.any(self.x <= 0):
            msg = f"the {self.link.label} family needs positive intensities"
            raise ValueError(msg)
        self._t = self.link.transform(self.x)
        self.priors = (priors or Priors()).resolved(self._t)
        self.priors.validate()
        self._x0_prior = required(self.priors.x0, "x0")
        self._k_prior = required(self.priors.k, "k")
        n_t0, n_k, n_rate = RESOLUTION[resolution]
        self._sizes = {"t0": n_t0, "log_k": n_k, "gamma": n_rate, "lam": n_rate}
        low, high = float(self._t.min()), float(self._t.max())
        span = high - low if high > low else 1.0
        prior_low, prior_high = self._x0_prior.interval(0.998)
        k_low, k_high = self._k_prior.interval(0.998)
        bounds: Bounds = {
            "t0": (max(prior_low, low - span), min(prior_high, high + span)),
            "log_k": (math.log(k_low), math.log(k_high)),
        }
        for name, value in (("gamma", self.priors.gamma), ("lam", self.priors.lam)):
            if isinstance(value, Beta):
                bounds[name] = _rate_bounds(value)
        self._evaluate(bounds)
        if refine:
            self._evaluate(self._mass_bounds(bounds))

    def _evaluate(self, bounds: Bounds) -> None:
        t0 = np.linspace(*bounds["t0"], self._sizes["t0"])
        log_k = np.linspace(*bounds["log_k"], self._sizes["log_k"])
        gamma, gamma_w = _rate_axis(
            self.priors.gamma, bounds.get("gamma"), self._sizes["gamma"]
        )
        lam, lam_w = _rate_axis(self.priors.lam, bounds.get("lam"), self._sizes["lam"])
        self._axes = {"t0": t0, "log_k": log_k, "gamma": gamma, "lam": lam}
        self.grid = {"t0": t0, "k": np.exp(log_k), "gamma": gamma, "lam": lam}
        mesh = np.meshgrid(t0, log_k, gamma, lam, indexing="ij")
        self._shape = mesh[0].shape
        t0_f, logk_f, gamma_f, lam_f = (m.ravel() for m in mesh)
        k_f = np.exp(logk_f)
        rate_weights = np.meshgrid(t0, log_k, gamma_w, lam_w, indexing="ij")
        # Densities on a log-k grid carry the Jacobian dk = k d(log k).
        log_prior = (
            self._x0_prior.logpdf(t0_f)
            + self._k_prior.logpdf(k_f)
            + logk_f
            + rate_weights[2].ravel()
            + rate_weights[3].ravel()
        )
        z = k_f[:, None] * (self._t[None, :] - t0_f[:, None]) + self.link.offset
        psi = gamma_f[:, None] + (1 - gamma_f - lam_f)[:, None] * self.link.cdf(z)
        psi = np.clip(psi, 1e-12, 1 - 1e-12)
        log_lik = (self.hits * np.log(psi) + (self.n - self.hits) * np.log1p(-psi)).sum(
            axis=1
        )
        log_post = log_prior + log_lik
        log_post = np.where(np.isfinite(log_post), log_post, -np.inf)
        self._log_post = log_post - special.logsumexp(log_post)
        self._params = {"t0": t0_f, "k": k_f, "gamma": gamma_f, "lam": lam_f}

    def _mass_bounds(self, bounds: Bounds) -> Bounds:
        """Bounds of each axis that keep all but `TAIL` of the mass on each side."""
        probs = self.weights.reshape(self._shape)
        refined = dict(bounds)
        for axis, name in enumerate(AXES):
            values, limits = self._axes[name], bounds.get(name)
            if values.size < 2 or limits is None:  # noqa: PLR2004
                continue
            marginal = probs.sum(axis=tuple(i for i in range(len(AXES)) if i != axis))
            cdf = np.cumsum(marginal)
            first = max(int(np.searchsorted(cdf, TAIL)) - 1, 0)
            last = min(int(np.searchsorted(cdf, 1 - TAIL)) + 1, values.size - 1)
            step = float(values[1] - values[0])
            low = max(float(values[first]) - step / 2, limits[0])
            high = min(float(values[last]) + step / 2, limits[1])
            refined[name] = (low, high) if high > low else limits
        return refined

    @property
    def weights(self) -> NDArray[np.float64]:
        """Posterior probability of each grid point (flattened)."""
        return np.exp(self._log_post)

    def marginal(self, name: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """Grid values and marginal posterior probabilities of one parameter.

        `name` is `x0`, `k`, `gamma`, or `lam`; `x0` is reported in intensity
        units.
        """
        key = "t0" if name == "x0" else name
        axis = list(self.grid).index(key)
        others = tuple(i for i in range(4) if i != axis)
        probs = self.weights.reshape(self._shape).sum(axis=others)
        values = self.grid[key]
        if name == "x0":
            values = self.link.untransform(values)
        return values, probs

    def summary(self, prob: float = 0.95) -> dict[str, float]:
        """Posterior mean, sd, and equal-tailed interval of each parameter."""
        alpha = (1 - prob) / 2
        out: dict[str, float] = {}
        for name in ("x0", "k", "gamma", "lam"):
            values, probs = self.marginal(name)
            column = "lambda" if name == "lam" else name
            mean = float(np.sum(values * probs))
            cdf = np.cumsum(probs)
            out[column] = mean
            out[f"{column}_sd"] = float(
                np.sqrt(max(np.sum(probs * (values - mean) ** 2), 0.0))
            )
            out[f"{column}_ci_low"] = float(
                values[min(np.searchsorted(cdf, alpha), values.size - 1)]
            )
            out[f"{column}_ci_high"] = float(
                values[min(np.searchsorted(cdf, 1 - alpha), values.size - 1)]
            )
        return out

    def curve(
        self, x: ArrayLike, *, prob: float = 0.9, max_points: int = 4000
    ) -> pl.DataFrame:
        """Posterior mean psychometric curve with an equal-tailed credible band.

        Only the `max_points` most probable grid points (renormalized) enter
        the band, which keeps it fast on fine grids.
        """
        xs = np.asarray(x, dtype=float)
        weights = self.weights
        top = np.argsort(weights)[::-1][:max_points]
        w = weights[top] / weights[top].sum()
        p = {name: values[top] for name, values in self._params.items()}
        t = self.link.transform(xs)[None, :]
        z = p["k"][:, None] * (t - p["t0"][:, None]) + self.link.offset
        curves = p["gamma"][:, None] + (1 - p["gamma"] - p["lam"])[
            :, None
        ] * self.link.cdf(z)
        alpha = (1 - prob) / 2
        order = np.argsort(curves, axis=0)
        sorted_curves = np.take_along_axis(curves, order, axis=0)
        cdf = np.cumsum(w[order], axis=0)
        columns = np.arange(xs.size)
        lower = sorted_curves[np.argmax(cdf >= alpha, axis=0), columns]
        upper = sorted_curves[np.argmax(cdf >= 1 - alpha, axis=0), columns]
        return pl.DataFrame(
            {INTENSITY: xs, "psi": w @ curves, "lower": lower, "upper": upper}
        )

    def sample(
        self, size: int = 1000, rng: np.random.Generator | int | None = None
    ) -> pl.DataFrame:
        """Draw parameter samples (grid points jittered within their cells)."""
        generator = np.random.default_rng(rng)
        idx = generator.choice(self.weights.size, size=size, p=self.weights)
        draws = {}
        for name, values in self._params.items():
            grid = self.grid[name]
            step = float(np.median(np.diff(grid))) if grid.size > 1 else 0.0
            jitter = (
                generator.uniform(-step / 2, step / 2, size) if name == "t0" else 0.0
            )
            draws[name] = values[idx] + jitter
        return pl.DataFrame(
            {
                "x0": self.link.untransform(draws["t0"]),
                "k": draws["k"],
                "gamma": draws["gamma"],
                "lambda": draws["lam"],
            }
        )


@dataclass(frozen=True)
class GridFit:
    """Grid posteriors for every block.

    Attributes:
        params: One row per block shaped like maximum-likelihood fits (posterior
            means with `_sd`, `_ci_low`, and `_ci_high` columns).
        points: The fitted points.
        keys: Hierarchy keys identifying blocks.
        link: Sigmoid family.
        posteriors: Grid posterior of each block, keyed by key tuples.
    """

    params: pl.DataFrame
    points: pl.DataFrame
    keys: list[str]
    link: str
    posteriors: dict[tuple[Any, ...], GridPosterior]

    def curves(
        self, x: ArrayLike | None = None, *, prob: float = 0.9, n: int = 120
    ) -> pl.DataFrame:
        """Posterior mean curves with credible bands for every block.

        Returns:
            Keys, `Intensity`, `psi`, `lower`, and `upper`.
        """
        if x is None:
            xs = self.points.get_column(INTENSITY).to_numpy().astype(float)
            lo, hi = float(xs.min()), float(xs.max())
            if get_link(self.link).log_x and lo > 0:
                grid = np.geomspace(lo / 1.1, hi * 1.1, n)
            else:
                pad = 0.05 * (hi - lo if hi > lo else 1.0)
                grid = np.linspace(lo - pad, hi + pad, n)
        else:
            grid = np.asarray(x, dtype=float)
        frames = []
        for key, posterior in self.posteriors.items():
            frame = posterior.curve(grid, prob=prob)
            frames.append(
                frame.with_columns(key_columns(self.keys, key, self.params.schema))
            )
        return pl.concat(frames).select(
            [*self.keys, INTENSITY, "psi", "lower", "upper"]
        )

    def psychometrics(self) -> dict[tuple[Any, ...], Any]:
        """Posterior-mean psychometric functions keyed by block key tuples."""
        from psychoanalyze.psychometric import Psychometric  # noqa: PLC0415

        return {
            tuple(row[k] for k in self.keys): Psychometric(
                x0=row["x0"],
                k=row["k"],
                gamma=row["gamma"],
                lam=row["lambda"],
                link=self.link,
            )
            for row in self.params.iter_rows(named=True)
        }


def fit_grid(
    data: FrameLike,
    *,
    link: str = "logistic",
    priors: Priors | dict[str, Any] | None = None,
    gamma: Any = None,  # noqa: ANN401
    lam: Any = None,  # noqa: ANN401
    resolution: str = "normal",
    prob: float = 0.95,
) -> GridFit:
    """Fit every block with an exact grid posterior (no PyMC needed).

    Args:
        data: Trials or points.
        link: Sigmoid family.
        priors: Priors, or a mapping of names to priors or notation.
        gamma: Guess-rate prior or fixed value (default fixed at 0).
        lam: Lapse-rate prior or fixed value (default `Beta(1, 19)`).
        resolution: Grid resolution: `coarse`, `normal`, or `fine`.
        prob: Credible-interval probability for `params`.

    Returns:
        A [`GridFit`][psychoanalyze.bayes.grid.GridFit].

    Examples:
        >>> import psychoanalyze as pa
        >>> sim = pa.simulate({"x0": 1.0, "k": 3.0}, trials_per_level=60, seed=2)
        >>> result = pa.bayes.fit_grid(sim.trials, lam=0.0)
        >>> 0.8 < result.params["x0"][0] < 1.2
        True
    """
    if isinstance(priors, dict):
        priors = Priors.from_dict(priors)
    priors = priors or Priors()
    overrides = {
        name: value
        for name, value in (("gamma", gamma), ("lam", lam))
        if value is not None
    }
    if overrides:
        priors = Priors.from_dict({**priors.__dict__, **overrides})
    priors.validate()
    pts = pa_points.ensure(data, ci=None)
    keys = group_keys(pts)
    groups = (
        pts.partition_by(keys, maintain_order=True, as_dict=True) if keys else {(): pts}
    )
    rows = []
    posteriors: dict[tuple[Any, ...], GridPosterior] = {}
    for key, frame in groups.items():
        key_tuple = key if isinstance(key, tuple) else (key,)
        posterior = GridPosterior(
            frame.get_column(INTENSITY).to_numpy(),
            frame.get_column(N_TRIALS).to_numpy(),
            frame.get_column(HITS).to_numpy(),
            link=link,
            priors=priors,
            resolution=resolution,
        )
        posteriors[key_tuple] = posterior
        summary = posterior.summary(prob)
        psi_link = get_link(link)
        t0 = psi_link.transform(np.array([summary["x0"]]))[0]
        rows.append(
            {
                **dict(zip(keys, key_tuple, strict=True)),
                **summary,
                "threshold": summary["x0"],
                "intercept": psi_link.offset - summary["k"] * t0,
                "slope": summary["k"],
                "n trials": int(frame.get_column(N_TRIALS).sum()),
                "link": psi_link.name,
            }
        )
    return GridFit(
        params=pl.DataFrame(rows),
        points=pts.with_columns(block_label(pts, keys)) if keys else pts,
        keys=keys,
        link=get_link(link).name,
        posteriors=posteriors,
    )
