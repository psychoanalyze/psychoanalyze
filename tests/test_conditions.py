"""Bayesian fits across conditions: constraints, contrasts, and comparison."""

import numpy as np
import polars as pl
import pytest

from psychoanalyze.bayes import conditions
from psychoanalyze.bayes.conditions import ConditionFit, Parameter

SAMPLING = {"draws": 150, "tune": 200, "chains": 2, "seed": 42}


def palamedes() -> pl.DataFrame:
    """Two conditions in 2AFC (https://www.palamedestoolbox.org/modelcomparisons.html)."""
    return pl.DataFrame(
        {
            "Intensity": [-2, -1, 0, 1, 2] * 2,
            "Hits": [62, 73, 84, 93, 99, 55, 68, 75, 91, 98],
            "n trials": [100] * 10,
            "Condition": ["A"] * 5 + ["B"] * 5,
        }
    )


def separated() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "Intensity": [-3, -2, -1, 0, 1, 2, 3] * 2,
            "Hits": [
                *(218, 270, 350, 385, 391, 391, 392),
                *(200, 201, 212, 250, 327, 375, 389),
            ],
            "n trials": [400] * 14,
            "Condition": ["A"] * 7 + ["B"] * 7,
        }
    )


# Settings and validation: no sampling.


def test_options_override_only_what_they_name():
    config = conditions.from_options(
        {
            "family": "probit",
            "slope": {"mode": "separate", "distribution": "student_t"},
            "lapse": {"upper": 0.25},
        }
    )
    assert config.family == "probit"
    assert config.slope == Parameter("separate", (0, 1), 1, distribution="student_t")
    assert config.lapse.upper == 0.25
    assert config.lapse.mode == "shared"
    assert config.guess == ConditionFit().guess


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ([], "JSON object"),
        ({"colour": 1}, "Unknown Bayesian model setting"),
        ({"slope": {"shape": 2}}, "A parameter accepts"),
        ({"threshold": {"prior": [0]}}, "two numbers"),
    ],
)
def test_options_reject_malformed_settings(options, message):
    with pytest.raises(ValueError, match=message):
        conditions.from_options(options)


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"guess": {"mode": "fixed", "fixed": 0.75}}, "Guess and lapse bounds"),
        ({"family": "cauchy"}, "Unknown curve family"),
        ({"subject_sd": 0}, "subject standard deviation"),
        ({"slope": {"mode": "fixed", "fixed": -1}}, "Invalid fixed slope"),
        ({"lapse": {"distribution": "normal"}}, "Unknown prior distribution"),
        (
            {
                "threshold": {"mode": "fixed"},
                "slope": {"mode": "fixed"},
                "lapse": {"mode": "fixed"},
            },
            "at least one parameter free",
        ),
    ],
)
def test_settings_are_validated_before_sampling(options, message):
    with pytest.raises(ValueError, match=message):
        conditions.from_options(options).validate(2)


def test_fixed_values_expand_or_match_the_conditions():
    assert (
        conditions.Parameter("fixed", (0, 1), 0.5).fixed_values(3).tolist() == [0.5] * 3
    )
    with pytest.raises(ValueError, match="one per condition"):
        conditions.Parameter("fixed", (0, 1), (0.4, 0.5)).fixed_values(3)


@pytest.mark.parametrize("family", conditions.FAMILIES)
def test_curve_families_are_centered_on_their_midpoint(family):
    z = np.array([-5.0, -1.0, 0.0, 1.0, 5.0])
    values = conditions.cdf(z, family)
    assert values[2] == pytest.approx(0.5)
    assert (np.diff(values) > 0).all()


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (palamedes().drop("Condition"), "needs a Condition column"),
        (palamedes().with_columns(pl.lit("A").alias("Condition")), "at least two"),
        (
            palamedes().with_columns(pl.lit(" ").alias("Condition")),
            "non-empty condition",
        ),
        (palamedes().drop("Hits"), "Supply Intensity and binary Result"),
        (
            palamedes().with_columns(pl.col("Hits") * 2),
            "valid integer hit and trial counts",
        ),
        (
            palamedes().with_columns(pl.lit(1.0).alias("Intensity")),
            "more than one stimulus intensity",
        ),
    ],
)
def test_data_are_validated_before_sampling(data, message):
    with pytest.raises(ValueError, match=message):
        conditions.fit(data)


def test_rejects_conditions_confounded_with_subjects():
    data = pl.DataFrame(
        {
            "Subject": ["A", "A", "B", "B"],
            "Condition": ["control", "control", "test", "test"],
            "Intensity": [10, 20, 10, 20],
            "Result": [0, 1, 0, 1],
        }
    )
    with pytest.raises(ValueError, match="At least one subject"):
        conditions.fit(data)


def test_weibull_needs_positive_intensities():
    data = pl.DataFrame(
        {
            "Intensity": [0.0, 1.0, 0.0, 1.0],
            "Result": [0, 1, 0, 1],
            "Condition": ["A", "A", "B", "B"],
        }
    )
    with pytest.raises(ValueError, match="strictly positive"):
        conditions.fit(data, config=conditions.from_options({"family": "weibull"}))


def test_threshold_configs_vary_only_the_threshold():
    config = conditions.from_options({"family": "gumbel"})
    candidates = conditions.threshold_configs(config)
    assert list(candidates) == ["Shared threshold", "Separate thresholds"]
    assert {c.threshold.mode for c in candidates.values()} == {"shared", "separate"}
    assert {c.family for c in candidates.values()} == {"gumbel"}
    with pytest.raises(ValueError, match="shared or separate"):
        conditions.threshold_configs(
            conditions.from_options({"threshold": {"mode": "fixed"}})
        )


# Sampling.


@pytest.mark.slow
@pytest.mark.bayes
def test_tensor_and_array_curves_agree():
    pt = pytest.importorskip("pytensor.tensor")
    z = np.array([-5.0, -1.0, 0.0, 1.0, 5.0])
    for family in conditions.FAMILIES:
        tensor = conditions.tensor_cdf(pt.as_tensor_variable(z), family).eval()
        np.testing.assert_allclose(tensor, conditions.cdf(z, family))


@pytest.mark.slow
@pytest.mark.bayes
def test_two_conditions_with_shared_slope_and_lapse():
    pytest.importorskip("pymc")
    result = conditions.fit(palamedes(), **SAMPLING)
    posterior = result["posterior"].to_dataset()
    assert posterior.coords["condition"].to_numpy().tolist() == ["A", "B"]
    assert result.attrs["reference_condition"] == "A"
    np.testing.assert_array_equal(posterior["gamma"].to_numpy(), 0.5)
    for parameter in ("condition_slope", "lam"):
        values = posterior[parameter].to_numpy()
        np.testing.assert_array_equal(values[..., 0], values[..., 1])
    midpoint = posterior["condition_midpoint"].to_numpy()
    difference = posterior["threshold_difference"].to_numpy()[..., 0]
    np.testing.assert_allclose(difference, midpoint[..., 1] - midpoint[..., 0])
    assert np.median(difference) > 0

    contrast = conditions.contrasts(result)
    assert contrast.select("condition", "reference").row(0) == ("B", "A")
    assert contrast["lower"][0] <= contrast["median"][0] <= contrast["upper"][0]

    curves = conditions.curves(result, [-100.0, -1.0, 1.0])
    assert curves.columns == ["Condition", "Intensity", "psi", "lower", "upper"]
    assert curves.filter(pl.col("Intensity") == -100)["psi"].to_list() == (
        pytest.approx([0.5, 0.5])
    )
    assert (curves["lower"] <= curves["psi"]).all()
    assert (curves["psi"] <= curves["upper"]).all()


@pytest.mark.slow
@pytest.mark.bayes
def test_weibull_with_fixed_values_and_separate_slopes():
    pytest.importorskip("pymc")
    data = pl.DataFrame(
        {
            "Intensity": [1.0, 2.0, 4.0, 8.0] * 3,
            "Hits": [25, 30, 39, 45, 26, 31, 36, 42, 33, 35, 38, 43],
            "n trials": [50] * 12,
            "Condition": ["A"] * 4 + ["B"] * 4 + ["C"] * 4,
        }
    )
    config = conditions.from_options(
        {
            "family": "weibull",
            "threshold": {"mode": "fixed", "fixed": [2, 3, 4]},
            "slope": {
                "mode": "separate",
                "distribution": "student_t",
                "prior": [0, 0.5],
            },
            "guess": {"mode": "fixed", "fixed": [0.4, 0.5, 0.6]},
            "lapse": {"mode": "fixed", "fixed": 0.05},
        }
    )
    result = conditions.fit(data, config=config, draws=30, tune=40, chains=1, seed=42)
    first = result["posterior"].to_dataset().isel(chain=0, draw=0)
    assert first.coords["comparison"].to_numpy().tolist() == ["B", "C"]
    np.testing.assert_allclose(first["condition_midpoint"], [2, 3, 4])
    np.testing.assert_allclose(first["threshold_difference"], [1, 2])
    assert first["log_slope"].shape[-1] == 3
    np.testing.assert_allclose(first["gamma"], [0.4, 0.5, 0.6])
    np.testing.assert_allclose(first["lam"], 0.05)
    # At a fixed midpoint the curve is halfway between its asymptotes.
    curve = conditions.curves(result, [4.0]).filter(pl.col("Condition") == "C")
    assert curve["psi"][0] == pytest.approx((0.6 + 0.95) / 2)


@pytest.mark.slow
@pytest.mark.bayes
def test_loo_ranks_threshold_models_and_reports_diagnostics():
    pytest.importorskip("pymc")
    data = separated()
    fits = {
        name: conditions.fit(data, config=config, log_likelihood=True, **SAMPLING)
        for name, config in conditions.threshold_configs().items()
    }
    table = conditions.compare(fits)
    assert table["model"].to_list() == ["Separate thresholds", "Shared threshold"]
    assert table["elpd_diff"][0] == 0
    assert -table["elpd_diff"][1] > table["dse"][1] > 0
    assert np.isfinite(table["max_rhat"].to_numpy()).all()
    assert (table["divergences"] >= 0).all()

    fits["Shared threshold"].attrs["data_fingerprint"] = "different data"
    with pytest.raises(ValueError, match="same observations"):
        conditions.compare(fits)
