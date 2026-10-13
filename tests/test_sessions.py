import datetime as dt

import polars as pl
import pytest

from psychoanalyze.data import sessions


@pytest.fixture
def dated() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "Subject": ["U", "U", "Y"],
            "Date": ["2020-01-02", "2020-01-05", "2020-02-01"],
            "threshold": [1.0, 2.0, 3.0],
        }
    )


def test_days_since_per_subject_mapping(dated):
    out = sessions.days_since(dated, {"U": "2020-01-01", "Y": dt.date(2020, 1, 31)})
    assert out.get_column("Days").to_list() == [1, 4, 1]


def test_days_since_single_reference_and_table(dated):
    assert sessions.days_since(dated, "2020-01-01").get_column("Days").to_list() == [
        1,
        4,
        31,
    ]
    table = pl.DataFrame(
        {"Subject": ["U", "Y"], "Surgery Date": ["2019-12-31", "2020-01-01"]}
    )
    assert sessions.days_since(dated, table).get_column("Days").to_list() == [2, 5, 31]


def test_sessions_from_trials_numbers_sessions_within_subject():
    trials = pl.DataFrame(
        {
            "Subject": ["U", "U", "U", "Y"],
            "Date": ["d1", "d1", "d2", "d1"],
            "Result": [0, 1, 1, 0],
        }
    )
    out = sessions.from_trials(trials)
    assert out.get_column("Session").to_list() == [0, 1, 0]
    assert out.get_column("n trials").to_list() == [2, 1, 1]


def test_longitudinal_means_and_intervals():
    blocks = pl.DataFrame(
        {
            "Subject": ["U", "U", "U", "Y"],
            "Days": [1, 1, 2, 1],
            "threshold": [1.0, 3.0, 5.0, 4.0],
            "threshold_ci_low": [0.5, 2.5, 4.0, 3.0],
            "threshold_ci_high": [1.5, 3.5, 6.0, 5.0],
        }
    )
    out = sessions.longitudinal(blocks)
    assert out.columns[:3] == ["Subject", "Days", "threshold_mean"]
    first = out.row(0, named=True)
    assert first["threshold_mean"] == 2.0
    assert first["n_blocks"] == 2
    assert first["threshold_ci_low"] < 2.0 < first["threshold_ci_high"]
    single = out.row(1, named=True)
    assert (single["threshold_ci_low"], single["threshold_ci_high"]) == (4.0, 6.0)
