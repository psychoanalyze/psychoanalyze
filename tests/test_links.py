import math

import numpy as np
import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from psychoanalyze import links

ALL = links.available()
z_values = st.floats(min_value=-5, max_value=5, allow_nan=False)


@pytest.mark.parametrize("name", ALL)
@given(z=z_values)
def test_ppf_inverts_cdf(name, z):
    link = links.get_link(name)
    p = float(link.cdf(z))
    # The Gumbel tail saturates to exactly 1.0 in floating point near z = 3.4.
    assume(1e-12 < p < 1 - 1e-9)
    assert link.ppf(p) == pytest.approx(z, abs=1e-5)


@pytest.mark.parametrize("name", ALL)
def test_cdf_is_a_monotone_probability(name):
    link = links.get_link(name)
    z = np.linspace(-8, 8, 401)
    values = link.cdf(z)
    assert np.all((values >= 0) & (values <= 1))
    assert np.all(np.diff(values) >= 0)


@pytest.mark.parametrize("name", ALL)
def test_pdf_is_the_derivative_of_cdf(name):
    link = links.get_link(name)
    z = np.linspace(-3, 3, 13)
    h = 1e-6
    numeric = (link.cdf(z + h) - link.cdf(z - h)) / (2 * h)
    assert np.allclose(link.pdf(z), numeric, atol=1e-6)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("logistic", 0.5),
        ("normal", 0.5),
        ("hyperbolic_secant", 0.5),
        ("quick", 0.5),
        ("gumbel", 1 - math.exp(-1)),
        ("weibull", 1 - math.exp(-1)),
        ("reverse_gumbel", math.exp(-1)),
    ],
)
def test_value_at_threshold(name, expected):
    assert links.get_link(name).f_at_threshold == pytest.approx(expected)


@pytest.mark.parametrize(
    ("alias", "canonical"),
    [
        ("logit", "logistic"),
        ("Probit", "normal"),
        ("cloglog", "gumbel"),
        ("log-weibull", "gumbel"),
        ("loglog", "reverse_gumbel"),
        ("hsec", "hyperbolic_secant"),
        ("Hyperbolic Secant", "hyperbolic_secant"),
    ],
)
def test_aliases_resolve(alias, canonical):
    assert links.get_link(alias).name == canonical


def test_unknown_link_lists_choices():
    with pytest.raises(ValueError, match="Choose one of"):
        links.get_link("sigmoidish")


def test_log_axis_families_vanish_at_zero_intensity():
    link = links.get_link("weibull")
    assert link.transform([0.0, -1.0])[0] == -math.inf
    assert link.cdf(link.transform([0.0]))[0] == 0.0


def test_every_family_has_an_equation():
    for name in ALL:
        assert links.get_link(name).equation.startswith("F(x) =")
