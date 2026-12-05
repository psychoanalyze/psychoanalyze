# Command line

Installing PsychoAnalyze adds the `psychoanalyze` command. It simulates,
validates, fits, and plots without writing Python, so it fits into shell
scripts, Makefiles, and pipelines:

```python exec="on" session="cli"
import contextlib
import shlex
import tempfile

from typer.testing import CliRunner

from psychoanalyze.cli import app

# Commands run in a scratch directory, so their files never land in the docs.
WORK = tempfile.mkdtemp(prefix="psychoanalyze-docs-")


def run(command: str, code: int = 0) -> None:
    """Run a `psychoanalyze` command and print it with its output."""
    with contextlib.chdir(WORK):
        result = CliRunner().invoke(app, shlex.split(command)[1:])
    if isinstance(result.exception, ImportError):
        raise result.exception
    assert result.exit_code == code, result.output
    print(f"$ {command}")
    print(result.output.rstrip())
```

```python exec="on" session="cli" result="console"
run("psychoanalyze --help")
```

`psychoanalyze COMMAND --help` describes each command's arguments and options.

## Files and output

Commands read and write CSV, TSV, Parquet, JSON, NDJSON, ZIP, and DuckDB
files, inferring the format from the extension, as
[`pa.read`][psychoanalyze.data.io.read] and
[`pa.write`][psychoanalyze.data.io.write] do. Input files follow the
[data contract](data.md#the-data-contract): trials (`Intensity` and `Result`)
or points (`Intensity`, `n trials`, and `Hits`), with optional `Subject`,
`Session`, and `Block` columns, and common alternative column names are
recognized. A [PsychoPy trial-by-trial export](data.md#psychopy-exports) is
recognized too and converted to trials, with a note on standard error; convert
it with [`psychopy.read`][psychoanalyze.data.psychopy.read] first when its
columns need to be chosen by hand.

Without `--output` (`-o`), a command prints its table; long tables are
shortened, and parameter tables show only the key estimates. With `--output`,
it writes the full table to the file instead and says how many rows it
wrote. Errors and warnings go to standard error.

A command exits with status 0 on success, 1 when the data are invalid or
cannot be fitted, and 2 when an argument is wrong or a file cannot be read:

```python exec="on" session="cli" result="console"
run("psychoanalyze validate missing.csv", code=2)
```

## `simulate` {#simulate}

Simulates a method-of-constant-stimuli experiment, as
[`pa.simulate`](simulation.md) does:

```python exec="on" session="cli" result="console"
run(
    "psychoanalyze simulate --x0 10 --k 0.8 --lam 0.02 --subjects 2 --blocks 2"
    " --subject-sd 1 --seed 0 --output trials.csv --truth truth.csv"
)
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--x0`, `--k`, `--gamma`, `--lam` | Population threshold, slope, guess rate, and lapse rate | 0, 1, 0, 0 |
| `--link` | [Sigmoid family](psychometric.md#sigmoid-families) | `logistic` |
| `--levels` | Number of stimulus levels, spaced evenly across the population function and widened to cover the spread | 7 |
| `--trials-per-level` | Trials at each level in each block | 20 |
| `--blocks`, `--subjects` | Blocks per subject and number of subjects | 1, 1 |
| `--block-sd`, `--subject-sd` | Between-block and between-subject spread of thresholds | 0, 0 |
| `--seed` | Random seed | none |
| `--truth` | Also write the generating parameters of every block to this file | |

## `validate` {#validate}

Checks a file against the [data contract](data.md#validation-errors) and
explains what is missing or malformed. `--schema` names the table type to
check against, `trials` by default; the others are `points`, `blocks`, and
`sessions`:

```python exec="on" session="cli" result="console"
run("psychoanalyze validate trials.csv")
run("psychoanalyze validate truth.csv", code=1)
run("psychoanalyze validate truth.csv --schema blocks")
```

## `points` {#points}

Aggregates trials into [points](data.md#points): trials and hits at each
intensity of each block, with binomial confidence intervals. `--ci` chooses
the interval: `wilson` (the default), `jeffreys`, `clopper-pearson`,
`agresti-coull`, or `wald`.

```python exec="on" session="cli" result="console"
run("psychoanalyze points trials.csv --output points.csv")
```

## `fit` {#fit}

Fits a psychometric function to every block by
[maximum likelihood](fitting.md):

```python exec="on" session="cli" result="console"
run("psychoanalyze fit trials.csv --lam free --plot fit.svg")
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--link` | Sigmoid family | `logistic` |
| `--gamma`, `--lam` | Guess and lapse rates: a fixed value, `free`, or bounds as `low,high` (see [Guess and lapse rates](fitting.md#guess-and-lapse-rates)) | 0, 0 |
| `--ci` | Interval method: `wald`, `bootstrap`, or `none` | `wald` |
| `--n-boot` | Bootstrap replicates | 200 |
| `--seed` | Random seed, for bootstrap intervals | none |
| `--plot` | Save the psychometric plot (SVG, PNG, PDF, or HTML) | |

`fit` takes several files at once and adds a `Source` column naming each
row's file; `--plot` then draws the last file's fit:

```python exec="on" session="cli" result="console"
run("psychoanalyze fit trials.csv points.csv --ci none")
```

## `compare` {#compare}

Fits several sigmoid families to the same data and ranks them by AIC, as
[`pa.compare_links`](fitting.md#comparing-sigmoid-families) does. `--links`
lists the families, separated by commas (`logistic,normal,gumbel,weibull` by
default), and `--gamma` and `--lam` work as for `fit`:

```python exec="on" session="cli" result="console"
run("psychoanalyze compare trials.csv --lam free")
```

## `plot` {#plot}

Fits the data and saves the [psychometric plot](plotting.md#psychometric-plots)
to `--output`, as SVG, PNG, PDF, HTML, or Vega-Lite JSON. `--link`, `--gamma`,
and `--lam` set the fit as for `fit`, `--log-x` draws a log intensity axis,
and `--title` titles the chart:

```python exec="on" session="cli" result="console"
run(
    "psychoanalyze plot trials.csv --lam free --log-x --title 'Two subjects' --output curves.svg"
)
```

Static formats need the `export` extra.

## `bayes` {#bayes}

Fits psychometric functions by [Bayesian inference](bayes.md) and prints
posterior means with 95% credible intervals for every block. `--method`
chooses the engine:

`grid`
:   [Exact grid posteriors](bayes.md#exact-grid-posteriors), one block at a
    time. Fast, and needs only the base install.

`mcmc`
:   A [hierarchical model](bayes.md#hierarchical-models) sampled with NUTS.
    Needs the `bayes` extra.

`auto` (default)
:   `mcmc` when PyMC is installed, `grid` otherwise.

```python exec="on" session="cli" result="console"
run("psychoanalyze bayes trials.csv --method grid --prior 'x0=Normal(10, 4)'")
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--link` | Sigmoid family | `logistic` |
| `--prior` | A prior as `NAME=PRIOR`, such as `x0='Normal(10, 4)'` or `k='LogNormal(0, 1)'`; repeat for several (see [Priors](bayes.md#priors)) | data-scaled defaults |
| `--gamma`, `--lam` | Guess and lapse rates: a fixed value or a `Beta` prior | `0`, `Beta(1, 19)` |
| `--pooling` | `mcmc`: `partial` (hierarchical), `none`, or `complete` | `partial` |
| `--likelihood` | `mcmc`: `binomial` or `beta-binomial` | `binomial` |
| `--draws`, `--tune`, `--chains` | `mcmc`: draws and tuning steps per chain, and the number of chains | 1000, 1000, 4 |
| `--seed` | Random seed | none |
| `--report` | `mcmc`: write a Markdown report of the priors, diagnostics, estimates, and checks | |
| `--netcdf` | `mcmc`: save every draw to a NetCDF file | |
| `--plot` | Save the psychometric curves with credible bands | |

With `mcmc`, the command also checks convergence and posterior predictive fit
and prints a warning with a remedy for each problem it finds:

```console
$ psychoanalyze bayes trials.csv --method mcmc --lam 'Beta(1, 19)' --seed 1 \
    --report report.md --netcdf samples.nc --plot bands.svg
```

## `adaptive` {#adaptive}

Runs an [adaptive procedure](adaptive.md) against a simulated observer and
prints the procedure's final estimate, then the trial history:

```python exec="on" session="cli" result="console"
run(
    "psychoanalyze adaptive --method psi --x0 10 --k 0.8 --low 0 --high 20"
    " --trials 60 --seed 1 --output psi.csv"
)
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--method` | `psi` ([Psi method](adaptive.md#the-psi-method)), `staircase` (3-down 1-up), or `weighted` (weighted up-down) | `psi` |
| `--x0`, `--k`, `--gamma`, `--lam`, `--link` | The simulated observer | 0, 1, 0, 0, `logistic` |
| `--trials` | Number of trials | 100 |
| `--low`, `--high` | Stimulus range; the Psi method chooses among 41 levels across it | -4, 4 |
| `--start`, `--step` | Staircases: starting level and step size | `--high`, 0.5 |
| `--target` | Weighted staircase: target probability of a yes | 0.75 |
| `--seed` | Random seed | none |

The history is an ordinary trial table, so `fit` and `bayes` take it directly.

## `datasets` {#datasets}

`datasets list` describes the [bundled datasets](../datasets.md), and
`datasets export NAME` writes one to a file (or prints it):

```python exec="on" session="cli" result="console"
run("psychoanalyze datasets list")
run("psychoanalyze datasets export nerve_cuff_weber --output weber.csv")
```

## `weber` {#weber}

Fits [Weber's law](analyses.md#webers-law) to a table of just-noticeable
differences. `--model` is `power` (the near-miss power law, by default),
`linear`, or `affine`. `--standard` and `--jnd` name the columns holding the
standard intensity and the difference threshold (`Standard` and `threshold`
by default), and `--by` fits each group of the comma-separated columns
separately:

```python exec="on" session="cli" result="console"
run("psychoanalyze weber weber.csv --by Subject,Dimension")
```

Without `--by`, `--plot` saves the Weber plot.

## `strength-duration` {#strength-duration}

Fits a [strength–duration curve](analyses.md#strength-duration-curves) to
threshold currents at several pulse widths, reporting the rheobase `Irh` and
the chronaxie `τ`. `--model` is `weiss` (the default) or `lapicque`;
`--pulse-width` and `--threshold` name the columns (`Pulse Width` and
`threshold` by default), and `--by` and `--plot` work as for `weber`:

```python exec="on" session="cli" result="console"
table = "Pulse Width,threshold\n50,410\n100,240\n200,150\n400,110\n800,92\n"
with open(f"{WORK}/sd.csv", "w", encoding="utf-8") as file:
    file.write(table)
print("$ cat sd.csv")
print(table.rstrip())
```

```python exec="on" session="cli" result="console"
run("psychoanalyze strength-duration sd.csv --plot sd.svg")
```

## `app` {#app}

Opens the [dashboard](../dashboard/index.md) in the browser. It needs the
`app` extra. `--edit` opens the notebook in the marimo editor instead,
`--port` sets the port, and `--headless` serves without opening a browser:

```console
$ psychoanalyze app --port 8080 --headless
```

## `version` {#version}

Prints the installed version:

```python exec="on" session="cli" result="console"
run("psychoanalyze version")
```
