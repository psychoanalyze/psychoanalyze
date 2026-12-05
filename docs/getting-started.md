# Getting started

## Install

PsychoAnalyze needs Python 3.12 or newer. Install it from PyPI with your
package manager of choice:

=== "uv"

    ```console
    $ uv add psychoanalyze
    ```

=== "pip"

    ```console
    $ pip install psychoanalyze
    ```

The core package fits, simulates, and plots with NumPy, SciPy, polars, and
Altair. Optional extras add more:

| Extra | Adds | Install |
| --- | --- | --- |
| `bayes` | Hierarchical Bayesian models with PyMC and nutpie | `pip install 'psychoanalyze[bayes]'` |
| `app` | The [dashboard](dashboard/index.md) (marimo) | `pip install 'psychoanalyze[app]'` |
| `io` | DuckDB databases and Arrow tables | `pip install 'psychoanalyze[io]'` |
| `export` | Saving charts as SVG, PNG, or PDF | `pip install 'psychoanalyze[export]'` |
| `all` | Everything above | `pip install 'psychoanalyze[all]'` |

## Try the dashboard

The quickest way to see what PsychoAnalyze does is the
[dashboard](https://psychoanalyze.github.io/psychoanalyze/app/){ .md-button },
which runs in your browser with nothing to install. To run it on your own machine instead, install the `app` extra and
start it from the command line:

```console
$ psychoanalyze app
```

## A first analysis

Simulate an observer whose threshold is 2 and slope 1.5, with a 2% lapse rate,
tested in three blocks of seven stimulus levels:

```python exec="on" session="start" source="above" result="text"
import psychoanalyze as pa

sim = pa.simulate({"x0": 2.0, "k": 1.5, "lam": 0.02}, n_blocks=3, seed=0)
print(sim.trials.head())
```

Each row is one trial: the stimulus `Intensity` and whether the observer said
yes (`Result` is 1) or no (0). Aggregating trials gives the hit rate at each
intensity, with a binomial confidence interval:

```python exec="on" session="start" source="above" result="text"
points = pa.aggregate(sim.trials)
print(points.head())
```

Fit a psychometric function to every block by maximum likelihood, letting the
lapse rate be estimated:

```python exec="on" session="start" source="above" result="text"
result = pa.fit(sim.trials, lam="free")
print(result.params.select("Block", "x0", "x0_ci_low", "x0_ci_high", "k", "lambda"))
```

and plot the data with the fitted curves:

```python exec="on" session="start" source="above" html="true"
chart = result.plot()
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

The estimates land close to the values that generated the data, which
`sim.truth` keeps for comparison.

## Your own data

Trial data need two columns: `Intensity` and `Result` (1 for yes, 0 for no).
Add `Block`, `Session`, or `Subject` columns to fit several psychometric
functions at once. Points (counts per intensity) work too, with `Intensity`,
`n trials`, and `Hits`. PsychoAnalyze reads CSV, TSV, Parquet, JSON, ZIP, and
DuckDB files:

```py
trials = pa.read("my_experiment.csv")
result = pa.fit(trials)
```

[`validate`][psychoanalyze.schemas.validate] explains what is missing or
malformed, and common column names such as `x`, `stimulus`, or `response` are
recognized. See [Data](guide/data.md) for the full data contract.

## From the command line

Every step above also runs without writing Python:

```console
$ psychoanalyze simulate --x0 2 --k 1.5 --lam 0.02 --blocks 3 --seed 0 --output trials.csv
$ psychoanalyze fit trials.csv --lam free --plot fit.svg
```

`psychoanalyze --help` lists every command; [Command line](guide/cli.md)
describes them.

## Next steps

- The [user guide](guide/index.md) walks through each part of the package.
- The [dashboard guide](dashboard/index.md) tours the dashboard.
- The [API reference](api.md) documents every function and class.
