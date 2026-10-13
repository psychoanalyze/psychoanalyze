import datetime as dt

import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa
from psychoanalyze.analysis import longitudinal


@pytest.fixture
def blocks() -> pl.DataFrame:
    days = np.repeat(np.arange(0, 100, 10), 2)
    threshold = 500 - 2.0 * days + np.tile([-5.0, 5.0], days.size // 2)
    return pl.DataFrame(
        {
            "Subject": "U",
            "Date": [dt.date(2020, 1, 1) + dt.timedelta(days=int(d)) for d in days],
            "threshold": threshold,
        }
    )


def test_thresholds_over_time_from_reference_dates(blocks):
    over = longitudinal.thresholds_over_time(
        blocks, reference={"U": dt.date(2020, 1, 1)}
    )
    assert over.get_column("Days").to_list() == list(range(0, 100, 10))
    assert over.get_column("n_blocks").to_list() == [2] * 10
    assert (
        over.get_column("threshold_ci_low") < over.get_column("threshold_mean")
    ).all()


def test_single_block_days_borrow_the_fit_interval():
    fits = pl.DataFrame(
        {
            "Subject": ["U"],
            "Days": [5],
            "threshold": [3.0],
            "x0_ci_low": [2.0],
            "x0_ci_high": [4.0],
        }
    )
    over = longitudinal.thresholds_over_time(fits)
    assert over.select("threshold_ci_low", "threshold_ci_high").row(0) == (2.0, 4.0)


def test_requires_days_or_reference(blocks):
    with pytest.raises(ValueError, match="reference"):
        longitudinal.thresholds_over_time(blocks)


def test_trend_estimates_slope_per_subject(blocks):
    over = longitudinal.thresholds_over_time(blocks, reference="2020-01-01")
    table = longitudinal.trend(over)
    row = table.row(0, named=True)
    assert row["slope"] == pytest.approx(-2.0, abs=1e-9)
    assert row["p_value"] < 1e-6
    assert row["slope_ci_low"] <= row["slope"] <= row["slope_ci_high"]


def test_thresholds_over_time_plot(blocks):
    over = longitudinal.thresholds_over_time(blocks, reference="2020-01-01")
    spec = pa.plot.thresholds_over_time(over, trend=longitudinal.trend(over)).to_dict()
    marks = [layer["mark"]["type"] for layer in spec["layer"]]
    assert marks == ["rule", "circle", "line"]
    domain = spec["layer"][1]["encoding"]["y"]["scale"]["domain"]
    assert domain[0] < 320 and domain[1] > 500
