import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa
from psychoanalyze.analysis import weber


@pytest.fixture
def power_law() -> pl.DataFrame:
    rng = np.random.default_rng(0)
    standard = np.repeat([10.0, 20.0, 40.0, 80.0, 160.0], 6)
    jnd = 0.2 * standard**0.9 * np.exp(rng.normal(0, 0.05, standard.size))
    return pl.DataFrame({"Standard": standard, "threshold": jnd, "Subject": "A"})


def test_weber_fraction_is_jnd_over_standard():
    df = weber.weber_fraction(
        pl.DataFrame({"Standard": [10.0, 20.0], "threshold": [1.0, 4.0]})
    )
    assert df.get_column("Weber fraction").to_list() == [0.1, 0.2]


def test_power_law_recovers_exponent(power_law):
    result = weber.fit(power_law)
    assert result.model == "power"
    assert result.beta == pytest.approx(0.9, abs=0.05)
    assert result.k == pytest.approx(0.2, rel=0.2)
    assert result.beta_ci_low < 0.9 < result.beta_ci_high
    assert result.r2 > 0.95


def test_linear_and_affine_models():
    data = pl.DataFrame({"Standard": [10.0, 20.0, 40.0], "threshold": [1.5, 2.5, 4.5]})
    linear = weber.fit(data, model="linear")
    affine = weber.fit(data, model="affine")
    assert linear.beta == 1.0
    assert linear.c == 0.0
    assert affine.k == pytest.approx(0.1)
    assert affine.c == pytest.approx(0.5)
    assert np.allclose(affine.predict([10.0, 40.0]), [1.5, 4.5])


def test_power_law_drops_non_positive_values(power_law):
    noisy = pl.concat(
        [
            power_law,
            pl.DataFrame({"Standard": [50.0], "threshold": [-1.0], "Subject": "A"}),
        ]
    )
    with pytest.warns(UserWarning, match="dropped 1"):
        result = weber.fit(noisy)
    assert result.dropped == 1


def test_fit_groups_and_curves(power_law):
    two = pl.concat([power_law, power_law.with_columns(pl.lit("B").alias("Subject"))])
    table = weber.fit_groups(two, by=["Subject"])
    assert table.get_column("Subject").to_list() == ["A", "B"]
    assert {"k", "β", "R²", "n"} <= set(table.columns)
    curve = weber.curves(weber.fit(power_law), low=10, high=160, n=5)
    assert curve.columns == ["Standard", "threshold"]
    assert curve.height == 5


def test_bundled_discrimination_data_follows_a_near_miss():
    data = pa.datasets.nerve_cuff_weber(dimension="Amp").filter(
        pl.col("Subject") == "Y"
    )
    with pytest.warns(UserWarning, match="dropped"):
        result = weber.fit(data)
    assert 0.8 <= result.beta <= 1.1


def test_weber_plot_layers(power_law):
    result = weber.fit(power_law)
    spec = pa.plot.weber(power_law, result, log_log=True).to_dict()
    marks = [layer["mark"]["type"] for layer in spec["layer"]]
    assert marks == ["circle", "line"]
    assert spec["layer"][1]["encoding"]["strokeDash"]["scale"]["domain"] == [
        "fit (power)",
        "Weber's law",
    ]
