"""Simulate psychophysical experiments.

[`simulate`][psychoanalyze.simulation.simulate] draws trials from a hierarchical
generative model:

1. a **population** psychometric function,
2. **subject**-level parameters scattered around the population,
3. **block**-level parameters scattered around each subject (optionally with a
   learning trend across blocks),
4. **trials** whose binary results are Bernoulli draws from each block's
   psychometric function.

The ground-truth parameters of every block are returned with the trials so
fitting procedures can be checked for parameter recovery.
"""

from __future__ import annotations

import string
from dataclasses import dataclass, fields
from typing import TYPE_CHECKING, Any, Literal

import numpy as np
import polars as pl
from scipy import special

from psychoanalyze.psychometric import Psychometric
from psychoanalyze.schemas import BLOCK, INTENSITY, RESULT, SUBJECT, TRIAL

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from numpy.typing import ArrayLike, NDArray

Design = Literal["constant", "random"]


@dataclass(frozen=True, slots=True)
class Spread:
    """Between-unit variability of psychometric parameters.

    Attributes:
        x0: Standard deviation of thresholds, in intensity units (in log units
            for log-axis families such as Weibull).
        k: Standard deviation of log slopes, so slopes vary multiplicatively.
        gamma: Standard deviation of guess rates on the logit scale.
        lam: Standard deviation of lapse rates on the logit scale.
    """

    x0: float = 0.0
    k: float = 0.0
    gamma: float = 0.0
    lam: float = 0.0

    @classmethod
    def coerce(cls, value: Spread | Mapping[str, float] | float | None) -> Spread:
        """Build from a mapping, a threshold SD, or `None` (no spread)."""
        if value is None:
            return cls()
        if isinstance(value, Spread):
            return value
        if isinstance(value, int | float):
            return cls(x0=float(value))
        names = {f.name for f in fields(cls)}
        aliases = {"lambda": "lam", "x_0": "x0", "slope": "k", "threshold": "x0"}
        kwargs = {aliases.get(key, key): float(v) for key, v in value.items()}
        unknown = set(kwargs) - names
        if unknown:
            msg = f"unknown spread parameters: {sorted(unknown)}"
            raise ValueError(msg)
        return cls(**kwargs)


@dataclass(frozen=True)
class Simulation:
    """Simulated trials together with the parameters that generated them.

    Attributes:
        trials: Trial table (`Subject`, `Block`, `Trial`, `Intensity`, `Result`).
        truth: One row per block with the generating `x0`, `k`, `gamma`,
            `lambda`, and `link`.
        levels: Stimulus levels used by the design.
        population: The population-level psychometric function.
    """

    trials: pl.DataFrame
    truth: pl.DataFrame
    levels: NDArray[np.float64]
    population: Psychometric

    def points(self, **kwargs: Any) -> pl.DataFrame:
        """Aggregate the simulated trials into points."""
        from psychoanalyze.data.points import from_trials  # noqa: PLC0415

        return from_trials(self.trials, **kwargs)


def subject_names(n: int) -> list[str]:
    """Letters `A`, `B`, ... followed by `S26`, `S27`, ... for large `n`."""
    letters = string.ascii_uppercase
    return [letters[i] if i < len(letters) else f"S{i}" for i in range(n)]


def _perturb(
    base: Psychometric,
    spread: Spread,
    rng: np.random.Generator,
    *,
    shift: float = 0.0,
) -> Psychometric:
    log_x = base.family.log_x
    x0 = base.x0
    if log_x:
        x0 = float(x0 * np.exp(rng.normal(0, spread.x0) + shift))
    else:
        x0 = float(x0 + rng.normal(0, spread.x0) + shift)
    k = float(base.k * np.exp(rng.normal(0, spread.k)))

    def rate(value: float, sd: float) -> float:
        if value <= 0 or sd <= 0:
            return value
        return float(special.expit(special.logit(value) + rng.normal(0, sd)))

    gamma, lam = rate(base.gamma, spread.gamma), rate(base.lam, spread.lam)
    total = gamma + lam
    if total >= 0.99:  # noqa: PLR2004
        gamma, lam = gamma * 0.99 / total, lam * 0.99 / total
    return base.replace(x0=x0, k=k, gamma=gamma, lam=lam)


def _population(psi: Psychometric | Mapping[str, Any] | None) -> Psychometric:
    if psi is None:
        return Psychometric()
    if isinstance(psi, Psychometric):
        return psi
    return Psychometric.from_dict(psi)


def _subjects(subjects: int | Sequence[str]) -> tuple[list[str], bool]:
    """Subject names and whether to add a `Subject` column."""
    if isinstance(subjects, int):
        if subjects < 1:
            msg = "subjects must be at least 1"
            raise ValueError(msg)
        return subject_names(subjects), subjects > 1
    return [str(s) for s in subjects], True


def _block_trials(
    psi: Psychometric,
    x: NDArray[np.float64],
    keys: Mapping[str, Any],
    rng: np.random.Generator,
) -> pl.DataFrame:
    result = (rng.random(x.size) < psi(x)).astype(np.int64)
    frame = pl.DataFrame(
        {
            TRIAL: np.arange(x.size, dtype=np.int64),
            INTENSITY: x,
            RESULT: result,
        }
    )
    return frame.with_columns(
        pl.lit(value, dtype=pl.Int64 if isinstance(value, int) else None).alias(key)
        for key, value in keys.items()
    )


def _truth(psi: Psychometric) -> dict[str, Any]:
    params = psi.to_dict()
    return {
        "x0": params["x0"],
        "k": params["k"],
        "gamma": params["gamma"],
        "lambda": params["lambda"],
        "threshold": psi.x0,
        "intercept": psi.intercept,
        "slope": psi.slope,
        "link": psi.link,
    }


def _default_levels(psi: Psychometric, n: int, spread_x0: float) -> NDArray[np.float64]:
    lo, hi = psi.range(0.03, 0.97)
    if psi.family.log_x:
        factor = float(np.exp(2 * spread_x0))
        return np.geomspace(lo / factor, hi * factor, n)
    return np.linspace(lo - 2 * spread_x0, hi + 2 * spread_x0, n)


def simulate(
    psi: Psychometric | Mapping[str, Any] | None = None,
    *,
    levels: ArrayLike | int = 7,
    trials_per_level: int = 20,
    n_blocks: int = 1,
    subjects: int | Sequence[str] = 1,
    design: Design = "constant",
    trials_per_block: int | None = None,
    subject_spread: Spread | Mapping[str, float] | float | None = None,
    block_spread: Spread | Mapping[str, float] | float | None = None,
    learning_rate: float = 0.0,
    shuffle: bool = True,
    seed: int | np.random.Generator | None = None,
) -> Simulation:
    """Simulate a (possibly multi-subject, multi-block) experiment.

    Args:
        psi: Population psychometric function, or a mapping of its parameters.
            Defaults to a standard logistic function.
        levels: Stimulus levels, or how many to space evenly across the
            population function (widened to cover between-unit spread).
        trials_per_level: Trials per level per block (`constant` design).
        n_blocks: Blocks per subject.
        subjects: Number of subjects or their names. A `Subject` column is
            added when there is more than one subject or names are given.
        design: `constant` presents every level `trials_per_level` times
            (method of constant stimuli); `random` draws each trial's level
            uniformly, giving unbalanced counts.
        trials_per_block: Trials per block for the `random` design; defaults
            to `trials_per_level * len(levels)`.
        subject_spread: Variability of subjects around the population.
        block_spread: Variability of blocks around their subject.
        learning_rate: Change in threshold per block (in log units for
            log-axis families); negative values model improvement with practice.
        shuffle: Randomize trial order within each block.
        seed: Seed or generator for reproducibility.

    Returns:
        A [`Simulation`][psychoanalyze.simulation.Simulation] with trials and the
        ground-truth parameters of every block.

    Examples:
        >>> sim = simulate({"x0": 0, "k": 2}, n_blocks=3, trials_per_level=10, seed=1)
        >>> sim.trials.columns
        ['Block', 'Trial', 'Intensity', 'Result']
        >>> sim.trials.height, sim.truth.height
        (210, 3)
    """
    rng = np.random.default_rng(seed)
    population = _population(psi)
    sub_spread = Spread.coerce(subject_spread)
    blk_spread = Spread.coerce(block_spread)
    names, with_subject = _subjects(subjects)
    if n_blocks < 1:
        msg = "n_blocks must be at least 1"
        raise ValueError(msg)
    if design not in {"constant", "random"}:
        msg = f"unknown design {design!r}; use 'constant' or 'random'"
        raise ValueError(msg)
    if isinstance(levels, int):
        drift = abs(learning_rate) * (n_blocks - 1)
        total_sd = float(np.hypot(sub_spread.x0, blk_spread.x0)) + drift
        grid = _default_levels(population, levels, total_sd)
    else:
        grid = np.asarray(levels, dtype=float)
    if grid.ndim != 1 or grid.size == 0:
        msg = "levels must be a positive integer or a non-empty 1-D sequence"
        raise ValueError(msg)
    schedule = np.repeat(grid, trials_per_level) if design == "constant" else None
    n_trials = trials_per_block or trials_per_level * grid.size

    trial_frames: list[pl.DataFrame] = []
    truth_rows: list[dict[str, Any]] = []
    for name in names:
        subject_psi = _perturb(population, sub_spread, rng)
        for block in range(n_blocks):
            block_psi = _perturb(
                subject_psi, blk_spread, rng, shift=learning_rate * block
            )
            x = rng.choice(grid, size=n_trials) if schedule is None else schedule
            if shuffle:
                x = rng.permutation(x)
            keys: dict[str, Any] = {SUBJECT: name} if with_subject else {}
            keys[BLOCK] = block
            trial_frames.append(_block_trials(block_psi, x, keys, rng))
            truth_rows.append({**keys, **_truth(block_psi)})
    trials = pl.concat(trial_frames)
    order = [SUBJECT] if with_subject else []
    order += [BLOCK, TRIAL, INTENSITY, RESULT]
    return Simulation(
        trials=trials.select(order),
        truth=pl.DataFrame(truth_rows),
        levels=grid,
        population=population,
    )
