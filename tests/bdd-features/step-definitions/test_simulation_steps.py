"""Exercise the empirical curve used by the dashboard as trials arrive."""

import polars as pl
from pytest_bdd import given, scenario, then, when

from psychoanalyze.data.points import from_trials


@scenario("../features/simulation.feature", "Psychometric curve updates after each trial")
def test_curve_updates_after_each_trial():
    """An incoming observation updates the empirical curve."""


@given("a psychometric function with a given threshold and slope")
def known_function(psychometric_function):
    assert psychometric_function.slope > 0


@given("a stimulus intensity range from 0 to a positive value")
def positive_range(stimulus_range):
    assert stimulus_range[0] == 0 < stimulus_range[1]


@given("an empty trial dataset", target_fixture="trials")
def initial_data(empty_trials):
    return empty_trials.with_columns(pl.lit(0).alias("Block"))


@given("empty plots on a dashboard")
def empty_curve(trials):
    assert from_trials(trials).is_empty()


@when("I start an online simulation session", target_fixture="curves")
def start_session():
    return []


@when("I simulate presentation of stimuli using the Method of Constant Stimuli for a go/no-go task")
def record_responses(trials, curves, psychometric_function):
    for trial, response in enumerate([1, 0, 1], start=1):
        trials = trials.vstack(pl.DataFrame(
            [(psychometric_function.threshold, response, trial, 0)],
            schema=trials.schema, orient="row",
        ))
        curves.append(from_trials(trials))


@then("the psychometric curve should update after each trial")
def updated_curve(curves):
    assert [curve["n trials"].item() for curve in curves] == [1, 2, 3]
    assert [curve["Hit Rate"].item() for curve in curves] == [1, 0.5, 2 / 3]
