"""Steps for features/online-session.feature."""

import numpy as np
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

import psychoanalyze as pa
from psychoanalyze.dashboard import controls as ctl

scenarios("online-session.feature")

OBSERVER = pa.Psychometric(x0=1.0, k=3.0)


@given(parsers.parse("a simulated observer with threshold {x0:g} and slope {k:g}"))
def observer(ctx, x0, k):
    ctx["observer"] = pa.Psychometric(x0=x0, k=k)


@when(parsers.parse('the "{procedure}" procedure runs for {trials:d} trials'))
def run(ctx, procedure, trials):
    low, high = ctx["observer"].range(0.005, 0.995)
    settings = ctl.Settings(
        procedure=procedure, low=low, high=high, step=(high - low) / 16
    )
    ctx["procedure"] = settings.make()
    pa.adaptive.run(ctx["procedure"], ctx["observer"], trials, seed=31)


@then(parsers.parse("its threshold estimate should be within {tolerance:g} of {x0:g}"))
def estimate(ctx, tolerance, x0):
    found = ctx["procedure"].estimate()
    value = found.get("x0", found.get("threshold"))
    assert value == pytest.approx(x0, abs=tolerance)


@given(parsers.parse('an online session using the "{procedure}" procedure'))
def session(ctx, procedure):
    ctx["session"] = ctl.Session(
        ctl.Settings(procedure=procedure, low=-3, high=5, step=0.5)
    )
    ctx["rng"] = np.random.default_rng(32)
    ctx["suggested"] = []


@given(
    parsers.parse(
        'an online session using the "{procedure}" procedure '
        "that stops after {limit:d} trials"
    )
)
def limited_session(ctx, procedure, limit):
    settings = ctl.Settings(procedure=procedure, low=-3, high=5, max_trials=limit)
    ctx["session"] = ctl.Session(settings)
    ctx["rng"] = np.random.default_rng(33)
    ctx["suggested"] = []


def _respond(ctx, count):
    for _ in range(count):
        session = ctx["session"]
        if session.finished:
            break
        level = session.next_intensity()
        ctx["suggested"].append(level)
        detected = bool(ctx["rng"].random() < OBSERVER(level))
        ctx["session"] = session.record(detected)
    ctx.setdefault("sd_history", []).append(ctx["session"].estimate().get("x0_sd"))


@when(parsers.parse("I record {count:d} responses from the observer"))
def record(ctx, count):
    _respond(ctx, count)


@when(parsers.parse("I record {count:d} more responses from the observer"))
def record_more(ctx, count):
    _respond(ctx, count)


@when("I undo the last response")
def undo(ctx):
    ctx["session"] = ctx["session"].undo()


@then(parsers.parse("the session should hold {count:d} trials"))
def holds(ctx, count):
    assert ctx["session"].trials().height == count


@then("each response should be at the intensity the procedure suggested")
def at_suggestion(ctx):
    recorded = [level for level, _ in ctx["session"].responses]
    assert recorded == ctx["suggested"]


@then("the threshold uncertainty should be smaller than after 10 responses")
def narrower(ctx):
    first, last = ctx["sd_history"][0], ctx["sd_history"][-1]
    assert last < first


@then("the next suggestion should equal the one before the fifth response")
def same_suggestion(ctx):
    assert ctx["session"].next_intensity() == ctx["suggested"][4]


@then("the session should be finished")
def finished(ctx):
    assert ctx["session"].finished
