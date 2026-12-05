"""Bayesian psychometric fits across experimental conditions.

[`fit`][psychoanalyze.bayes.conditions.fit] fits one psychometric curve per
condition, and the differences between their thresholds, with each of the four
parameters constrained across conditions:

`shared`
:   One value for every condition.

`separate`
:   A value per condition.

`fixed`
:   Supplied values: one for every condition, or one per condition.

The threshold is the curve's midpoint, halfway between the guess rate and the
upper asymptote, for every family. With several subjects, an estimated
threshold also gets a baseline offset per subject, drawn from a half-normal
spread, so conditions are compared within subjects. The first condition in
sorted order is the reference.

The defaults describe two-alternative forced choice: a logistic curve, separate
thresholds, a shared slope and lapse rate, and the guess rate fixed at 0.5.
Priors on the threshold and log slope are on the standardized intensity scale
(intensities centered and scaled by their trial-weighted mean and standard
deviation; log intensities for Weibull).

Fitting needs the `bayes` extra; the settings and their validation do not.
"""

from __future__ import annotations

import json
import math
import warnings
from dataclasses import asdict, dataclass, field, replace
from hashlib import sha256
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
import polars as pl

from psychoanalyze.links import Link, get_link
from psychoanalyze.schemas import HITS, INTENSITY, N_TRIALS, RESULT, SUBJECT

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    import xarray as xr
    from numpy.typing import ArrayLike, NDArray

CONDITION = "Condition"

Family = Literal["logistic", "probit", "gumbel", "weibull"]
Mode = Literal["shared", "separate", "fixed"]
FAMILIES: tuple[Family, ...] = ("logistic", "probit", "gumbel", "weibull")
"""Curve families: logistic, cumulative normal, Gumbel, and Weibull (log intensity)."""

_LINKS = {
    "logistic": "logistic",
    "probit": "normal",
    "gumbel": "gumbel",
    "weibull": "weibull",
}
# Shifts each family's standardized axis so that the CDF is 0.5 at 0.
_MIDPOINT = {"logistic": 0.0, "normal": 0.0, "gumbel": math.log(math.log(2))}
_PARAMETERS = ("threshold", "slope", "guess", "lapse")
_SETTINGS = {*_PARAMETERS, "family", "shift_prior", "subject_sd"}
_PARAMETER_SETTINGS = {"mode", "prior", "fixed", "upper", "distribution"}


@dataclass(frozen=True)
class Parameter:
    """Constraint and prior for one psychometric parameter.

    Attributes:
        mode: `shared`, `separate`, or `fixed`.
        prior: For the threshold and log slope, the location and scale on the
            standardized scale; for the guess and lapse rates, Beta shapes.
        fixed: Fixed value: one for every condition, or one per condition in
            sorted order. Thresholds are in stimulus units; slopes per unit
            intensity (per unit log intensity for Weibull).
        upper: Upper bound of a free guess or lapse rate, which is `upper`
            times a Beta variable.
        distribution: `normal` or `student_t` (4 degrees of freedom) for the
            threshold and log slope, `beta` or `uniform` for the rates; `None`
            for Normal or Beta.
    """

    mode: Mode
    prior: tuple[float, float]
    fixed: float | tuple[float, ...] = 0.0
    upper: float = 0.5
    distribution: str | None = None

    def fixed_values(self, count: int) -> NDArray[np.float64]:
        """The fixed value of each of `count` conditions.

        Raises:
            ValueError: `fixed` has neither one value nor `count` values.
        """
        values = np.asarray(self.fixed, dtype=float)
        if values.ndim == 0:
            return np.full(count, values.item())
        if values.shape != (count,):
            msg = f"Supply one fixed value or one per condition ({count})."
            raise ValueError(msg)
        return values


@dataclass(frozen=True)
class ConditionFit:
    """Curve family, parameter constraints, and priors of a condition fit.

    Attributes:
        family: `logistic`, `probit` (cumulative normal), `gumbel`, or
            `weibull` (Gumbel on log intensity).
        threshold: The threshold (midpoint) constraint.
        slope: The slope constraint.
        guess: The guess-rate constraint.
        lapse: The lapse-rate constraint.
        shift_prior: Normal mean and standard deviation of each non-reference
            threshold shift, on the standardized scale (separate thresholds).
        subject_sd: Half-normal scale of the subjects' baseline offsets.
    """

    family: Family = "logistic"
    threshold: Parameter = field(
        default_factory=lambda: Parameter("separate", (0, 2.5))
    )
    slope: Parameter = field(default_factory=lambda: Parameter("shared", (0, 1), 1))
    guess: Parameter = field(default_factory=lambda: Parameter("fixed", (1, 9), 0.5))
    lapse: Parameter = field(default_factory=lambda: Parameter("shared", (1, 19)))
    shift_prior: tuple[float, float] = (0, 1)
    subject_sd: float = 1.0

    def validate(self, count: int) -> None:
        """Check the settings for `count` conditions before sampling.

        Raises:
            ValueError: A family, mode, prior, fixed value, or bound is invalid,
                or every parameter is fixed.
        """
        if self.family not in FAMILIES:
            msg = f"Unknown curve family: {self.family!r}."
            raise ValueError(msg)
        if not math.isfinite(self.subject_sd) or self.subject_sd <= 0:
            msg = "The subject standard deviation prior scale must be positive."
            raise ValueError(msg)
        if all(getattr(self, name).mode == "fixed" for name in _PARAMETERS):
            msg = "Leave at least one parameter free to fit the data."
            raise ValueError(msg)
        if self.threshold.mode == "separate":
            _check_prior(self.shift_prior, "the threshold shift")
        for name in _PARAMETERS:
            self._validate_parameter(name, count)
        bounds = [
            spec.fixed_values(count)
            if spec.mode == "fixed"
            else np.full(count, spec.upper)
            for spec in (self.guess, self.lapse)
        ]
        total = bounds[0] + bounds[1]
        both_fixed = self.guess.mode == self.lapse.mode == "fixed"
        if (total > 1).any() or (both_fixed and (total >= 1).any()):
            msg = "Guess and lapse bounds must leave room for an increasing curve."
            raise ValueError(msg)

    def _validate_parameter(self, name: str, count: int) -> None:
        spec: Parameter = getattr(self, name)
        rate = name in {"guess", "lapse"}
        if spec.mode not in {"fixed", "shared", "separate"}:
            msg = f"Unknown constraint for {name}: {spec.mode!r}."
            raise ValueError(msg)
        if spec.mode == "fixed":
            values = spec.fixed_values(count)
            invalid = (
                not np.isfinite(values).all()
                or (name == "slope" and (values <= 0).any())
                or (rate and ((values < 0) | (values >= 1)).any())
                or (
                    name == "threshold"
                    and self.family == "weibull"
                    and (values <= 0).any()
                )
            )
            if invalid:
                msg = f"Invalid fixed {name} value."
                raise ValueError(msg)
            return
        allowed = {"beta", "uniform"} if rate else {"normal", "student_t"}
        if spec.distribution is not None and spec.distribution not in allowed:
            msg = f"Unknown prior distribution for {name}: {spec.distribution!r}."
            raise ValueError(msg)
        if spec.distribution != "uniform":
            _check_prior(spec.prior, name, positive_first=rate)
        if rate and not 0 < spec.upper <= 1:
            msg = f"The {name} prior upper bound must be in (0, 1]."
            raise ValueError(msg)

    @property
    def link(self) -> Link:
        """The family's sigmoid from [`pa.links`][psychoanalyze.links]."""
        return get_link(_LINKS[self.family])


def _check_prior(
    prior: tuple[float, float], name: str, *, positive_first: bool = False
) -> None:
    first, second = prior
    if (
        not all(map(math.isfinite, prior))
        or second <= 0
        or (positive_first and first <= 0)
    ):
        msg = f"Invalid prior for {name}; the scale or Beta shapes must be positive."
        raise ValueError(msg)


def from_options(options: object) -> ConditionFit:
    """Settings from JSON-compatible options; omitted ones keep their defaults.

    Examples:
        >>> config = from_options({"family": "probit", "slope": {"mode": "separate"}})
        >>> config.family, config.slope.mode, config.guess.fixed
        ('probit', 'separate', 0.5)

    Raises:
        ValueError: The options are not a mapping of known settings.
    """
    if not isinstance(options, dict):
        msg = "Bayesian model settings must be a JSON object."
        raise ValueError(msg)  # noqa: TRY004 - malformed input, as below
    if unknown := options.keys() - _SETTINGS:
        msg = f"Unknown Bayesian model setting: {', '.join(sorted(map(str, unknown)))}."
        raise ValueError(msg)
    defaults = ConditionFit()
    try:
        return replace(
            defaults,
            family=cast("Family", options.get("family", defaults.family)),
            **{
                name: _parameter(options.get(name, {}), getattr(defaults, name))
                for name in _PARAMETERS
            },
            shift_prior=_pair(options.get("shift_prior", defaults.shift_prior)),
            subject_sd=float(options.get("subject_sd", defaults.subject_sd)),
        )
    except (TypeError, ValueError) as exc:
        msg = f"Invalid Bayesian model settings: {exc}"
        raise ValueError(msg) from exc


def _parameter(options: object, default: Parameter) -> Parameter:
    if not isinstance(options, dict) or options.keys() - _PARAMETER_SETTINGS:
        msg = "A parameter accepts mode, prior, fixed, upper, and distribution."
        raise ValueError(msg)
    fixed = options.get("fixed", default.fixed)
    return Parameter(
        mode=cast("Mode", str(options.get("mode", default.mode))),
        prior=_pair(options.get("prior", default.prior)),
        fixed=tuple(map(float, fixed))
        if isinstance(fixed, list | tuple)
        else float(fixed),
        upper=float(options.get("upper", default.upper)),
        distribution=options.get("distribution", default.distribution),
    )


def _pair(values: object) -> tuple[float, float]:
    if not isinstance(values, list | tuple) or len(values) != 2:  # noqa: PLR2004
        msg = "Each prior requires two numbers."
        raise ValueError(msg)
    return float(values[0]), float(values[1])


def threshold_configs(config: ConditionFit | None = None) -> dict[str, ConditionFit]:
    """Shared- and separate-threshold versions of `config`, for comparison.

    Raises:
        ValueError: The thresholds are fixed.
    """
    config = config or ConditionFit()
    if config.threshold.mode == "fixed":
        msg = "Select shared or separate thresholds before comparing threshold models."
        raise ValueError(msg)
    return {
        f"{label} threshold{'s' * (mode == 'separate')}": replace(
            config, threshold=replace(config.threshold, mode=mode)
        )
        for label, mode in (("Shared", "shared"), ("Separate", "separate"))
    }


def cdf(z: ArrayLike, family: str) -> NDArray[np.float64]:
    """The family's sigmoid at `z`, centered so that it is 0.5 at 0."""
    link = get_link(_LINKS[family])
    return link.cdf(np.asarray(z, dtype=float) + _MIDPOINT[link.kind])


def tensor_cdf(z: Any, family: str) -> Any:  # noqa: ANN401
    """[`cdf`][psychoanalyze.bayes.conditions.cdf] as a PyTensor expression."""
    from psychoanalyze.bayes.model import link_cdf  # noqa: PLC0415

    link = get_link(_LINKS[family])
    return link_cdf(link, z + _MIDPOINT[link.kind])


def _with_conditions(data: pl.DataFrame) -> pl.DataFrame:
    if CONDITION not in data.columns:
        msg = "A condition fit needs a Condition column."
        raise ValueError(msg)
    if SUBJECT not in data.columns:
        data = data.with_columns(pl.lit("All").alias(SUBJECT))
    data = data.with_columns(
        pl.col(CONDITION).cast(pl.String).str.strip_chars(),
        pl.col(SUBJECT).cast(pl.String).str.strip_chars(),
    )
    blank = pl.col(CONDITION).is_null() | (pl.col(CONDITION) == "")
    if data.filter(blank | pl.col(SUBJECT).is_null()).height:
        msg = "Every row needs a non-empty condition and subject."
        raise ValueError(msg)
    if data.get_column(CONDITION).n_unique() < 2:  # noqa: PLR2004
        msg = "A condition fit needs at least two conditions."
        raise ValueError(msg)
    return data


def observations(
    data: pl.DataFrame,
) -> tuple[NDArray[np.float64], NDArray[np.int64], NDArray[np.int64]]:
    """Intensities, hits, and trial counts of each row, in row order.

    Rows are trials (`Intensity` and a binary `Result`) or counts
    (`Intensity`, `Hits`, and `n trials`).

    Raises:
        ValueError: Columns are missing or a value is invalid.
    """
    if RESULT in data.columns:
        data = data.with_columns(pl.col(RESULT).alias(HITS), pl.lit(1).alias(N_TRIALS))
    if not {INTENSITY, HITS, N_TRIALS} <= set(data.columns):
        msg = "Supply Intensity and binary Result, or Intensity, Hits and n trials."
        raise ValueError(msg)
    x, hits, totals = (
        data.select(pl.col(INTENSITY, HITS, N_TRIALS).cast(pl.Float64, strict=False))
        .to_numpy()
        .T
    )
    if (
        not np.isfinite([x, hits, totals]).all()
        or np.any((totals <= 0) | (hits < 0) | (hits > totals))
        or np.any(hits != np.floor(hits))
        or np.any(totals != np.floor(totals))
    ):
        msg = (
            "Each row needs a finite intensity and valid integer hit and trial counts."
        )
        raise ValueError(msg)
    return x, hits.astype(np.int64), totals.astype(np.int64)


def _require_connected(groups: pl.DataFrame, count: int) -> None:
    """Every condition must be reachable from the reference through subjects."""
    seen = [
        set(rows.get_column("condition_idx").to_list())
        for _, rows in groups.group_by(SUBJECT)
    ]
    reachable = {0}
    while True:
        before = len(reachable)
        for indices in seen:
            if reachable & indices:
                reachable |= indices
        if len(reachable) == before:
            break
    if len(reachable) != count:
        msg = (
            "At least one subject must have observations in both conditions."
            if count == 2  # noqa: PLR2004
            else "Subjects must link every condition to the reference condition."
        )
        raise ValueError(msg)


def _standardize(
    x: NDArray[np.float64], totals: NDArray[np.int64], family: str
) -> tuple[NDArray[np.float64], float, float]:
    if family == "weibull":
        if (x <= 0).any():
            msg = "Weibull fitting requires strictly positive intensities."
            raise ValueError(msg)
        x = np.log(x)
    mean = float(np.average(x, weights=totals))
    sd = float(np.sqrt(np.average((x - mean) ** 2, weights=totals)))
    if sd == 0:
        msg = "A condition fit needs more than one stimulus intensity."
        raise ValueError(msg)
    return (x - mean) / sd, mean, sd


def fit(
    data: pl.DataFrame,
    *,
    config: ConditionFit | None = None,
    draws: int = 1000,
    tune: int = 1000,
    chains: int = 4,
    target_accept: float = 0.95,
    seed: int | None = None,
    log_likelihood: bool = False,
) -> xr.DataTree:
    """Fit a psychometric curve per condition and their threshold differences.

    Args:
        data: Trials (`Intensity`, binary `Result`) or counts (`Intensity`,
            `Hits`, `n trials`), with a `Condition` column and an optional
            `Subject` column. Each row is one binomial observation; repeated
            blocks of a subject and condition share one curve.
        config: Family, constraints, and priors; the 2AFC defaults when omitted.
        draws: Draws per chain.
        tune: Tuning steps per chain.
        chains: Number of chains.
        target_accept: NUTS target acceptance rate; raise it toward 0.99 when
            the fit reports divergences.
        seed: Random seed.
        log_likelihood: Also store each row's log-likelihood, for
            [`compare`][psychoanalyze.bayes.conditions.compare].

    Returns:
        The samples. The posterior holds, by `condition`, the threshold
        `condition_midpoint`, the slope `condition_slope` (in stimulus units),
        and the rates `gamma` and `lam`, and by `comparison` (each
        non-reference condition), `threshold_difference` from the reference.
        `attrs` record the settings, conditions, and a fingerprint of the data.

    Raises:
        ValueError: The data or settings are invalid, or conditions are
            confounded with subjects.
    """
    config = config or ConditionFit()
    data = _with_conditions(data)
    labels = sorted(data.get_column(CONDITION).unique().to_list())
    count = len(labels)
    config.validate(count)
    x_raw, hits, totals = observations(data)
    x, x_mean, x_sd = _standardize(x_raw, totals, config.family)

    data = data.with_columns(
        pl.col(CONDITION).replace_strict(labels, range(count)).alias("condition_idx")
    )
    subjects = sorted(data.get_column(SUBJECT).unique().to_list())
    groups = data.select(SUBJECT, "condition_idx").unique()
    if config.threshold.mode == "separate":
        _require_connected(groups, count)
    condition_idx = data.get_column("condition_idx").to_numpy()
    subject_idx = (
        data.get_column(SUBJECT)
        .replace_strict(subjects, range(len(subjects)))
        .to_numpy()
    )
    design = data.select(SUBJECT, CONDITION).with_columns(
        pl.Series(INTENSITY, x_raw), pl.Series(HITS, hits), pl.Series(N_TRIALS, totals)
    )
    tree = _sample(
        config,
        labels,
        subjects,
        observed=(x, x_raw, hits, totals, condition_idx, subject_idx),
        scale=(x_mean, x_sd),
        sampler={
            "draws": draws,
            "tune": tune,
            "chains": chains,
            "target_accept": target_accept,
            "seed": seed,
        },
        log_likelihood=log_likelihood,
    )
    tree.attrs.update(
        x_mean=x_mean,
        x_sd=x_sd,
        family=config.family,
        conditions=json.dumps(labels),
        reference_condition=labels[0],
        settings=json.dumps(asdict(config)),
        data_fingerprint=sha256(design.write_csv().encode()).hexdigest(),
    )
    return tree


def _sample(
    config: ConditionFit,
    labels: Sequence[str],
    subjects: Sequence[str],
    *,
    observed: tuple[np.ndarray, ...],
    scale: tuple[float, float],
    sampler: dict[str, Any],
    log_likelihood: bool,
) -> xr.DataTree:
    import pymc as pm  # noqa: PLC0415
    import pytensor.tensor as pt  # noqa: PLC0415
    from pymc.stats import compute_log_likelihood  # noqa: PLC0415

    from psychoanalyze.bayes.workflow import _sampler  # noqa: PLC0415

    x, x_raw, hits, totals, condition_idx, subject_idx = observed
    x_mean, x_sd = scale
    count = len(labels)
    coords = {"condition": list(labels), "comparison": list(labels[1:])}
    coords["obs"] = list(range(len(x)))
    if len(subjects) > 1:
        coords["subject"] = list(subjects)
    weibull = config.family == "weibull"
    with pm.Model(coords=coords) as model:
        pm.Data("intensity", x_raw, dims="obs")
        pm.Data("trials", totals, dims="obs")
        location, offset = _locations(
            pm, pt, config, count=count, subjects=len(subjects), scale=scale
        )
        slope = _slope(pm, pt, config.slope, count, x_sd)
        guess = _rate(pm, pt, config.guess, "guess", count)
        lapse = _rate(pm, pt, config.lapse, "lapse", count)

        midpoint = location * x_sd + x_mean
        midpoint = pt.exp(midpoint) if weibull else midpoint
        pm.Deterministic("condition_midpoint", midpoint, dims="condition")
        pm.Deterministic(
            "threshold_difference", midpoint[1:] - midpoint[0], dims="comparison"
        )
        pm.Deterministic("condition_slope", slope / x_sd, dims="condition")
        pm.Deterministic("gamma", guess, dims="condition")
        pm.Deterministic("lam", lapse, dims="condition")

        z = slope[condition_idx] * (x - location[condition_idx] - offset[subject_idx])
        p = guess[condition_idx] + (
            1 - guess[condition_idx] - lapse[condition_idx]
        ) * tensor_cdf(z, config.family)
        p = pt.clip(p, 1e-9, 1 - 1e-9)
        pm.Binomial("hits", n=totals, p=p, observed=hits, dims="obs")
        tree = pm.sample(
            draws=sampler["draws"],
            tune=sampler["tune"],
            chains=sampler["chains"],
            cores=1,
            target_accept=sampler["target_accept"],
            random_seed=sampler["seed"],
            nuts_sampler=_sampler("auto"),
            progressbar=False,
        )
        if log_likelihood:
            tree = compute_log_likelihood(tree, model=model, progressbar=False)
    tree.attrs["sampled_parameters"] = json.dumps([v.name for v in model.free_RVs])
    return tree


def _prior(pm: Any, name: str, spec: Parameter, size: int | None) -> Any:  # noqa: ANN401
    loc, scale = spec.prior
    shape = {} if size is None else {"shape": size}
    if spec.distribution == "student_t":
        return pm.StudentT(name, nu=4, mu=loc, sigma=scale, **shape)
    return pm.Normal(name, mu=loc, sigma=scale, **shape)


def _locations(
    pm: Any,  # noqa: ANN401
    pt: Any,  # noqa: ANN401
    config: ConditionFit,
    *,
    count: int,
    subjects: int,
    scale: tuple[float, float],
) -> tuple[Any, Any]:
    """Standardized condition thresholds and subject offsets."""
    spec = config.threshold
    offsets = pt.zeros(subjects)
    if spec.mode == "fixed":
        values = spec.fixed_values(count)
        values = np.log(values) if config.family == "weibull" else values
        return pt.as_tensor_variable((values - scale[0]) / scale[1]), offsets
    locations = pt.ones(count) * _prior(pm, "baseline_midpoint", spec, None)
    if spec.mode == "separate":
        mu, sigma = config.shift_prior
        shift = pm.Normal("condition_shift", mu=mu, sigma=sigma, shape=count - 1)
        locations = locations + pt.concatenate([pt.zeros(1), shift])
    if subjects > 1:
        spread = pm.HalfNormal("subject_midpoint_sd", sigma=config.subject_sd)
        offsets = spread * pm.Normal("subject_offset", dims="subject")
    return locations, offsets


def _slope(pm: Any, pt: Any, spec: Parameter, count: int, x_sd: float) -> Any:  # noqa: ANN401
    """Standardized slope of each condition."""
    if spec.mode == "fixed":
        return pt.as_tensor_variable(spec.fixed_values(count) * x_sd)
    size = count if spec.mode == "separate" else 1
    return pt.broadcast_to(pt.exp(_prior(pm, "log_slope", spec, size)), (count,))


def _rate(pm: Any, pt: Any, spec: Parameter, name: str, count: int) -> Any:  # noqa: ANN401
    if spec.mode == "fixed":
        return pt.as_tensor_variable(spec.fixed_values(count))
    size = count if spec.mode == "separate" else 1
    alpha, beta = (1.0, 1.0) if spec.distribution == "uniform" else spec.prior
    fraction = pm.Beta(f"{name}_fraction", alpha, beta, shape=size)
    return pt.broadcast_to(spec.upper * fraction, (count,))


def _draws(tree: xr.DataTree, name: str) -> NDArray[np.float64]:
    """Posterior draws of a variable as (samples, ...)."""
    da = tree["posterior"].to_dataset()[name]
    return da.stack(sample=("chain", "draw")).transpose("sample", ...).to_numpy()


def contrasts(tree: xr.DataTree, *, prob: float = 0.9) -> pl.DataFrame:
    """Each condition's threshold difference from the reference.

    Returns:
        `condition`, `reference`, the posterior `median`, the equal-tailed
        `lower` and `upper` bounds at `prob`, and `p_positive`, the posterior
        probability that the difference is positive.
    """
    labels = json.loads(tree.attrs["conditions"])
    differences = _draws(tree, "threshold_difference")
    alpha = (1 - prob) / 2
    return pl.DataFrame(
        {
            "condition": labels[1:],
            "reference": [labels[0]] * (len(labels) - 1),
            "median": np.median(differences, axis=0),
            "lower": np.quantile(differences, alpha, axis=0),
            "upper": np.quantile(differences, 1 - alpha, axis=0),
            "p_positive": (differences > 0).mean(axis=0),
        }
    )


def curves(
    tree: xr.DataTree,
    x: ArrayLike | None = None,
    *,
    prob: float = 0.9,
    n: int = 120,
) -> pl.DataFrame:
    """Each condition's curve: posterior median and pointwise credible band.

    Args:
        tree: A fit from [`fit`][psychoanalyze.bayes.conditions.fit].
        x: Intensities; by default `n` points spanning the fitted data.
        prob: Probability of the equal-tailed band.
        n: Number of default intensities.

    Returns:
        `Condition`, `Intensity`, `psi` (median), `lower`, and `upper`, for a
        subject at the population baseline.
    """
    family = tree.attrs["family"]
    labels = json.loads(tree.attrs["conditions"])
    if x is None:
        observed = tree["constant_data"].to_dataset()["intensity"].to_numpy()
        low, high = float(observed.min()), float(observed.max())
        grid = (
            np.geomspace(low / 1.1, high * 1.1, n)
            if family == "weibull"
            else np.linspace(low, high, n)
        )
    else:
        grid = np.asarray(x, dtype=float)
    t = np.log(grid) if family == "weibull" else grid
    midpoint = _draws(tree, "condition_midpoint")
    midpoint = np.log(midpoint) if family == "weibull" else midpoint
    slope, guess, lapse = (_draws(tree, v) for v in ("condition_slope", "gamma", "lam"))
    alpha = (1 - prob) / 2
    frames = []
    for c, label in enumerate(labels):
        z = slope[:, c, None] * (t[None, :] - midpoint[:, c, None])
        psi = guess[:, c, None] + (1 - guess[:, c, None] - lapse[:, c, None]) * cdf(
            z, family
        )
        frames.append(
            pl.DataFrame(
                {
                    CONDITION: label,
                    INTENSITY: grid,
                    "psi": np.median(psi, axis=0),
                    "lower": np.quantile(psi, alpha, axis=0),
                    "upper": np.quantile(psi, 1 - alpha, axis=0),
                }
            )
        )
    return pl.concat(frames)


def diagnostics(tree: xr.DataTree) -> dict[str, float | int | None]:
    """Largest R-hat, smallest bulk and tail ESS, and divergences of a fit.

    R-hat needs at least two chains and is `None` otherwise.
    """
    import arviz_stats as azs  # noqa: PLC0415

    names = json.loads(tree.attrs.get("sampled_parameters", "[]"))
    posterior = tree["posterior"].to_dataset()
    stats = tree["sample_stats"].to_dataset() if "sample_stats" in tree else None
    summary = (
        pl.from_pandas(
            azs.summary(tree, var_names=names, kind="diagnostics", round_to="none")
        )
        if names and posterior.sizes["draw"] >= 4  # noqa: PLR2004
        else None
    )

    def extreme(column: str, reducer: Any) -> float | None:  # noqa: ANN401
        if summary is None or column not in summary.columns:
            return None
        values = summary.get_column(column).drop_nans().drop_nulls()
        return float(reducer(values.to_numpy())) if values.len() else None

    return {
        "max_rhat": extreme("r_hat", np.max) if posterior.sizes["chain"] > 1 else None,
        "min_ess_bulk": extreme("ess_bulk", np.min),
        "min_ess_tail": extreme("ess_tail", np.min),
        "divergences": int(stats["diverging"].sum())
        if stats is not None and "diverging" in stats
        else None,
    }


def compare(fits: Mapping[str, xr.DataTree]) -> pl.DataFrame:
    """Rank condition fits of the same rows by PSIS-LOO.

    Each held-out observation is one row of the fitted data: one trial, or one
    count row. The fits must come from the same rows in the same order and be
    sampled with `log_likelihood=True`.

    Returns:
        One row per model, best first: `model`, `elpd`, `se`, `elpd_diff`
        (0 for the best, negative for the others), `dse` (standard error of the
        difference), `weight`, `pareto_k_flags` (observations whose Pareto k is
        too high for a reliable estimate), `warning`, and the
        [`diagnostics`][psychoanalyze.bayes.conditions.diagnostics].

    Raises:
        ValueError: Fewer than two fits, different data, or no log-likelihood.
    """
    import arviz_stats as azs  # noqa: PLC0415

    fingerprints = {tree.attrs.get("data_fingerprint") for tree in fits.values()}
    if len(fits) < 2 or len(fingerprints) != 1 or None in fingerprints:  # noqa: PLR2004
        msg = (
            "Compare at least two models fitted to the same observations "
            "in the same order."
        )
        raise ValueError(msg)
    if any("log_likelihood" not in tree.children for tree in fits.values()):
        msg = "Model comparison needs fits made with log_likelihood=True."
        raise ValueError(msg)
    with warnings.catch_warnings():
        # High Pareto k is reported in the table instead (`pareto_k_flags`).
        warnings.simplefilter("ignore", UserWarning)
        loos = {name: azs.loo(tree) for name, tree in fits.items()}
        ranking = azs.compare(loos, round_to="none")
    table = pl.from_pandas(ranking.reset_index()).rename({"index": "model"})
    rows = []
    for row in table.iter_rows(named=True):
        name = row["model"]
        k = np.asarray(loos[name].pareto_k).ravel()
        flags = int(np.count_nonzero(k > getattr(loos[name], "good_k", 0.7)))
        rows.append(
            {
                "model": name,
                "elpd": float(row["elpd"]),
                "se": float(row["se"]),
                "elpd_diff": float(row["elpd_diff"]),
                "dse": float(row["dse"]),
                "weight": float(row["weight"]),
                "pareto_k_flags": flags,
                "warning": bool(row.get("warning", False)) or flags > 0,
                **diagnostics(fits[name]),
            }
        )
    return pl.DataFrame(rows)


__all__ = [
    "FAMILIES",
    "ConditionFit",
    "Parameter",
    "cdf",
    "compare",
    "contrasts",
    "curves",
    "diagnostics",
    "fit",
    "from_options",
    "observations",
    "tensor_cdf",
    "threshold_configs",
]
