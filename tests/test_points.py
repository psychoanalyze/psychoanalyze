import numpy as np
import polars as pl
import pytest
from hypothesis import given
from hypothesis import strategies as st

from psychoanalyze.data import points as pa_points
from psychoanalyze.schemas import SchemaError

METHODS = ["wilson", "jeffreys", "clopper-pearson", "agresti-coull", "wald"]


def test_from_trials_counts_hits_per_level(small_trials):
    pts = pa_points.from_trials(small_trials)
    assert pts.columns == [
        "Block",
        "Intensity",
        "n trials",
        "Hits",
        "Hit Rate",
        "ci_low",
        "ci_high",
    ]
    assert pts.get_column("n trials").to_list() == [2, 2, 2, 2]
    assert pts.get_column("Hits").to_list() == [1, 2, 0, 1]
    rate = pts.get_column("Hits") / pts.get_column("n trials")
    assert (pts.get_column("Hit Rate") == rate).all()


def test_from_trials_without_keys():
    df = pl.DataFrame({"Intensity": [1.0, 1.0, 2.0], "Result": [0, 1, 1]})
    assert pa_points.from_trials(df, ci=None).columns == [
        "Intensity",
        "n trials",
        "Hits",
        "Hit Rate",
    ]


@pytest.mark.parametrize("method", METHODS)
@given(n=st.integers(1, 200), data=st.data())
def test_intervals_contain_the_observed_rate(method, n, data):
    hits = data.draw(st.integers(0, n))
    low, high = pa_points.binomial_ci(hits, n, method=method)
    p = hits / n
    assert 0 <= low <= high <= 1
    if method != "wald":
        assert low - 1e-12 <= p <= high + 1e-12


@pytest.mark.parametrize("method", ["clopper-pearson", "jeffreys"])
def test_exact_bounds_at_the_edges(method):
    low, _ = pa_points.binomial_ci(0, 10, method=method)
    _, high = pa_points.binomial_ci(10, 10, method=method)
    assert low == 0
    assert high == 1


def test_wilson_coverage_is_close_to_nominal():
    rng = np.random.default_rng(1)
    n, p = 40, 0.3
    hits = rng.binomial(n, p, size=4000)
    low, high = pa_points.binomial_ci(hits, n)
    coverage = np.mean((low <= p) & (p <= high))
    assert 0.92 < coverage < 0.98


def test_unknown_interval_method():
    with pytest.raises(ValueError, match="unknown"):
        pa_points.binomial_ci(1, 2, method="bogus")  # type: ignore[arg-type]


def test_validate_fills_rates_and_rejects_impossible_counts():
    pts = pa_points.validate(pl.DataFrame({"x": [1.0], "n": [10], "hits": [4]}))
    assert pts.get_column("Hit Rate").item() == 0.4
    assert {"ci_low", "ci_high"} <= set(pts.columns)
    with pytest.raises(ValueError, match="exceeds"):
        pa_points.validate(
            pl.DataFrame({"Intensity": [1.0], "n trials": [2], "Hits": [3]})
        )


def test_ensure_accepts_points_or_trials(small_trials):
    pts = pa_points.from_trials(small_trials)
    assert pa_points.is_points(pts)
    assert not pa_points.is_points(small_trials)
    assert pa_points.ensure(pts).equals(pts)
    assert pa_points.ensure(small_trials).equals(pts)


def test_trials_errors_surface_from_aggregation():
    with pytest.raises(SchemaError):
        pa_points.from_trials(pl.DataFrame({"Result": [1]}))
