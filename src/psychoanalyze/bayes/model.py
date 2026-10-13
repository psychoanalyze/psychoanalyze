"""PyMC models of psychometric functions.

The model samples in standardized units, $t_{std} = (t(x) - c)/s$ where $t$ is
the family's axis and $c$, $s$ center and scale the tested intensities, so
thresholds and slopes are well conditioned whatever the units. Priors given in
data units are transformed exactly, and every parameter is reported back in
data units through deterministic nodes:

| Variable | Dims | Meaning |
| --- | --- | --- |
| `x0`, `threshold` | block | threshold (location) per block |
| `k` | block | slope per block |
| `intercept` | block | GLM intercept per block |
| `gamma`, `lam` | (block) | free guess and lapse rates |
| `mu_x0`, `sigma_x0` | | population threshold and its spread (partial pooling) |
| `x0_subject` | subject | subject thresholds (partial pooling, several subjects) |
| `mu_k`, `sigma_log_k` | | population (median) slope and log-slope spread |
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

import numpy as np

from psychoanalyze.bayes.priors import LogNormal
from psychoanalyze.bayes.spec import required
from psychoanalyze.data import points as pa_points
from psychoanalyze.data.blocks import label as block_label
from psychoanalyze.schemas import HITS, INTENSITY, N_TRIALS, SUBJECT, group_keys

if TYPE_CHECKING:
    import polars as pl

    from psychoanalyze.bayes.priors import Beta, LocationPrior, ScalePrior
    from psychoanalyze.bayes.spec import ModelSpec
    from psychoanalyze.links import Link
    from psychoanalyze.schemas import FrameLike


@dataclass(frozen=True)
class Design:
    """Data arrays and labels prepared for a model.

    Attributes:
        points: Points with a `Series` block label column.
        keys: Hierarchy keys identifying blocks.
        blocks: One row per block (keys and `Series`), in model order.
        block_idx: Block index of each point.
        subjects: Subject labels, or `None` without several subjects.
        block_subject: Subject index of each block, or `None`.
        t: Intensities on the family's axis.
        center: Center used to standardize `t`.
        scale: Scale used to standardize `t`.
        n: Trials per point.
        hits: Hits per point.
    """

    points: pl.DataFrame
    keys: list[str]
    blocks: pl.DataFrame
    block_idx: np.ndarray
    subjects: list[str] | None
    block_subject: np.ndarray | None
    t: np.ndarray
    center: float
    scale: float
    n: np.ndarray
    hits: np.ndarray

    @property
    def t_std(self) -> np.ndarray:
        """Standardized intensities."""
        return (self.t - self.center) / self.scale

    @property
    def block_labels(self) -> list[str]:
        """Block labels in model order."""
        return self.blocks.get_column("Series").to_list()

    @property
    def n_trials(self) -> int:
        """Total number of trials."""
        return int(self.n.sum())

    @classmethod
    def from_data(cls, data: FrameLike, link: Link) -> Design:
        """Aggregate data to points and index blocks and subjects."""
        pts = pa_points.ensure(data, ci=None)
        keys = group_keys(pts)
        pts = pts.with_columns(block_label(pts, keys))
        x = pts.get_column(INTENSITY).to_numpy().astype(float)
        if link.log_x and np.any(x <= 0):
            msg = f"the {link.label} family needs positive intensities"
            raise ValueError(msg)
        t = link.transform(x)
        low, high = float(t.min()), float(t.max())
        center = (low + high) / 2
        scale = (high - low) / 2 if high > low else 1.0
        blocks = pts.select([*keys, "Series"]).unique(maintain_order=True)
        if keys:
            blocks = blocks.sort(keys)
        order = {
            label: i for i, label in enumerate(blocks.get_column("Series").to_list())
        }
        block_idx = np.array([order[s] for s in pts.get_column("Series").to_list()])
        subjects = block_subject = None
        if SUBJECT in keys and pts.get_column(SUBJECT).n_unique() > 1:
            subjects = sorted(map(str, blocks.get_column(SUBJECT).unique().to_list()))
            index = {s: i for i, s in enumerate(subjects)}
            block_subject = np.array(
                [index[str(s)] for s in blocks.get_column(SUBJECT).to_list()]
            )
        return cls(
            points=pts,
            keys=keys,
            blocks=blocks,
            block_idx=block_idx,
            subjects=subjects,
            block_subject=block_subject,
            t=t,
            center=center,
            scale=scale,
            n=pts.get_column(N_TRIALS).to_numpy().astype(np.int64),
            hits=pts.get_column(HITS).to_numpy().astype(np.int64),
        )


def link_cdf(link: Link, z: Any) -> Any:  # noqa: ANN401
    """The family's standardized CDF as a PyTensor expression."""
    import pytensor.tensor as pt  # noqa: PLC0415

    match link.kind:
        case "logistic":
            return pt.sigmoid(z)
        case "normal":
            return 0.5 * pt.erfc(-z / math.sqrt(2))
        case "gumbel":
            return -pt.expm1(-pt.exp(z))
        case "reverse_gumbel":
            return pt.exp(-pt.exp(-z))
        case "hyperbolic_secant":
            return pt.arctan(pt.exp(math.pi / 2 * z)) * (2 / math.pi)
    msg = f"no PyTensor CDF for {link.kind!r}"  # pragma: no cover
    raise ValueError(msg)  # pragma: no cover


def _location(
    spec: ModelSpec, design: Design, prior: LocationPrior
) -> tuple[Any, dict[str, Any]]:
    """Standardized block locations and population nodes."""
    import pymc as pm  # noqa: PLC0415

    c, s = design.center, design.scale
    std_prior = prior.shift_scale(c, s)
    extra: dict[str, Any] = {}
    n_blocks = len(design.block_labels)
    if spec.pooling == "complete":
        shared = std_prior.to_pymc("t0_std")
        return shared * np.ones(n_blocks), extra
    if spec.pooling == "none":
        return std_prior.to_pymc("t0_std", dims="block"), extra
    priors = spec.priors
    mu = std_prior.to_pymc("mu_t0_std")
    block_sd = required(priors.x0_sd, "x0_sd").times(1 / s)
    sigma_block = block_sd.to_pymc("sigma_t0_block_std")
    base = mu
    if design.subjects is not None and design.block_subject is not None:
        subject_sd = required(priors.subject_sd, "subject_sd").times(1 / s)
        sigma_subject = subject_sd.to_pymc("sigma_t0_subject_std")
        if spec.centered:
            subject_t0 = pm.Normal("t0_subject_std", mu, sigma_subject, dims="subject")
        else:
            z_subject = pm.Normal("z_t0_subject", 0, 1, dims="subject")
            subject_t0 = mu + sigma_subject * z_subject
        extra["subject_t0"] = subject_t0
        extra["sigma_subject"] = sigma_subject
        base = subject_t0[design.block_subject]
    if spec.centered:
        t0 = pm.Normal("t0_std", base, sigma_block, dims="block")
    else:
        t0 = base + sigma_block * pm.Normal("z_t0_block", 0, 1, dims="block")
    extra["mu"] = mu
    extra["sigma_block"] = sigma_block
    return t0, extra


def _slope(
    spec: ModelSpec, design: Design, prior: ScalePrior
) -> tuple[Any, dict[str, Any]]:
    """Standardized block slopes (k * scale) and population nodes."""
    import pymc as pm  # noqa: PLC0415
    import pytensor.tensor as pt  # noqa: PLC0415

    s = design.scale
    n_blocks = len(design.block_labels)
    extra: dict[str, Any] = {}
    if spec.slope == "shared" or spec.pooling == "complete":
        shared = prior.times(s).to_pymc("k_std")
        return shared * np.ones(n_blocks), extra
    if spec.pooling == "none":
        return prior.times(s).to_pymc("k_std", dims="block"), extra
    # Block slopes are log-normal around the population's median slope. A
    # LogNormal slope prior gives the median's log directly; any other prior
    # with positive support is placed on the median itself.
    if isinstance(prior, LogNormal):
        mu = pm.Normal("mu_log_k_std", prior.mu + math.log(s), prior.sigma)
    else:
        mu = pt.log(prior.times(s).to_pymc("median_k_std"))
    tau = spec.priors.log_k_sd.to_pymc("sigma_log_k")
    use_subject = spec.slope == "subject" and design.block_subject is not None
    dims = "subject" if use_subject else "block"
    if spec.centered:
        log_k = pm.Normal("log_k_std", mu, tau, dims=dims)
    else:
        log_k = mu + tau * pm.Normal("z_log_k", 0, 1, dims=dims)
    if use_subject:
        log_k = log_k[design.block_subject]
    extra["mu_log_k"] = mu
    return pt.exp(log_k), extra


def _rate(name: str, value: Beta | float, spec: ModelSpec) -> Any:  # noqa: ANN401
    if isinstance(value, int | float):
        return float(value)
    dims = "block" if spec.rates == "block" else None
    return value.to_pymc(name, dims=dims) if dims else value.to_pymc(name)


def build(data: FrameLike, spec: ModelSpec) -> tuple[Any, Design]:
    """Build the PyMC model for `data` under `spec`.

    Returns:
        The `pymc.Model` and the [`Design`][psychoanalyze.bayes.model.Design]
        holding its data and labels.
    """
    import pymc as pm  # noqa: PLC0415
    import pytensor.tensor as pt  # noqa: PLC0415

    link = spec.link_()
    design = Design.from_data(data, link)
    priors = spec.priors.resolved(design.t)
    spec = replace(spec, priors=priors)
    coords: dict[str, Any] = {
        "block": design.block_labels,
        "point": np.arange(design.points.height),
    }
    if design.subjects is not None:
        coords["subject"] = design.subjects
    c, s = design.center, design.scale
    with pm.Model(coords=coords) as model:
        t = pm.Data("t_std", design.t_std, dims="point")
        n = pm.Data("n", design.n, dims="point")
        t0, loc = _location(spec, design, required(priors.x0, "x0"))
        k, slope = _slope(spec, design, required(priors.k, "k"))
        gamma = _rate("gamma", priors.gamma, spec)
        lam = _rate("lam", priors.lam, spec)
        idx = design.block_idx
        z = k[idx] * (t - t0[idx]) + link.offset
        gamma_i = (
            gamma[idx]
            if spec.rates == "block" and not isinstance(gamma, float)
            else gamma
        )
        lam_i = (
            lam[idx] if spec.rates == "block" and not isinstance(lam, float) else lam
        )
        p = gamma_i + (1 - gamma_i - lam_i) * link_cdf(link, z)
        p = pt.clip(p, 1e-9, 1 - 1e-9)
        if spec.likelihood == "binomial":
            pm.Binomial("hits", n=n, p=p, observed=design.hits, dims="point")
        else:
            kappa = priors.kappa.to_pymc("kappa")
            pm.BetaBinomial(
                "hits",
                alpha=p * kappa,
                beta=(1 - p) * kappa,
                n=n,
                observed=design.hits,
                dims="point",
            )
        t0_data = c + s * t0
        x0 = pt.exp(t0_data) if link.log_x else t0_data
        k_data = k / s
        pm.Deterministic("x0", x0, dims="block")
        pm.Deterministic("threshold", x0, dims="block")
        pm.Deterministic("k", k_data, dims="block")
        pm.Deterministic("intercept", link.offset - k_data * t0_data, dims="block")
        if "mu" in loc:
            mu_data = c + s * loc["mu"]
            pm.Deterministic("mu_x0", pt.exp(mu_data) if link.log_x else mu_data)
            pm.Deterministic("sigma_x0", s * loc["sigma_block"])
        if "subject_t0" in loc:
            subject_data = c + s * loc["subject_t0"]
            pm.Deterministic(
                "x0_subject",
                pt.exp(subject_data) if link.log_x else subject_data,
                dims="subject",
            )
            pm.Deterministic("sigma_x0_subject", s * loc["sigma_subject"])
        if "mu_log_k" in slope:
            pm.Deterministic("mu_k", pt.exp(slope["mu_log_k"]) / s)
    return model, design


def default_priors(data: FrameLike, link: str = "logistic") -> dict[str, str]:
    """The priors a model would use for `data` when none are given."""
    from psychoanalyze.bayes.spec import Priors  # noqa: PLC0415
    from psychoanalyze.links import get_link  # noqa: PLC0415

    resolved = get_link(link)
    design = Design.from_data(data, resolved)
    return Priors().resolved(design.t).describe()


__all__ = ["Design", "build", "default_priors", "link_cdf"]
