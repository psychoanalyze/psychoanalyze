import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa

# Legacy test modules for subsystems rebuilt later in this stack.
collect_ignore = [
    "test_bayes.py",
    "test_dashboard.py",
    "test_strength_duration.py",
    "test_weber.py",
]


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(0)


@pytest.fixture
def simulation() -> pa.Simulation:
    return pa.simulate(
        {"x0": 1.0, "k": 3.0},
        n_blocks=2,
        subjects=2,
        trials_per_level=40,
        seed=0,
    )


@pytest.fixture
def trials(simulation: pa.Simulation) -> pl.DataFrame:
    return simulation.trials


@pytest.fixture
def small_trials() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "Block": [0, 0, 0, 0, 1, 1, 1, 1],
            "Intensity": [0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 1.0, 1.0],
            "Result": [0, 1, 1, 1, 0, 0, 0, 1],
        }
    )
