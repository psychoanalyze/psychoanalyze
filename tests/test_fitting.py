import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa


def big_simulation(
    psi: pa.Psychometric, *, seed: int = 0, n: int = 400
) -> pa.Simulation:
    return pa.simulate(
        psi,
        levels=psi.levels(9, p_low=0.03, p_high=0.97),
        trials_per_level=n,
        seed=seed,
    )


@pytest.mark.parametrize("link", ["logistic", "normal", "gumbel", "weibull", "quick"])
def test_recovers_parameters(link):
    truth = pa.Psychometric(x0=2.0, k=3.0, link=link)
    result = pa.fit(big_simulation(truth).trials, link=link)
    row = result.params.row(0, named=True)
    assert row["x0"] == pytest.approx(2.0, rel=0.05)
    assert row["k"] == pytest.approx(3.0, rel=0.15)
    assert row["converged"]
    assert row["x0_ci_low"] < row["x0"] < row["x0_ci_high"]


def test_threshold_is_minus_intercept_over_slope(trials):
    params = pa.fit(trials).params
    assert np.allclose(params["threshold"], -params["intercept"] / params["slope"])


def test_two_alternative_forced_choice_with_fixed_guess_rate():
    truth = pa.Psychometric(x0=1.0, k=4.0, gamma=0.5)
    result = pa.fit(big_simulation(truth, seed=1).trials, gamma=0.5)
    row = result.params.row(0, named=True)
    assert row["gamma"] == 0.5
    assert row["x0"] == pytest.approx(1.0, abs=0.08)


def test_free_lapse_rate_is_estimated_within_bounds():
    truth = pa.Psychometric(x0=0.0, k=3.0, lam=0.04)
    result = pa.fit(big_simulation(truth, seed=2, n=800).trials, lam="free")
    lam = result.params.get_column("lambda").item()
    assert 0.0 <= lam <= 0.06
    assert lam == pytest.approx(0.04, abs=0.02)


def test_bounds_and_free_guess_rate():
    truth = pa.Psychometric(x0=0.0, k=2.0, gamma=0.2)
    result = pa.fit(big_simulation(truth, seed=3).trials, gamma=(0.0, 0.4))
    assert result.params.get_column("gamma").item() == pytest.approx(0.2, abs=0.05)


def test_wald_intervals_have_roughly_nominal_coverage():
    truth = pa.Psychometric(x0=1.0, k=2.0)
    sim = pa.simulate(
        truth, levels=truth.levels(7), trials_per_level=30, n_blocks=60, seed=4
    )
    params = pa.fit(sim.trials).params
    covered = (params["x0_ci_low"] <= 1.0) & (params["x0_ci_high"] >= 1.0)
    assert covered.mean() >= 0.85


def test_bootstrap_intervals_and_goodness_of_fit(simulation):
    one_block = simulation.trials.filter(pl.col("Subject") == "A", pl.col("Block") == 0)
    row = pa.fit(one_block, ci="bootstrap", n_boot=40, seed=1).params.row(0, named=True)
    assert row["x0_ci_low"] < row["x0"] < row["x0_ci_high"]
    assert 0 < row["p_gof_boot"] <= 1
    assert 0 <= row["p_gof"] <= 1


def test_points_and_trials_give_identical_fits(trials):
    from_trials = pa.fit(trials, ci=None).params
    from_points = pa.fit(pa.aggregate(trials), ci=None).params
    assert np.allclose(from_trials["x0"], from_points["x0"])


def test_degenerate_blocks_do_not_crash():
    flat = pl.DataFrame({"Intensity": [1.0, 2.0, 3.0] * 5, "Result": [0] * 15})
    row = pa.fit(flat).params.row(0, named=True)
    assert not row["converged"]


def test_compare_links_prefers_the_generating_family():
    truth = pa.Psychometric(x0=3.0, k=4.0, link="weibull")
    table = pa.compare_links(big_simulation(truth, seed=5, n=600).trials)
    assert table.get_column("link")[0] in {"weibull", "gumbel"}
    assert table.get_column("weight").sum() == pytest.approx(1.0)
    assert table.get_column("delta_aic")[0] == 0.0


def test_compare_links_skips_families_that_cannot_fit():
    data = pl.DataFrame({"Intensity": [-1.0, 0.0, 1.0] * 4, "Result": [0, 1, 1] * 4})
    with pytest.warns(UserWarning, match="weibull"):
        table = pa.compare_links(data, links=["logistic", "weibull"])
    assert table.get_column("link").to_list() == ["logistic"]


def test_result_accessors(simulation):
    result = pa.fit(simulation.trials)
    psi = result.psychometric(Subject="A", Block=1)
    assert isinstance(psi, pa.Psychometric)
    assert len(result.psychometrics()) == 4
    curves = result.curves(n=50)
    assert curves.height == 200
    assert curves.columns == ["Subject", "Block", "Intensity", "psi"]
    assert np.allclose(result.predict([1.0], Subject="A", Block=1), psi([1.0]))
    assert "residual" in result.points.columns
    with pytest.raises(KeyError, match="matches 2 blocks"):
        result.psychometric(Subject="A")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"gamma": 0.6, "lam": 0.5},
        {"lam": "loose"},
        {"gamma": (0.5, 0.2)},
        {"ci": "jackknife"},
    ],
)
def test_invalid_settings(trials, kwargs):
    with pytest.raises(ValueError):
        pa.fit(trials, **kwargs)
