"""Adaptive psychophysical procedures.

Every procedure uses the same *ask/tell* interface, so it can drive a live
experiment (for example from PsychoPy) or a simulated observer:

```python
proc = PsiMethod(levels=np.linspace(0, 10, 41))
while not proc.finished:
    x = proc.next_intensity()
    response = present_stimulus(x)  # your experiment
    proc.update(x, response)
proc.estimate()
```

Procedures:

- [`Staircase`][psychoanalyze.adaptive.Staircase]: transformed (Levitt, 1971)
  and weighted (Kaernbach, 1991) up-down staircases.
- [`PsiMethod`][psychoanalyze.adaptive.PsiMethod]: Bayesian adaptive estimation
  of threshold, slope, and optionally guess and lapse rates (Kontsevich & Tyler,
  1999), including the Psi-marginal variant that treats chosen parameters as
  nuisances (Prins, 2013).
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import numpy as np
import polars as pl
from scipy import optimize, special

from psychoanalyze.links import get_link
from psychoanalyze.schemas import INTENSITY, RESULT, TRIAL

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from numpy.typing import ArrayLike, NDArray

    from psychoanalyze.psychometric import Psychometric

    LogPrior = Callable[..., ArrayLike]


class Procedure(ABC):
    """Base class for adaptive procedures (ask/tell interface)."""

    def __init__(self) -> None:
        """Start with an empty trial history."""
        self.history: list[dict[str, Any]] = []

    @abstractmethod
    def next_intensity(self) -> float:
        """Intensity to present on the next trial."""

    @abstractmethod
    def update(self, intensity: float, response: bool | int) -> None:
        """Record the response to a presented intensity."""

    @property
    def finished(self) -> bool:
        """Whether the stopping rule has been met."""
        return False

    @abstractmethod
    def estimate(self) -> dict[str, float]:
        """Current parameter estimates."""

    def trials(self) -> pl.DataFrame:
        """Trial history as a trial table (`Trial`, `Intensity`, `Result`, ...)."""
        if not self.history:
            return pl.DataFrame(
                {TRIAL: [], INTENSITY: [], RESULT: []},
                schema={TRIAL: pl.Int64, INTENSITY: pl.Float64, RESULT: pl.Int64},
            )
        return (
            pl.DataFrame(self.history)
            .with_columns(pl.int_range(pl.len(), dtype=pl.Int64).alias(TRIAL))
            .select([TRIAL, pl.exclude(TRIAL)])
        )


def _runs_probability(p: float, n_down: int, n_up: int) -> float:
    """Probability that `n_down` successes in a row occur before `n_up` failures.

    Feller's formula for competing success and failure runs in Bernoulli trials.
    """
    q = 1.0 - p
    a, b = p ** (n_down - 1), q ** (n_up - 1)
    return a * (1 - q**n_up) / (a + b - a * b)


@dataclass
class Staircase(Procedure):
    """Transformed and weighted up-down staircase.

    The intensity steps *down* after `n_down` consecutive "yes"/correct
    responses and *up* after `n_up` consecutive "no"/incorrect responses. Step
    sizes follow `steps`, advancing to the next size after each reversal.

    Use [`transformed`][psychoanalyze.adaptive.Staircase.transformed] for the
    classic 1-up/n-down rules and
    [`weighted`][psychoanalyze.adaptive.Staircase.weighted] for unequal steps
    that target any performance level.

    Args:
        start: Starting intensity.
        steps: Step sizes; after the last reversal-driven change the last size
            repeats.
        n_down: Consecutive yes responses needed to step down.
        n_up: Consecutive no responses needed to step up.
        up_ratio: Up step as a multiple of the down step.
        log_steps: Multiply/divide the intensity by `exp(step)` instead of
            adding/subtracting `step`; keeps intensities positive.
        min_intensity: Lower bound for intensities.
        max_intensity: Upper bound for intensities.
        max_trials: Stop after this many trials.
        max_reversals: Stop after this many reversals.
    """

    start: float
    steps: Sequence[float] = (1.0,)
    n_down: int = 1
    n_up: int = 1
    up_ratio: float = 1.0
    log_steps: bool = False
    min_intensity: float | None = None
    max_intensity: float | None = None
    max_trials: int | None = None
    max_reversals: int | None = None
    _intensity: float = field(init=False, repr=False)
    _run: int = field(default=0, init=False, repr=False)
    _direction: int = field(default=0, init=False, repr=False)
    _step_index: int = field(default=0, init=False, repr=False)
    reversals: list[float] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        """Validate settings and start at `start`."""
        Procedure.__init__(self)
        if self.n_down < 1 or self.n_up < 1:
            msg = "n_down and n_up must be positive"
            raise ValueError(msg)
        if not self.steps or any(s <= 0 for s in self.steps):
            msg = "steps must be positive"
            raise ValueError(msg)
        if self.log_steps and self.start <= 0:
            msg = "log_steps needs a positive start intensity"
            raise ValueError(msg)
        self._intensity = self._clip(self.start)

    @classmethod
    def transformed(
        cls,
        start: float,
        step: float | Sequence[float] = 1.0,
        *,
        n_down: int = 3,
        n_up: int = 1,
        **kwargs: Any,
    ) -> Staircase:
        """Levitt's transformed up-down rule (1-up/3-down targets 79.4%)."""
        steps = (step,) if isinstance(step, int | float) else tuple(step)
        return cls(start=start, steps=steps, n_down=n_down, n_up=n_up, **kwargs)

    @classmethod
    def weighted(
        cls,
        start: float,
        step: float | Sequence[float] = 1.0,
        *,
        target: float = 0.75,
        **kwargs: Any,
    ) -> Staircase:
        """Kaernbach's weighted 1-up/1-down rule converging on `target`."""
        if not 0 < target < 1:
            msg = "target must lie strictly between 0 and 1"
            raise ValueError(msg)
        steps = (step,) if isinstance(step, int | float) else tuple(step)
        return cls(
            start=start,
            steps=steps,
            n_down=1,
            n_up=1,
            up_ratio=target / (1 - target),
            **kwargs,
        )

    @property
    def target(self) -> float:
        """Probability of a yes response at which the staircase converges."""
        balance = self.up_ratio / (1 + self.up_ratio)

        def gap(p: float) -> float:
            return _runs_probability(p, self.n_down, self.n_up) - balance

        return float(optimize.brentq(gap, 1e-9, 1 - 1e-9))

    @property
    def step(self) -> float:
        """Current down-step size."""
        return float(self.steps[min(self._step_index, len(self.steps) - 1)])

    def _clip(self, x: float) -> float:
        low = -math.inf if self.min_intensity is None else self.min_intensity
        high = math.inf if self.max_intensity is None else self.max_intensity
        return float(min(max(x, low), high))

    def _move(self, x: float, direction: int) -> float:
        size = self.step * (self.up_ratio if direction > 0 else 1.0)
        if self.log_steps:
            return x * math.exp(direction * size)
        return x + direction * size

    def next_intensity(self) -> float:
        """Intensity for the next trial."""
        return self._intensity

    def update(self, intensity: float, response: bool | int) -> None:
        """Record a response and move the staircase."""
        yes = bool(response)
        if yes:
            self._run = self._run + 1 if self._run > 0 else 1
        else:
            self._run = self._run - 1 if self._run < 0 else -1
        direction = 0
        if self._run >= self.n_down:
            direction = -1
        elif -self._run >= self.n_up:
            direction = 1
        reversal = bool(direction and self._direction and direction != self._direction)
        self.history.append(
            {
                INTENSITY: float(intensity),
                RESULT: int(yes),
                "Step": self.step,
                "Reversal": reversal,
            }
        )
        if reversal:
            self.reversals.append(float(intensity))
            self._step_index += 1
        if direction:
            self._direction = direction
            self._run = 0
            self._intensity = self._clip(self._move(float(intensity), direction))

    @property
    def finished(self) -> bool:
        """Whether `max_trials` or `max_reversals` has been reached."""
        if self.max_trials is not None and len(self.history) >= self.max_trials:
            return True
        return (
            self.max_reversals is not None and len(self.reversals) >= self.max_reversals
        )

    def threshold(self, last: int | None = None) -> float:
        """Mean intensity over the last `last` reversals (all but the first two).

        Uses the geometric mean when `log_steps` is set. Returns NaN without
        reversals.
        """
        points = self.reversals
        if last is None:
            points = points[2:] if len(points) > 4 else points  # noqa: PLR2004
        else:
            points = points[-last:]
        if not points:
            return math.nan
        values = np.asarray(points)
        if self.log_steps:
            return float(np.exp(np.mean(np.log(values))))
        return float(np.mean(values))

    def estimate(self) -> dict[str, float]:
        """Threshold estimate and the performance level it targets."""
        return {
            "threshold": self.threshold(),
            "target": self.target,
            "reversals": float(len(self.reversals)),
        }


class PsiMethod(Procedure):
    """Bayesian adaptive estimation with the Psi method.

    Keeps a posterior over a grid of psychometric-function parameters and picks
    each stimulus to minimize the expected entropy of the posterior over the
    parameters of interest (Kontsevich & Tyler, 1999). Listing parameters in
    `nuisance` gives the Psi-marginal method (Prins, 2013), which spends no
    trials pinning down, for example, the lapse rate.

    Args:
        levels: Candidate stimulus intensities.
        x0: Threshold grid; defaults to 41 values spanning the levels.
        k: Slope grid; defaults to 25 log-spaced values.
        gamma: Guess rate, fixed or a grid.
        lam: Lapse rate, fixed or a grid.
        link: Sigmoid family.
        prior: Optional log-prior over the flattened grid, or a callable of the
            parameter arrays `(x0, k, gamma, lam)` returning log densities.
        nuisance: Parameters to marginalize out when choosing stimuli.
        max_trials: Stop after this many trials.
    """

    def __init__(
        self,
        levels: ArrayLike,
        *,
        x0: ArrayLike | None = None,
        k: ArrayLike | None = None,
        gamma: float | ArrayLike = 0.0,
        lam: float | ArrayLike = 0.0,
        link: str = "logistic",
        prior: ArrayLike | LogPrior | None = None,
        nuisance: Sequence[str] = (),
        max_trials: int | None = None,
    ) -> None:
        """Build the parameter grid and the likelihood table."""
        super().__init__()
        self.levels = np.sort(np.asarray(levels, dtype=float))
        self.link = get_link(link)
        lo, hi = float(self.levels.min()), float(self.levels.max())
        span = hi - lo if hi > lo else 1.0
        if x0 is None:
            if self.link.log_x:
                x0 = np.geomspace(max(lo, 1e-9), hi, 41)
            else:
                x0 = np.linspace(lo - 0.1 * span, hi + 0.1 * span, 41)
        if k is None:
            scale = math.log(hi / lo) if self.link.log_x and lo > 0 else span
            k = np.geomspace(0.5 / scale, 40 / scale, 25)
        self.grid: dict[str, NDArray[np.float64]] = {
            "x0": np.atleast_1d(np.asarray(x0, dtype=float)),
            "k": np.atleast_1d(np.asarray(k, dtype=float)),
            "gamma": np.atleast_1d(np.asarray(gamma, dtype=float)),
            "lam": np.atleast_1d(np.asarray(lam, dtype=float)),
        }
        unknown = set(nuisance) - set(self.grid)
        if unknown:
            msg = f"unknown nuisance parameters: {sorted(unknown)}"
            raise ValueError(msg)
        self.nuisance = tuple(nuisance)
        self.max_trials = max_trials
        mesh = np.meshgrid(*self.grid.values(), indexing="ij")
        self._shape = mesh[0].shape
        self._params = {
            name: m.ravel() for name, m in zip(self.grid, mesh, strict=True)
        }
        self._table = self._psi(self.levels)
        if prior is None:
            log_prior = np.zeros(self._table.shape[0])
        elif callable(prior):
            log_prior = np.asarray(
                prior(
                    self._params["x0"],
                    self._params["k"],
                    self._params["gamma"],
                    self._params["lam"],
                ),
                dtype=float,
            )
        else:
            log_prior = np.asarray(prior, dtype=float).ravel()
        self._log_post = log_prior - _logsumexp(log_prior)

    def _psi(self, x: NDArray[np.float64]) -> NDArray[np.float64]:
        p = self._params
        t = self.link.transform(x)[None, :]
        z = (
            p["k"][:, None] * (t - self.link.transform(p["x0"])[:, None])
            + self.link.offset
        )
        psi = p["gamma"][:, None] + (1 - p["gamma"] - p["lam"])[
            :, None
        ] * self.link.cdf(z)
        return np.clip(psi, 1e-12, 1 - 1e-12)

    @property
    def posterior(self) -> NDArray[np.float64]:
        """Posterior probabilities with one axis per parameter."""
        return np.exp(self._log_post).reshape(self._shape)

    def _interest_entropy(self, post: NDArray[np.float64]) -> NDArray[np.float64]:
        """Entropy of the marginal over non-nuisance parameters, per column."""
        if self.nuisance:
            axes = tuple(list(self.grid).index(name) for name in self.nuisance)
            shaped = post.reshape(*self._shape, post.shape[-1])
            post = shaped.sum(axis=axes).reshape(-1, post.shape[-1])
        return -special.xlogy(post, post).sum(axis=0)

    def expected_entropy(self) -> NDArray[np.float64]:
        """Expected posterior entropy after presenting each candidate level."""
        post = np.exp(self._log_post)[:, None]
        joint_yes = post * self._table
        joint_no = post * (1 - self._table)
        p_yes = joint_yes.sum(axis=0)
        p_no = 1 - p_yes
        h_yes = self._interest_entropy(joint_yes / np.maximum(p_yes, 1e-300))
        h_no = self._interest_entropy(joint_no / np.maximum(p_no, 1e-300))
        return p_yes * h_yes + p_no * h_no

    def next_intensity(self) -> float:
        """Level that minimizes the expected posterior entropy."""
        return float(self.levels[int(np.argmin(self.expected_entropy()))])

    def update(self, intensity: float, response: bool | int) -> None:
        """Bayes-update the posterior with one response."""
        x = float(intensity)
        matches = np.flatnonzero(np.isclose(self.levels, x))
        column = (
            self._table[:, matches[0]]
            if matches.size
            else self._psi(np.asarray([x]))[:, 0]
        )
        yes = bool(response)
        self._log_post = self._log_post + np.log(column if yes else 1 - column)
        self._log_post -= _logsumexp(self._log_post)
        est = self.estimate()
        self.history.append(
            {
                INTENSITY: x,
                RESULT: int(yes),
                "x0_mean": est["x0"],
                "x0_sd": est["x0_sd"],
                "k_mean": est["k"],
                "k_sd": est["k_sd"],
            }
        )

    @property
    def finished(self) -> bool:
        """Whether `max_trials` has been reached."""
        return self.max_trials is not None and len(self.history) >= self.max_trials

    def marginal(self, name: str) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
        """Grid values and marginal posterior probabilities of one parameter."""
        axis = list(self.grid).index(name)
        others = tuple(i for i in range(len(self._shape)) if i != axis)
        return self.grid[name], self.posterior.sum(axis=others)

    def estimate(self) -> dict[str, float]:
        """Posterior means and standard deviations of every parameter."""
        out: dict[str, float] = {}
        for name in self.grid:
            values, probs = self.marginal(name)
            mean = float(np.sum(values * probs))
            sd = float(np.sqrt(max(np.sum(probs * (values - mean) ** 2), 0.0)))
            out[name] = mean
            out[f"{name}_sd"] = sd
        return out

    def curve(self, x: ArrayLike | None = None, *, prob: float = 0.9) -> pl.DataFrame:
        """Posterior mean psychometric curve with a credible band.

        Returns:
            Columns `Intensity`, `psi` (posterior mean), `lower`, and `upper`.
        """
        xs = (
            np.linspace(self.levels.min(), self.levels.max(), 101)
            if x is None
            else np.asarray(x, dtype=float)
        )
        weights = np.exp(self._log_post)
        curves = self._psi(xs)
        mean = weights @ curves
        alpha = (1 - prob) / 2
        lower, upper = _weighted_quantiles(curves, weights, [alpha, 1 - alpha])
        return pl.DataFrame(
            {INTENSITY: xs, "psi": mean, "lower": lower, "upper": upper}
        )


def _logsumexp(values: NDArray[np.float64]) -> float:
    top = float(np.max(values))
    return top + float(np.log(np.sum(np.exp(values - top))))


def _weighted_quantiles(
    samples: NDArray[np.float64],
    weights: NDArray[np.float64],
    qs: Sequence[float],
) -> list[NDArray[np.float64]]:
    order = np.argsort(samples, axis=0)
    sorted_values = np.take_along_axis(samples, order, axis=0)
    cum = np.cumsum(weights[order], axis=0)
    cum /= cum[-1]
    out = []
    for q in qs:
        idx = np.argmax(cum >= q, axis=0)
        out.append(sorted_values[idx, np.arange(samples.shape[1])])
    return out


def run(
    procedure: Procedure,
    observer: Psychometric,
    n_trials: int | None = None,
    *,
    seed: int | np.random.Generator | None = None,
) -> pl.DataFrame:
    """Run a procedure against a simulated observer.

    Args:
        procedure: Any [`Procedure`][psychoanalyze.adaptive.Procedure].
        observer: The simulated observer's psychometric function.
        n_trials: Number of trials; defaults to the procedure's stopping rule.
        seed: Seed or generator for the observer's responses.

    Returns:
        The procedure's trial history (see
        [`Procedure.trials`][psychoanalyze.adaptive.Procedure.trials]).
    """
    if n_trials is None and not _has_stopping_rule(procedure):
        msg = "pass n_trials or give the procedure a stopping rule"
        raise ValueError(msg)
    rng = np.random.default_rng(seed)
    count = 0
    while not procedure.finished and (n_trials is None or count < n_trials):
        x = procedure.next_intensity()
        response = bool(rng.random() < float(observer(x)))
        procedure.update(x, response)
        count += 1
    return procedure.trials()


def _has_stopping_rule(procedure: Procedure) -> bool:
    return any(
        getattr(procedure, attr, None) is not None
        for attr in ("max_trials", "max_reversals")
    )
