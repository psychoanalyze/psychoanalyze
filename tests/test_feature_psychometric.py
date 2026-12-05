"""Steps for features/psychometric-function.feature."""

import numpy as np
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

import psychoanalyze as pa
from psychoanalyze.links import get_link

scenarios("psychometric-function.feature")


@given(parsers.parse('the default link function is "{name}"'))
def default_link(name):
    assert get_link(name).name == pa.Psychometric(x0=0, k=1).link


@given(
    parsers.parse('I have points data with "Intensity", "Hits", "n trials", "Block"')
)
def points(ctx):
    sim = pa.simulate({"x0": 1.0, "k": 2.0}, n_blocks=3, trials_per_level=40, seed=11)
    ctx["points"] = pa.data.points.from_trials(sim.trials)


@when("I fit a psychometric function per block")
def fit(ctx):
    ctx["fit"] = pa.fit(ctx["points"])


@then(parsers.parse('every block should have a "threshold", "slope", and "intercept"'))
def parameters(ctx):
    params = ctx["fit"].params
    assert params.height == 3
    assert (
        params.select("threshold", "slope", "intercept")
        .null_count()
        .sum_horizontal()
        .item()
        == 0
    )


@then("each threshold should equal minus its intercept over its slope")
def identity(ctx):
    params = ctx["fit"].params
    np.testing.assert_allclose(
        params["threshold"], -params["intercept"] / params["slope"]
    )


@given(
    parsers.parse(
        "block parameters x0 {x0:g}, k {k:g}, gamma {gamma:g}, and lambda {lam:g}"
    )
)
def block_parameters(ctx, x0, k, gamma, lam):
    ctx["psi"] = pa.Psychometric(x0=x0, k=k, gamma=gamma, lam=lam)


@when("I generate the psychometric curve")
def curve(ctx):
    ctx["x"] = np.linspace(-10, 10, 201)
    ctx["y"] = ctx["psi"](ctx["x"])


@then(
    parsers.parse(
        'the curve should follow "psi(x) = gamma + (1 - gamma - lambda) * F(x; x0, k)"'
    )
)
def formula(ctx):
    psi = ctx["psi"]
    expected = psi.gamma + (1 - psi.gamma - psi.lam) / (
        1 + np.exp(-psi.k * (ctx["x"] - psi.x0))
    )
    np.testing.assert_allclose(ctx["y"], expected)


@then("the curve should be bounded between gamma and 1 - lambda")
def bounded(ctx):
    psi = ctx["psi"]
    assert ctx["y"].min() >= psi.gamma
    assert ctx["y"].max() <= 1 - psi.lam


@given("I have a Bayesian grid fit of a block")
def grid_fit(ctx):
    sim = pa.simulate({"x0": 0.5, "k": 3.0}, trials_per_level=30, seed=12)
    ctx["grid"] = pa.bayes.fit_grid(sim.trials, lam=0.0)


@when("I compute a 90% credible band for the curve")
def band(ctx):
    ctx["band"] = ctx["grid"].curves(prob=0.9)


@then("I should get lower and upper bounds for each intensity")
def bounds(ctx):
    band = ctx["band"]
    assert {"Intensity", "lower", "upper"} <= set(band.columns)
    assert band.get_column("Intensity").n_unique() == band.height


@then("the bounds should be ordered with lower below upper")
def ordered(ctx):
    band = ctx["band"]
    assert (band["lower"] <= band["upper"]).all()
    assert (band["upper"] - band["lower"]).max() > 0


@then("the band should contain the posterior mean curve")
def contains_mean(ctx):
    band = ctx["band"]
    assert ((band["lower"] <= band["psi"]) & (band["psi"] <= band["upper"])).all()


@given(parsers.parse('trials simulated from a "{family}" observer at threshold {x0:g}'))
def family_trials(ctx, family, x0):
    psi = pa.Psychometric(x0=x0, k=4.0 if get_link(family).log_x else 3.0, link=family)
    ctx["trials"] = pa.simulate(psi, trials_per_level=120, seed=13).trials


@when(parsers.parse('I fit them with the "{family}" family'))
def fit_family(ctx, family):
    ctx["fit"] = pa.fit(ctx["trials"], link=family)


@then(parsers.parse("the estimated threshold should be within {tolerance:g} of {x0:g}"))
def recovered(ctx, tolerance, x0):
    assert ctx["fit"].params["threshold"][0] == pytest.approx(x0, abs=tolerance)


@when("I compare the logistic, normal, and Gumbel families")
def compare(ctx):
    ctx["table"] = pa.compare_links(
        ctx["trials"], links=["logistic", "normal", "gumbel"]
    )


@then("each family should have an AIC and a BIC")
def criteria(ctx):
    table = ctx["table"]
    assert table.height == 3
    assert table.select("aic", "bic").null_count().sum_horizontal().item() == 0


@then("the Akaike weights should sum to 1")
def weights(ctx):
    assert ctx["table"]["weight"].sum() == pytest.approx(1.0)


@given("I have points and fits for multiple blocks")
def multiple(ctx):
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=4, seed=14)
    ctx["fit"] = pa.fit(sim.trials)


def _rows(chart):
    spec = chart.to_dict()
    rows = [
        row for data in spec["datasets"].values() for row in data if "Series" in row
    ]
    colors = [
        layer["encoding"]["color"]["scale"]["domain"]
        for layer in spec["layer"]
        if "field" in layer["encoding"].get("color", {})
    ]
    return rows, colors


@when(parsers.parse('I restrict the plot to blocks "{first}" and "{second}"'))
def restrict(ctx, first, second):
    ctx["chosen"] = {first, second}
    ctx["filtered"] = _rows(
        pa.plot.psychometric(fit=ctx["fit"], blocks=[first, second])
    )
    ctx["full"] = _rows(pa.plot.psychometric(fit=ctx["fit"]))


@then("only those blocks should be rendered in the plot")
def only_those(ctx):
    rows, _ = ctx["filtered"]
    assert {row["Series"] for row in rows} == ctx["chosen"]


@then("their colors should match the unfiltered plot")
def same_colors(ctx):
    _, filtered = ctx["filtered"]
    _, full = ctx["full"]
    assert filtered == full
    assert filtered[0] == [0, 1, 2, 3]


@given(
    parsers.parse(
        "simulation parameters x0 {x0:g}, k {k:g}, gamma {gamma:g}, and lambda {lam:g}"
    )
)
def simulation_parameters(ctx, x0, k, gamma, lam):
    ctx["psi"] = pa.Psychometric(x0=x0, k=k, gamma=gamma, lam=lam)


@given(
    parsers.parse(
        "simulation settings of {blocks:d} blocks and {levels:d} intensity levels"
    )
)
def settings(ctx, blocks, levels):
    ctx["settings"] = {"n_blocks": blocks, "levels": levels}


@when("I generate simulated trials")
def generate(ctx):
    ctx["trials"] = pa.simulate(ctx["psi"], seed=15, **ctx["settings"]).trials


@then(
    parsers.parse('I should get trial data with columns "Intensity", "Result", "Block"')
)
def trial_columns(ctx):
    assert {"Intensity", "Result", "Block"} <= set(ctx["trials"].columns)


@then(parsers.parse("the number of blocks should be {blocks:d}"))
def blocks(ctx, blocks):
    assert ctx["trials"]["Block"].n_unique() == blocks


@then(parsers.parse("the number of intensity levels should be {levels:d}"))
def levels(ctx, levels):
    assert ctx["trials"]["Intensity"].n_unique() == levels
