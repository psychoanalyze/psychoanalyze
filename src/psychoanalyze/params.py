"""Conversions between psychometric-function parameterizations.

The core sigmoid can be written in *location-scale* form $F((x - \\mu)/\\sigma)$
or in *GLM* form $F(\\beta_0 + \\beta_1 x)$:

$$
\\beta_1 = 1/\\sigma, \\qquad \\beta_0 = -\\mu / \\sigma, \\qquad
\\mu = -\\beta_0 / \\beta_1 .
$$

PsychoAnalyze's `x0` is the location $\\mu$ and `k` the slope $\\beta_1$.
"""


def intercept_to_location(intercept: float, scale: float) -> float:
    """Location $\\mu = -\\beta_0 \\sigma$ from the GLM intercept and the scale."""
    return -intercept * scale


def location_to_intercept(location: float, scale: float) -> float:
    """GLM intercept $\\beta_0 = -\\mu / \\sigma$."""
    return -location / scale


def slope_to_scale(slope: float) -> float:
    """Scale $\\sigma = 1 / \\beta_1$."""
    return 1 / slope


def scale_to_slope(scale: float) -> float:
    """GLM slope $\\beta_1 = 1 / \\sigma$."""
    return 1 / scale


def threshold_from_glm(intercept: float, slope: float) -> float:
    """Threshold $x_0 = -\\beta_0 / \\beta_1$ of a logistic or probit fit."""
    return -intercept / slope
