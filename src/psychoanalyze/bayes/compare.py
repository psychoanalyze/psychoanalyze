"""Model comparison and prior sensitivity for Bayesian psychometric fits."""

from __future__ import annotations

import warnings
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
import polars as pl

from psychoanalyze.bayes.priors import Normal, Uniform
from psychoanalyze.bayes.spec import required

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from psychoanalyze.bayes.priors import LocationPrior
    from psychoanalyze.bayes.workflow import BayesFit
    from psychoanalyze.schemas import FrameLike

Criterion = Literal["loo", "waic"]

PARETO_K_BAD = 0.7
"""Pareto k above this marks an observation whose LOO estimate is unreliable."""


def compare(fits: Mapping[str, BayesFit], *, ic: Criterion = "loo") -> pl.DataFrame:
    """Rank fitted models by expected log predictive density.

    Args:
        fits: Fitted models keyed by name (all fitted to the same data).
        ic: `loo` (Pareto-smoothed importance sampling, recommended) or `waic`.

    Returns:
        One row per model, best first: `model`, `elpd`, `se`, `elpd_diff`,
        `dse` (standard error of the difference, LOO only), `p` (effective
        number of parameters), `weight` (stacking weights for LOO, Akaike-style
        weights for WAIC), and `warning` with `bad_k_fraction` flagging unreliable
        LOO estimates (more than 10% of Pareto k above 0.7).
    """
    if ic == "waic":
        rows = []
        for name, result in fits.items():
            w = result.waic()
            rows.append(
                {
                    "model": name,
                    "elpd": w["elpd_waic"],
                    "se": w["se"],
                    "p": w["p_waic"],
                    "warning": w["n_high_variance"] > 0,
                }
            )
        table = pl.DataFrame(rows).sort("elpd", descending=True)
        elpd = table.get_column("elpd").to_numpy()
        weights = np.exp(elpd - elpd.max())
        # Same sign convention as arviz_stats.compare: 0 for the best model,
        # negative for the others.
        return table.with_columns(
            pl.Series("elpd_diff", elpd - elpd.max()),
            pl.Series("weight", weights / weights.sum()),
        ).select("model", "elpd", "se", "elpd_diff", "p", "weight", "warning")
    if ic != "loo":
        msg = f"unknown criterion {ic!r}; use 'loo' or 'waic'"
        raise ValueError(msg)
    import arviz_stats as azs  # noqa: PLC0415

    with warnings.catch_warnings():
        # High Pareto k is reported in the table instead (`bad_k_fraction`).
        warnings.simplefilter("ignore", UserWarning)
        loos = {name: result.loo() for name, result in fits.items()}
        table = azs.compare(loos, round_to="none")
    frame = pl.from_pandas(table.reset_index()).rename({"index": "model"})
    bad = {}
    for name, loo in loos.items():
        k = np.asarray(loo.pareto_k).ravel()
        bad[name] = float(np.mean(k > PARETO_K_BAD)) if k.size else 0.0
    frame = frame.with_columns(
        pl.col("model")
        .replace_strict(bad, return_dtype=pl.Float64)
        .alias("bad_k_fraction")
    )
    keep = [
        c
        for c in ("model", "elpd", "se", "elpd_diff", "dse", "p", "weight")
        if c in frame.columns
    ]
    return frame.select(*keep, "bad_k_fraction").with_columns(
        (pl.col("bad_k_fraction") > 0.1).alias("warning")  # noqa: PLR2004
    )


@dataclass(frozen=True)
class Sensitivity:
    """Posterior estimates across prior widths.

    Attributes:
        table: One row per prior scale and parameter: `scale`, `prior`,
            `parameter`, `block`, `mean`, and `sd`.
        verdict: Per parameter and block, `Robust` when posterior means move by
            less than half a posterior standard deviation across the prior
            scales, otherwise `Sensitive`.
    """

    table: pl.DataFrame
    verdict: pl.DataFrame

    @property
    def robust(self) -> bool:
        """Whether every estimate is robust to the prior widths tried."""
        return bool((self.verdict.get_column("verdict") == "Robust").all())


def _scaled(prior: LocationPrior, factor: float) -> LocationPrior:
    if isinstance(prior, Normal):
        return Normal(prior.mu, prior.sigma * factor)
    center = (prior.lower + prior.upper) / 2
    half = (prior.upper - prior.lower) / 2 * factor
    return Uniform(center - half, center + half)


def sensitivity(
    data: FrameLike,
    *,
    scales: Sequence[float] = (0.25, 0.5, 1.0, 2.0, 4.0),
    parameters: Sequence[str] = ("x0", "mu_x0"),
    draws: int = 500,
    tune: int = 500,
    chains: int = 2,
    seed: int | None = None,
    **model_kwargs: Any,
) -> Sensitivity:
    """Refit with the threshold prior widened and narrowed.

    The threshold prior's spread is multiplied by each scale (1 is the
    original), and the posterior means and standard deviations are collected.

    Args:
        data: Trials or points.
        scales: Multipliers for the threshold prior's spread.
        parameters: Posterior quantities to track (block-level `x0`, population
            `mu_x0`, ...).
        draws: Draws per chain for each refit.
        tune: Tuning iterations per chain for each refit.
        chains: Chains for each refit.
        seed: Random seed.
        **model_kwargs: Options for [`model`][psychoanalyze.bayes.workflow.model].

    Returns:
        A [`Sensitivity`][psychoanalyze.bayes.compare.Sensitivity] summary.
    """
    from psychoanalyze.bayes.workflow import model as build_model  # noqa: PLC0415

    base = build_model(data, **model_kwargs)
    base_prior = required(base.spec.priors.x0, "x0")
    rows = []
    for scale in scales:
        prior = _scaled(base_prior, scale)
        priors = replace(base.spec.priors, x0=prior)
        kwargs: dict[str, Any] = {**model_kwargs, "priors": priors}
        kwargs.pop("gamma", None)
        kwargs.pop("lam", None)
        fitted = build_model(data, **kwargs).sample(
            draws=draws, tune=tune, chains=chains, seed=seed
        )
        posterior = fitted._group("posterior")  # noqa: SLF001
        for name in parameters:
            if name not in posterior:
                continue
            da = posterior[name]
            means = da.mean(("chain", "draw")).to_numpy().ravel()
            sds = da.std(("chain", "draw")).to_numpy().ravel()
            labels = (
                da.coords["block"].to_numpy().tolist()
                if "block" in da.dims
                else ([None] * means.size)
            )
            for label, mean, sd in zip(labels, means, sds, strict=True):
                rows.append(
                    {
                        "scale": float(scale),
                        "prior": str(prior),
                        "parameter": name,
                        "block": None if label is None else str(label),
                        "mean": float(mean),
                        "sd": float(sd),
                    }
                )
    table = pl.DataFrame(rows)
    verdict = (
        table.group_by(["parameter", "block"], maintain_order=True)
        .agg(
            (pl.col("mean").max() - pl.col("mean").min()).alias("range"),
            pl.col("sd").mean().alias("typical_sd"),
        )
        .with_columns(
            pl.when(pl.col("range") < 0.5 * pl.col("typical_sd"))
            .then(pl.lit("Robust"))
            .otherwise(pl.lit("Sensitive"))
            .alias("verdict")
        )
    )
    return Sensitivity(table=table, verdict=verdict)


def power_scaling(
    fit: BayesFit, var_names: Sequence[str] | None = None
) -> pl.DataFrame:
    """Power-scaling sensitivity of each parameter to its prior and likelihood.

    Uses `arviz_stats.psense_summary` (Kallioinen et al., 2023): a parameter
    whose posterior moves when the prior is power-scaled while the likelihood
    is informative signals prior-data conflict; one sensitive to neither may be
    weakly identified.

    Returns:
        One row per parameter with `prior` and `likelihood` sensitivities and a
        `diagnosis`.
    """
    import arviz_stats as azs  # noqa: PLC0415

    posterior = fit._require_posterior()  # noqa: SLF001
    if "log_prior" not in posterior.children:
        from pymc.stats import compute_log_prior  # noqa: PLC0415

        posterior = compute_log_prior(posterior, model=fit.model, progressbar=False)
        fit.posterior = posterior
    names = (
        list(var_names)
        if var_names is not None
        else [
            n
            for n in ("mu_x0", "sigma_x0", "mu_k", "gamma", "lam")
            if n in posterior["posterior"]
        ]
    )
    table = azs.psense_summary(posterior, var_names=names)
    return pl.from_pandas(table.reset_index()).rename({"index": "parameter"})


def elpd_difference_z(table: pl.DataFrame) -> pl.DataFrame:
    """Add `z = elpd_diff / dse` to a LOO comparison table (|z| > 2 is notable)."""
    if "dse" not in table.columns:
        return table
    return table.with_columns(
        pl.when(pl.col("dse") > 0)
        .then(pl.col("elpd_diff") / pl.col("dse"))
        .otherwise(None)
        .alias("z")
    )


__all__ = [
    "PARETO_K_BAD",
    "Sensitivity",
    "compare",
    "elpd_difference_z",
    "power_scaling",
    "sensitivity",
]
