import math

import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa
from psychoanalyze.analysis import strength_duration as sd

PW = np.array([50.0, 100.0, 200.0, 400.0, 800.0])


def weiss_data(rheobase=100.0, chronaxie=200.0, noise=0.0, seed=0) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    current = rheobase * (1 + chronaxie / PW) * (1 + rng.normal(0, noise, PW.size))
    return pl.DataFrame({"Pulse Width": PW, "threshold": current})


def test_weiss_recovers_rheobase_and_chronaxie():
    result = sd.fit(weiss_data())
    assert result.rheobase == pytest.approx(100.0)
    assert result.chronaxie == pytest.approx(200.0)
    assert result.r2 == pytest.approx(1.0)
    assert result.to_dict()["Irh"] > 0
    assert result.to_dict()["τ"] > 0


def test_threshold_doubles_at_the_chronaxie():
    result = sd.fit(weiss_data(noise=0.02))
    assert result.predict(result.chronaxie) == pytest.approx(2 * result.rheobase)
    assert result.charge_threshold == pytest.approx(result.rheobase * result.chronaxie)


def test_lapicque_fits_exponential_data():
    rheobase, chronaxie = 50.0, 120.0
    tau_m = chronaxie / math.log(2)
    current = rheobase / (1 - np.exp(-PW / tau_m))
    result = sd.fit(
        pl.DataFrame({"Pulse Width": PW, "threshold": current}), model="lapicque"
    )
    assert result.rheobase == pytest.approx(rheobase, rel=1e-4)
    assert result.chronaxie == pytest.approx(chronaxie, rel=1e-4)
    assert result.predict(chronaxie) == pytest.approx(2 * rheobase, rel=1e-4)


def test_noisy_data_gives_intervals_around_the_truth():
    result = sd.fit(weiss_data(noise=0.03, seed=1))
    assert result.rheobase_ci_low < 100 < result.rheobase_ci_high
    assert result.chronaxie_ci_low < 200 < result.chronaxie_ci_high


def test_non_physical_estimates_are_constrained():
    increasing = pl.DataFrame(
        {"Pulse Width": PW, "threshold": [10.0, 20.0, 30.0, 40.0, 50.0]}
    )
    result = sd.fit(increasing)
    assert result.at_bound
    assert result.rheobase >= 0
    assert math.isnan(result.rheobase_ci_low)


def test_fit_needs_two_pulse_widths():
    with pytest.raises(ValueError, match="two or more"):
        sd.fit(pl.DataFrame({"Pulse Width": [100.0, 100.0], "threshold": [1.0, 2.0]}))
    with pytest.raises(ValueError, match="unknown model"):
        sd.fit(weiss_data(), model="bogus")  # type: ignore[arg-type]


def test_from_fits_combines_amplitude_and_width_blocks():
    params = pl.DataFrame(
        {
            "Subject": ["U", "U"],
            "Block": [0, 1],
            "Dimension": ["Amp", "Width"],
            "Fixed": [200.0, 300.0],
            "threshold": [350.0, 150.0],
        }
    )
    pairs = sd.from_fits(params)
    assert pairs.select("Dimension", "Pulse Width", "threshold").rows() == [
        ("Amp", 200.0, 350.0),
        ("Width", 150.0, 300.0),
    ]


def test_fit_groups_skips_unfittable_groups():
    data = pl.concat(
        [
            weiss_data().with_columns(pl.lit("A").alias("Subject")),
            pl.DataFrame(
                {"Pulse Width": [100.0], "threshold": [5.0], "Subject": ["B"]}
            ),
        ]
    )
    table = sd.fit_groups(data, by=["Subject"])
    assert table.get_column("Subject").to_list() == ["A"]


def test_curves_and_plot():
    result = sd.fit(weiss_data())
    curve = sd.curves(result, n=10)
    assert curve.columns == ["Pulse Width", "threshold", "charge"]
    spec = pa.plot.strength_duration(weiss_data(), result).to_dict()
    marks = [layer["mark"]["type"] for layer in spec["layer"]]
    assert marks == ["circle", "line", "rule", "rule"]
    assert spec["layer"][0]["encoding"]["x"]["title"] == "Pulse width (μs)"
    assert spec["layer"][0]["encoding"]["y"]["title"] == "Threshold current (μA)"
