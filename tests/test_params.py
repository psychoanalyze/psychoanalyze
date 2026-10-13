import pytest
from hypothesis import assume, given
from hypothesis.strategies import floats

from psychoanalyze import params

finite = floats(min_value=-1e6, max_value=1e6, allow_nan=False)


@given(finite, finite)
def test_location_and_intercept_round_trip(location, scale):
    assume(abs(scale) > 1e-3)
    intercept = params.location_to_intercept(location, scale)
    assert params.intercept_to_location(intercept, scale) == pytest.approx(
        location, rel=1e-9, abs=1e-6
    )


@given(finite)
def test_slope_and_scale_are_reciprocal(scale):
    assume(abs(scale) > 1e-3)
    assert params.slope_to_scale(params.scale_to_slope(scale)) == pytest.approx(scale)


def test_threshold_from_glm():
    assert params.threshold_from_glm(intercept=-6.0, slope=3.0) == 2.0
