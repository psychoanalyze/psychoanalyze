import numpy as np
import polars as pl
import pytest

from psychoanalyze.data import trials


@pytest.fixture
def coded() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "Subject": ["U"] * 6,
            "Intensity": [150.0, 150.0, 150.0, 120.0, 150.0, 90.0],
            "Result": [1, 0, 2, 3, 3, 1],
        }
    )


def test_decode_results_maps_responses_and_catch_trials(coded):
    out = trials.decode_results(coded)
    assert out.get_column("Outcome").to_list() == [
        "Hit",
        "Miss",
        "False Alarm",
        "Correct Rejection",
        "Correct Rejection",
        "Hit",
    ]
    assert out.get_column("Result").to_list() == [1, 0, 1, 0, 0, 1]
    assert out.get_column("Catch").to_list() == [False, False, True, True, True, False]
    assert out.filter(pl.col("Catch")).get_column("Intensity").unique().to_list() == [
        0.0
    ]
    assert out.get_column("Code").to_list() == coded.get_column("Result").to_list()


def test_decode_results_can_keep_logged_intensities(coded):
    out = trials.decode_results(coded, catch_intensity=None)
    assert (
        out.get_column("Intensity").to_list() == coded.get_column("Intensity").to_list()
    )


def test_decode_results_rejects_unknown_codes():
    with pytest.raises(ValueError, match=r"unknown outcome codes.*\[7\]"):
        trials.decode_results(pl.DataFrame({"Intensity": [1.0], "Result": [7]}))


def test_assign_blocks_is_dense_and_deterministic():
    df = pl.DataFrame({"Date": ["b", "a", "b", "c"], "Amp2": [0, 0, 5, 0]})
    out = trials.assign_blocks(df, by=["Date", "Amp2"])
    assert out.get_column("Block").to_list() == [1, 0, 2, 3]
    assert out.equals(trials.assign_blocks(out, by=["Date", "Amp2"]))


def test_summarize_counts_each_block(small_trials):
    summary = trials.summarize(small_trials)
    assert summary.get_column("n trials").to_list() == [4, 4]
    assert summary.get_column("n levels").to_list() == [2, 2]
    assert summary.get_column("p(yes)").to_list() == [0.75, 0.25]


def test_signal_detection_without_correction():
    df = pl.DataFrame(
        {
            "Result": [1] * 8 + [0] * 2 + [1] * 2 + [0] * 8,
            "Catch": [False] * 10 + [True] * 10,
        }
    )
    sdt = trials.signal_detection(df, correction="none")
    expected = 2 * 0.8416212335729143
    assert sdt.get_column("d_prime").item() == pytest.approx(expected)
    assert sdt.get_column("criterion").item() == pytest.approx(0.0, abs=1e-12)


def test_signal_detection_needs_catch_column(small_trials):
    with pytest.raises(ValueError, match="Catch"):
        trials.signal_detection(small_trials)


def test_from_points_expands_counts():
    points = pl.DataFrame({"Intensity": [1.0, 2.0], "n trials": [3, 2], "Hits": [1, 2]})
    expanded = trials.from_points(points)
    assert expanded.height == 5
    assert expanded.group_by("Intensity").agg(pl.col("Result").sum()).sort(
        "Intensity"
    ).get_column("Result").to_list() == [1, 2]
    assert np.array_equal(expanded.get_column("Intensity").to_numpy(), [1, 1, 1, 2, 2])
