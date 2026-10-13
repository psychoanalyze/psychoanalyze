"""The psychometric function.

$$
\\psi(x) = \\gamma + (1 - \\gamma - \\lambda) \\, F(x; x_0, k)
$$

* $x_0$: threshold (location) of the core sigmoid $F$,
* $k$: slope (spread) of $F$,
* $\\gamma$: guess rate, the lower asymptote,
* $\\lambda$: lapse rate, one minus the upper asymptote,
* $F$: a sigmoid family from [`psychoanalyze.links`][psychoanalyze.links].

For the logistic family with no guessing or lapsing this is ordinary logistic
regression with `intercept = -k * x0` and `slope = k`, so the threshold is
`-intercept / slope`.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, replace
from typing import TYPE_CHECKING, Any, Self

import numpy as np

from psychoanalyze.links import Link, get_link

if TYPE_CHECKING:
    from collections.abc import Mapping

    from numpy.typing import ArrayLike, NDArray

_KEY_ALIASES: dict[str, tuple[str, ...]] = {
    "x0": ("x0", "x_0", "threshold", "location", "alpha", "x₀"),
    "k": ("k", "slope", "beta", "steepness"),
    "gamma": ("gamma", "guess", "guess_rate", "guess rate", "γ"),
    "lam": ("lam", "lambda", "lambda_", "lapse", "lapse_rate", "lapse rate", "λ"),
    "link": ("link", "family", "sigmoid"),
}


@dataclass(frozen=True, slots=True)
class Psychometric:
    """A psychometric function $\\psi(x) = \\gamma + (1-\\gamma-\\lambda) F(x)$.

    Instances are immutable and callable.

    Args:
        x0: Threshold (location) of the core sigmoid.
        k: Slope of the core sigmoid; must be positive.
        gamma: Guess rate (lower asymptote) in `[0, 1)`.
        lam: Lapse rate (one minus the upper asymptote) in `[0, 1)`.
        link: Sigmoid family name or [`Link`][psychoanalyze.links.Link].

    Examples:
        >>> psi = Psychometric(x0=2.0, k=1.5, gamma=0.5, lam=0.02)
        >>> round(float(psi(2.0)), 3)
        0.74
        >>> round(psi.inverse(0.75), 3)
        2.056
    """

    x0: float = 0.0
    k: float = 1.0
    gamma: float = 0.0
    lam: float = 0.0
    link: str = "logistic"
    _link: Link = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Validate parameters and resolve the link family."""
        resolved = get_link(self.link)
        object.__setattr__(self, "link", resolved.name)
        object.__setattr__(self, "_link", resolved)
        for name in ("x0", "k", "gamma", "lam"):
            value = getattr(self, name)
            if not math.isfinite(value):
                msg = f"{name} must be finite, got {value!r}"
                raise ValueError(msg)
            object.__setattr__(self, name, float(value))
        if self.k <= 0:
            msg = f"slope k must be positive, got {self.k!r}"
            raise ValueError(msg)
        if not (0 <= self.gamma < 1 and 0 <= self.lam < 1):
            msg = "guess and lapse rates must lie in [0, 1)"
            raise ValueError(msg)
        if self.gamma + self.lam >= 1:
            msg = "guess rate + lapse rate must be less than 1"
            raise ValueError(msg)
        if resolved.log_x and self.x0 <= 0:
            msg = f"the {resolved.label} family needs a positive threshold x0"
            raise ValueError(msg)

    @property
    def family(self) -> Link:
        """The resolved sigmoid family."""
        return self._link

    def z(self, x: ArrayLike) -> NDArray[np.float64]:
        """Standardized axis $z = k(t(x) - t(x_0)) + c$."""
        link = self._link
        return self.k * (link.transform(x) - link.transform(self.x0)) + link.offset

    def f(self, x: ArrayLike) -> NDArray[np.float64]:
        """Core sigmoid $F(x)$ without guessing or lapsing."""
        return self._link.cdf(self.z(x))

    def __call__(self, x: ArrayLike) -> NDArray[np.float64]:
        """Evaluate $\\psi(x)$."""
        return self.gamma + (1.0 - self.gamma - self.lam) * self.f(x)

    def inverse_f(self, p: ArrayLike) -> NDArray[np.float64] | float:
        """Intensity at which the core sigmoid $F$ reaches `p`."""
        link = self._link
        z = link.ppf(p)
        t = (z - link.offset) / self.k + link.transform(self.x0)
        out = link.untransform(t)
        return float(out) if np.ndim(out) == 0 else out

    def inverse(self, p: ArrayLike) -> NDArray[np.float64] | float:
        """Intensity at which $\\psi$ reaches `p`.

        Returns NaN for probabilities outside $(\\gamma, 1 - \\lambda)$.
        """
        p = np.asarray(p, dtype=float)
        span = 1.0 - self.gamma - self.lam
        with np.errstate(invalid="ignore", divide="ignore"):
            q = (p - self.gamma) / span
        q = np.where((q > 0) & (q < 1), q, np.nan)
        return self.inverse_f(q)

    def threshold(self, p: float | None = None) -> float:
        """Threshold of the function.

        Args:
            p: Performance level on $\\psi$. If omitted, return the location
                parameter $x_0$.

        Returns:
            The intensity at which $\\psi(x) = p$, or $x_0$.
        """
        if p is None:
            return self.x0
        return float(self.inverse(p))

    def slope_at(self, x: ArrayLike) -> NDArray[np.float64]:
        """Derivative $d\\psi/dx$ at `x`."""
        x = np.asarray(x, dtype=float)
        link = self._link
        dz_dx = self.k / x if link.log_x else np.full_like(x, self.k)
        return (1.0 - self.gamma - self.lam) * link.pdf(self.z(x)) * dz_dx

    @property
    def intercept(self) -> float:
        """GLM intercept $\\beta_0$ such that $z = \\beta_0 + \\beta_1 t(x)$."""
        link = self._link
        return float(link.offset - self.k * link.transform(self.x0))

    @property
    def slope(self) -> float:
        """GLM slope $\\beta_1$ (equal to `k`)."""
        return self.k

    @property
    def scale(self) -> float:
        """Spread $\\sigma = 1/k$ in the location-scale parameterization."""
        return 1.0 / self.k

    @classmethod
    def from_glm(
        cls,
        intercept: float,
        slope: float,
        *,
        gamma: float = 0.0,
        lam: float = 0.0,
        link: str | Link = "logistic",
    ) -> Self:
        """Build from GLM coefficients $z = \\beta_0 + \\beta_1 t(x)$."""
        resolved = get_link(link)
        t0 = (resolved.offset - intercept) / slope
        x0 = float(resolved.untransform(t0))
        return cls(x0=x0, k=slope, gamma=gamma, lam=lam, link=resolved.name)

    @classmethod
    def from_dict(cls, params: Mapping[str, Any]) -> Self:
        """Build from a mapping that may use common aliases.

        Accepts keys such as `x_0`/`threshold`, `slope`, `guess_rate`, and
        `lambda`.
        """
        lowered = {str(key).strip().lower(): value for key, value in params.items()}
        kwargs: dict[str, Any] = {}
        for name, aliases in _KEY_ALIASES.items():
            for alias in aliases:
                if alias in lowered and lowered[alias] is not None:
                    kwargs[name] = lowered[alias]
                    break
        return cls(**kwargs)

    def to_dict(self) -> dict[str, float | str]:
        """Parameters as a plain dict with spec column names."""
        return {
            "x0": self.x0,
            "k": self.k,
            "gamma": self.gamma,
            "lambda": self.lam,
            "link": self.link,
        }

    def replace(self, **changes: Any) -> Self:
        """Return a copy with some parameters changed."""
        return replace(self, **changes)

    def range(self, p_low: float = 0.01, p_high: float = 0.99) -> tuple[float, float]:
        """Intensities at which $F$ reaches `p_low` and `p_high`."""
        bounds = np.asarray(self.inverse_f([p_low, p_high]), dtype=float)
        return float(bounds[0]), float(bounds[1])

    def levels(
        self,
        n: int = 7,
        *,
        p_low: float = 0.05,
        p_high: float = 0.95,
    ) -> NDArray[np.float64]:
        """Evenly spaced stimulus levels spanning $F$ from `p_low` to `p_high`.

        Levels are spaced linearly, or geometrically for log-axis families.
        """
        lo, hi = self.range(p_low, p_high)
        if self._link.log_x:
            return np.geomspace(lo, hi, n)
        return np.linspace(lo, hi, n)

    def sample(
        self,
        x: ArrayLike,
        n: ArrayLike = 1,
        rng: np.random.Generator | int | None = None,
    ) -> NDArray[np.int64]:
        """Draw binomial hit counts for `n` trials at each intensity `x`."""
        generator = np.random.default_rng(rng)
        return generator.binomial(np.asarray(n), self(x))

    def latex(self, precision: int = 3) -> str:
        """LaTeX for $\\psi$ with the parameter values substituted."""
        fmt = f"{{:.{precision}g}}"
        span = fmt.format(1 - self.gamma - self.lam)
        core = self._link.equation.removeprefix("F(x) = ")
        core = core.replace("x_0", fmt.format(self.x0)).replace("k", fmt.format(self.k))
        return f"\\psi(x) = {fmt.format(self.gamma)} + {span} \\cdot {core}"

    def as_dict(self) -> dict[str, Any]:
        """Dataclass fields as a dict (`lam` keeps its attribute name)."""
        return {key: value for key, value in asdict(self).items() if key != "_link"}
