"""Steps for features/real-data-analyses.feature."""

import warnings

import numpy as np
import polars as pl
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

import psychoanalyze as pa
from psychoanalyze.analysis import longitudinal, strength_duration, weber
from psychoanalyze.dashboard import controls as ctl

scenarios("real-data-analyses.feature")


def _mark(layer):
    mark = layer["mark"]
    return mark if isinstance(mark, str) else mark["type"]


def _rows(spec, layer):
    return spec["datasets"][layer["data"]["name"]]


@given("the bundled nerve cuff datasets")
def datasets():
    assert set(pa.datasets.DATASETS) == {"nerve_cuff_detection", "nerve_cuff_weber"}


@given(parsers.parse('the amplitude-discrimination thresholds of subject "{subject}"'))
def thresholds(ctx, subject):
    data = pa.datasets.nerve_cuff_weber(dimension="Amp")
    ctx["jnd"] = data.filter(pl.col("Subject") == subject)


@when("I fit Weber's law and render the Weber plot")
def weber_plot(ctx):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        fit = weber.fit(ctx["jnd"])
    chart = pa.plot.weber(
        ctx["jnd"],
        {"Y": fit},
        color="Subject",
        x_title="Reference charge (nC)",
        y_title="Difference threshold (nC)",
    )
    ctx["spec"] = chart.to_dict()


@then("the reference charge should be on the x-axis")
def x_axis(ctx):
    for layer in ctx["spec"]["layer"]:
        assert layer["encoding"]["x"]["field"] == "Standard"
        assert layer["encoding"]["x"]["title"] == "Reference charge (nC)"


@then("the difference threshold should be on the y-axis")
def y_axis(ctx):
    circle = next(layer for layer in ctx["spec"]["layer"] if _mark(layer) == "circle")
    assert circle["encoding"]["y"]["field"] == "threshold"
    assert circle["encoding"]["y"]["title"] == "Difference threshold (nC)"


@then("points should be rendered as scatter markers")
def markers(ctx):
    circle = next(layer for layer in ctx["spec"]["layer"] if _mark(layer) == "circle")
    assert len(_rows(ctx["spec"], circle)) == ctx["jnd"].height


@then("the fitted trend should be drawn as a line")
def trend_line(ctx):
    assert any(_mark(layer) == "line" for layer in ctx["spec"]["layer"])


@then(parsers.parse('points should be colored by "{field}"'))
def colored(ctx, field):
    circle = next(layer for layer in ctx["spec"]["layer"] if _mark(layer) == "circle")
    assert circle["encoding"]["color"]["field"] == field


@when("I fit the proportional Weber model")
def proportional(ctx):
    ctx["fit"] = weber.fit(ctx["jnd"], model="linear")


@then('the Weber fraction "k" should equal the slope of the fit through the origin')
def through_origin(ctx):
    data = ctx["jnd"].drop_nulls(["Standard", "threshold"])
    x = data["Standard"].to_numpy()
    y = data["threshold"].to_numpy()
    assert ctx["fit"].k == pytest.approx(np.sum(x * y) / np.sum(x * x))


@then("it should lie between 0 and 1")
def fraction_range(ctx):
    assert 0 < ctx["fit"].k < 1


@given(parsers.parse('the best strength-duration session of subject "{subject}"'))
def best_session(ctx, subject):
    sessions = ctl.strength_duration_sessions(subject)
    label = max(sessions, key=lambda text: int(text.rsplit("· ", 1)[1].split()[0]))
    date, active, ret = sessions[label]
    points = ctl.example_points(subject, date=date).filter(
        pl.col("Active Channels") == active, pl.col("Return Channels") == ret
    )
    ctx["pairs"] = strength_duration.from_fits(ctl.fit_example(points))


@when("I fit the Weiss model and render the strength-duration plot")
def sd_plot(ctx):
    ctx["fit"] = strength_duration.fit(ctx["pairs"])
    ctx["spec"] = pa.plot.strength_duration(ctx["pairs"], ctx["fit"]).to_dict()


@then("the x-axis should display pulse width")
def pulse_width_axis(ctx):
    circle = next(layer for layer in ctx["spec"]["layer"] if _mark(layer) == "circle")
    assert circle["encoding"]["x"]["field"] == "Pulse Width"


@then("the y-axis should display threshold current")
def current_axis(ctx):
    circle = next(layer for layer in ctx["spec"]["layer"] if _mark(layer) == "circle")
    assert "current" in circle["encoding"]["y"]["title"].lower()


@then("a chronaxie marker should appear at τ")
def chronaxie(ctx):
    rule = next(
        layer
        for layer in ctx["spec"]["layer"]
        if _mark(layer) == "rule" and "x" in layer["encoding"]
    )
    (row,) = _rows(ctx["spec"], rule)
    assert row["x"] == pytest.approx(ctx["fit"].chronaxie)


@then("a rheobase line should appear at Irh")
def rheobase(ctx):
    rule = next(
        layer
        for layer in ctx["spec"]["layer"]
        if _mark(layer) == "rule" and "y" in layer["encoding"]
    )
    (row,) = _rows(ctx["spec"], rule)
    assert row["y"] == pytest.approx(ctx["fit"].to_dict()["Irh"])


@given(parsers.parse('the amplitude blocks of subject "{subject}" at {width:d} μs'))
def amplitude_blocks(ctx, subject, width):
    ctx["points"] = ctl.example_points(subject, "Amp").filter(pl.col("Fixed") == width)


@when("I fit every session and summarize thresholds over time")
def over_time(ctx):
    fits = ctl.with_days(ctl.fit_example(ctx["points"]))
    ctx["trend"] = longitudinal.trend(longitudinal.thresholds_over_time(fits))


@then(parsers.parse('the threshold trend for "{subject}" should be negative'))
def negative(ctx, subject):
    row = ctx["trend"].filter(pl.col("Subject") == subject).row(0, named=True)
    assert row["slope"] < 0
    assert row["slope_ci_high"] < 0
    ctx["row"] = row


@then(parsers.parse("the trend should be significant at the {alpha:g} level"))
def significant(ctx, alpha):
    assert ctx["row"]["p_value"] < alpha
