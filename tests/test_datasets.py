import polars as pl
import pytest

import psychoanalyze as pa


def test_detection_points_are_valid_points():
    points = pa.datasets.nerve_cuff_detection()
    assert pa.data.points.is_points(points)
    pa.data.points.validate(points)
    assert set(points.get_column("Subject").unique()) == {"U", "Y", "Z"}
    assert set(points.get_column("Dimension").unique()) == {"Amp", "Width"}
    assert points.get_column("Block").n_unique() > 600


def test_detection_filters():
    amp = pa.datasets.nerve_cuff_detection(dimension="Amp", catch=False)
    assert amp.get_column("Dimension").unique().to_list() == ["Amp"]
    assert not amp.get_column("Catch").any()
    # A few sham stimuli at 0 μA were coded as ordinary hits and misses.
    intensity = amp.get_column("Intensity")
    assert (intensity >= 0).all()
    assert (intensity > 0).mean() > 0.95


def test_days_since_implant_match_the_recorded_dates():
    points = pa.datasets.nerve_cuff_detection().filter(pl.col("Subject") == "U")
    row = points.row(0, named=True)
    implant = pa.datasets.IMPLANT_DATES["U"]
    assert (row["Date"] - implant).days == row["Days"]
    z = pa.datasets.nerve_cuff_detection().filter(pl.col("Subject") == "Z")
    assert z.get_column("Days").null_count() == z.height


def test_weber_data_has_intervals_around_thresholds():
    weber = pa.datasets.nerve_cuff_weber()
    assert weber.height == 309
    inside = (weber.get_column("ci_low") <= weber.get_column("threshold")) & (
        weber.get_column("threshold") <= weber.get_column("ci_high")
    )
    assert inside.all()
    fraction = weber.get_column("threshold") / weber.get_column("Standard")
    assert (fraction - weber.get_column("Weber fraction")).abs().max() < 1e-6


def test_unknown_dataset():
    with pytest.raises(KeyError, match="nerve_cuff_detection"):
        pa.datasets.load("missing")


def test_real_blocks_fit():
    points = pa.datasets.nerve_cuff_detection(dimension="Amp")
    first = points.filter(pl.col("Block") == points.get_column("Block").min())
    result = pa.fit(
        first.select("Intensity", "n trials", "Hits"), gamma="free", lam="free"
    )
    row = result.params.row(0, named=True)
    assert row["x0"] > 0
    assert 0 <= row["gamma"] <= 0.5
