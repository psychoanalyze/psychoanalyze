"""Model specification: priors and structure of a Bayesian psychometric model."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, fields, replace
from typing import TYPE_CHECKING, Any, Literal

import numpy as np

from psychoanalyze.bayes.priors import (
    LOCATION_PRIORS,
    SCALE_PRIORS,
    Beta,
    Gamma,
    HalfNormal,
    LogNormal,
    Normal,
    coerce,
)

if TYPE_CHECKING:
    from psychoanalyze.bayes.priors import LocationPrior, ScalePrior
    from psychoanalyze.links import Link

Pooling = Literal["partial", "none", "complete"]
Slope = Literal["block", "subject", "shared"]
Rates = Literal["shared", "block"]
Likelihood = Literal["binomial", "beta-binomial"]

_LOGIT_90 = math.log(9)  # logit(0.9): half the 10%-90% width of a logistic


def required[T](value: T | None, name: str) -> T:
    """A prior that has been filled in by `Priors.resolved`.

    Raises:
        ValueError: The prior is still unset.
    """
    if value is None:
        msg = f"the {name} prior is unset; resolve the priors against the data first"
        raise ValueError(msg)
    return value


@dataclass(frozen=True)
class Priors:
    """Priors on the psychometric parameters, in data units.

    Unset priors get weakly informative defaults scaled to the tested
    intensities (see [`resolved`][psychoanalyze.bayes.spec.Priors.resolved]).

    Attributes:
        x0: Threshold (location). For log-axis families (Weibull, Quick) this is
            a prior on $\\log x_0$.
        k: Slope; must have positive support.
        gamma: Guess rate: a fixed number or a prior (e.g. `Beta(1, 9)`).
        lam: Lapse rate: a fixed number or a prior.
        x0_sd: Between-block spread of thresholds (hierarchical models).
        subject_sd: Between-subject spread of thresholds (hierarchical models).
        log_k_sd: Between-block spread of log slopes (hierarchical models).
        kappa: Concentration of the beta-binomial likelihood (overdispersion).
    """

    x0: LocationPrior | None = None
    k: ScalePrior | None = None
    gamma: Beta | float = 0.0
    lam: Beta | float = field(default_factory=lambda: Beta(1, 19))
    x0_sd: ScalePrior | None = None
    subject_sd: ScalePrior | None = None
    log_k_sd: ScalePrior = field(default_factory=lambda: HalfNormal(0.5))
    kappa: ScalePrior = field(default_factory=lambda: Gamma(2, 0.1))

    @classmethod
    def from_dict(cls, values: dict[str, Any]) -> Priors:
        """Build from a mapping of names to priors, notation strings, or numbers.

        Raises:
            TypeError: A name is not a prior of the model.
        """
        aliases = {"lambda": "lam", "x_0": "x0", "slope": "k", "threshold": "x0"}
        kwargs: dict[str, Any] = {
            aliases.get(k, k): coerce(v) for k, v in values.items()
        }
        names = [f.name for f in fields(cls)]
        unknown = sorted(set(kwargs) - set(names))
        if unknown:
            msg = f"unknown priors {unknown}; expected some of {names}"
            raise TypeError(msg)
        return cls(**kwargs)

    def resolved(self, t: np.ndarray) -> Priors:
        """Fill unset priors with defaults scaled to the transformed intensities `t`.

        Defaults: the threshold is centered on the tested range with half a
        range of spread (95% of thresholds within the range widened by half on
        each side, since tested ranges are chosen to bracket the threshold), the
        slope covers 10%-90% widths from a few percent of the range to twice the
        range, and between-unit spreads are typically under a quarter range.
        """
        finite = t[np.isfinite(t)]
        low, high = (
            (float(finite.min()), float(finite.max())) if finite.size else (0.0, 1.0)
        )
        span = high - low if high > low else 1.0
        center = (low + high) / 2
        k_median = 2 * _LOGIT_90 / (0.5 * span)
        return replace(
            self,
            x0=self.x0 if self.x0 is not None else Normal(center, span / 2),
            k=self.k if self.k is not None else LogNormal(math.log(k_median), 1.0),
            x0_sd=self.x0_sd if self.x0_sd is not None else HalfNormal(span / 4),
            subject_sd=self.subject_sd
            if self.subject_sd is not None
            else HalfNormal(span / 4),
        )

    def validate(self) -> None:
        """Check that each prior has a compatible family and support."""
        if self.x0 is not None and not isinstance(self.x0, LOCATION_PRIORS):
            msg = f"the threshold prior must be Normal or Uniform, got {self.x0}"
            raise TypeError(msg)
        if self.k is not None and not isinstance(self.k, SCALE_PRIORS):
            msg = (
                f"the slope prior needs positive support (e.g. LogNormal), got {self.k}"
            )
            raise TypeError(msg)
        for name in ("gamma", "lam"):
            value = getattr(self, name)
            if isinstance(value, int | float) and not 0 <= value < 1:
                msg = f"a fixed {name} must lie in [0, 1)"
                raise ValueError(msg)
            if not isinstance(value, int | float) and not isinstance(value, Beta):
                msg = f"the {name} prior must be a Beta distribution or a number"
                raise TypeError(msg)
        for name in ("x0_sd", "subject_sd", "log_k_sd", "kappa"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, SCALE_PRIORS):
                msg = f"the {name} prior needs positive support, got {value}"
                raise TypeError(msg)

    def describe(self) -> dict[str, str]:
        """Human-readable summary of every prior."""
        return {
            name: (
                f"fixed at {value:g}" if isinstance(value, int | float) else str(value)
            )
            for name, value in (
                ("x0", self.x0),
                ("k", self.k),
                ("gamma", self.gamma),
                ("lambda", self.lam),
                ("x0_sd", self.x0_sd),
                ("subject_sd", self.subject_sd),
                ("log_k_sd", self.log_k_sd),
                ("kappa", self.kappa),
            )
            if value is not None
        }


@dataclass(frozen=True)
class ModelSpec:
    """Structure of a Bayesian psychometric model.

    Attributes:
        link: Sigmoid family.
        pooling: `partial` (hierarchical: blocks share a population, nested in
            subjects when there are several), `none` (independent blocks), or
            `complete` (one function for all blocks).
        slope: Vary slopes by `block`, by `subject`, or keep one `shared` slope.
        rates: Free guess and lapse rates are `shared` by all blocks or vary by
            `block`.
        likelihood: `binomial`, or `beta-binomial` for overdispersed counts.
        centered: Use the centered parameterization of the hierarchy (the
            default non-centered form usually samples better with few trials
            per block).
        priors: Parameter priors.
    """

    link: str = "logistic"
    pooling: Pooling = "partial"
    slope: Slope = "block"
    rates: Rates = "shared"
    likelihood: Likelihood = "binomial"
    centered: bool = False
    priors: Priors = field(default_factory=Priors)

    def __post_init__(self) -> None:
        """Validate options."""
        options = {
            "pooling": ("partial", "none", "complete"),
            "slope": ("block", "subject", "shared"),
            "rates": ("shared", "block"),
            "likelihood": ("binomial", "beta-binomial"),
        }
        for name, allowed in options.items():
            if getattr(self, name) not in allowed:
                msg = f"{name} must be one of {allowed}, got {getattr(self, name)!r}"
                raise ValueError(msg)
        self.priors.validate()

    def label(self) -> str:
        """Short description for tables and legends."""
        parts = [self.link, f"{self.pooling} pooling"]
        if self.slope != "block":
            parts.append(f"{self.slope} slope")
        if self.likelihood != "binomial":
            parts.append(self.likelihood)
        return ", ".join(parts)

    def link_(self) -> Link:
        """The resolved sigmoid family."""
        from psychoanalyze.links import get_link  # noqa: PLC0415

        return get_link(self.link)
