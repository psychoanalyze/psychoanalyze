# Adaptive procedures

The method of constant stimuli spends many trials far from threshold, where
they say little. Adaptive procedures choose each stimulus from the responses
so far and concentrate trials where they are informative.
[`psychoanalyze.adaptive`][psychoanalyze.adaptive] has two kinds: up-down
staircases and the Bayesian Psi method.

## The ask/tell interface

Every [`Procedure`][psychoanalyze.adaptive.Procedure] works the same way: ask
it for an intensity, present the stimulus, and tell it the response. The loop
fits around any experiment code, such as a PsychoPy script:

```py
import numpy as np
import psychoanalyze as pa

procedure = pa.adaptive.PsiMethod(levels=np.linspace(0, 10, 41), max_trials=80)
while not procedure.finished:
    x = procedure.next_intensity()  # ask
    yes = present_stimulus(x)  # your experiment: True for a yes response
    procedure.update(x, yes)  # tell
print(procedure.estimate())
trials = procedure.trials()  # a trial table to save or fit
```

`finished` turns true when the procedure's stopping rule is met,
`estimate()` returns its current estimates as a dictionary, and `trials()`
returns the history as a [trial table](data.md#trials) (`Trial`, `Intensity`,
`Result`, and columns specific to the procedure).

[`pa.adaptive.run`][psychoanalyze.adaptive.run] runs the same loop against a
simulated observer, a [`Psychometric`](psychometric.md) whose responses are
random draws, which is how you compare procedures and settings before an
experiment. It stops at the procedure's stopping rule or after `n_trials`,
whichever comes first, and needs at least one of them.

## Staircases

A [`Staircase`][psychoanalyze.adaptive.Staircase] steps the intensity down
after `n_down` consecutive yes responses and up after `n_up` consecutive no
responses. It converges on the intensity at which those two events are
equally likely, a fixed point on the psychometric function that
[`target`][psychoanalyze.adaptive.Staircase.target] reports.

`steps`
:   Step sizes. The staircase moves to the next size at each reversal of
    direction and keeps the last one, so `[1.0, 0.5, 0.25]` starts coarse and
    refines.

`up_ratio`
:   Up steps as a multiple of down steps.

`log_steps`
:   Multiply and divide the intensity by $e^{\text{step}}$ instead of adding
    and subtracting, which keeps intensities positive.

`min_intensity`, `max_intensity`
:   Limits on the intensities presented.

`max_trials`, `max_reversals`
:   Stopping rules.

Two constructors cover the classic designs.
[`Staircase.transformed`][psychoanalyze.adaptive.Staircase.transformed] is
Levitt's (1971) transformed rule, 1-up/3-down by default, which converges
where three yes responses in a row are as likely as not: $p^3 = 0.5$, or
79.4% yes. [`Staircase.weighted`][psychoanalyze.adaptive.Staircase.weighted]
is Kaernbach's (1991) weighted 1-up/1-down rule, whose up steps are
`target / (1 - target)` times its down steps, so it converges on any `target`.

```python exec="on" session="adaptive" source="above" result="text"
import numpy as np
import psychoanalyze as pa

observer = pa.Psychometric(x0=2.0, k=1.5)
staircase = pa.adaptive.Staircase.transformed(
    start=6.0, step=[1.0, 0.5, 0.25], max_reversals=12
)
history = pa.adaptive.run(staircase, observer, seed=0)
print(history.head())
print(staircase.estimate())
print(observer.threshold(staircase.target))
```

The staircase's [`threshold`][psychoanalyze.adaptive.Staircase.threshold] is
the mean intensity at its reversals, leaving out the first two when there are
more than four (the geometric mean with `log_steps`); `threshold(last=6)`
averages the last six instead. Here it estimates the observer's 79.4% point,
printed last. [`pa.plot.staircase`][psychoanalyze.plot.adaptive.staircase]
draws the track: filled dots are yes responses, hollow dots no responses,
ringed dots reversals, and the line the estimate.

```python exec="on" session="adaptive" source="above" html="true"
chart = pa.plot.staircase(history, threshold=staircase.threshold())
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

A weighted staircase aims at 75% directly:

```python exec="on" session="adaptive" source="above" result="text"
weighted = pa.adaptive.Staircase.weighted(
    start=6.0, step=[1.0, 0.5, 0.25], target=0.75, max_trials=80
)
pa.adaptive.run(weighted, observer, seed=1)
print(weighted.estimate())
print(observer.threshold(0.75))
```

!!! tip "Finish with small steps"
    Averages of reversal points drift away from the target point as steps
    grow, and more so with the unequal steps of a weighted staircase. Shrink
    the steps as the run goes on, or [fit](#fitting-adaptive-data) the trial
    history instead of averaging reversals.

## The Psi method

The [`PsiMethod`][psychoanalyze.adaptive.PsiMethod] (Kontsevich & Tyler, 1999)
keeps a posterior distribution over a grid of psychometric functions. Before
each trial it computes, for every candidate level, how much a response there
would be expected to shrink the posterior's uncertainty (its entropy), and
presents the level that would shrink it most. It estimates the threshold and
the slope at once.

`levels`
:   The candidate intensities.

`x0`, `k`
:   Grids of thresholds and slopes. By default 41 thresholds spanning the
    levels and 25 log-spaced slopes scaled to them.

`gamma`, `lam`
:   Fixed guess and lapse rates, or grids of them to estimate as well.

`link`
:   The [sigmoid family](psychometric.md#sigmoid-families).

`prior`
:   Log prior probabilities over the grid, as an array or a function of the
    parameter arrays `(x0, k, gamma, lam)`; flat by default.

`nuisance`
:   Parameters to estimate without spending trials on them (below).

`max_trials`
:   The stopping rule.

```python exec="on" session="adaptive" source="above" result="text"
psi = pa.adaptive.PsiMethod(levels=np.linspace(-2, 6, 41), max_trials=60)
trials = pa.adaptive.run(psi, observer, seed=0)
print(trials.head())
print({name: round(value, 3) for name, value in psi.estimate().items()})
```

[`estimate`][psychoanalyze.adaptive.PsiMethod.estimate] returns the posterior
mean and standard deviation of every parameter, and the history records the
running estimates of the threshold and slope after each trial.
[`pa.plot.convergence`][psychoanalyze.plot.adaptive.convergence] follows
them, here with the observer's true threshold for reference:

```python exec="on" session="adaptive" source="above" html="true"
chart = pa.plot.convergence(trials, truth=observer.x0)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

[`curve`][psychoanalyze.adaptive.PsiMethod.curve] gives the posterior mean
psychometric function with a credible band (90% by default), which the
psychometric plot draws over the data:

```python exec="on" session="adaptive" source="above" html="true"
curve = psi.curve()
chart = pa.plot.psychometric(pa.aggregate(trials), curve, band=curve, error_bars=False)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

[`marginal`][psychoanalyze.adaptive.PsiMethod.marginal] returns one
parameter's posterior over its grid, and
[`posterior`][psychoanalyze.adaptive.PsiMethod.posterior] the whole grid, with
one axis per parameter.

### Nuisance parameters

Estimating the lapse rate along with the threshold makes the threshold robust
to lapses, but the plain Psi method then spends trials at high intensities to
pin the lapse rate down. Listing it in `nuisance` gives the Psi-marginal
method (Prins, 2013): the lapse rate is still part of the model and the
estimates, but stimuli are chosen only to learn about the other parameters.

```python exec="on" session="adaptive" source="above" result="text"
marginal = pa.adaptive.PsiMethod(
    levels=np.linspace(-2, 6, 41),
    lam=[0.0, 0.02, 0.05, 0.1],
    nuisance=["lam"],
    max_trials=60,
)
pa.adaptive.run(marginal, observer.replace(lam=0.04), seed=0)
estimate = marginal.estimate()
print({name: round(estimate[name], 3) for name in ["x0", "x0_sd", "lam", "lam_sd"]})
```

Sixty trials say little about a 4% lapse rate, so its posterior stays wide,
but the threshold estimate is averaged over the plausible lapse rates rather
than assuming there are none.

## Fitting adaptive data

The history of any procedure is an ordinary trial table, with unbalanced
counts across intensities, so the [maximum-likelihood](fitting.md) and
[Bayesian](bayes.md) fits apply directly:

```python exec="on" session="adaptive" source="above" result="text"
result = pa.fit(trials)
print(result.params.select("x0", "x0_ci_low", "x0_ci_high", "k"))
```

[`psychoanalyze adaptive`](cli.md#adaptive) runs the same simulations from the
command line, and the dashboard's online mode runs a procedure while you
record responses with the keyboard (see the [dashboard
guide](../dashboard/index.md)).
