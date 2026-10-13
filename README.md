# PsychoAnalyze

Interactive data simulation and analysis for psychophysics.

[![CI](https://github.com/psychoanalyze/psychoanalyze/actions/workflows/ci.yaml/badge.svg)](https://github.com/psychoanalyze/psychoanalyze/actions/workflows/ci.yaml)
[![PyPI](https://img.shields.io/pypi/v/psychoanalyze)](https://pypi.org/project/psychoanalyze/)
[![Python versions](https://img.shields.io/pypi/pyversions/psychoanalyze)](https://pypi.org/project/psychoanalyze/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/psychoanalyze/psychoanalyze/blob/main/LICENSE)
[![Documentation](https://img.shields.io/badge/docs-psychoanalyze.github.io-2a78d6)](https://psychoanalyze.github.io/psychoanalyze/)
[![Dashboard](https://img.shields.io/badge/dashboard-open%20in%20your%20browser-eb6834)](https://psychoanalyze.github.io/psychoanalyze/app/)

PsychoAnalyze simulates psychophysical experiments, fits psychometric functions
by maximum likelihood or Bayesian inference, runs adaptive procedures, and
analyzes thresholds across stimuli, sessions, and subjects. Use it as a Python
library, from the command line, or through a dashboard that runs entirely in
your browser.

**[Documentation](https://psychoanalyze.github.io/psychoanalyze/)** ·
**[Dashboard](https://psychoanalyze.github.io/psychoanalyze/app/)** ·
**[Changelog](https://github.com/psychoanalyze/psychoanalyze/blob/main/CHANGELOG.md)**

## Features

- **Psychometric functions** with logistic, normal, Gumbel, Weibull, Quick, and
  other sigmoid families, guess and lapse rates, and GLM conversions.
- **A data pipeline** from trials to points, blocks, and sessions, with a
  validated data contract, binomial confidence intervals, signal-detection
  measures, and CSV, Parquet, JSON, ZIP, and DuckDB files.
- **Simulation** of multi-subject, multi-block experiments with known ground
  truth, between-unit spread, learning, and adaptive sampling.
- **Maximum-likelihood fitting** with fixed or free guess and lapse rates, Wald
  or bootstrap intervals, goodness of fit, and model comparison.
- **Bayesian inference**: exact grid posteriors in NumPy, and hierarchical PyMC
  models that follow the Bayesian workflow, from prior predictive checks to
  diagnostics, posterior predictive checks, LOO comparison, and prior
  sensitivity.
- **Adaptive procedures**: transformed and weighted staircases and the Psi
  method.
- **Threshold analyses**: Weber's law, strength–duration curves, and thresholds
  over time, with real nerve-cuff stimulation data to try them on.
- **Altair charts** for every step, exportable as SVG, PNG, PDF, or HTML.
- **A marimo dashboard** for simulating, uploading, fitting, recording online
  sessions, and downloading results without writing code.

## Install

```console
$ pip install psychoanalyze
```

or `uv add psychoanalyze`. Optional extras: `bayes` (PyMC models), `app` (the
dashboard), `io` (DuckDB and Arrow), `export` (SVG, PNG, and PDF charts), or
`all`, e.g. `pip install 'psychoanalyze[all]'`. Python 3.12 or newer is
required.

## Quick start

```python
import psychoanalyze as pa

# Three blocks from an observer with threshold 2, slope 1.5, and 2% lapses.
sim = pa.simulate({"x0": 2.0, "k": 1.5, "lam": 0.02}, n_blocks=3, seed=0)

# Fit each block by maximum likelihood, estimating the lapse rate too.
result = pa.fit(sim.trials, lam="free")
print(result.params.select("Block", "x0", "x0_ci_low", "x0_ci_high", "k", "lambda"))

# An Altair chart: shown inline in notebooks, or saved with pa.plot.save.
chart = result.plot()
```

The same from the command line:

```console
$ psychoanalyze simulate --x0 2 --k 1.5 --lam 0.02 --blocks 3 --seed 0 --output trials.csv
$ psychoanalyze fit trials.csv --lam free --plot fit.svg
```

## Dashboard

![The dashboard: simulation controls, fitted psychometric functions with the true curves, and per-block estimates](https://raw.githubusercontent.com/psychoanalyze/psychoanalyze/main/docs/assets/dashboard/overview.png)

[Open the dashboard](https://psychoanalyze.github.io/psychoanalyze/app/) to
simulate observers, upload your own trials, fit them with maximum likelihood or
Bayesian methods, and download tables and charts. It runs in your browser
through WebAssembly. To run it locally instead:

```console
$ pip install 'psychoanalyze[app]'
$ psychoanalyze app
```

## Data

PsychoAnalyze bundles detection and discrimination data from rhesus macaques
with peripheral nerve cuff electrodes (`pa.datasets`). If you use them, please
cite Schlichenmeyer TC, et al. (2022), *Journal of Neural Engineering* 19,
066009, <https://doi.org/10.1088/1741-2552/ac9e76>.

## Citing

If PsychoAnalyze helps your research, please cite it using the metadata in
[`CITATION.cff`](https://github.com/psychoanalyze/psychoanalyze/blob/main/CITATION.cff) (GitHub's "Cite this repository" button formats
it for you).

## Contributing

Contributions, feature requests, and bug reports are welcome; see
[CONTRIBUTING.md](https://github.com/psychoanalyze/psychoanalyze/blob/main/CONTRIBUTING.md). To start coding right away:

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/psychoanalyze/psychoanalyze?quickstart=1)

## License

PsychoAnalyze is released under the [MIT License](https://github.com/psychoanalyze/psychoanalyze/blob/main/LICENSE).
