# Simulation

[`pa.simulate`][psychoanalyze.simulation.simulate] generates experiments whose
true parameters you know. Use it to plan a study (how many trials does a
threshold this precise need?), to check that an analysis recovers what
generated the data, and to try out PsychoAnalyze without data of your own.

Simulated data come from a hierarchy:

1. a **population** psychometric function,
2. **subjects** whose parameters scatter around the population,
3. **blocks** whose parameters scatter around their subject, optionally
   drifting from block to block, and
4. **trials** whose responses are random draws from their block's
   psychometric function.

## A first simulation

Describe the population function with a
[`Psychometric`](psychometric.md) or a dictionary of its parameters (the
default is a logistic function with $x_0 = 0$ and $k = 1$):

```python exec="on" session="simulation" source="above" result="text"
import polars as pl
import psychoanalyze as pa

sim = pa.simulate({"x0": 10.0, "k": 0.8, "lam": 0.02}, n_blocks=3, seed=0)
print(sim.trials.head())
print(sim.levels)
```

The result is a [`Simulation`][psychoanalyze.simulation.Simulation]:

`trials`
:   The trial table, with `Block`, `Trial` (presentation order within the
    block), `Intensity`, and `Result`, and `Subject` when there are subjects.

`truth`
:   The parameters that generated each block.

`levels`
:   The stimulus levels of the design.

`population`
:   The population function, as a `Psychometric`.

`points()`
:   The trials aggregated into [points](data.md#points).

Pass `seed` whenever you want the same data again.

## Stimulus levels and designs

With `levels=7` (the default), the levels are evenly spaced from where the
population function reaches 3% to where it reaches 97%, widened by twice the
between-unit spread of thresholds (and any learning drift) so they cover
every subject and block. Log-axis families such as Weibull get geometrically
spaced levels. Pass a list to choose the levels yourself.

The default design is the method of constant stimuli: every block presents
each level `trials_per_level` times (20 by default) in random order
(`shuffle=False` keeps them in order). With `design="random"`, each trial's
level is drawn at random instead, `trials_per_block` times, which gives the
unbalanced counts of an experiment that sampled levels at random:

```python exec="on" session="simulation" source="above" result="text"
random = pa.simulate(
    {"x0": 10.0, "k": 0.8},
    levels=[4, 7, 10, 13, 16],
    design="random",
    trials_per_block=60,
    seed=1,
)
print(random.points().select("Intensity", "n trials", "Hits", "Hit Rate"))
```

## Subjects, blocks, and spread

`subjects` sets the number of subjects, named `A`, `B`, `C`, ..., or takes a
list of names; a `Subject` column appears when there is more than one subject
or when you name them. `n_blocks` sets the blocks per subject.

Real subjects differ, and so do one subject's blocks. `subject_spread` and
`block_spread` describe that variability with a
[`Spread`][psychoanalyze.simulation.Spread], a dictionary, or a single number
(a threshold standard deviation):

| `Spread` field | Standard deviation of |
| --- | --- |
| `x0` | thresholds, in intensity units (log units for log-axis families) |
| `k` | log slopes, so slopes vary by a factor rather than an amount |
| `gamma` | guess rates, on the logit scale |
| `lam` | lapse rates, on the logit scale |

A rate of exactly 0 stays 0, whatever its spread.

```python exec="on" session="simulation" source="above" result="text"
study = pa.simulate(
    {"x0": 10.0, "k": 0.8, "lam": 0.02},
    subjects=3,
    n_blocks=4,
    subject_spread=1.5,
    block_spread=pa.Spread(x0=0.5, k=0.2),
    seed=7,
)
print(study.truth.select("Subject", "Block", "x0", "k", "lambda").head(6))
```

### Learning

`learning_rate` shifts the threshold by that much from one block to the next
(in log units for log-axis families). A negative rate models improvement with
practice:

```python exec="on" session="simulation" source="above" result="text"
practice = pa.simulate({"x0": 10.0, "k": 0.8}, n_blocks=5, learning_rate=-0.5, seed=2)
print(practice.truth.select("Block", "x0"))
```

## The ground truth

`sim.truth` has one row per block with the hierarchy keys and the generating
`x0`, `k`, `gamma`, `lambda`, `threshold`, `intercept`, `slope`, and `link`,
the same columns as a [fit's](fitting.md) parameter table, so the two compare
directly. Psychometric plots draw it as dashed curves next to the fitted ones:

```python exec="on" session="simulation" source="above" html="true"
result = pa.fit(study.trials, lam="free")
chart = result.plot(truth=study.truth, blocks=["A · 0", "B · 0", "C · 0"])
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Parameter recovery

[`recovery`][psychoanalyze.data.blocks.recovery] joins estimates to the truth,
one row per block and parameter, with the `error` and, when the estimates
have intervals, whether the interval `covered` the true value:

```python exec="on" session="simulation" source="above" result="text"
table = pa.data.blocks.recovery(result.params, study.truth, parameters=["x0", "k"])
summary = table.group_by("parameter").agg(
    pl.col("error").mean().alias("bias"),
    pl.col("error").abs().mean().alias("mean |error|"),
    pl.col("covered").mean().alias("coverage"),
)
print(summary.sort("parameter"))
```

Over many simulated blocks, 95% intervals should cover the truth about 95% of
the time; much less means the intervals are too narrow for your design.
[`pa.plot.recovery`][psychoanalyze.plot.core.recovery] shows estimates against
true values, one panel per parameter, with the identity line for reference:

```python exec="on" session="simulation" source="above" html="true"
chart = pa.plot.recovery(table)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

### Planning an experiment

Simulation answers design questions before you collect data. For example, how
precise is the threshold with more trials per level?

```python exec="on" session="simulation" source="above" result="text"
for n in (10, 20, 40):
    plan = pa.simulate({"x0": 10.0, "k": 0.8}, n_blocks=20, trials_per_level=n, seed=3)
    fits = pa.fit(plan.trials).params
    width = (fits["x0_ci_high"] - fits["x0_ci_low"]).median()
    print(f"{n:>2} trials per level: median 95% interval width {width:.2f}")
```

Each doubling of the trials narrows the interval by a factor of about
$1/\sqrt{2}$, so halving its width takes four times the trials.

Swap in your own population function, levels, and spreads to plan a real
study, or run the same simulation through the [Bayesian](bayes.md) models to
see what pooling gains. The [dashboard](../dashboard/index.md) simulates
interactively, and [`psychoanalyze simulate`](cli.md#simulate) from the command
line.
