"""Prior distributions for psychometric parameters.

Priors are plain dataclasses evaluated with NumPy/SciPy, so grid posteriors
and plots work without PyMC (for example in the browser). Each prior can be
turned into a PyMC distribution and rescaled exactly when the model samples in
standardized units:

* location priors (`Normal`, `Uniform`) map through $(x - c)/s$,
* scale priors (`LogNormal`, `HalfNormal`, `Gamma`, `Exponential`, `Uniform`)
  map through multiplication by $s$.

[`parse`][psychoanalyze.bayes.priors.parse] reads the familiar notation
`"Normal(100, 50)"` or `"Beta(alpha=1, beta=9)"`.
"""

from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass, fields
from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
from scipy import stats

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray


@dataclass(frozen=True, slots=True)
class _Prior:
    """Shared behaviour of prior distributions."""

    symbols: ClassVar[dict[str, str]] = {}
    positive: ClassVar[tuple[str, ...]] = ()

    def __post_init__(self) -> None:
        """Reject non-finite parameters and non-positive scales or shapes."""
        for f in fields(self):
            value = getattr(self, f.name)
            if not math.isfinite(value):
                msg = f"{type(self).__name__} needs a finite {f.name}, got {value}"
                raise ValueError(msg)
            if f.name in self.positive and value <= 0:
                msg = f"{type(self).__name__} needs {f.name} > 0, got {value:g}"
                raise ValueError(msg)

    def _frozen(self) -> Any:  # noqa: ANN401
        raise NotImplementedError

    def logpdf(self, x: ArrayLike) -> NDArray[np.float64]:
        """Log density at `x` (−inf outside the support)."""
        return np.asarray(self._frozen().logpdf(np.asarray(x, dtype=float)))

    def pdf(self, x: ArrayLike) -> NDArray[np.float64]:
        """Density at `x`."""
        return np.exp(self.logpdf(x))

    def sample(
        self,
        size: int | tuple[int, ...] = 1,
        rng: np.random.Generator | int | None = None,
    ) -> NDArray[np.float64]:
        """Draw samples."""
        return np.asarray(
            self._frozen().rvs(size=size, random_state=np.random.default_rng(rng))
        )

    def interval(self, prob: float = 0.95) -> tuple[float, float]:
        """Central interval containing `prob` of the prior mass."""
        low, high = self._frozen().interval(prob)
        return float(low), float(high)

    @property
    def mean(self) -> float:
        """Prior mean."""
        return float(self._frozen().mean())

    @property
    def sd(self) -> float:
        """Prior standard deviation."""
        return float(self._frozen().std())

    def __str__(self) -> str:
        """Notation such as `Normal(μ=0, σ=1)`, to four significant digits."""
        args = ", ".join(
            f"{self.symbols.get(f.name, f.name)}={_number_text(getattr(self, f.name))}"
            for f in fields(self)
        )
        return f"{type(self).__name__}({args})"


def _number_text(value: float) -> str:
    """Four significant digits, with rounding noise such as 1e-16 shown as 0."""
    return f"{0.0 if abs(value) < 1e-12 else value:.4g}"  # noqa: PLR2004


@dataclass(frozen=True, slots=True)
class Normal(_Prior):
    """Normal distribution with mean `mu` and standard deviation `sigma`."""

    mu: float = 0.0
    sigma: float = 1.0
    symbols: ClassVar[dict[str, str]] = {"mu": "μ", "sigma": "σ"}
    positive: ClassVar[tuple[str, ...]] = ("sigma",)

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.norm(self.mu, self.sigma)

    def shift_scale(self, shift: float, scale: float) -> Normal:
        """Distribution of $(X - shift)/scale$."""
        return Normal((self.mu - shift) / scale, self.sigma / scale)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.Normal(name, mu=self.mu, sigma=self.sigma, **kwargs)


@dataclass(frozen=True, slots=True)
class Uniform(_Prior):
    """Uniform distribution on `[lower, upper]`."""

    lower: float = 0.0
    upper: float = 1.0

    def __post_init__(self) -> None:
        """Require `lower < upper`."""
        # Explicit arguments: zero-argument super() fails in slotted dataclasses.
        super(Uniform, self).__post_init__()
        if self.lower >= self.upper:
            msg = f"Uniform needs lower < upper, got {self.lower:g} and {self.upper:g}"
            raise ValueError(msg)

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.uniform(self.lower, self.upper - self.lower)

    def shift_scale(self, shift: float, scale: float) -> Uniform:
        """Distribution of $(X - shift)/scale$."""
        return Uniform((self.lower - shift) / scale, (self.upper - shift) / scale)

    def times(self, factor: float) -> Uniform:
        """Distribution of $X \\cdot factor$."""
        return Uniform(self.lower * factor, self.upper * factor)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.Uniform(name, lower=self.lower, upper=self.upper, **kwargs)


@dataclass(frozen=True, slots=True)
class LogNormal(_Prior):
    """Log-normal distribution: $\\log X \\sim \\text{Normal}(\\mu, \\sigma)$."""

    mu: float = 0.0
    sigma: float = 1.0
    symbols: ClassVar[dict[str, str]] = {"mu": "μ", "sigma": "σ"}
    positive: ClassVar[tuple[str, ...]] = ("sigma",)

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.lognorm(s=self.sigma, scale=math.exp(self.mu))

    def times(self, factor: float) -> LogNormal:
        """Distribution of $X \\cdot factor$."""
        return LogNormal(self.mu + math.log(factor), self.sigma)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.LogNormal(name, mu=self.mu, sigma=self.sigma, **kwargs)


@dataclass(frozen=True, slots=True)
class HalfNormal(_Prior):
    """Half-normal distribution with scale `sigma`."""

    sigma: float = 1.0
    symbols: ClassVar[dict[str, str]] = {"sigma": "σ"}
    positive: ClassVar[tuple[str, ...]] = ("sigma",)

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.halfnorm(scale=self.sigma)

    def times(self, factor: float) -> HalfNormal:
        """Distribution of $X \\cdot factor$."""
        return HalfNormal(self.sigma * factor)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.HalfNormal(name, sigma=self.sigma, **kwargs)


@dataclass(frozen=True, slots=True)
class Gamma(_Prior):
    """Gamma distribution with shape `alpha` and rate `beta`."""

    alpha: float = 2.0
    beta: float = 1.0
    symbols: ClassVar[dict[str, str]] = {"alpha": "α", "beta": "β"}
    positive: ClassVar[tuple[str, ...]] = ("alpha", "beta")

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.gamma(self.alpha, scale=1 / self.beta)

    def times(self, factor: float) -> Gamma:
        """Distribution of $X \\cdot factor$."""
        return Gamma(self.alpha, self.beta / factor)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.Gamma(name, alpha=self.alpha, beta=self.beta, **kwargs)


@dataclass(frozen=True, slots=True)
class Exponential(_Prior):
    """Exponential distribution with rate `lam`."""

    lam: float = 1.0
    symbols: ClassVar[dict[str, str]] = {"lam": "λ"}
    positive: ClassVar[tuple[str, ...]] = ("lam",)

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.expon(scale=1 / self.lam)

    def times(self, factor: float) -> Exponential:
        """Distribution of $X \\cdot factor$."""
        return Exponential(self.lam / factor)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.Exponential(name, lam=self.lam, **kwargs)


@dataclass(frozen=True, slots=True)
class Beta(_Prior):
    """Beta distribution with shapes `alpha` and `beta` (for rates in [0, 1])."""

    alpha: float = 1.0
    beta: float = 1.0
    symbols: ClassVar[dict[str, str]] = {"alpha": "α", "beta": "β"}
    positive: ClassVar[tuple[str, ...]] = ("alpha", "beta")

    def _frozen(self) -> Any:  # noqa: ANN401
        return stats.beta(self.alpha, self.beta)

    def to_pymc(self, name: str, **kwargs: Any) -> Any:  # noqa: ANN401
        """Create the matching PyMC random variable."""
        import pymc as pm  # noqa: PLC0415

        return pm.Beta(name, alpha=self.alpha, beta=self.beta, **kwargs)


Prior = Normal | Uniform | LogNormal | HalfNormal | Gamma | Exponential | Beta
"""Any supported prior distribution."""

LocationPrior = Normal | Uniform
"""Priors for locations, which shift and scale with the data."""

ScalePrior = LogNormal | HalfNormal | Gamma | Exponential | Uniform
"""Priors with positive support, which scale with the data."""

LOCATION_PRIORS = (Normal, Uniform)
SCALE_PRIORS = (LogNormal, HalfNormal, Gamma, Exponential, Uniform)

_CLASSES: dict[str, type[Prior]] = {
    cls.__name__.lower(): cls
    for cls in (Normal, Uniform, LogNormal, HalfNormal, Gamma, Exponential, Beta)
}
_ALIASES = {
    "μ": "mu",
    "σ": "sigma",
    "α": "alpha",
    "β": "beta",
    "λ": "lam",
    "lambda": "lam",
    "sd": "sigma",
    "low": "lower",
    "high": "upper",
}
_PATTERN = re.compile(r"^\s*([A-Za-z]+)\s*\((.*)\)\s*$")


def _number(text: str) -> float:
    try:
        return float(ast.literal_eval(text))
    except (ValueError, TypeError, SyntaxError) as exc:
        msg = f"expected a number, got {text!r}"
        raise ValueError(msg) from exc


def parse(text: str) -> Prior:
    """Parse prior notation such as `"Normal(100, 50)"` or `"Beta(α=1, β=9)"`.

    Arguments can be positional (in the order of the dataclass fields) or named
    with field names or Greek symbols.

    Examples:
        >>> str(parse("Normal(μ=100, σ=50)"))
        'Normal(μ=100, σ=50)'
        >>> parse("halfnormal(2)")
        HalfNormal(sigma=2.0)
    """
    match = _PATTERN.match(text)
    if match is None:
        msg = f"cannot parse prior {text!r}; write e.g. 'Normal(0, 1)'"
        raise ValueError(msg)
    name, body = match.groups()
    cls = _CLASSES.get(name.lower())
    if cls is None:
        choices = ", ".join(c.__name__ for c in _CLASSES.values())
        msg = f"unknown prior {name!r}; choose one of: {choices}"
        raise ValueError(msg)
    names = [f.name for f in fields(cls)]
    args: list[float] = []
    kwargs: dict[str, float] = {}
    for part in filter(None, (p.strip() for p in body.split(","))):
        if "=" in part:
            key, value = (s.strip() for s in part.split("=", 1))
            key = _ALIASES.get(key, key)
            if key not in names:
                msg = f"{cls.__name__} has no parameter {key!r}; expected {names}"
                raise ValueError(msg)
            kwargs[key] = _number(value)
        else:
            args.append(_number(part))
    try:
        return cls(*args, **kwargs)
    except TypeError as exc:
        msg = f"{cls.__name__} takes parameters {names}: {exc}"
        raise ValueError(msg) from exc


def coerce(value: Prior | str | float) -> Prior | float:
    """Accept a prior, prior notation, or a number (a fixed value)."""
    if isinstance(value, str):
        return parse(value)
    return value
