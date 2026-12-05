# Bayesian workflow

[`pa.bayes`][psychoanalyze.bayes] fits psychometric functions by Bayesian
inference. Two engines share one interface:

| Engine | Function | Pooling | Needs |
| --- | --- | --- | --- |
| [Exact grid posteriors](#exact-grid-posteriors) | [`fit_grid`][psychoanalyze.bayes.grid.fit_grid] | None: each block on its own | NumPy only; runs everywhere, including the browser |
| [Hierarchical models](#hierarchical-models) | [`model`][psychoanalyze.bayes.workflow.model], [`fit`][psychoanalyze.bayes.workflow.fit] | Partial, none, or complete | PyMC, from the `bayes` extra |

Both summarize every block in a table shaped like a
[maximum-likelihood](fitting.md) fit, with posterior means in place of point
estimates and equal-tailed credible intervals in the `_ci_low` and `_ci_high`
columns, so the same plots and downstream code work for every method.

The examples on this page share one simulated experiment: three subjects
whose thresholds differ, three blocks each, and 10 trials at each of 7 levels
per block.

```python exec="on" session="bayes" source="above" result="text"
import polars as pl
import psychoanalyze as pa

population = {"x0": 10.0, "k": 0.8, "lam": 0.02}
sim = pa.simulate(
    population,
    subjects=3,
    n_blocks=3,
    trials_per_level=10,
    subject_spread=1.0,
    block_spread=0.5,
    seed=3,
)
print(sim.truth.select("Subject", "Block", "x0", "k"))
```

## Exact grid posteriors

[`fit_grid`][psychoanalyze.bayes.grid.fit_grid] evaluates prior ×
likelihood on a grid over the threshold, the slope (on a log scale), and each
free rate, then normalizes. With at most four parameters this is exact up to
the grid's resolution and takes a fraction of a second per block:

```python exec="on" session="bayes" source="above" result="text"
grid = pa.bayes.fit_grid(sim.trials)
print(
    grid.params.select(
        "Subject", "Block", "x0", "x0_ci_low", "x0_ci_high", "k", "lambda"
    )
)
```

By default the guess rate is fixed at 0 and the lapse rate gets a
`Beta(1, 19)` prior; `gamma` and `lam` take a fixed number or a prior, as in
`fit_grid(trials, gamma=0.5)` for two-alternative forced choice. `link` picks
the [sigmoid family](psychometric.md#sigmoid-families) and `priors` sets the
[priors](#priors). `resolution` is `"coarse"`, `"normal"` (the default), or
`"fine"`; after a first pass over the prior's plausible range, each axis is
re-gridded onto the region holding nearly all the posterior mass, so
informative data are resolved as finely as vague data.

A [`GridFit`][psychoanalyze.bayes.grid.GridFit] keeps each block's
[`GridPosterior`][psychoanalyze.bayes.grid.GridPosterior] in `posteriors`,
keyed by the block's key values:

```python exec="on" session="bayes" source="above" result="text"
posterior = grid.posteriors[("A", 0)]
values, probabilities = posterior.marginal("x0")
print(f"P(x0 > 12) = {probabilities[values > 12].sum():.2f}")
print(posterior.sample(5, rng=0))
```

[`marginal`][psychoanalyze.bayes.grid.GridPosterior.marginal] returns a
parameter's grid values and posterior probabilities,
[`summary`][psychoanalyze.bayes.grid.GridPosterior.summary] its mean, standard
deviation, and interval, [`sample`][psychoanalyze.bayes.grid.GridPosterior.sample]
draws parameter sets, and [`curve`][psychoanalyze.bayes.grid.GridPosterior.curve]
the posterior mean curve with a credible band.
[`pa.plot.bayes.grid_marginals`][psychoanalyze.plot.bayes.grid_marginals]
draws each estimated parameter's posterior (solid) over its prior (dashed):

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.bayes.grid_marginals(posterior)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

Passed as `fit`, a grid fit is drawn with 90% credible bands:

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.psychometric(fit=grid, interactive=False)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Priors

Priors are written in the familiar notation, with positional or named
parameters, and [`parse`][psychoanalyze.bayes.priors.parse] reads them:

```python exec="on" session="bayes" source="above" result="text"
prior = pa.bayes.parse("Normal(10, 4)")
print(prior, prior.interval(0.95))
print(pa.bayes.parse("Beta(alpha=1, beta=9)"), pa.bayes.parse("LogNormal(μ=0, σ=1)"))
```

The classes ([`Normal`][psychoanalyze.bayes.priors.Normal],
[`Uniform`][psychoanalyze.bayes.priors.Uniform],
[`LogNormal`][psychoanalyze.bayes.priors.LogNormal],
[`HalfNormal`][psychoanalyze.bayes.priors.HalfNormal],
[`Gamma`][psychoanalyze.bayes.priors.Gamma],
[`Exponential`][psychoanalyze.bayes.priors.Exponential], and
[`Beta`][psychoanalyze.bayes.priors.Beta]) can be used directly. Wherever a
prior is accepted, a class instance, its notation, or (for the rates) a fixed
number works. Each parameter takes particular families:

| Parameter | Meaning | Families | Default |
| --- | --- | --- | --- |
| `x0` | Threshold | `Normal`, `Uniform` | Normal centered on the tested range, with a standard deviation of half the range |
| `k` | Slope | Positive: `LogNormal`, `HalfNormal`, `Gamma`, `Exponential`, `Uniform` | LogNormal covering curves that rise (10% to 90%) over a few percent of the range to twice the range |
| `gamma` | Guess rate | A number or `Beta` | Fixed at 0 |
| `lam` | Lapse rate | A number or `Beta` | `Beta(1, 19)` |
| `x0_sd` | Between-block threshold spread (hierarchical) | Positive | HalfNormal with a scale of a quarter of the range |
| `subject_sd` | Between-subject threshold spread (hierarchical) | Positive | HalfNormal with a scale of a quarter of the range |
| `log_k_sd` | Between-block spread of log slopes (hierarchical) | Positive | `HalfNormal(0.5)` |
| `kappa` | Beta-binomial concentration | Positive | `Gamma(2, 0.1)` |

Priors are in the units of the data. For the log-axis families, Weibull and
Quick, the threshold prior is on $\log x_0$. The defaults are weakly
informative: they rule out thresholds far outside the tested range and
absurdly shallow or steep curves, and otherwise let the data speak.
[`default_priors`][psychoanalyze.bayes.model.default_priors] shows the ones a model
would use for a data set:

```python exec="on" session="bayes" source="above" result="text"
for name, prior in pa.bayes.default_priors(sim.trials).items():
    print(f"{name:>10}: {prior}")
```

Pass priors as a mapping (`"lambda"`, `"threshold"`, and `"slope"` are
accepted as aliases) or as a [`Priors`][psychoanalyze.bayes.spec.Priors]
object. Unset priors keep their defaults:

```python exec="on" session="bayes" source="above" result="text"
informed = pa.bayes.fit_grid(
    sim.trials, priors={"x0": "Normal(10, 4)"}, lam="Beta(1, 49)"
)
print(
    informed.params.select(
        "Subject", "Block", "x0", "x0_ci_low", "x0_ci_high", "lambda"
    )
)
```

## Hierarchical models

The grid fits each block alone. When blocks come from the same subjects and
the same population, a hierarchical model lets them share information:
each block's threshold is drawn from its subject's, and each subject's from
the population's:

$$
\begin{aligned}
\mu &\sim p(x_0) &
x_{0,s} &\sim \mathcal{N}(\mu,\ \sigma_\text{subject}) &
x_{0,b} &\sim \mathcal{N}(x_{0,s[b]},\ \sigma_\text{block}) \\
\log k_b &\sim \mathcal{N}(\log \tilde k,\ \tau) &
\text{Hits}_i &\sim \text{Binomial}\big(n_i,\ \psi(x_i;\ x_{0,b[i]}, k_{b[i]}, \gamma, \lambda)\big)
\end{aligned}
$$

The spreads $\sigma_\text{subject}$ and $\sigma_\text{block}$ are estimated
from the data. Blocks with few or noisy trials are pulled toward their
subject's threshold (shrinkage), and every estimate borrows strength from the
others. With one subject, the subject level is left out.

[`model`][psychoanalyze.bayes.workflow.model] builds the model without
sampling it, and [`fit`][psychoanalyze.bayes.workflow.fit] builds and samples
it in one call. Both need the `bayes` extra (`pip install 'psychoanalyze[bayes]'`).
Their options set the model's structure:

| Option | Values | Default |
| --- | --- | --- |
| `pooling` | `"partial"`: the hierarchy above; `"none"`: independent blocks, each with the threshold prior; `"complete"`: one function for every block | `"partial"` |
| `slope` | Slopes vary by `"block"` or by `"subject"`, or one `"shared"` slope | `"block"` |
| `rates` | Free guess and lapse rates are `"shared"` by all blocks or vary by `"block"` | `"shared"` |
| `likelihood` | `"binomial"`, or `"beta-binomial"` for counts more variable than a binomial allows | `"binomial"` |
| `centered` | Use the centered parameterization of the hierarchy. The default non-centered form usually samples better with few trials per block. | `False` |
| `link`, `priors`, `gamma`, `lam` | As for [grid posteriors](#exact-grid-posteriors) | |

A model with fewer than 50 trials warns that its estimates will lean on the
priors.

### The workflow

A [`BayesFit`][psychoanalyze.bayes.workflow.BayesFit] walks through the steps
of the Bayesian workflow (Gelman et al., 2020): check the priors against
plausible data, sample, check the sampler, check the fit against the data,
compare alternative models, and check how much the conclusions depend on the
priors. Its sampling methods return the fit itself, so steps chain:

```python exec="on" session="bayes" source="above" result="text"
result = pa.bayes.model(sim.trials, priors={"x0": "Normal(10, 4)"})
print(result)
```

#### Prior predictive check

[`sample_prior_predictive`][psychoanalyze.bayes.workflow.BayesFit.sample_prior_predictive]
draws parameters and data from the priors alone.
[`pa.plot.bayes.prior_predictive`][psychoanalyze.plot.bayes.prior_predictive]
draws curves from the prior over one block's data. They should cover
plausible psychometric functions for the tested intensities; if most rise
outside the tested range, the priors deserve a second look:

```python exec="on" session="bayes" source="above" html="true"
result.sample_prior_predictive(seed=1)
chart = pa.plot.bayes.prior_predictive(result)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

#### Sampling and convergence

[`sample`][psychoanalyze.bayes.workflow.BayesFit.sample] runs NUTS, through
nutpie when it is installed and loads (it is, with the `bayes` extra), and
otherwise through PyMC's own NUTS, with 1000 draws
after 1000 tuning steps in each of 4 chains and a target acceptance rate of
0.95. [`diagnose`][psychoanalyze.bayes.workflow.BayesFit.diagnose] then checks
the sampler and says what to do about each problem it finds:

```python exec="on" session="bayes" source="above" result="text"
result.sample(seed=1)
diagnostics = result.diagnose()
print(diagnostics.ok, diagnostics.warnings, diagnostics.divergences)
```

The checks are R-hat above 1.01, bulk or tail effective sample sizes below
400, divergent transitions, draws that hit the maximum tree depth, and a low
energy BFMI (below 0.3). Divergences call for a higher `target_accept` (such
as 0.99), and low effective sample sizes for more draws or chains.
`diagnostics.table` lists each parameter's R-hat, effective sample sizes,
and Monte Carlo error.
[`pa.plot.bayes.trace`][psychoanalyze.plot.bayes.trace] draws the chains of
the first few blocks, thinned evenly so the chart stays small; chains that
mixed well overlap without trends or stuck stretches:

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.bayes.trace(result, max_blocks=2)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

#### Estimates

[`params`][psychoanalyze.bayes.workflow.BayesFit.params] summarizes every
block like a maximum-likelihood fit, and
[`summary`][psychoanalyze.bayes.workflow.BayesFit.summary] summarizes any
model variable, including the population-level ones: `mu_x0` (population
threshold), `sigma_x0` (between-block spread), `x0_subject` and
`sigma_x0_subject` (subject thresholds and their spread), and `mu_k`
(population median slope):

```python exec="on" session="bayes" source="above" result="text"
print(result.params().select("Subject", "Block", "x0", "x0_ci_low", "x0_ci_high", "k"))
population = result.summary(["mu_x0", "sigma_x0", "sigma_x0_subject", "mu_k"])
print(population.select("parameter", "mean", "sd", "2.5%", "97.5%", "r_hat"))
```

[`draws`][psychoanalyze.bayes.workflow.BayesFit.draws] returns the draws in
long format, [`curves`][psychoanalyze.bayes.workflow.BayesFit.curves] the
posterior mean curves with credible bands, and
[`psychometrics`][psychoanalyze.bayes.workflow.BayesFit.psychometrics] each
block's posterior-mean [`Psychometric`](psychometric.md).
[`shrinkage`][psychoanalyze.bayes.workflow.BayesFit.shrinkage] sets each
block's pooled estimate beside an independent maximum-likelihood fit, and
[`pa.plot.bayes.shrinkage`][psychoanalyze.plot.bayes.shrinkage] links the
two, with the population mean dashed. Blocks with little data move furthest:

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.bayes.shrinkage(result.shrinkage())
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

#### Posterior predictive check

[`sample_posterior_predictive`][psychoanalyze.bayes.workflow.BayesFit.sample_posterior_predictive]
simulates replicated data from the posterior. Data the model describes well
look like their replicates.
[`ppc_pvalues`][psychoanalyze.bayes.workflow.BayesFit.ppc_pvalues] compares
two discrepancy measures, chi-square and deviance, between the observed and
replicated data; a p-value near 0 or 1 signals misfit, and the verdict is
`PASS` between 0.05 and 0.95:

```python exec="on" session="bayes" source="above" result="text"
result.sample_posterior_predictive(seed=1)
print(result.ppc_pvalues())
```

[`ppc`][psychoanalyze.bayes.workflow.BayesFit.ppc] sets each observed hit
rate beside its 90% posterior predictive interval, and
[`pa.plot.bayes.posterior_predictive`][psychoanalyze.plot.bayes.posterior_predictive]
plots them: points inside their interval are filled, points outside hollow,
and about 90% should fall inside:

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.bayes.posterior_predictive(result, max_blocks=3)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

A failing check suggests a different family, free guess or lapse rates, slopes
that vary by block, or the beta-binomial likelihood for overdispersed data.

#### Comparing models

[`compare`][psychoanalyze.bayes.compare.compare] ranks models fitted to the same data
by their expected log predictive density (ELPD), estimated by Pareto-smoothed
importance-sampling leave-one-out cross-validation (`ic="loo"`, the default)
or by WAIC (`ic="waic"`). Here partial pooling against independent blocks:

```python exec="on" session="bayes" source="above" result="text"
independent = pa.bayes.fit(
    sim.trials, pooling="none", priors={"x0": "Normal(10, 4)"}, seed=1
)
table = pa.bayes.elpd_difference_z(
    pa.bayes.compare({"partial": result, "none": independent})
)
print(table.select("model", "elpd", "se", "elpd_diff", "dse", "z", "weight", "warning"))
```

The best model comes first. `elpd_diff` is each model's ELPD minus the
best's, and `dse` the standard error of that difference;
[`elpd_difference_z`][psychoanalyze.bayes.compare.elpd_difference_z] adds their ratio
`z`, where $|z| > 2$ is a notable difference. `weight` holds stacking weights.
`warning` flags models for which more than 10% of the observations have a
Pareto $k$ above 0.7, which makes their LOO estimate unreliable.
[`pa.plot.bayes.compare`][psychoanalyze.plot.bayes.compare] draws the table:

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.bayes.compare(table)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

#### Prior sensitivity

[`sensitivity`][psychoanalyze.bayes.compare.sensitivity] refits the model
with the threshold prior narrowed and widened and reports whether the
estimates move. An estimate is `Robust` when its posterior mean moves by less
than half a posterior standard deviation across the scales:

```python exec="on" session="bayes" source="above" result="text"
check = pa.bayes.sensitivity(
    sim.trials,
    scales=(0.5, 1.0, 2.0),
    parameters=("mu_x0",),
    priors={"x0": "Normal(10, 4)"},
    draws=500,
    tune=500,
    chains=2,
    seed=1,
)
print(check.verdict.select("parameter", "range", "typical_sd", "verdict"), check.robust)
```

The defaults try five scales from a quarter to four times the prior's spread
and track both the block thresholds (`x0`) and the population threshold
(`mu_x0`). [`pa.plot.bayes.sensitivity`][psychoanalyze.plot.bayes.sensitivity]
plots the estimates against the scale.
[`power_scaling`][psychoanalyze.bayes.compare.power_scaling] gives a cheaper
check that needs no refits: it power-scales the prior and the likelihood of an
existing fit (Kallioinen et al., 2023) and diagnoses prior-data conflict or a
weak likelihood for each parameter.

### Saving results

[`report`][psychoanalyze.bayes.workflow.BayesFit.report] writes the model, its
priors, the sampler settings and diagnostics, the estimates, and the checks as
Markdown, and [`to_netcdf`][psychoanalyze.bayes.workflow.BayesFit.to_netcdf]
saves every draw for further analysis with ArviZ or xarray:

```py
from pathlib import Path

Path("report.md").write_text(result.report())
result.to_netcdf("samples.nc")
```

Sampling takes seconds to minutes, so
[`FitCache`][psychoanalyze.bayes.cache.FitCache] keeps sampled fits on disk,
keyed by the data, every model and sampler setting, and the PsychoAnalyze
version. [`fit`][psychoanalyze.bayes.cache.FitCache.fit] takes the arguments
of [`pa.bayes.fit`][psychoanalyze.bayes.workflow.fit] and returns the fit and
whether it came from the cache:

```py
cache = pa.bayes.FitCache(".psychoanalyze-cache")
result, cached = cache.fit(trials, pooling="partial", seed=1)
```

## Comparing conditions

When one experiment measures the same subjects under several conditions, such
as with and without a cue, the question is usually how far the thresholds
differ. [`conditions.fit`][psychoanalyze.bayes.conditions.fit] fits one curve
per condition and the difference of each condition's threshold from the
reference, the first condition in sorted order. It needs a `Condition` column
and takes trials (`Result`) or counts (`Hits` and `n trials`). The threshold
here is the curve's midpoint, halfway between the guess rate and the upper
asymptote. With several subjects, each subject also gets a baseline offset of
its threshold, so the conditions are compared within subjects.

Four subjects, each tested with and without a cue in two-alternative forced
choice; the cue lowers the threshold by 0.4:

```python exec="on" session="bayes" source="above" result="text"
import numpy as np
from psychoanalyze.bayes import conditions

rng = np.random.default_rng(7)
frames = []
for subject, offset in zip("ABCD", rng.normal(0, 0.2, 4), strict=True):
    for condition, shift in (("cued", 0.0), ("uncued", 0.4)):
        observer = pa.Psychometric(x0=1.0 + offset + shift, k=3.0, gamma=0.5)
        run = pa.simulate(observer, levels=[0.25, 0.5, 0.75, 1, 1.5, 2, 3], seed=rng)
        frames.append(
            run.trials.with_columns(
                Subject=pl.lit(subject), Condition=pl.lit(condition)
            )
        )
cueing = pl.concat(frames)

fitted = conditions.fit(cueing, draws=500, seed=1)
print(conditions.contrasts(fitted))
print(conditions.diagnostics(fitted))
```

[`contrasts`][psychoanalyze.bayes.conditions.contrasts] gives each difference
from the reference: its posterior median, a 90% credible interval, and
`p_positive`, the posterior probability that it is positive.
[`diagnostics`][psychoanalyze.bayes.conditions.diagnostics] condenses the
convergence checks of [Sampling and convergence](#sampling-and-convergence)
into the largest R-hat, the smallest effective sample sizes, and the number of
divergences. A few subjects inform the spread of their offsets only weakly,
which can cause divergences; a higher `target_accept`, such as 0.99, or more
subjects remove them. The samples are an xarray `DataTree` whose posterior
holds `condition_midpoint`, `condition_slope`, `gamma`, and `lam` by
condition, and `threshold_difference` by comparison.

[`curves`][psychoanalyze.bayes.conditions.curves] gives each condition's
posterior median curve and 90% band for a subject at the population baseline,
which the psychometric plot draws over the data colored by condition:

```python exec="on" session="bayes" source="above" html="true"
bands = conditions.curves(fitted)
chart = pa.plot.psychometric(
    points=pa.aggregate(cueing, by=["Condition"]),
    fit=bands.select("Condition", "Intensity", "psi"),
    band=bands.select("Condition", "Intensity", "lower", "upper"),
    color="Condition",
    thresholds=False,
    interactive=False,
)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

### Constraints and priors

A [`ConditionFit`][psychoanalyze.bayes.conditions.ConditionFit] sets the curve
family and constrains each parameter across conditions: `shared` estimates one
value for all conditions, `separate` one per condition, and `fixed` uses given
values. The defaults describe two-alternative forced choice:

| Parameter | Default | Prior |
| --- | --- | --- |
| `threshold` | `separate` | Normal(0, 2.5) for the reference, and Normal(0, 1) (`shift_prior`) for each other condition's shift |
| `slope` | `shared` | Normal(0, 1) on the log slope |
| `guess` | `fixed` at 0.5 | |
| `lapse` | `shared` | 0.5 × Beta(1, 19) |

The family is `logistic`, `probit` (cumulative normal), `gumbel`, or `weibull`,
which works on log intensity and needs positive intensities. Threshold and
log-slope priors are on the standardized scale, with intensities centered and
scaled by their trial-weighted mean and standard deviation; `distribution` may
make them Student-t with 4 degrees of freedom. Rate priors are Beta shapes,
scaled to `upper`, or `uniform`. Fixed values are in stimulus units: one for
all conditions, or one per condition in sorted order. `subject_sd` sets the
half-normal scale of the subjects' offsets.

[`from_options`][psychoanalyze.bayes.conditions.from_options] reads the same
settings from a JSON-compatible mapping and keeps the defaults for whatever it
omits, which suits configuration files:

```python exec="on" session="bayes" source="above" result="text"
yes_no = conditions.from_options(
    {
        "family": "probit",
        "slope": {"mode": "separate", "distribution": "student_t", "prior": [0, 0.5]},
        "guess": {"mode": "shared", "prior": [1, 9], "upper": 0.3},
        "lapse": {"mode": "fixed", "fixed": 0.02},
    }
)
yes_no.validate(2)
print(yes_no.threshold, yes_no.slope, sep="\n")
```

Settings are checked before sampling: unknown families or modes, invalid priors,
fixed values out of range, and guess and lapse bounds that leave no room for a
rising curve raise a `ValueError`, as does fixing every parameter. With
separate thresholds and several subjects, subjects tested in more than one
condition must link every condition to the reference, or the differences would
be confounded with the subjects.

### Shared or separate thresholds

Whether the conditions differ at all is a comparison of two models: one
threshold for every condition, or one each.
[`threshold_configs`][psychoanalyze.bayes.conditions.threshold_configs] makes
both from one set of settings, and
[`compare`][psychoanalyze.bayes.conditions.compare] ranks fits of the same rows
by PSIS-LOO, as in [Comparing models](#comparing-models), with each fit's
diagnostics alongside:

```python exec="on" session="bayes" source="above" result="text"
candidates = {
    name: conditions.fit(cueing, config=config, log_likelihood=True, draws=500, seed=1)
    for name, config in conditions.threshold_configs().items()
}
ranking = conditions.compare(candidates)
print(ranking.select("model", "elpd", "elpd_diff", "dse", "weight", "divergences"))
```

Each held-out observation is one row of the data, here one trial, so the
comparison is about predicting new trials from the same subjects. Fits from
different data, or sampled without `log_likelihood=True`, are refused. For a
frequentist test of one subject, see
[Differences between conditions](analyses.md#differences-between-conditions).

## Plots

[`pa.plot.bayes`][psychoanalyze.plot.bayes] has a chart for each step. Every
function returns an Altair chart; see [Plots](plotting.md) for themes and
saving.

| Step | Function | Shows |
| --- | --- | --- |
| Priors | [`prior_predictive`][psychoanalyze.plot.bayes.prior_predictive], [`spaghetti`][psychoanalyze.plot.bayes.spaghetti] | Curves drawn from the prior over a block's data |
| Grid posterior | [`grid_marginals`][psychoanalyze.plot.bayes.grid_marginals] | Each parameter's posterior over its prior |
| Sampling | [`trace`][psychoanalyze.plot.bayes.trace] | Draws by chain |
| Posterior | [`posterior`][psychoanalyze.plot.bayes.posterior] | One parameter's density per block, over its prior |
| Posterior | [`forest`][psychoanalyze.plot.bayes.forest] | Each block's estimate and interval, optionally beside another fit's |
| Posterior | [`shrinkage`][psychoanalyze.plot.bayes.shrinkage] | Independent estimates pulled toward the population |
| Fit | [`posterior_predictive`][psychoanalyze.plot.bayes.posterior_predictive] | Observed hit rates against predictive intervals |
| Comparison | [`compare`][psychoanalyze.plot.bayes.compare] | ELPD of each model with its standard error |
| Sensitivity | [`sensitivity`][psychoanalyze.plot.bayes.sensitivity] | Estimates as the prior is narrowed and widened |

The psychometric plot draws any Bayesian fit with credible bands. A forest
plot sets the hierarchical estimates beside the independent grid fits:

```python exec="on" session="bayes" source="above" html="true"
chart = pa.plot.bayes.forest(
    result.params(), reference=grid.params, names=("Partial pooling", "Grid")
)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

The [`bayes`](cli.md#bayes) command fits from the command line, and the
dashboard's [Bayesian workflow tab](../dashboard/analyses.md#bayesian-workflow)
runs every step interactively.

## Pooling study on the nerve-cuff detection data

[`psychoanalyze.analysis.pooling`][psychoanalyze.analysis.pooling] fits a
three-level generative model (population → subject × train duration × electrode
group → session) to the bundled
[`nerve_cuff_detection`][psychoanalyze.datasets.nerve_cuff_detection] trials.
Catch trials are modeled explicitly at intensity 0, and the same likelihood is
compared under no, complete, and partial pooling.
[`psychoanalyze.data.detection`][psychoanalyze.data.detection] prepares the
binomial cells and documents the `Result` outcome codes (0 miss, 1 hit, 2 false
alarm, 3 correct rejection).

```sh
uv run --extra bayes python -m psychoanalyze.analysis.pooling --out results/detection_pooling
uv run --all-extras marimo edit nbs/detection_pooling.py
```

The study compares all three pooling regimes by PSIS-LOO, held-out trial
thinning (10%, 25%, and 50% training fractions), and parameter recovery on fake
data simulated from the fitted hierarchical posterior. Partial pooling reduces
threshold error most in sparse sessions while maintaining calibrated 94%
intervals.

