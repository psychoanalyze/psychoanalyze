import math

import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa
from psychoanalyze.adaptive import PsiMethod, Staircase, run


@pytest.mark.parametrize(
    ("n_up", "n_down", "target"),
    [(1, 1, 0.5), (1, 2, 0.7071), (1, 3, 0.7937), (2, 1, 0.2929), (1, 4, 0.8409)],
)
def test_transformed_staircase_targets(n_up, n_down, target):
    assert Staircase(start=0, n_up=n_up, n_down=n_down).target == pytest.approx(
        target, abs=1e-4
    )


@pytest.mark.parametrize("target", [0.6, 0.75, 0.9])
def test_weighted_staircase_targets(target):
    assert Staircase.weighted(start=0, target=target).target == pytest.approx(target)


def test_steps_shrink_after_reversals_and_respect_bounds():
    stair = Staircase(
        start=0.0, steps=(1.0, 0.5), min_intensity=-1.0, max_intensity=1.0
    )
    for response in [True, True, False, False, False]:
        stair.update(stair.next_intensity(), response)
    assert stair.reversals == [-1.0]
    assert stair.step == 0.5
    assert stair.next_intensity() == 0.5


def test_log_steps_keep_intensities_positive():
    stair = Staircase(start=1.0, steps=(math.log(2),), log_steps=True)
    for _ in range(10):
        stair.update(stair.next_intensity(), True)
    assert stair.next_intensity() == pytest.approx(2.0**-10)


def test_staircase_converges_on_its_target():
    observer = pa.Psychometric(x0=1.0, k=3.0)
    stair = Staircase.transformed(
        start=3.0, step=[0.4, 0.2, 0.1], n_down=3, max_reversals=40
    )
    run(stair, observer, seed=0)
    expected = observer.inverse(stair.target)
    assert stair.threshold() == pytest.approx(expected, abs=0.15)
    assert stair.finished


def test_staircase_history_marks_reversals():
    stair = Staircase.transformed(start=2.0, step=0.5, max_trials=40)
    history = run(stair, pa.Psychometric(), seed=1)
    assert history.columns == ["Trial", "Intensity", "Result", "Step", "Reversal"]
    assert history.height == 40
    assert history.get_column("Reversal").sum() == len(stair.reversals)


def test_psi_method_estimates_threshold_and_slope():
    observer = pa.Psychometric(x0=1.0, k=3.0)
    psi = PsiMethod(levels=np.linspace(-1, 3, 41), max_trials=150)
    history = run(psi, observer, seed=3)
    est = psi.estimate()
    assert est["x0"] == pytest.approx(1.0, abs=3 * est["x0_sd"] + 0.05)
    assert est["k"] == pytest.approx(3.0, abs=3 * est["k_sd"])
    assert (
        history.get_column("x0_sd").to_list()[-1]
        < history.get_column("x0_sd").to_list()[0]
    )


def test_psi_marginal_with_lapse_nuisance():
    psi = PsiMethod(
        levels=np.linspace(-2, 2, 21),
        lam=[0.0, 0.02, 0.05],
        nuisance=["lam"],
        max_trials=40,
    )
    run(psi, pa.Psychometric(lam=0.02), seed=4)
    values, probs = psi.marginal("lam")
    assert values.tolist() == [0.0, 0.02, 0.05]
    assert probs.sum() == pytest.approx(1.0)


def test_psi_accepts_off_grid_intensities_and_priors():
    prior = lambda x0, k, gamma, lam: -0.5 * x0**2  # noqa: E731, ARG005
    psi = PsiMethod(levels=[-1.0, 0.0, 1.0], prior=prior)
    psi.update(0.37, True)
    assert psi.posterior.sum() == pytest.approx(1.0)
    curve = psi.curve([-1.0, 0.0, 1.0], prob=0.8)
    assert (curve.get_column("lower") <= curve.get_column("upper")).all()


def test_unknown_nuisance_parameter():
    with pytest.raises(ValueError, match="nuisance"):
        PsiMethod(levels=[0.0, 1.0], nuisance=["tau"])


def test_run_requires_a_stopping_rule():
    with pytest.raises(ValueError, match="stopping rule"):
        run(PsiMethod(levels=[0.0, 1.0]), pa.Psychometric())


def test_empty_history_has_a_schema():
    trials = Staircase(start=0).trials()
    assert trials.schema == pl.Schema(
        {"Trial": pl.Int64, "Intensity": pl.Float64, "Result": pl.Int64}
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"n_down": 0},
        {"steps": ()},
        {"steps": (-1.0,)},
        {"start": 0.0, "log_steps": True},
    ],
)
def test_invalid_staircases(kwargs):
    with pytest.raises(ValueError):
        Staircase(**{"start": 1.0, **kwargs})
