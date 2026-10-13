"""Sigmoid families ("link functions") for psychometric functions.

Every family is a cumulative distribution function $G$ evaluated on a
standardized axis

$$
z = k \\, \\big(t(x) - t(x_0)\\big) + c,
$$

where $t$ is the identity for families defined on linear intensity and the
natural logarithm for families defined on log intensity (Weibull, Quick), and
$c$ is a family-specific offset. The core sigmoid of the psychometric function
is $F(x) = G(z)$, so $x_0$ is the location (threshold) and $k$ the slope
parameter for every family.

| Family | $G(z)$ | Axis | $F(x_0)$ | Aliases |
| --- | --- | --- | --- | --- |
| `logistic` | $1 / (1 + e^{-z})$ | linear | 0.5 | `logit` |
| `normal` | $\\Phi(z)$ | linear | 0.5 | `probit`, `gaussian` |
| `gumbel` | $1 - e^{-e^{z}}$ | linear | 0.632 | `cloglog`, `log-weibull` |
| `reverse_gumbel` | $e^{-e^{-z}}$ | linear | 0.368 | `loglog` |
| `hyperbolic_secant` | $\\frac{2}{\\pi}\\arctan e^{\\pi z/2}$ | linear | 0.5 | `hsec` |
| `weibull` | $1 - e^{-e^{z}}$ | log | 0.632 | |
| `quick` | $1 - 2^{-e^{z}}$ | log | 0.5 | |

In GLM terms $G^{-1}$ is the link function, so `logit`, `probit`, and
`cloglog` select the logistic, normal, and Gumbel families.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

import numpy as np
from scipy import special

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

Kind = Literal[
    "logistic",
    "normal",
    "gumbel",
    "reverse_gumbel",
    "hyperbolic_secant",
]

_HALF_PI = math.pi / 2


@dataclass(frozen=True, slots=True)
class Link:
    """A sigmoid family $F(x) = G(k(t(x) - t(x_0)) + c)$.

    Attributes:
        name: Canonical family name.
        label: Human-readable name.
        kind: Which standardized CDF $G$ the family uses.
        log_x: Whether the family is defined on log intensity.
        offset: The constant $c$ added to the standardized axis.
        aliases: Alternative names accepted by
            [`get_link`][psychoanalyze.links.get_link].
    """

    name: str
    label: str
    kind: Kind
    log_x: bool = False
    offset: float = 0.0
    aliases: tuple[str, ...] = ()

    def cdf(self, z: ArrayLike) -> NDArray[np.float64]:
        """Evaluate the standardized CDF $G(z)$."""
        z = np.asarray(z, dtype=float)
        match self.kind:
            case "logistic":
                return special.expit(z)
            case "normal":
                return special.ndtr(z)
            case "gumbel":
                return -np.expm1(-np.exp(z))
            case "reverse_gumbel":
                return np.exp(-np.exp(-z))
            case "hyperbolic_secant":
                return np.arctan(np.exp(_HALF_PI * z)) / _HALF_PI

    def ppf(self, p: ArrayLike) -> NDArray[np.float64]:
        """Evaluate the inverse CDF $G^{-1}(p)$ (the GLM link function)."""
        p = np.asarray(p, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            match self.kind:
                case "logistic":
                    return special.logit(p)
                case "normal":
                    return special.ndtri(p)
                case "gumbel":
                    return np.log(-np.log1p(-p))
                case "reverse_gumbel":
                    return -np.log(-np.log(p))
                case "hyperbolic_secant":
                    return np.log(np.tan(_HALF_PI * p)) / _HALF_PI

    def pdf(self, z: ArrayLike) -> NDArray[np.float64]:
        """Evaluate the standardized density $G'(z)$."""
        z = np.asarray(z, dtype=float)
        match self.kind:
            case "logistic":
                g = special.expit(z)
                return g * (1.0 - g)
            case "normal":
                return np.exp(-0.5 * z**2) / math.sqrt(2 * math.pi)
            case "gumbel":
                return np.exp(z - np.exp(z))
            case "reverse_gumbel":
                return np.exp(-z - np.exp(-z))
            case "hyperbolic_secant":
                return 0.5 / np.cosh(_HALF_PI * z)

    def transform(self, x: ArrayLike) -> NDArray[np.float64]:
        """Map intensities onto the family's axis ($t(x)$)."""
        x = np.asarray(x, dtype=float)
        if not self.log_x:
            return x
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(x > 0, np.log(np.where(x > 0, x, 1.0)), -np.inf)

    def untransform(self, t: ArrayLike) -> NDArray[np.float64]:
        """Inverse of [`transform`][psychoanalyze.links.Link.transform]."""
        t = np.asarray(t, dtype=float)
        return np.exp(t) if self.log_x else t

    @property
    def f_at_threshold(self) -> float:
        """Value of $F$ at $x = x_0$."""
        return float(self.cdf(self.offset))

    @property
    def equation(self) -> str:
        """LaTeX expression for $F(x)$ in terms of $x_0$ and $k$."""
        if self.name in _EQUATIONS:
            return _EQUATIONS[self.name]
        axis = "k(\\ln x - \\ln x_0)" if self.log_x else _LINEAR
        return f"F(x) = G\\left({axis}\\right)"  # pragma: no cover - custom families


_LINEAR = "k(x - x_0)"
_EQUATIONS = {
    "logistic": f"F(x) = \\frac{{1}}{{1 + e^{{-{_LINEAR}}}}}",
    "normal": f"F(x) = \\Phi\\left({_LINEAR}\\right)",
    "gumbel": f"F(x) = 1 - \\exp\\left(-e^{{{_LINEAR}}}\\right)",
    "reverse_gumbel": f"F(x) = \\exp\\left(-e^{{-{_LINEAR}}}\\right)",
    "hyperbolic_secant": (
        "F(x) = \\frac{2}{\\pi}\\arctan\\left("
        f"e^{{\\frac{{\\pi}}{{2}}{_LINEAR}}}\\right)"
    ),
    "weibull": "F(x) = 1 - \\exp\\left(-(x / x_0)^{k}\\right)",
    "quick": "F(x) = 1 - 2^{-(x / x_0)^{k}}",
}


LINKS: dict[str, Link] = {
    link.name: link
    for link in (
        Link("logistic", "Logistic", "logistic", aliases=("logit",)),
        Link(
            "normal",
            "Cumulative normal",
            "normal",
            aliases=("probit", "gaussian", "cumulative_normal", "norm"),
        ),
        Link("gumbel", "Gumbel", "gumbel", aliases=("cloglog", "log_weibull")),
        Link("reverse_gumbel", "Reverse Gumbel", "reverse_gumbel", aliases=("loglog",)),
        Link(
            "hyperbolic_secant",
            "Hyperbolic secant",
            "hyperbolic_secant",
            aliases=("hsec", "sech"),
        ),
        Link("weibull", "Weibull", "gumbel", log_x=True),
        Link("quick", "Quick", "gumbel", log_x=True, offset=math.log(math.log(2))),
    )
}

_ALIASES: dict[str, str] = {
    alias: link.name for link in LINKS.values() for alias in (link.name, *link.aliases)
}


def _normalize(name: str) -> str:
    return name.strip().lower().replace("-", "_").replace(" ", "_")


def get_link(link: str | Link) -> Link:
    """Resolve a family name or alias to a [`Link`][psychoanalyze.links.Link].

    Args:
        link: A `Link` instance or a family name such as `"logit"`, `"probit"`,
            `"cloglog"`, `"weibull"`, or `"quick"` (case-insensitive).

    Returns:
        The matching `Link`.

    Raises:
        ValueError: If the name is not a known family or alias.

    Examples:
        >>> get_link("probit").name
        'normal'
    """
    if isinstance(link, Link):
        return link
    key = _ALIASES.get(_normalize(link))
    if key is None:
        options = ", ".join(sorted(_ALIASES))
        msg = f"Unknown link function {link!r}. Choose one of: {options}."
        raise ValueError(msg)
    return LINKS[key]


def available() -> list[str]:
    """List the canonical names of the built-in sigmoid families."""
    return list(LINKS)
