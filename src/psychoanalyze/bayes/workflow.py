"""The Bayesian workflow for psychometric models.

[`BayesFit`][psychoanalyze.bayes.workflow.BayesFit] walks through the steps of
Gelman et al.'s *Bayesian workflow* (2020):

1. specify priors and structure ([`ModelSpec`][psychoanalyze.bayes.spec.ModelSpec]),
2. check the priors against plausible data (prior predictive),
3. sample the posterior with NUTS,
4. diagnose the sampler (divergences, R-hat, ESS, tree depth, BFMI),
5. check the fit against the data (posterior predictive, Bayesian p-values),
6. compare alternative models (LOO, WAIC), and
7. check sensitivity to the priors.
"""

from __future__ import annotations

import importlib.util
import math
import warnings
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Literal, Self

import numpy as np
import polars as pl
from scipy import special

from psychoanalyze.bayes.model import Design, build
from psychoanalyze.bayes.spec import ModelSpec, Priors
from psychoanalyze.data.blocks import key_columns
from psychoanalyze.schemas import HIT_RATE, INTENSITY, N_TRIALS

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    import xarray as xr
    from numpy.typing import ArrayLike, NDArray

    from psychoanalyze.bayes.priors import Beta
    from psychoanalyze.bayes.spec import Likelihood, Pooling, Rates, Slope
    from psychoanalyze.fitting import FitResult
    from psychoanalyze.schemas import FrameLike

Sampler = Literal["auto", "nutpie", "pymc"]

MIN_TRIALS = 50
"""Below this many trials the fit warns that priors will dominate."""

BLOCK_PARAMETERS = ("x0", "k", "gamma", "lam", "threshold", "intercept")


@dataclass(frozen=True)
class Diagnostics:
    """Convergence diagnostics with actionable warnings.

    Attributes:
        table: R-hat, effective sample sizes, and Monte Carlo errors per
            parameter.
        divergences: Number of divergent transitions.
        treedepth_hits: Draws that hit the maximum tree depth.
        bfmi: Bayesian fraction of missing information per chain.
        warnings: Problems found, each with a remedy.
    """

    table: pl.DataFrame
    divergences: int
    treedepth_hits: int
    bfmi: list[float]
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Whether no problems were found."""
        return not self.warnings


def _sampler(choice: Sampler) -> Literal["nutpie", "pymc"]:
    """The NUTS implementation: nutpie for `auto` when it imports, else PyMC's.

    Installed is not enough: inside a marimo notebook, nutpie's import of
    ArviZ runs marimo's ArviZ formatter, which needs matplotlib and fails
    without it.
    """
    if choice != "auto":
        return choice
    try:
        import nutpie  # noqa: F401, PLC0415
    except ImportError:
        return "pymc"
    return "nutpie"


def _require_pymc() -> None:
    if importlib.util.find_spec("pymc") is None:  # pragma: no cover - depends on extras
        msg = (
            "Bayesian models need the `bayes` extra: pip install 'psychoanalyze[bayes]'"
        )
        raise ImportError(msg)


class BayesFit:
    """A Bayesian psychometric model and its samples.

    Create one with [`model`][psychoanalyze.bayes.workflow.model] (unsampled) or
    [`fit`][psychoanalyze.bayes.workflow.fit] (sampled). Sampling methods
    return the fit itself, so steps chain:

    ```python
    result = (
        bayes.model(trials)
        .sample_prior_predictive()
        .sample()
        .sample_posterior_predictive()
    )
    ```

    Attributes:
        spec: The model specification (with resolved default priors).
        design: Data arrays and block labels.
        model: The underlying `pymc.Model`.
        posterior: Posterior samples (an `xarray.DataTree`), once sampled.
        prior: Prior and prior predictive samples, once drawn.
        predictive: Posterior predictive samples, once drawn.
        notes: Warnings raised while building or sampling.
    """

    def __init__(self, model: Any, design: Design, spec: ModelSpec) -> None:  # noqa: ANN401
        """Wrap a built model."""
        self.model = model
        self.design = design
        self.spec = spec
        self.posterior: xr.DataTree | None = None
        self.prior: xr.DataTree | None = None
        self.predictive: xr.DataTree | None = None
        self.notes: list[str] = []
        self.sampler_settings: dict[str, Any] = {}

    def __repr__(self) -> str:
        """Short summary."""
        state = "sampled" if self.posterior is not None else "unsampled"
        return (
            f"BayesFit({self.spec.label()}, blocks={len(self.design.block_labels)}, "
            f"trials={self.design.n_trials}, {state})"
        )

    @property
    def keys(self) -> list[str]:
        """Hierarchy keys identifying blocks."""
        return self.design.keys

    def sample_prior_predictive(
        self, draws: int = 500, seed: int | None = None
    ) -> Self:
        """Draw parameters and data from the priors alone."""
        import pymc as pm  # noqa: PLC0415

        with self.model:
            self.prior = pm.sample_prior_predictive(draws=draws, random_seed=seed)
        return self

    def sample(
        self,
        draws: int = 1000,
        tune: int = 1000,
        chains: int = 4,
        target_accept: float = 0.95,
        *,
        sampler: Sampler = "auto",
        seed: int | None = None,
        progressbar: bool = False,
    ) -> Self:
        """Sample the posterior with NUTS (via nutpie when installed).

        Args:
            draws: Draws per chain after tuning.
            tune: Tuning (warm-up) iterations per chain.
            chains: Number of chains.
            target_accept: Target acceptance rate; raise it toward 0.99 when
                divergences appear.
            sampler: `nutpie` (fast, compiled), `pymc`, or `auto`.
            seed: Random seed.
            progressbar: Show a progress bar.
        """
        import pymc as pm  # noqa: PLC0415
        from pymc.stats import compute_log_likelihood  # noqa: PLC0415

        backend = _sampler(sampler)
        self.sampler_settings = {
            "draws": draws,
            "tune": tune,
            "chains": chains,
            "target_accept": target_accept,
            "sampler": backend,
            "seed": seed,
        }
        with self.model, warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            posterior = pm.sample(
                draws=draws,
                tune=tune,
                chains=chains,
                cores=1,
                target_accept=target_accept,
                nuts_sampler=backend,
                random_seed=seed,
                progressbar=progressbar,
            )
            # Pointwise log-likelihood for LOO and WAIC.
            self.posterior = compute_log_likelihood(
                posterior, model=self.model, progressbar=False
            )
        return self

    def sample_posterior_predictive(self, seed: int | None = None) -> Self:
        """Simulate replicated data from the posterior."""
        import pymc as pm  # noqa: PLC0415

        posterior = self._require_posterior()
        with self.model:
            self.predictive = pm.sample_posterior_predictive(
                posterior, random_seed=seed, progressbar=False
            )
        return self

    def _require_posterior(self) -> xr.DataTree:
        if self.posterior is None:
            msg = "sample the posterior first (call .sample())"
            raise RuntimeError(msg)
        return self.posterior

    def _group(self, group: str) -> xr.Dataset:
        if group == "posterior":
            return self._require_posterior()["posterior"].to_dataset()
        if group == "prior":
            if self.prior is None:
                msg = "draw prior samples first (call .sample_prior_predictive())"
                raise RuntimeError(msg)
            return self.prior["prior"].to_dataset()
        msg = f"unknown group {group!r}"
        raise ValueError(msg)

    def block_draws(self, name: str, group: str = "posterior") -> NDArray[np.float64]:
        """Draws of a block parameter as an array of shape (samples, blocks).

        Fixed parameters (such as a fixed guess rate) are broadcast.
        """
        ds = self._group(group)
        n_blocks = len(self.design.block_labels)
        sample_dims = [d for d in ("chain", "draw") if d in ds.dims]
        n_samples = int(np.prod([ds.sizes[d] for d in sample_dims]))
        if name not in ds:
            fixed = getattr(self.spec.priors, name)
            return np.full((n_samples, n_blocks), float(fixed))
        values = ds[name].stack(sample=sample_dims).transpose("sample", ...).to_numpy()
        if values.ndim == 1:
            return np.repeat(values[:, None], n_blocks, axis=1)
        return values

    def _psi(
        self, x: NDArray[np.float64], block_idx: NDArray[np.int64], group: str
    ) -> NDArray[np.float64]:
        """Psychometric probabilities, shape (samples, len(x))."""
        link = self.spec.link_()
        x0 = self.block_draws("x0", group)[:, block_idx]
        k = self.block_draws("k", group)[:, block_idx]
        gamma = self.block_draws("gamma", group)[:, block_idx]
        lam = self.block_draws("lam", group)[:, block_idx]
        t = link.transform(x)[None, :]
        z = k * (t - link.transform(x0)) + link.offset
        return gamma + (1 - gamma - lam) * link.cdf(z)

    def draws(
        self,
        var_names: Sequence[str] = ("x0", "k", "gamma", "lam"),
        group: str = "posterior",
    ) -> pl.DataFrame:
        """Draws in long format: `chain`, `draw`, `parameter`, `block`, `value`.

        Population-level parameters have a null `block`.
        """
        ds = self._group(group)
        frames = []
        for name in var_names:
            if name not in ds:
                continue
            da = ds[name]
            df = pl.from_pandas(da.to_dataframe(name=name).reset_index())
            block = (
                pl.col("block").cast(pl.String)
                if "block" in df.columns
                else (
                    pl.col("subject").cast(pl.String)
                    if "subject" in df.columns
                    else pl.lit(None, pl.String)
                )
            )
            frames.append(
                df.select(
                    pl.col("chain").cast(pl.Int64)
                    if "chain" in df.columns
                    else pl.lit(0).alias("chain"),
                    pl.col("draw").cast(pl.Int64),
                    pl.lit(name).alias("parameter"),
                    block.alias("block"),
                    pl.col(name).cast(pl.Float64).alias("value"),
                )
            )
        return pl.concat(frames) if frames else pl.DataFrame()

    def summary(
        self,
        var_names: Sequence[str] | None = None,
        *,
        prob: float = 0.95,
    ) -> pl.DataFrame:
        """Posterior summary: mean, sd, equal-tailed interval, ESS, and R-hat.

        Columns: `parameter`, `mean`, `sd`, `{lo}%`, `{hi}%` (e.g. `2.5%` and
        `97.5%`), `ess_bulk`, `ess_tail`, `r_hat`, and `mcse_mean`.
        """
        import arviz_stats as azs  # noqa: PLC0415

        posterior = self._require_posterior()
        names = list(var_names) if var_names is not None else self._summary_vars()
        table = azs.summary(
            posterior, var_names=names, ci_prob=prob, ci_kind="eti", round_to="none"
        )
        frame = pl.from_pandas(table.reset_index()).rename({"index": "parameter"})
        lo, hi = 50 * (1 - prob), 50 * (1 + prob)
        bounds = [c for c in frame.columns if c.endswith(("_lb", "_ub"))]
        if len(bounds) != len(("lower", "upper")):
            return frame
        return frame.rename({bounds[0]: f"{lo:g}%", bounds[1]: f"{hi:g}%"})

    def _summary_vars(self) -> list[str]:
        ds = self._group("posterior")
        wanted = [
            "mu_x0",
            "sigma_x0",
            "sigma_x0_subject",
            "x0_subject",
            "mu_k",
            "sigma_log_k",
            "x0",
            "k",
            "gamma",
            "lam",
            "kappa",
        ]
        return [name for name in wanted if name in ds]

    def params(self, *, prob: float = 0.95) -> pl.DataFrame:
        """Per-block posterior summaries shaped like maximum-likelihood fits.

        Columns match [`FitResult.params`][psychoanalyze.fitting.FitResult]: keys,
        `x0`, `k`, `gamma`, `lambda`, `threshold`, `intercept`, `slope`,
        `n trials`, `link`, and for each parameter `{name}_sd`,
        `{name}_ci_low`, and `{name}_ci_high` (equal-tailed credible
        intervals). Point estimates are posterior means.
        """
        alpha = (1 - prob) / 2
        table = (
            self.design.blocks.select(self.design.keys)
            if self.design.keys
            else pl.DataFrame({"_": [0] * len(self.design.block_labels)})
        )
        columns: dict[str, Any] = {}
        for name in BLOCK_PARAMETERS:
            out = "lambda" if name == "lam" else name
            draws = self.block_draws(name)
            columns[out] = draws.mean(axis=0)
            columns[f"{out}_sd"] = draws.std(axis=0)
            columns[f"{out}_ci_low"] = np.quantile(draws, alpha, axis=0)
            columns[f"{out}_ci_high"] = np.quantile(draws, 1 - alpha, axis=0)
        trials = np.bincount(self.design.block_idx, weights=self.design.n).astype(
            np.int64
        )
        frame = table.with_columns(pl.Series(k, v) for k, v in columns.items())
        return frame.drop("_", strict=False).with_columns(
            pl.col("k").alias("slope"),
            pl.Series(N_TRIALS, trials),
            pl.lit(self.spec.link_().name).alias("link"),
        )

    def psychometrics(self) -> dict[tuple[Any, ...], Any]:
        """Posterior-mean psychometric functions keyed by block key tuples."""
        from psychoanalyze.psychometric import Psychometric  # noqa: PLC0415

        out = {}
        for row in self.params().iter_rows(named=True):
            key = tuple(row[k] for k in self.design.keys)
            gamma, lam = row["gamma"], row["lambda"]
            out[key] = Psychometric(
                x0=row["x0"], k=row["k"], gamma=gamma, lam=lam, link=self.spec.link
            )
        return out

    def curves(
        self,
        x: ArrayLike | None = None,
        *,
        prob: float = 0.9,
        n: int = 120,
        group: str = "posterior",
    ) -> pl.DataFrame:
        """Posterior (or prior) mean curves with equal-tailed credible bands.

        Returns:
            Keys, `Intensity`, `psi` (mean), `lower`, and `upper`.
        """
        grid = self._grid(x, n)
        alpha = (1 - prob) / 2
        frames = []
        for b, row in enumerate(self.design.blocks.iter_rows(named=True)):
            psi = self._psi(grid, np.full(grid.size, b), group)
            frame = pl.DataFrame(
                {
                    INTENSITY: grid,
                    "psi": psi.mean(axis=0),
                    "lower": np.quantile(psi, alpha, axis=0),
                    "upper": np.quantile(psi, 1 - alpha, axis=0),
                }
            )
            frames.append(frame.with_columns(self._keys(row)))
        return pl.concat(frames).select(
            [*self.design.keys, INTENSITY, "psi", "lower", "upper"]
        )

    def _keys(self, row: dict[str, Any]) -> list[pl.Expr]:
        keys = self.design.keys
        return key_columns(keys, [row[k] for k in keys], self.design.blocks.schema)

    def _grid(self, x: ArrayLike | None, n: int) -> NDArray[np.float64]:
        if x is not None:
            return np.asarray(x, dtype=float)
        xs = self.design.points.get_column(INTENSITY).to_numpy().astype(float)
        lo, hi = float(xs.min()), float(xs.max())
        if self.spec.link_().log_x and lo > 0:
            return np.geomspace(lo / 1.1, hi * 1.1, n)
        pad = 0.05 * (hi - lo if hi > lo else 1.0)
        return np.linspace(lo - pad, hi + pad, n)

    def prior_curves(
        self, n_draws: int = 50, x: ArrayLike | None = None, n: int = 80
    ) -> pl.DataFrame:
        """Individual prior predictive curves for a spaghetti plot.

        Returns:
            Keys, `draw`, `Intensity`, and `psi`.
        """
        grid = self._grid(x, n)
        frames = []
        for b, row in enumerate(self.design.blocks.iter_rows(named=True)):
            psi = self._psi(grid, np.full(grid.size, b), "prior")[:n_draws]
            draws = np.repeat(np.arange(psi.shape[0]), grid.size)
            frame = pl.DataFrame(
                {
                    "draw": draws,
                    INTENSITY: np.tile(grid, psi.shape[0]),
                    "psi": psi.ravel(),
                }
            )
            frames.append(frame.with_columns(self._keys(row)))
        return pl.concat(frames)

    def _replicated(self) -> NDArray[np.float64]:
        if self.predictive is None:
            msg = (
                "draw posterior predictive samples first "
                "(call .sample_posterior_predictive())"
            )
            raise RuntimeError(msg)
        da = self.predictive["posterior_predictive"]["hits"]
        return (
            da.stack(sample=("chain", "draw"))
            .transpose("sample", ...)
            .to_numpy()
            .astype(float)
        )

    def ppc(self, *, prob: float = 0.9) -> pl.DataFrame:
        """Observed hit rates beside posterior predictive intervals.

        Returns:
            The points with `pp_mean`, `pp_low`, `pp_high` (replicated hit
            rates) and `covered` (whether the observed rate falls inside).
        """
        replicated = self._replicated() / self.design.n[None, :]
        alpha = (1 - prob) / 2
        low = np.quantile(replicated, alpha, axis=0)
        high = np.quantile(replicated, 1 - alpha, axis=0)
        observed = self.design.hits / self.design.n
        return self.design.points.with_columns(
            pl.Series(HIT_RATE, observed),
            pl.Series("pp_mean", replicated.mean(axis=0)),
            pl.Series("pp_low", low),
            pl.Series("pp_high", high),
            pl.Series("covered", (observed >= low) & (observed <= high)),
        )

    def ppc_pvalues(self) -> pl.DataFrame:
        """Posterior predictive p-values for chi-square and deviance discrepancies.

        Values near 0 or 1 signal misfit: the check is marked `PASS` when the
        p-value lies between 0.05 and 0.95.
        """
        replicated = self._replicated()
        x = self.design.points.get_column(INTENSITY).to_numpy().astype(float)
        p = np.clip(self._psi(x, self.design.block_idx, "posterior"), 1e-9, 1 - 1e-9)
        n = self.design.n[None, :].astype(float)
        observed = self.design.hits[None, :].astype(float)
        p = p[: replicated.shape[0]]

        def chi_square(y: NDArray[np.float64]) -> NDArray[np.float64]:
            return (((y - n * p) ** 2) / (n * p * (1 - p))).sum(axis=1)

        def deviance(y: NDArray[np.float64]) -> NDArray[np.float64]:
            with np.errstate(divide="ignore", invalid="ignore"):
                first = np.where(y > 0, y * np.log(y / (n * p)), 0.0)
                second = np.where(
                    n - y > 0, (n - y) * np.log((n - y) / (n * (1 - p))), 0.0
                )
            return 2 * (first + second).sum(axis=1)

        rows = []
        for name, stat in (("chi-square", chi_square), ("deviance", deviance)):
            obs_stat = stat(np.broadcast_to(observed, replicated.shape))
            rep_stat = stat(replicated)
            value = float(np.mean(rep_stat >= obs_stat))
            rows.append(
                {
                    "statistic": name,
                    "observed": float(obs_stat.mean()),
                    "replicated": float(rep_stat.mean()),
                    "p_value": value,
                    "verdict": "PASS" if 0.05 < value < 0.95 else "FAIL",  # noqa: PLR2004
                }
            )
        return pl.DataFrame(rows)

    def diagnose(self, *, max_rhat: float = 1.01, min_ess: float = 400) -> Diagnostics:
        """Check convergence and explain any problems.

        Args:
            max_rhat: Largest acceptable R-hat.
            min_ess: Smallest acceptable bulk and tail effective sample size.
        """
        posterior = self._require_posterior()
        table = self.summary()
        stats = posterior["sample_stats"].to_dataset()
        divergences = int(stats["diverging"].sum()) if "diverging" in stats else 0
        depth_hits = 0
        if "reached_max_treedepth" in stats:
            depth_hits = int(stats["reached_max_treedepth"].sum())
        bfmi = _bfmi(stats)
        notes = []
        if divergences:
            notes.append(
                f"{divergences} divergent transitions: raise target_accept (e.g. 0.99) "
                "or use the non-centered parameterization"
            )
        high_rhat = table.filter(pl.col("r_hat") > max_rhat)
        if high_rhat.height:
            names = ", ".join(high_rhat.get_column("parameter").to_list()[:6])
            notes.append(f"R-hat above {max_rhat} for {names}: increase draws and tune")
        low_ess = table.filter(
            (pl.col("ess_bulk") < min_ess) | (pl.col("ess_tail") < min_ess)
        )
        if low_ess.height:
            names = ", ".join(low_ess.get_column("parameter").to_list()[:6])
            notes.append(
                f"effective sample size below {min_ess:g} for {names}: run more draws "
                "or more chains"
            )
        if depth_hits:
            notes.append(
                f"{depth_hits} draws hit the maximum tree depth: reparameterize"
            )
        low_bfmi = [round(v, 2) for v in bfmi if v < 0.3]  # noqa: PLR2004
        if low_bfmi:
            notes.append(
                f"low energy BFMI {low_bfmi}: the posterior may be poorly explored"
            )
        return Diagnostics(
            table=table.select(
                "parameter",
                *[
                    c
                    for c in ("ess_bulk", "ess_tail", "r_hat", "mcse_mean")
                    if c in table.columns
                ],
            ),
            divergences=divergences,
            treedepth_hits=depth_hits,
            bfmi=bfmi,
            warnings=notes,
        )

    def loo(self) -> Any:  # noqa: ANN401
        """Pareto-smoothed importance-sampling leave-one-out cross-validation."""
        import arviz_stats as azs  # noqa: PLC0415

        return azs.loo(self._require_posterior())

    def waic(self) -> dict[str, float]:
        """Widely applicable information criterion from the pointwise log-likelihood."""
        posterior = self._require_posterior()
        ll = posterior["log_likelihood"]["hits"]
        values = ll.stack(sample=("chain", "draw")).transpose("sample", ...).to_numpy()
        lppd_i = special.logsumexp(values, axis=0) - math.log(values.shape[0])
        p_i = values.var(axis=0, ddof=1)
        elpd_i = lppd_i - p_i
        return {
            "elpd_waic": float(elpd_i.sum()),
            "se": float(math.sqrt(elpd_i.size * elpd_i.var())),
            "p_waic": float(p_i.sum()),
            "waic": float(-2 * elpd_i.sum()),
            "n_high_variance": int((p_i > 0.4).sum()),  # noqa: PLR2004
        }

    def shrinkage(
        self, mle: FitResult | None = None, parameter: str = "x0"
    ) -> pl.DataFrame:
        """Compare no-pooling estimates with partially pooled posterior means.

        Args:
            mle: Independent maximum-likelihood fits of the same blocks; fitted
                here when omitted.
            parameter: `x0` or `k`.

        Returns:
            Keys, `Series`, `independent`, `pooled`, `ci_low`, `ci_high`, and the
            `population` mean.
        """
        from psychoanalyze import fitting  # noqa: PLC0415

        if mle is None:
            mle = fitting.fit(
                self.design.points.drop("Series"),
                link=self.spec.link,
                gamma=self._fixed_or("gamma", 0.0),
                lam=self._fixed_or("lam", 0.0),
                ci=None,
            )
        params = self.params()
        keys = self.design.keys
        joined = params.select(
            *keys,
            pl.col(parameter).alias("pooled"),
            pl.col(f"{parameter}_ci_low").alias("ci_low"),
            pl.col(f"{parameter}_ci_high").alias("ci_high"),
        ).join(
            mle.params.select(*keys, pl.col(parameter).alias("independent")),
            on=keys,
            how="left",
        )
        ds = self._group("posterior")
        population = (
            float(ds["mu_x0"].mean())
            if parameter == "x0" and "mu_x0" in ds
            else math.nan
        )
        if parameter == "k" and "mu_k" in ds:
            population = float(ds["mu_k"].mean())
        return joined.with_columns(
            self.design.blocks.get_column("Series").alias("Series"),
            pl.lit(population).alias("population"),
        )

    def _fixed_or(self, name: str, default: float) -> float:
        value = getattr(self.spec.priors, name)
        return float(value) if isinstance(value, int | float) else default

    def to_netcdf(self, path: str | Path) -> Path:
        """Save all samples (prior, posterior, predictive) to one NetCDF file."""
        from pathlib import Path  # noqa: PLC0415

        import xarray as xr  # noqa: PLC0415

        tree = self._require_posterior().copy()
        for extra in (self.prior, self.predictive):
            if extra is None:
                continue
            for name, child in extra.children.items():
                if name not in tree.children:
                    tree[name] = xr.DataTree(child.to_dataset())
        target = Path(path)
        tree.to_netcdf(target, engine="h5netcdf")
        return target

    def report(self) -> str:
        """Markdown report of priors, diagnostics, estimates, and checks."""
        lines = [f"# Bayesian psychometric fit ({self.spec.label()})", ""]
        lines.append(
            f"{len(self.design.block_labels)} blocks, {self.design.n_trials} trials, "
            f"{self.design.points.height} points."
        )
        lines += ["", "## Priors", ""]
        lines += [f"- **{k}**: {v}" for k, v in self.spec.priors.describe().items()]
        if self.posterior is not None:
            diag = self.diagnose()
            settings = ", ".join(f"{k}={v}" for k, v in self.sampler_settings.items())
            lines += ["", "## Sampling", "", f"Settings: {settings}.", ""]
            lines.append(
                "No convergence problems found."
                if diag.ok
                else "\n".join(f"- ⚠ {w}" for w in diag.warnings)
            )
            lines += ["", "## Estimates", "", _markdown(self.summary())]
        if self.predictive is not None:
            lines += [
                "",
                "## Posterior predictive checks",
                "",
                _markdown(self.ppc_pvalues()),
            ]
        if self.notes:
            lines += ["", "## Notes", ""] + [f"- {note}" for note in self.notes]
        return "\n".join(lines) + "\n"


def _bfmi(stats: xr.Dataset) -> list[float]:
    if "energy" not in stats:
        return []
    energy = stats["energy"].to_numpy()
    values = []
    for chain in np.atleast_2d(energy):
        diff = np.diff(chain)
        var = np.var(chain)
        values.append(float(np.mean(diff**2) / var) if var > 0 else math.nan)
    return values


def _markdown(df: pl.DataFrame, digits: int = 3) -> str:
    def cell(value: Any) -> str:  # noqa: ANN401
        if isinstance(value, float):
            return f"{value:.{digits}g}"
        return str(value)

    header = "| " + " | ".join(df.columns) + " |"
    rule = "| " + " | ".join("---" for _ in df.columns) + " |"
    rows = ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.iter_rows()]
    return "\n".join([header, rule, *rows])


def model(
    data: FrameLike,
    *,
    link: str = "logistic",
    pooling: Pooling = "partial",
    slope: Slope = "block",
    rates: Rates = "shared",
    likelihood: Likelihood = "binomial",
    centered: bool = False,
    priors: Priors | dict[str, Any] | None = None,
    gamma: Beta | float | str | None = None,
    lam: Beta | float | str | None = None,
) -> BayesFit:
    """Build an unsampled Bayesian psychometric model.

    Args:
        data: Trials or points, with optional `Subject`/`Session`/`Block` keys.
        link: Sigmoid family.
        pooling: `partial` (hierarchical), `none`, or `complete`.
        slope: Slopes vary by `block`, by `subject`, or are `shared`.
        rates: Free guess and lapse rates are `shared` or vary by `block`.
        likelihood: `binomial` or `beta-binomial`.
        centered: Use the centered hierarchical parameterization.
        priors: A [`Priors`][psychoanalyze.bayes.spec.Priors] or a mapping of
            names to priors or notation (`{"x0": "Normal(100, 50)"}`).
        gamma: Shortcut for the guess-rate prior or fixed value.
        lam: Shortcut for the lapse-rate prior or fixed value.

    Returns:
        A [`BayesFit`][psychoanalyze.bayes.workflow.BayesFit] ready to sample.
    """
    _require_pymc()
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
    spec = ModelSpec(
        link=link,
        pooling=pooling,
        slope=slope,
        rates=rates,
        likelihood=likelihood,
        centered=centered,
        priors=priors,
    )
    built, design = build(data, spec)
    resolved = replace(spec, priors=spec.priors.resolved(design.t))
    result = BayesFit(built, design, resolved)
    if design.n_trials < MIN_TRIALS:
        note = (
            f"only {design.n_trials} trials: estimates will lean on the priors; "
            "consider more informative priors or more data"
        )
        warnings.warn(note, UserWarning, stacklevel=2)
        result.notes.append(note)
    return result


def fit(
    data: FrameLike,
    *,
    draws: int = 1000,
    tune: int = 1000,
    chains: int = 4,
    target_accept: float = 0.95,
    sampler: Sampler = "auto",
    seed: int | None = None,
    prior_predictive: bool = True,
    posterior_predictive: bool = True,
    progressbar: bool = False,
    **kwargs: Any,
) -> BayesFit:
    """Build and sample a Bayesian psychometric model in one call.

    Takes the model options of [`model`][psychoanalyze.bayes.workflow.model]
    plus sampler settings, and also draws prior and posterior predictive
    samples by default.

    Examples:
        ```python
        import psychoanalyze as pa

        sim = pa.simulate({"x0": 1, "k": 3}, n_blocks=4, subjects=2, seed=0)
        result = pa.bayes.fit(sim.trials, seed=1)
        result.params()
        result.diagnose().warnings
        ```
    """
    result = model(data, **kwargs)
    if prior_predictive:
        result.sample_prior_predictive(seed=seed)
    result.sample(
        draws=draws,
        tune=tune,
        chains=chains,
        target_accept=target_accept,
        sampler=sampler,
        seed=seed,
        progressbar=progressbar,
    )
    if posterior_predictive:
        result.sample_posterior_predictive(seed=seed)
    return result
