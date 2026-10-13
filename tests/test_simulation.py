import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa


def test_constant_stimuli_design_is_balanced():
    sim = pa.simulate(
        {"x0": 0, "k": 2}, levels=5, trials_per_level=12, n_blocks=3, seed=1
    )
    counts = sim.trials.group_by(["Block", "Intensity"]).len()
    assert counts.height == 15
    assert (counts.get_column("len") == 12).all()
    assert sim.trials.get_column("Block").n_unique() == 3
    assert sim.truth.height == 3


def test_random_design_draws_levels_with_replacement():
    sim = pa.simulate(
        levels=[1.0, 2.0, 3.0], design="random", trials_per_block=90, seed=2
    )
    counts = sim.trials.group_by("Intensity").len().get_column("len")
    assert sim.trials.height == 90
    assert counts.n_unique() > 1


def test_subjects_are_named_and_tracked():
    sim = pa.simulate(subjects=["U", "Y"], n_blocks=2, seed=3)
    assert sim.trials.columns[0] == "Subject"
    assert sim.truth.select("Subject", "Block").rows() == [
        ("U", 0),
        ("U", 1),
        ("Y", 0),
        ("Y", 1),
    ]
    assert pa.simulate(subjects=30).truth.get_column("Subject")[-1] == "S29"


def test_seeds_make_simulations_reproducible():
    a = pa.simulate(n_blocks=2, block_spread={"x0": 0.3}, seed=7)
    b = pa.simulate(n_blocks=2, block_spread={"x0": 0.3}, seed=7)
    assert a.trials.equals(b.trials)
    assert a.truth.equals(b.truth)


def test_spread_scatters_block_parameters():
    sim = pa.simulate(
        {"x0": 0.0, "k": 1.0, "lam": 0.05},
        n_blocks=200,
        trials_per_level=1,
        block_spread={"x0": 0.5, "k": 0.2, "lam": 0.3},
        seed=4,
    )
    truth = sim.truth
    assert truth.get_column("x0").std() == pytest.approx(0.5, rel=0.2)
    assert np.log(truth.get_column("k").to_numpy()).std() == pytest.approx(
        0.2, rel=0.25
    )
    assert truth.get_column("lambda").n_unique() > 1


def test_learning_trend_lowers_thresholds():
    sim = pa.simulate({"x0": 2.0}, n_blocks=5, learning_rate=-0.25, seed=5)
    assert np.allclose(np.diff(sim.truth.get_column("x0").to_numpy()), -0.25)


def test_log_axis_families_keep_thresholds_positive():
    sim = pa.simulate(
        pa.Psychometric(x0=50.0, k=3.0, link="weibull"),
        n_blocks=20,
        block_spread={"x0": 0.5},
        seed=6,
    )
    assert (sim.truth.get_column("x0") > 0).all()
    assert (sim.trials.get_column("Intensity") > 0).all()


def test_results_follow_the_psychometric_function():
    psi = pa.Psychometric(x0=0.0, k=1.5, gamma=0.2, lam=0.05)
    sim = pa.simulate(psi, levels=[-3.0, 0.0, 3.0], trials_per_level=4000, seed=8)
    rates = sim.points().sort("Intensity").get_column("Hit Rate").to_numpy()
    assert np.allclose(rates, psi(np.array([-3.0, 0.0, 3.0])), atol=0.025)


def test_points_helper_aggregates(simulation):
    assert simulation.points().get_column("n trials").sum() == simulation.trials.height


@pytest.mark.parametrize(
    "kwargs",
    [{"subjects": 0}, {"n_blocks": 0}, {"levels": []}, {"design": "staircase"}],
)
def test_invalid_designs(kwargs):
    with pytest.raises(ValueError):
        pa.simulate(**kwargs)


def test_spread_rejects_unknown_parameters():
    with pytest.raises(ValueError, match="unknown"):
        pa.Spread.coerce({"tau": 1.0})


def test_trials_have_canonical_columns(simulation):
    assert simulation.trials.columns == [
        "Subject",
        "Block",
        "Trial",
        "Intensity",
        "Result",
    ]
    assert simulation.trials.schema["Result"] == pl.Int64
