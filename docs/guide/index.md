# User guide

This guide walks through PsychoAnalyze one topic at a time. Its examples run
when the documentation is built, so the output you see is what the code
produces. For a five-minute tour, start with
[Getting started](../getting-started.md); for every function and option, see
the [API reference](../api.md).

All examples import the package as `pa`:

```py
import psychoanalyze as pa
```

## The data model

Psychophysical data come in levels, each one aggregating the level below it.
PsychoAnalyze keeps every level as a [polars](https://pola.rs) DataFrame with
fixed column names, so the output of one step is the input of the next:

| Level | One row per | Main columns | Made by |
| --- | --- | --- | --- |
| Trials | stimulus presentation | `Intensity`, `Result` (1 for yes, 0 for no) | your experiment, [`pa.simulate`][psychoanalyze.simulation.simulate], [adaptive procedures](adaptive.md) |
| Points | block and stimulus level | `Intensity`, `n trials`, `Hits`, `Hit Rate`, `ci_low`, `ci_high` | [`pa.aggregate`][psychoanalyze.data.points.from_trials] |
| Blocks | psychometric function | `x0`, `k`, `gamma`, `lambda`, `threshold`, intervals, fit statistics | [`pa.fit`][psychoanalyze.fitting.fit], [`pa.bayes`](bayes.md) |
| Sessions | subject and day | `Date`, `Days` since a reference date | [`sessions.from_trials`][psychoanalyze.data.sessions.from_trials], [`days_since`][psychoanalyze.data.sessions.days_since] |

The optional columns `Subject`, `Session`, and `Block` place each row in the
hierarchy: every combination of them that occurs is one block, and each block
gets its own psychometric function. One simulated experiment shows the levels
side by side:

```python exec="on" session="guide" source="above" result="text"
import psychoanalyze as pa

sim = pa.simulate({"x0": 2.0, "k": 1.5}, n_blocks=2, seed=0)
trials = sim.trials
points = pa.aggregate(trials)
blocks = pa.fit(trials).params
print(f"{trials.height} trials → {points.height} points → {blocks.height} blocks")
```

Fitting and plotting functions accept trials or points interchangeably, as
polars or pandas DataFrames, PyArrow tables, or plain dictionaries of columns,
and return polars DataFrames. [Data](data.md) describes every table in detail.

## The psychometric function

Every block is summarized by a psychometric function, the probability of a
"yes" response at stimulus intensity $x$:

$$
\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x;\,x_0, k)
$$

$F$ is a sigmoid with threshold $x_0$ and slope $k$, $\gamma$ is the guess
rate (the lower asymptote), and $\lambda$ the lapse rate (one minus the upper
asymptote). [Psychometric functions](psychometric.md) covers the parameters
and the sigmoid families $F$ can take.

## In this guide

| Page | Covers |
| --- | --- |
| [Data](data.md) | The data contract, validation, outcome codes and catch trials, aggregation, signal detection, and file formats |
| [Psychometric functions](psychometric.md) | Parameters, sigmoid families, thresholds at any performance level, and GLM conversions |
| [Simulation](simulation.md) | Simulated experiments with known ground truth, between-unit spread, learning, and parameter recovery |
| [Maximum likelihood](fitting.md) | Fixed and free guess and lapse rates, confidence intervals, goodness of fit, and comparing families |
| [Bayesian workflow](bayes.md) | Grid posteriors, hierarchical PyMC models, priors, diagnostics, predictive checks, model comparison, and threshold differences between conditions |
| [Adaptive procedures](adaptive.md) | Staircases and the Psi method, against a simulated observer or in a live experiment |
| [Threshold analyses](analyses.md) | Weber's law, strength–duration curves, thresholds over time, and differences between conditions |
| [Plots](plotting.md) | Psychometric plots and their options, the theme, and saving charts |
| [Command line](cli.md) | Every `psychoanalyze` command |
| [Notebooks](../notebooks.md) | PsychoAnalyze in marimo and Jupyter |

To analyze data without writing code, use the
[dashboard](../dashboard/index.md), which runs the same functions in your
browser.
