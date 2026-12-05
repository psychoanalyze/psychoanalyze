"""The bootstrap likelihood-ratio test of shared against separate thresholds."""

import polars as pl
import pytest

from psychoanalyze.analysis import conditions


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


def test_detects_separated_thresholds_reproducibly():
    result = conditions.threshold_test(separated(), simulations=39, seed=42)
    assert result == conditions.threshold_test(separated(), simulations=39, seed=42)
    assert result.statistic > 20
    # No simulation under shared thresholds reaches the observed statistic.
    assert result.p_value == pytest.approx(1 / 40)
    assert result.simulations == 39
    assert not result.at_boundary


def test_identical_conditions_are_not_significant():
    data = separated()
    same = data.with_columns(
        pl.concat([data["Hits"].head(7), data["Hits"].head(7)]).alias("Hits")
    )
    result = conditions.threshold_test(same, simulations=39, seed=1)
    assert result.statistic == pytest.approx(0, abs=1e-6)
    assert result.p_value > 0.5


def test_trials_and_counts_give_the_same_statistic():
    counts = pl.DataFrame(
        {
            "Intensity": [1.0, 2.0, 3.0] * 2,
            "Hits": [3, 6, 9, 1, 4, 8],
            "n trials": [10] * 6,
            "Condition": ["A"] * 3 + ["B"] * 3,
        }
    )
    trials = pl.concat(
        pl.DataFrame(
            {
                "Intensity": [row["Intensity"]] * row["n trials"],
                "Result": [1] * row["Hits"] + [0] * (row["n trials"] - row["Hits"]),
                "Condition": [row["Condition"]] * row["n trials"],
            }
        )
        for row in counts.iter_rows(named=True)
    )
    by_counts = conditions.threshold_test(counts, simulations=9, seed=3)
    by_trials = conditions.threshold_test(trials, simulations=9, seed=3)
    assert by_trials.statistic == pytest.approx(by_counts.statistic, rel=1e-6)


@pytest.mark.parametrize(
    ("kwargs", "data", "message"),
    [
        ({"guess": 0.6, "lapse": 0.5}, separated(), "sum to less than 1"),
        ({"simulations": 0}, separated(), "at least one bootstrap simulation"),
        (
            {},
            separated().with_columns(pl.Series("Subject", ["S1"] * 7 + ["S2"] * 7)),
            "one subject at a time",
        ),
        ({}, separated().drop("Condition"), "Condition column"),
        (
            {},
            separated().with_columns(pl.lit(0.0).alias("Intensity")),
            "more than one stimulus intensity",
        ),
    ],
)
def test_rejects_invalid_input(kwargs, data, message):
    with pytest.raises(ValueError, match=message):
        conditions.threshold_test(data, **kwargs)
