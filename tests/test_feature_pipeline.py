"""Steps for features/data-pipeline.feature."""

import math
from pathlib import Path

import numpy as np
import polars as pl
import pytest
import yaml
from pytest_bdd import given, parsers, scenarios, then, when

import psychoanalyze as pa
from psychoanalyze.analysis import longitudinal, strength_duration, weber
from psychoanalyze.dashboard import controls as ctl
from psychoanalyze.data import points as pa_points
from psychoanalyze.data import views
from psychoanalyze.schemas import SCHEMAS

scenarios("data-pipeline.feature")

CONTRACT = Path(__file__).parents[1] / "data-contract.odcs.yaml"


def columns(text):
    return [part.strip().strip('"') for part in text.split(",")]


def layers(chart):
    spec = chart.to_dict()
    return spec, spec.get("layer", [])


@given("the psychoanalyze data contract is valid")
def contract_is_valid():
    contract = yaml.safe_load(CONTRACT.read_text())
    assert contract["apiVersion"].startswith("v3")


@given(parsers.parse("I have trial data with columns {names}"), target_fixture="ctx")
def trial_data(names):
    sim = pa.simulate({"x0": 1.0, "k": 3.0}, n_blocks=2, trials_per_level=30, seed=4)
    trials = sim.trials
    assert set(columns(names)) <= set(trials.columns)
    return {"trials": trials, "truth": sim.truth}


@when(parsers.parse('I aggregate trials by "{column}"'))
def aggregate(ctx, column):
    ctx["points"] = pa_points.from_trials(ctx["trials"])
    assert column in ctx["points"].columns


@then(parsers.parse("I should get points with {names}"))
def points_have(ctx, names):
    assert set(columns(names)) <= set(ctx["points"].columns)


@then(parsers.parse('"Hit Rate" should equal "Hits / n trials"'))
def hit_rate(ctx):
    points = ctx["points"]
    np.testing.assert_allclose(points["Hit Rate"], points["Hits"] / points["n trials"])


@then("binomial confidence intervals should be calculated")
def binomial_intervals(ctx):
    points = ctx["points"]
    assert (points["ci_low"] <= points["Hit Rate"]).all()
    assert (points["Hit Rate"] <= points["ci_high"]).all()


@given(
    parsers.parse('I have points data with "Intensity" and "Hit Rate"'),
    target_fixture="ctx",
)
def points_data():
    sim = pa.simulate({"x0": 1.0, "k": 3.0}, n_blocks=2, trials_per_level=60, seed=5)
    return {"points": pa_points.from_trials(sim.trials)}


@when("I fit a psychometric function per block")
def fit_blocks(ctx):
    ctx["fit"] = pa.fit(ctx["points"])


@then(parsers.parse("I should get block parameters with {names}"))
def block_parameters(ctx, names):
    assert set(columns(names)) <= set(ctx["fit"].params.columns)


@then(parsers.parse('"threshold" should equal "-intercept / slope"'))
def threshold_identity(ctx):
    params = ctx["fit"].params
    np.testing.assert_allclose(
        params["threshold"], -params["intercept"] / params["slope"], rtol=1e-9
    )


@then("the fitted curve should pass the goodness-of-fit test")
def goodness_of_fit(ctx):
    assert (ctx["fit"].params["p_gof"] > 0.01).all()


@given(parsers.parse('I have raw "Intensity" values'), target_fixture="ctx")
def raw_values():
    return {"raw": pl.DataFrame({"Intensity": [1.0, 2.0, 4.0, 8.0, 16.0]})}


@when("I derive intensity views")
def derive_views(ctx):
    ctx["views"] = views.add_views(ctx["raw"])


@then(parsers.parse("I should get the views {names}"))
def views_have(ctx, names):
    assert set(columns(names)) <= set(ctx["views"].columns)


@then(parsers.parse('"Intensity_log" should equal "log(Intensity_raw)"'))
def log_view(ctx):
    df = ctx["views"]
    np.testing.assert_allclose(df["Intensity_log"], np.log(df["Intensity_raw"]))


@then('"Intensity_z" should be standardized with mean 0 and std 1')
def z_view(ctx):
    z = ctx["views"]["Intensity_z"].to_numpy()
    assert z.mean() == pytest.approx(0, abs=1e-12)
    assert z.std() == pytest.approx(1, rel=1e-9) or z.std(ddof=1) == pytest.approx(1)


@given(
    "I have fitted blocks from several sessions of one subject", target_fixture="ctx"
)
def session_fits():
    points = ctl.example_points("Z", "Amp")
    return {"fits": ctl.with_days(ctl.fit_example(points))}


@when("I summarize thresholds over time")
def over_time(ctx):
    ctx["over"] = longitudinal.thresholds_over_time(ctx["fits"])


@then(parsers.parse("I should get longitudinal data with {names}"))
def longitudinal_columns(ctx, names):
    assert set(columns(names)) <= set(ctx["over"].columns)
    assert ctx["over"].height > 5


@then("confidence intervals should be calculated per day")
def per_day_intervals(ctx):
    over = ctx["over"].drop_nulls(["threshold_ci_low", "threshold_ci_high"])
    assert over.height > 0
    assert (over["threshold_ci_low"] <= over["threshold_mean"]).all()
    assert (over["threshold_mean"] <= over["threshold_ci_high"]).all()


@given(
    parsers.parse('I have JND estimates with "Standard", "threshold"'),
    target_fixture="ctx",
)
def jnd_estimates():
    data = pa.datasets.nerve_cuff_weber(dimension="Amp").filter(
        pl.col("Subject") == "Y"
    )
    return {"jnd": data}


@when(parsers.parse('I fit a power law "log(ΔI) ~ β·log(I)"'))
def power_law(ctx):
    with pytest.warns(UserWarning, match="non-positive"):
        ctx["weber"] = weber.fit(ctx["jnd"], model="power")


@then(parsers.parse("I should get Weber parameters with {names}"))
def weber_parameters(ctx, names):
    assert set(columns(names)) <= set(ctx["weber"].to_dict())


@then(parsers.parse('"β" should be in the range [{low:g}, {high:g}]'))
def beta_range(ctx, low, high):
    assert low <= ctx["weber"].beta <= high


@given(
    parsers.parse('I have pulse-width thresholds with "Pulse Width", "threshold"'),
    target_fixture="ctx",
)
def pulse_width_thresholds():
    points = ctl.example_points("U", date="2017-01-05").filter(
        pl.col("Active Channels") == 15, pl.col("Return Channels") == 128
    )
    return {"pairs": strength_duration.from_fits(ctl.fit_example(points))}


@when(parsers.parse('I fit the Weiss equation "I = Irh·(1 + τ / PW)"'))
def weiss(ctx):
    ctx["sd"] = strength_duration.fit(ctx["pairs"], model="weiss")


@then(parsers.parse("I should get strength-duration parameters with {names}"))
def sd_parameters(ctx, names):
    assert set(columns(names)) <= set(ctx["sd"].to_dict())


@then(parsers.parse('"{name}" should be positive'))
def positive(ctx, name):
    assert ctx["sd"].to_dict()[name] > 0


@given(
    parsers.parse('I have trials with "Intensity", "Result", "Block", "Subject"'),
    target_fixture="ctx",
)
def hierarchical_trials():
    sim = pa.simulate(
        {"x0": 1.0, "k": 3.0},
        n_blocks=2,
        subjects=2,
        trials_per_level=15,
        subject_spread={"x0": 0.3},
        seed=6,
    )
    return {"trials": sim.trials}


@when("I run PyMC inference")
def run_pymc(ctx):
    pytest.importorskip("pymc")
    ctx["bayes"] = pa.bayes.fit(
        ctx["trials"], draws=200, tune=200, chains=2, seed=1, posterior_predictive=False
    )


@then(parsers.parse('I should get posterior draws with "chain", "draw", "x0", "k"'))
def posterior_draws(ctx):
    draws = ctx["bayes"].draws(["x0", "k"])
    assert {"chain", "draw", "parameter", "value"} <= set(draws.columns)
    assert set(draws["parameter"]) == {"x0", "k"}


@then(parsers.parse("I should get a posterior summary with {names}"))
def posterior_summary(ctx, names):
    assert set(columns(names)) <= set(ctx["bayes"].summary().columns)


@then(parsers.parse("I should get hierarchical parameters {names}"))
def hierarchical_parameters(ctx, names):
    posterior = ctx["bayes"].posterior["posterior"]
    assert set(columns(names)) <= set(posterior.data_vars)


@given(
    parsers.parse('I have points with "Intensity", "Hit Rate", "ci_low", "ci_high"'),
    target_fixture="ctx",
)
def plotted_points():
    sim = pa.simulate({"x0": 2.0, "k": 2.0}, n_blocks=2, trials_per_level=40, seed=7)
    return {"points": pa_points.from_trials(sim.trials)}


@given("I have fitted blocks for them")
def fitted_for_plot(ctx):
    ctx["fit"] = pa.fit(ctx["points"])


@when("I generate the psychometric function plot")
def psychometric_plot(ctx):
    ctx["spec"], ctx["layers"] = layers(pa.plot.psychometric(fit=ctx["fit"]))


@then(parsers.parse('the y-axis should display "Hit Rate" from 0 to 1'))
def y_axis(ctx):
    line = next(layer for layer in ctx["layers"] if layer["mark"]["type"] == "line")
    y = line["encoding"]["y"]
    assert y["title"] == "Hit Rate"
    assert y["scale"]["domain"] == [0, 1]


@then("observed points should be rendered as scatter markers")
def scatter(ctx):
    assert any(layer["mark"]["type"] == "circle" for layer in ctx["layers"])


@then("the fitted curve should be rendered as a continuous line")
def curve(ctx):
    assert any(layer["mark"]["type"] == "line" for layer in ctx["layers"])


@then("a vertical threshold marker should appear at each threshold")
def threshold_rules(ctx):
    rules = [
        layer
        for layer in ctx["layers"]
        if layer["mark"]["type"] == "rule" and "psi_at" in str(layer["encoding"])
    ]
    assert len(rules) == 1
    values = ctx["spec"]["datasets"][rules[0]["data"]["name"]]
    assert sorted(row["threshold"] for row in values) == pytest.approx(
        sorted(ctx["fit"].params["threshold"].to_list())
    )


@then("error bars should use the binomial confidence intervals")
def error_bars(ctx):
    bars = [
        layer
        for layer in ctx["layers"]
        if layer["mark"]["type"] == "rule"
        and layer["encoding"].get("y2", {}).get("field") == "ci_high"
    ]
    assert len(bars) == 1


@when(parsers.parse('I plot them with a "{scale}" axis in "{units}" units'))
def scaled_plot(ctx, scale, units):
    ctx["spec"], ctx["layers"] = layers(
        pa.plot.psychometric(ctx["points"], x_scale=scale, units=units)
    )


@then(parsers.parse('the x-axis should use a "{scale}" scale'))
def x_scale(ctx, scale):
    x = ctx["layers"][-1]["encoding"]["x"]
    assert x["scale"]["type"] == scale


@then(parsers.parse('the x-axis title should mention "{text}"'))
def x_title(ctx, text):
    assert text in ctx["layers"][-1]["encoding"]["x"]["title"]


@given("simulated trials, points, and block fits", target_fixture="ctx")
def tables():
    sim = pa.simulate({"x0": 0.0, "k": 1.5}, n_blocks=2, seed=8)
    fit = pa.fit(sim.trials)
    return {"trials": sim.trials, "points": fit.points, "blocks": fit.params}


@when("I validate every table against the contract")
def validate_tables(ctx):
    ctx["valid"] = {
        name: SCHEMAS[name].validate(ctx[name])
        for name in ("trials", "points", "blocks")
    }


@then(parsers.parse('"{name}" should match the {schema} schema'))
def matches(ctx, name, schema):
    assert schema == name
    assert ctx["valid"][name].height == ctx[name].height


@then("the contract file should list every schema")
def contract_lists_schemas():
    contract = yaml.safe_load(CONTRACT.read_text())
    names = {table["name"] for table in contract["schema"]}
    assert set(SCHEMAS) <= names
    assert not math.isnan(len(names))
