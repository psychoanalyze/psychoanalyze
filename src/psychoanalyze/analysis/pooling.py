r"""Generative hierarchical psychometric model for yes/no detection with catch trials.

Three pooling regimes share one likelihood, so any difference in predictive
accuracy is due to how information is shared across sessions:

`none`
    Every block (one subject's session at one train duration) gets its own
    psychometric curve under a fixed, weakly informative prior. Nothing is
    shared.
`complete`
    One curve per group (subject × train duration × electrode). Sessions are
    assumed identical. Group curves are still drawn from the population.
`partial`
    Block parameters are drawn from their group's distribution, and group
    means from a population distribution; every mean and spread is learned.
    Sparse sessions borrow strength from the rest of their group, and small
    groups from the population. Well-measured sessions keep their own
    estimate.

Generative story for block $b$ in group $g$, parameter $k$:

```text
mu_k     ~ Normal(prior center_k, prior sd_k)        (population means)
tau_k    ~ HalfNormal(group scale_k)                 (between-group sds)
m_gk     ~ Normal(mu_k, tau_k)                       (group means)
sigma_k  ~ HalfNormal(session scale_k)               (between-session sds)
theta_bk ~ Normal(m_gk, sigma_k)                     (session values)
```

An LKJ-correlated version was tried first: the session-level correlations came
out small ($|r| < 0.2$), and the joint centered parameterization sampled very
slowly, so the parameters deviate independently.

The population layer sits over the groups rather than the three animals:
with three subjects, a subject layer would be identified almost entirely by its
prior.

```text
theta_b = (log x0_b, log(w_b / x0_b), logit gamma_b, logit lambda_b)

catch cell:     yes ~ Binomial(n, gamma_b)
stimulus cell:  yes ~ Binomial(n, gamma_b + (1 - gamma_b)(1 - lambda_b) F(x))
                F(x) = logistic((x - x0_b) / w_b)
```

`x0` is the detection threshold (µA), `w` the spread (scale) of the
sigmoid, `gamma` the guess (false-alarm) rate, and `lambda` the lapse rate.
The high-threshold mixture keeps $p \in (0, 1)$ without constraining
$\gamma + \lambda$. The spread is parameterized relative to the threshold
because, across subjects whose thresholds differ tenfold, the Weber-like ratio
$w / x_0$ is what stays comparable.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
import polars as pl
from scipy.optimize import minimize
from scipy.special import expit, logit, logsumexp
from scipy.stats import binom

from psychoanalyze.data import detection

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    import pymc as pm
    import xarray as xr

Pooling = Literal["none", "complete", "partial"]
POOLINGS: tuple[Pooling, ...] = ("none", "complete", "partial")
POOLING_LABELS: dict[str, str] = {
    "none": "No pooling",
    "complete": "Complete pooling",
    "partial": "Partial pooling (hierarchical)",
}

PARAMS = ("log_threshold", "log_rel_spread", "logit_guess", "logit_lapse")

# Population means. A typical ICMS detection threshold sits in the low hundreds
# of uA, so the population mean is centered at 200 uA with sd 0.5 (94% within
# [80, 510] uA); individual groups spread around it by tau. The spread
# is about 10% of threshold. Guess rates (false alarms) run near 10%; logit sd 1
# lets them range over about [1.5%, 45%]. Lapses are rarer and less certain: a
# first version centered at 5% with sd 1 was flagged by power-scaling as in
# conflict with the data (population lapse near 1%), so the prior was widened
# to a 3% center with sd 1.5 rather than re-centered on the estimate.
PRIOR_CENTER = np.array([np.log(200.0), np.log(0.1), logit(0.10), logit(0.03)])
PRIOR_CENTER_SD = np.array([0.5, 0.6, 1.0, 1.5])
# Between-group sd scales (HalfNormal). Groups differ by subject, train duration,
# and electrode, and thresholds can differ tenfold between animals (log 10 =
# 2.3), so the threshold scale is wide.
GROUP_SD_SCALE = np.array([1.0, 0.5, 1.0, 1.0])
# Between-session sd scales (HalfNormal). Day-to-day thresholds rarely drift by
# more than a factor of 2 (0.7 on log scale). Guess and lapse rates vary more
# across sessions because they track motivation and criterion.
SESSION_SD_SCALE = np.array([0.5, 0.5, 1.0, 1.5])
# No-pooling prior sd per block: the marginal sd that the hierarchical prior
# implies for a block (population, group, and session spread combined), so the
# regimes start from the same prior spread.
NOPOOL_SD = np.sqrt(PRIOR_CENTER_SD**2 + GROUP_SD_SCALE**2 + SESSION_SD_SCALE**2)

Stage = Literal["full", "thin", "sim"]
STAGES: tuple[Stage, ...] = ("full", "thin", "sim")

_RHAT_THRESHOLD = 1.01
_PARETO_K_THRESHOLD = 0.7
_PROB_EPS = 1e-15


def _import_bayes(module: str) -> Any:  # noqa: ANN401
    """Import an optional `bayes`-extra dependency with a clear error message."""
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        msg = (
            f"psychoanalyze.analysis.pooling requires `{module}`; "
            "install the `bayes` extra: `pip install psychoanalyze[bayes]`"
        )
        raise ImportError(msg) from exc


def _nuts_sampler() -> Literal["nutpie", "pymc"]:
    """Use nutpie when it imports cleanly, otherwise fall back to PyMC's NUTS."""
    try:
        import nutpie  # noqa: F401, PLC0415
    except ImportError:
        return "pymc"
    return "nutpie"


def _coords(cells: pl.DataFrame, blocks: pl.DataFrame) -> dict[str, Any]:
    groups = blocks.sort("group_idx")["Group"].unique(maintain_order=True).to_list()
    return {
        "block": blocks["Label"].to_list(),
        "param": list(PARAMS),
        "group": groups,
        "cell": [int(c) for c in cells["cell_idx"]],
    }


def build_model(
    cells: pl.DataFrame,
    blocks: pl.DataFrame,
    pooling: Pooling = "partial",
) -> pm.Model:
    """Build the PyMC model for one pooling regime."""
    pm = _import_bayes("pymc")
    pt = _import_bayes("pytensor.tensor")

    coords = _coords(cells, blocks)
    with pm.Model(coords=coords) as model:
        amp = pm.Data(
            "amplitude",
            cells["Amplitude"].to_numpy().astype(float),
            dims="cell",
        )
        is_catch = pm.Data(
            "is_catch",
            cells["Catch"].to_numpy().astype(float),
            dims="cell",
        )
        cell_block = pm.Data("cell_block", cells["block_idx"].to_numpy(), dims="cell")
        n_trials = pm.Data("n_trials", cells["n"].to_numpy(), dims="cell")
        block_group = pm.Data(
            "block_group",
            blocks["group_idx"].to_numpy(),
            dims="block",
        )

        if pooling == "none":
            z = pm.Normal("z_block", 0.0, 1.0, dims=("block", "param"))
            theta = pm.Deterministic(
                "theta",
                PRIOR_CENTER[None, :] + NOPOOL_SD[None, :] * z,
                dims=("block", "param"),
            )
        else:
            mu_pop = pm.Normal("mu_pop", PRIOR_CENTER, PRIOR_CENTER_SD, dims="param")
            tau_group = pm.HalfNormal("tau_group", GROUP_SD_SCALE, dims="param")
            # Centered: every group holds at least three data-rich sessions.
            group_mean = pm.Normal(
                "group_mean",
                mu_pop[None, :],
                tau_group[None, :],
                dims=("group", "param"),
            )
            theta_mean = group_mean[block_group]

            if pooling == "complete":
                theta = pm.Deterministic("theta", theta_mean, dims=("block", "param"))
            else:
                sigma = pm.HalfNormal("sigma_session", SESSION_SD_SCALE, dims="param")
                # Threshold and guess rate are pinned down by every session's
                # data (catch trials fix the guess rate), so they are centered.
                # Spread and lapse are often weakly identified (curves that never
                # saturate), so they are non-centered to avoid funnels.
                th_x0 = pm.Normal(
                    "theta_threshold",
                    theta_mean[:, 0],
                    sigma[0],
                    dims="block",
                )
                th_guess = pm.Normal(
                    "theta_guess",
                    theta_mean[:, 2],
                    sigma[2],
                    dims="block",
                )
                z_spread = pm.Normal("z_spread", 0.0, 1.0, dims="block")
                z_lapse = pm.Normal("z_lapse", 0.0, 1.0, dims="block")
                theta = pm.Deterministic(
                    "theta",
                    pt.stack(
                        [
                            th_x0,
                            theta_mean[:, 1] + sigma[1] * z_spread,
                            th_guess,
                            theta_mean[:, 3] + sigma[3] * z_lapse,
                        ],
                        axis=1,
                    ),
                    dims=("block", "param"),
                )

        threshold = pm.Deterministic("threshold", pt.exp(theta[:, 0]), dims="block")
        spread = pm.Deterministic(
            "spread",
            threshold * pt.exp(theta[:, 1]),
            dims="block",
        )
        guess = pm.Deterministic("guess", pm.math.sigmoid(theta[:, 2]), dims="block")
        lapse = pm.Deterministic("lapse", pm.math.sigmoid(theta[:, 3]), dims="block")

        detect = pm.math.sigmoid((amp - threshold[cell_block]) / spread[cell_block]) * (
            1.0 - is_catch
        )
        g = guess[cell_block]
        p = g + (1.0 - g) * (1.0 - lapse[cell_block]) * detect
        pm.Binomial(
            "obs",
            n=n_trials,
            p=p,
            observed=cells["y"].to_numpy(),
            dims="cell",
        )
    return model


@dataclass(frozen=True)
class SamplerSettings:
    """MCMC sampling settings for [`fit`][psychoanalyze.analysis.pooling.fit]."""

    draws: int = 1000
    tune: int = 1000
    target_accept: float = 0.9
    seed_name: str = "detection-pooling"

    @property
    def seed(self) -> int:
        """Deterministic integer seed derived from `seed_name`."""
        return sum(map(ord, self.seed_name))


def fit(
    cells: pl.DataFrame,
    blocks: pl.DataFrame,
    pooling: Pooling,
    settings: SamplerSettings | None = None,
    *,
    predictive: bool = True,
    seed_offset: int = 0,
) -> xr.DataTree:
    """Sample one pooling regime and attach log-likelihood and predictive draws."""
    pm = _import_bayes("pymc")
    cfg = settings if settings is not None else SamplerSettings()
    rng = np.random.default_rng(cfg.seed + seed_offset)
    model = build_model(cells, blocks, pooling)
    with model:
        idata = pm.sample(
            draws=cfg.draws,
            tune=cfg.tune,
            target_accept=cfg.target_accept,
            nuts_sampler=_nuts_sampler(),
            random_seed=rng,
            progressbar=False,
        )
        # nutpie ignores idata_kwargs; compute these explicitly for LOO and psense.
        pm.stats.compute_log_likelihood(idata, model=model, progressbar=False)
        pm.stats.compute_log_prior(idata, model=model, progressbar=False)
        if predictive:
            prior = pm.sample_prior_predictive(draws=500, random_seed=rng)
            idata.update(
                {k: v for k, v in prior.children.items() if k not in idata.children}
            )
            pm.sample_posterior_predictive(
                idata,
                random_seed=rng,
                progressbar=False,
                extend_inferencedata=True,
            )
    idata.attrs["pooling"] = pooling
    return idata


def prior_predictive(
    cells: pl.DataFrame,
    blocks: pl.DataFrame,
    pooling: Pooling = "partial",
    draws: int = 500,
    seed: int = sum(map(ord, "detection-pooling-prior")),
) -> xr.DataTree:
    """Draw from the full generative model before seeing data."""
    pm = _import_bayes("pymc")
    with build_model(cells, blocks, pooling):
        return pm.sample_prior_predictive(draws=draws, random_seed=seed)


# ---------------------------------------------------------------------------
# Posterior summaries
# ---------------------------------------------------------------------------


def _stacked(
    idata: xr.DataTree,
    var: str,
    group: str = "posterior",
) -> xr.DataArray:
    return idata[group][var].stack(sample=("chain", "draw"))


def _cell_probabilities_draws(
    idata: xr.DataTree,
    cells: pl.DataFrame,
    group: str = "posterior",
) -> np.ndarray:
    """Compute $P(\\text{yes})$ per draw and cell with shape `(chain, draw, cell)`."""
    theta = (
        idata[group]["theta"].transpose("chain", "draw", "block", "param").to_numpy()
    )
    b = cells["block_idx"].to_numpy()
    x = cells["Amplitude"].to_numpy()
    catch = cells["Catch"].to_numpy()
    th = theta[:, :, b, :]
    x0 = np.exp(th[..., 0])
    w = x0 * np.exp(th[..., 1])
    g = expit(th[..., 2])
    lam = expit(th[..., 3])
    detect = np.where(catch[None, None, :], 0.0, expit((x[None, None, :] - x0) / w))
    return np.asarray(g + (1.0 - g) * (1.0 - lam) * detect, dtype=float)


def cell_probabilities(
    idata: xr.DataTree,
    cells: pl.DataFrame,
    group: str = "posterior",
) -> np.ndarray:
    """Compute $P(\\text{yes})$ for every cell and posterior draw `(sample, cell)`."""
    p = _cell_probabilities_draws(idata, cells, group=group)
    return p.reshape(-1, p.shape[-1])


def curve_band(
    idata: xr.DataTree,
    block_idx: int,
    amplitudes: np.ndarray,
    prob: float = 0.94,
) -> pl.DataFrame:
    """Posterior predictive $P(\\text{yes})$ curve for one block over amplitudes."""
    grid = pl.DataFrame(
        {
            "block_idx": np.full(len(amplitudes), block_idx),
            "Amplitude": np.asarray(amplitudes, dtype=float),
            "Catch": np.zeros(len(amplitudes), dtype=bool),
        },
    )
    p = cell_probabilities(idata, grid)
    tail = (1.0 - prob) / 2.0
    return grid.select("Amplitude").with_columns(
        pl.Series("Mean", p.mean(axis=0)),
        pl.Series("Low", np.quantile(p, tail, axis=0)),
        pl.Series("High", np.quantile(p, 1.0 - tail, axis=0)),
    )


def heldout_lpd(
    idata: xr.DataTree,
    train_cells: pl.DataFrame,
    test_cells: pl.DataFrame,
) -> np.ndarray:
    """Pointwise log posterior predictive density of held-out counts, per cell.

    Uses the proper Bayesian predictive: log of the posterior *mean* likelihood.
    """
    p = cell_probabilities(idata, train_cells)
    n = test_cells["n"].to_numpy()
    y = test_cells["y"].to_numpy()
    ll = binom.logpmf(y[None, :], n[None, :], p)
    return logsumexp(ll, axis=0) - np.log(ll.shape[0])


@dataclass(frozen=True)
class TrialLoo:
    """Exact trial-level (Bernoulli) PSIS-LOO computed from a Binomial cell fit.

    Because the Binomial cell likelihood yields the same posterior as the
    underlying Bernoulli trials up to a data-only combinatorial constant,
    leaving out a single trial divides the likelihood by $p_c$ (for a "yes"
    trial) or $1 - p_c$ (for a "no" trial). Running PSIS once per active
    `(cell, outcome)` pair and weighting by trial counts recovers exact
    trial-level PSIS-LOO over all trials, with session-clustered standard
    errors across blocks.
    """

    elpd: float
    se: float
    p_loo: float
    max_pareto_k: float
    trials_pareto_k_over_0_7: int
    n_trials: int
    elpd_block: np.ndarray
    elpd_outcome: np.ndarray
    outcome_counts: np.ndarray
    pareto_k: np.ndarray


def trial_loo(idata: xr.DataTree, cells: pl.DataFrame) -> TrialLoo:
    """Compute exact leave-one-trial-out PSIS-LOO with block-clustered SE."""
    azs = _import_bayes("arviz_stats")
    xr = _import_bayes("xarray")

    y = cells["y"].to_numpy().astype(np.int64)
    n = cells["n"].to_numpy().astype(np.int64)
    n_miss = n - y
    b_idx = cells["block_idx"].to_numpy().astype(np.int64)
    n_blocks = int(idata["posterior"].sizes["block"])

    counts = np.concatenate([y, n_miss])
    active = counts > 0
    active_counts = counts[active]
    active_blocks = np.concatenate([b_idx, b_idx])[active]
    n_trials = int(active_counts.sum())
    if n_trials == 0:
        msg = "cells contains zero trials"
        raise ValueError(msg)

    p = np.clip(_cell_probabilities_draws(idata, cells), _PROB_EPS, 1.0 - _PROB_EPS)
    ll_active = np.concatenate([np.log(p), np.log1p(-p)], axis=2)[:, :, active]

    dummy = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset({"theta": idata["posterior"]["theta"]}),
            "log_likelihood": xr.Dataset(
                {"trial": (("chain", "draw", "obs"), ll_active)}
            ),
        },
    )
    with warnings.catch_warnings():
        # Pareto-k counts and maxima are surfaced directly on TrialLoo.
        warnings.simplefilter("ignore", UserWarning)
        loo = azs.loo(dummy, var_name="trial", pointwise=True)

    elpd_u = np.asarray(loo.elpd_i.values, dtype=float)
    k_u = np.asarray(loo.pareto_k.values, dtype=float)
    n_samples = ll_active.shape[0] * ll_active.shape[1]
    lppd_u = logsumexp(ll_active.reshape(n_samples, -1), axis=0) - np.log(n_samples)
    p_loo_u = lppd_u - elpd_u

    elpd_block = np.bincount(
        active_blocks,
        weights=active_counts * elpd_u,
        minlength=n_blocks,
    )
    se = float(elpd_block.std(ddof=1) * np.sqrt(n_blocks)) if n_blocks > 1 else 0.0
    return TrialLoo(
        elpd=float(elpd_block.sum()),
        se=se,
        p_loo=float(np.sum(active_counts * p_loo_u)),
        max_pareto_k=float(k_u.max()),
        trials_pareto_k_over_0_7=int(np.sum(active_counts[k_u > _PARETO_K_THRESHOLD])),
        n_trials=n_trials,
        elpd_block=elpd_block,
        elpd_outcome=elpd_u,
        outcome_counts=active_counts,
        pareto_k=k_u,
    )


def _stacking_weights(loos: Mapping[str, TrialLoo]) -> dict[str, float]:
    """Trial-weighted Bayesian stacking weights (Yao et al., 2018)."""
    names = list(loos)
    k_models = len(names)
    if k_models == 1:
        return {names[0]: 1.0}

    counts = loos[names[0]].outcome_counts.astype(float)
    for name in names[1:]:
        if not np.array_equal(loos[name].outcome_counts, loos[names[0]].outcome_counts):
            msg = "All TrialLoo objects must be computed on identical cells"
            raise ValueError(msg)

    mat = np.column_stack([loos[name].elpd_outcome for name in names])
    exp_lpd = np.exp(mat - mat.max(axis=1, keepdims=True))

    def _neg_obj_and_grad(w: np.ndarray) -> tuple[float, np.ndarray]:
        mix = np.maximum(exp_lpd @ w, 1e-300)
        val = -float(np.sum(counts * np.log(mix)))
        grad = -((counts / mix) @ exp_lpd)
        return val, grad

    res = minimize(
        _neg_obj_and_grad,
        np.full(k_models, 1.0 / k_models),
        jac=True,
        method="SLSQP",
        bounds=[(0.0, 1.0)] * k_models,
        constraints={
            "type": "eq",
            "fun": lambda w: float(np.sum(w) - 1.0),
            "jac": lambda _w: np.ones(k_models),
        },
        options={"ftol": 1e-12, "maxiter": 500},
    )
    w = np.clip(np.asarray(res.x, dtype=float), 0.0, 1.0)
    w /= w.sum()
    return dict(zip(names, w.tolist(), strict=True))


def compare_trial_loo(loos: Mapping[str, TrialLoo]) -> pl.DataFrame:
    """Rank models by trial-level PSIS-LOO with session-clustered SE and stacking."""
    if not loos:
        msg = "loos must contain at least one model"
        raise ValueError(msg)
    weights = _stacking_weights(loos)
    ranked = sorted(loos, key=lambda name: loos[name].elpd, reverse=True)
    best = loos[ranked[0]]
    n_blocks = len(best.elpd_block)

    rows = []
    for rank, name in enumerate(ranked):
        item = loos[name]
        if rank == 0:
            elpd_diff = 0.0
            dse = 0.0
        else:
            diff_b = item.elpd_block - best.elpd_block
            elpd_diff = float(diff_b.sum())
            dse = float(diff_b.std(ddof=1) * np.sqrt(n_blocks)) if n_blocks > 1 else 0.0
        rows.append(
            {
                "Model": name,
                "rank": rank,
                "elpd": item.elpd,
                "se": item.se,
                "p": item.p_loo,
                "elpd_diff": elpd_diff,
                "dse": dse,
                "weight": weights[name],
                "max_pareto_k": item.max_pareto_k,
                "trials_pareto_k_over_0.7": item.trials_pareto_k_over_0_7,
            }
        )
    return pl.DataFrame(rows)


def block_summary(
    idata: xr.DataTree,
    blocks: pl.DataFrame,
    hdi_prob: float = 0.94,
) -> pl.DataFrame:
    """Posterior mean, sd, and HDI of each block's curve parameters."""
    azs = _import_bayes("arviz_stats")
    posterior = idata["posterior"].to_dataset()
    rows: list[pl.DataFrame] = []
    for var in ("threshold", "spread", "guess", "lapse"):
        da = posterior[var]
        interval = azs.hdi(da, prob=hdi_prob)
        lo = interval.sel(ci_bound="lower").values
        hi = interval.sel(ci_bound="upper").values
        rows.append(
            pl.DataFrame(
                {
                    "block_idx": np.arange(da.sizes["block"]),
                    "Parameter": var,
                    "Mean": np.asarray(da.mean(("chain", "draw"))),
                    "SD": np.asarray(da.std(("chain", "draw"))),
                    "Low": lo,
                    "High": hi,
                },
            ),
        )
    return pl.concat(rows).join(
        blocks.select(
            [
                "block_idx",
                "Label",
                "Group",
                "Subject",
                "Date",
                "Duration",
                "Electrode",
                "n_stim",
                "n_catch",
            ],
        ),
        on="block_idx",
    )


# ---------------------------------------------------------------------------
# Experiments that test whether pooling helps
# ---------------------------------------------------------------------------


def simulate_from_posterior(
    idata: xr.DataTree,
    cells: pl.DataFrame,
    rng: np.random.Generator,
) -> tuple[pl.DataFrame, np.ndarray]:
    """Simulate a replicate experiment from one joint posterior draw.

    Keeps the real design (blocks, amplitudes, trial counts). Returns the
    simulated cells and the true `theta` `(block, param)` that generated them.
    """
    xr = _import_bayes("xarray")
    theta = _stacked(idata, "theta").transpose("sample", "block", "param").values
    pick = int(rng.integers(theta.shape[0]))
    truth = theta[pick]
    one = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), truth[None, None])}
            )
        },
    )
    p = cell_probabilities(one, cells)[0]
    y = rng.binomial(cells["n"].to_numpy(), p)
    return cells.with_columns(pl.Series("y", y)), truth


def recovery_table[K: str](
    fits: Mapping[K, xr.DataTree],
    truth: np.ndarray,
    blocks: pl.DataFrame,
    hdi_prob: float = 0.94,
) -> pl.DataFrame:
    """Per-block error and interval coverage of each fit against the known truth."""
    azs = _import_bayes("arviz_stats")
    out = []
    for name, idata in fits.items():
        theta = idata["posterior"].to_dataset()["theta"]
        mean = np.asarray(theta.mean(("chain", "draw")))
        interval = azs.hdi(theta, prob=hdi_prob)
        lo = interval.sel(ci_bound="lower").values
        hi = interval.sel(ci_bound="upper").values
        for k, param in enumerate(PARAMS):
            out.append(
                pl.DataFrame(
                    {
                        "Model": str(name),
                        "block_idx": np.arange(len(blocks)),
                        "Parameter": param,
                        "Truth": truth[:, k],
                        "Estimate": mean[:, k],
                        "Error": mean[:, k] - truth[:, k],
                        "Covered": (truth[:, k] >= lo[:, k])
                        & (truth[:, k] <= hi[:, k]),
                        "Width": hi[:, k] - lo[:, k],
                    },
                ),
            )
    return pl.concat(out).join(
        blocks.select(["block_idx", "Subject", "n_stim", "Label"]),
        on="block_idx",
    )


@dataclass
class StudyConfig:
    """Configuration for [`run_study`][psychoanalyze.analysis.pooling.run_study]."""

    out_dir: Path
    settings: SamplerSettings = field(default_factory=SamplerSettings)
    train_fractions: tuple[float, ...] = (0.1, 0.25, 0.5)
    poolings: tuple[Pooling, ...] = POOLINGS


def _default_log(msg: str) -> None:
    sys.stdout.write(f"{msg}\n")
    sys.stdout.flush()


def run_study(
    config: StudyConfig,
    log: Callable[[str], Any] = _default_log,
    stages: tuple[Stage, ...] = STAGES,
) -> None:
    """Fit all regimes on the full data, thinned splits, and a simulated replicate.

    Every artifact lands in `config.out_dir` and is skipped if it already
    exists, so an interrupted run resumes where it stopped. `full` and `thin`
    are independent and can run in separate processes; `sim` needs the
    full-data hierarchical fit.
    """
    xr = _import_bayes("xarray")
    out = Path(config.out_dir)
    (out / "fits").mkdir(parents=True, exist_ok=True)
    cells, blocks = detection.load_detection_cells()
    cells.write_parquet(out / "cells.parquet")
    blocks.write_parquet(out / "blocks.parquet")
    log(
        f"data: {len(blocks)} blocks, {len(cells)} cells, "
        f"{int(cells['n'].sum())} trials",
    )

    def fitted(path: Path, make: Callable[[], xr.DataTree]) -> xr.DataTree:
        if path.exists():
            return xr.open_datatree(path)
        log(f"fit: {path.stem}")
        idata = make()
        idata.to_netcdf(path)
        log(f"saved: {path.stem}")
        return idata

    if "full" in stages:
        _full_stage(config, cells, blocks, fitted)
    if "thin" in stages:
        _thin_stage(config, cells, blocks, fitted)
    if "sim" in stages:
        _sim_stage(config, cells, blocks, fitted)
    log("done")


def _full_stage(
    config: StudyConfig,
    cells: pl.DataFrame,
    blocks: pl.DataFrame,
    fitted: Callable[[Path, Callable[[], xr.DataTree]], xr.DataTree],
) -> None:
    """Full data: trial-level LOO comparison, diagnostics, shrinkage summaries."""
    azs = _import_bayes("arviz_stats")
    out = Path(config.out_dir)
    full = {
        p: fitted(
            out / "fits" / f"full-{p}.nc",
            lambda p=p: fit(cells, blocks, p, config.settings),
        )
        for p in config.poolings
    }
    loo = {POOLING_LABELS[p]: trial_loo(full[p], cells) for p in config.poolings}
    compare_trial_loo(loo).write_csv(out / "loo_compare.csv")
    diag = {}
    for p, idata in full.items():
        posterior = idata["posterior"].to_dataset()
        sample_stats = idata["sample_stats"].to_dataset()
        var_names = [
            v
            for v in ("mu_pop", "tau_group", "group_mean", "sigma_session", "theta")
            if v in posterior
        ]
        post = posterior[var_names]
        block_rhat = azs.rhat(posterior["theta"]).max("param")
        item = loo[POOLING_LABELS[p]]
        diag[p] = {
            "divergences": int(np.asarray(sample_stats["diverging"]).sum()),
            "max_rhat": float(azs.rhat(post).to_array().max()),
            "min_ess_bulk": float(azs.ess(post).to_array().min()),
            "blocks_rhat_over_1.01": int((block_rhat > _RHAT_THRESHOLD).sum()),
            "max_pareto_k": item.max_pareto_k,
            "trials_pareto_k_over_0.7": item.trials_pareto_k_over_0_7,
        }
    (out / "diagnostics.json").write_text(json.dumps(diag, indent=2), encoding="utf-8")
    pl.concat(
        [
            block_summary(full[p], blocks).with_columns(pl.lit(p).alias("Model"))
            for p in config.poolings
        ],
    ).write_parquet(out / "block_summary.parquet")


def _thin_stage(
    config: StudyConfig,
    cells: pl.DataFrame,
    blocks: pl.DataFrame,
    fitted: Callable[[Path, Callable[[], xr.DataTree]], xr.DataTree],
) -> None:
    """Held-out trials at increasing training fractions."""
    out = Path(config.out_dir)
    rows = []
    for frac in config.train_fractions:
        split_rng = np.random.default_rng(config.settings.seed + int(frac * 1000))
        train, test = detection.thin_cells(cells, frac, split_rng)
        for p in config.poolings:
            idata = fitted(
                out / "fits" / f"thin{int(frac * 100):02d}-{p}.nc",
                lambda p=p, train=train: fit(
                    train,
                    blocks,
                    p,
                    config.settings,
                    predictive=False,
                ),
            )
            lpd = heldout_lpd(idata, train, test)
            rows.append(
                pl.DataFrame(
                    {
                        "train_fraction": frac,
                        "Model": p,
                        "cell_idx": cells["cell_idx"],
                        "block_idx": cells["block_idx"],
                        "n_test": test["n"],
                        "lpd": lpd,
                    },
                ),
            )
    pl.concat(rows).write_parquet(out / "heldout_lpd.parquet")


def _sim_stage(
    config: StudyConfig,
    cells: pl.DataFrame,
    blocks: pl.DataFrame,
    fitted: Callable[[Path, Callable[[], xr.DataTree]], xr.DataTree],
) -> None:
    """Fake data from the fitted hierarchical model: does pooling recover truth?"""
    xr = _import_bayes("xarray")
    out = Path(config.out_dir)
    source = out / "fits" / "full-partial.nc"
    if not source.exists():
        msg = f"{source} is missing; run the 'full' stage first"
        raise FileNotFoundError(msg)
    sim_rng = np.random.default_rng(config.settings.seed + 7)
    sim_cells, truth = simulate_from_posterior(xr.open_datatree(source), cells, sim_rng)
    np.save(out / "sim_truth.npy", truth)
    sim_cells.write_parquet(out / "sim_cells.parquet")
    sim_fits = {
        p: fitted(
            out / "fits" / f"sim-{p}.nc",
            lambda p=p: fit(
                sim_cells,
                blocks,
                p,
                config.settings,
                predictive=False,
                seed_offset=7,
            ),
        )
        for p in config.poolings
    }
    recovery_table(sim_fits, truth, blocks).write_parquet(out / "recovery.parquet")


def main() -> None:
    """CLI entry point for `python -m psychoanalyze.analysis.pooling`."""
    summary = (__doc__ or "").splitlines()[0]
    parser = argparse.ArgumentParser(description=summary)
    parser.add_argument("--out", type=Path, default=Path("results/detection_pooling"))
    parser.add_argument("--draws", type=int, default=1000)
    parser.add_argument("--tune", type=int, default=1000)
    parser.add_argument(
        "--stage",
        choices=[*STAGES, "all"],
        action="append",
        default=None,
    )
    args = parser.parse_args()
    stages = STAGES if not args.stage or "all" in args.stage else tuple(args.stage)
    run_study(
        StudyConfig(
            out_dir=args.out,
            settings=SamplerSettings(draws=args.draws, tune=args.tune),
        ),
        stages=stages,
    )


__all__ = [
    "GROUP_SD_SCALE",
    "NOPOOL_SD",
    "PARAMS",
    "POOLINGS",
    "POOLING_LABELS",
    "PRIOR_CENTER",
    "PRIOR_CENTER_SD",
    "SESSION_SD_SCALE",
    "STAGES",
    "Pooling",
    "SamplerSettings",
    "Stage",
    "StudyConfig",
    "TrialLoo",
    "block_summary",
    "build_model",
    "cell_probabilities",
    "compare_trial_loo",
    "curve_band",
    "fit",
    "heldout_lpd",
    "main",
    "prior_predictive",
    "recovery_table",
    "run_study",
    "simulate_from_posterior",
    "trial_loo",
]


if __name__ == "__main__":
    main()
