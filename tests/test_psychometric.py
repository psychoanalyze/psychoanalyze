import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

import psychoanalyze as pa
from psychoanalyze.links import available


def test_documented_example():
    psi = pa.Psychometric(x0=2.0, k=1.5, gamma=0.5, lam=0.02)
    assert float(psi(2.0)) == pytest.approx(0.74)
    assert psi.inverse(0.75) == pytest.approx(2.0556, abs=1e-4)


@given(
    gamma=st.floats(0, 0.5),
    lam=st.floats(0, 0.2),
    x=st.floats(-10, 10),
)
def test_curve_follows_the_formula_and_stays_in_bounds(gamma, lam, x):
    psi = pa.Psychometric(x0=1.0, k=2.0, gamma=gamma, lam=lam)
    value = float(psi(x))
    assert value == pytest.approx(gamma + (1 - gamma - lam) * float(psi.f(x)))
    assert gamma - 1e-12 <= value <= 1 - lam + 1e-12


@pytest.mark.parametrize("link", available())
@given(p=st.floats(0.05, 0.95))
def test_inverse_round_trips(link, p):
    psi = pa.Psychometric(x0=2.0, k=3.0, gamma=0.02, lam=0.01, link=link)
    x = psi.inverse(p)
    assert float(psi(x)) == pytest.approx(p, abs=1e-8)


def test_inverse_outside_the_asymptotes_is_nan():
    psi = pa.Psychometric(gamma=0.5, lam=0.1)
    assert np.isnan(psi.inverse(0.4))
    assert np.isnan(psi.inverse(0.95))


@pytest.mark.parametrize("link", available())
def test_glm_round_trip(link):
    psi = pa.Psychometric(x0=1.5, k=2.5, link=link)
    again = pa.Psychometric.from_glm(psi.intercept, psi.slope, link=link)
    assert again.x0 == pytest.approx(psi.x0)
    assert again.k == pytest.approx(psi.k)


def test_threshold_equals_minus_intercept_over_slope():
    psi = pa.Psychometric(x0=3.0, k=0.5)
    assert psi.threshold() == pytest.approx(-psi.intercept / psi.slope)


def test_threshold_at_a_performance_level():
    psi = pa.Psychometric(x0=0.0, k=1.0, gamma=0.5)
    assert psi.threshold(0.75) == pytest.approx(0.0)


@pytest.mark.parametrize("link", available())
def test_slope_matches_numerical_derivative(link):
    psi = pa.Psychometric(x0=2.0, k=1.7, gamma=0.1, lam=0.05, link=link)
    x = np.array([1.0, 2.0, 3.0])
    h = 1e-6
    numeric = (psi(x + h) - psi(x - h)) / (2 * h)
    assert np.allclose(psi.slope_at(x), numeric, rtol=1e-5)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"k": 0.0},
        {"k": -1.0},
        {"gamma": 0.6, "lam": 0.5},
        {"gamma": 1.0},
        {"x0": float("nan")},
        {"x0": -1.0, "link": "weibull"},
    ],
)
def test_invalid_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        pa.Psychometric(**kwargs)


def test_from_dict_accepts_aliases():
    psi = pa.Psychometric.from_dict(
        {"x_0": 1.0, "slope": 2.0, "Guess Rate": 0.5, "lambda": 0.01, "link": "probit"}
    )
    assert (psi.x0, psi.k, psi.gamma, psi.lam, psi.link) == (
        1.0,
        2.0,
        0.5,
        0.01,
        "normal",
    )
    assert psi.to_dict()["lambda"] == 0.01


def test_levels_span_the_requested_range():
    psi = pa.Psychometric(x0=1.0, k=2.0)
    levels = psi.levels(9, p_low=0.1, p_high=0.9)
    assert len(levels) == 9
    assert float(psi.f(levels[0])) == pytest.approx(0.1)
    assert float(psi.f(levels[-1])) == pytest.approx(0.9)


def test_log_axis_levels_are_geometric():
    levels = pa.Psychometric(x0=10.0, k=3.0, link="weibull").levels(5)
    ratios = levels[1:] / levels[:-1]
    assert np.allclose(ratios, ratios[0])


def test_sampling_is_reproducible():
    psi = pa.Psychometric()
    x = np.linspace(-2, 2, 5)
    assert np.array_equal(psi.sample(x, 50, rng=1), psi.sample(x, 50, rng=1))


def test_latex_substitutes_values():
    text = pa.Psychometric(x0=1.0, k=2.0, gamma=0.5).latex()
    assert text.startswith("\\psi(x) = 0.5")
    assert "x_0" not in text
