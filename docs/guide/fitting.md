# Maximum likelihood

[`pa.fit`][psychoanalyze.fitting.fit] fits one psychometric function to every
block by maximum likelihood, maximizing the binomial log-likelihood of the
observed hits $h_i$ out of $n_i$ trials at each intensity $x_i$:

$$
\log L = \sum_i \log \binom{n_i}{h_i} + h_i \log \psi(x_i)
    + (n_i - h_i) \log\big(1 - \psi(x_i)\big)
$$

```python exec="on" session="fitting" source="above" result="text"
import polars as pl
import psychoanalyze as pa

sim = pa.simulate({"x0": 10.0, "k": 0.8, "lam": 0.03}, n_blocks=3, seed=0)
result = pa.fit(sim.trials)
print(result)
print(result.params.select("Block", "x0", "x0_ci_low", "x0_ci_high", "k", "converged"))
```

The data can be trials or points. Blocks are the combinations of the
hierarchy keys present (`Subject`, `Session`, `Block`), or of the columns you
pass as `by`. `link` chooses the [sigmoid family](psychometric.md#sigmoid-families),
logistic by default.

## Guess and lapse rates

`gamma` and `lam` each take one of three forms:

A number
:   The rate is fixed at that value. Both default to 0.

`"free"`
:   The rate is estimated within default bounds: $[0, 0.5]$ for the guess
    rate and $[0, 0.06]$ for the lapse rate
    ([`DEFAULT_BOUNDS`][psychoanalyze.fitting.DEFAULT_BOUNDS]).

`(low, high)`
:   The rate is estimated within your bounds, with $0 \le$ `low` $<$ `high`
    $< 1$.

The largest possible guess and lapse rates must sum to less than 1, leaving
room for the sigmoid. Which to choose depends on the task:

- In two-alternative forced choice, fix the guess rate at chance: `gamma=0.5`.
- In yes/no tasks with catch trials, free it: `gamma="free"`. The catch
  trials, at intensity 0 after [decoding](data.md#outcome-codes-and-catch-trials),
  pin it down.
- Free the lapse rate with a small upper bound, `lam="free"`. A single lapse
  on an easy trial otherwise drags the upper asymptote down and flattens the
  slope (Wichmann & Hill, 2001).

```python exec="on" session="fitting" source="above" result="text"
free = pa.fit(sim.trials, lam="free")
columns = ["Block", "x0", "k", "lambda", "lambda_ci_low", "lambda_ci_high"]
print(free.params.select(columns))
```

In a forced-choice fit with `gamma=0.5` and no lapses, $\psi(x_0) = 0.75$, so
$x_0$ is the 75% threshold:

```python exec="on" session="fitting" source="above" result="text"
afc = pa.simulate({"x0": 10.0, "k": 0.8, "gamma": 0.5}, trials_per_level=40, seed=1)
psi = pa.fit(afc.trials, gamma=0.5).psychometric()
print(psi.threshold(), psi(psi.threshold()))
```

## Confidence intervals

Every estimated parameter gets a standard error (`x0_se`, `k_se`,
`gamma_se`, `lambda_se`) and an interval (`x0_ci_low`, `x0_ci_high`, ...) at
the confidence `level` (0.95 by default). `ci` chooses how they are computed:

`"wald"` (default)
:   From the curvature of the log-likelihood at its maximum (the observed
    Fisher information). Fast. Slope intervals are formed on the log scale, so
    they stay positive, and so are threshold intervals of the log-axis
    families. A rate estimated at one of its bounds gets no Wald interval
    (`NaN`), since the curvature says nothing about a boundary.

`"bootstrap"`
:   A parametric bootstrap: simulates `n_boot` data sets (200 by default) from
    the fitted function, refits each, and takes percentiles of the estimates.
    Slower, but more trustworthy with few trials or with rates near a bound.
    Pass `seed` to make it reproducible.

`None`
:   No intervals, for speed.

Fixed rates have no uncertainty: their interval collapses to the fixed value.

```python exec="on" session="fitting" source="above" result="text"
block = sim.trials.filter(pl.col("Block") == 0)
boot = pa.fit(block, lam="free", ci="bootstrap", n_boot=100, seed=1)
print(boot.params.select("x0", "x0_ci_low", "x0_ci_high", "k_ci_low", "k_ci_high"))
```

This example uses 100 replicates to stay fast; use at least the default 200,
and more for intervals whose ends you report.

## Goodness of fit

Each block's fit statistics sit beside its estimates:

| Column | Meaning |
| --- | --- |
| `log_lik` | Maximized log-likelihood |
| `deviance` | Twice the log-likelihood ratio against the saturated model, which fits every point exactly |
| `dof` | Degrees of freedom: stimulus levels minus estimated parameters |
| `p_gof` | Probability of a deviance this large if the model were right ($\chi^2$ approximation) |
| `p_gof_boot` | The same probability from the bootstrap replicates (`ci="bootstrap"` only) |
| `aic`, `bic` | Akaike and Bayesian information criteria, $2p - 2\log L$ and $p \ln N - 2\log L$ |
| `n_params`, `n trials`, `n levels` | Estimated parameters $p$, trials $N$, and stimulus levels |
| `converged` | Whether the fit can be trusted (see below) |

```python exec="on" session="fitting" source="above" result="text"
statistics = ["Block", "log_lik", "deviance", "dof", "p_gof", "aic", "bic"]
print(result.params.select(statistics))
```

A small `p_gof` means the function does not describe the data: the wrong
family, lapses with a fixed lapse rate, or a subject whose threshold drifted
within the block. The $\chi^2$ approximation is poor with few trials per
level; prefer the bootstrap p-value then.

`converged` is false when the optimizer failed, when the threshold or slope
ended at the edge of its search range, or when a block has only yes or only no
responses, which leaves the threshold undetermined. Filter on it before
analyzing thresholds further:

```py
good = result.params.filter(pl.col("converged"))
```

### Residuals

`result.points` holds the fitted points with the predicted `psi` and the
deviance `residual` of each point, the signed square root of its contribution
to the deviance. [`pa.plot.residuals`][psychoanalyze.plot.core.residuals]
plots them; residuals should scatter around 0 without a pattern across
intensity:

```python exec="on" session="fitting" source="above" html="true"
chart = pa.plot.residuals(result)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Working with a fit

A [`FitResult`][psychoanalyze.fitting.FitResult] holds the parameter table
(`params`), the fitted points (`points`), the hierarchy keys that identify a
block (`keys`), the family (`link`), and the settings used (`settings`). Its
methods turn the table back into functions:

[`psychometric(**keys)`][psychoanalyze.fitting.FitResult.psychometric]
:   The fitted [`Psychometric`](psychometric.md) of one block, selected by key
    values; a `KeyError` if the keys match no block or several.

[`psychometrics()`][psychoanalyze.fitting.FitResult.psychometrics]
:   Every block's function, keyed by tuples of key values.

[`predict(x, **keys)`][psychoanalyze.fitting.FitResult.predict]
:   One block's function evaluated at `x`.

[`curves(x=None, n=200)`][psychoanalyze.fitting.FitResult.curves]
:   Every block's curve on a grid spanning the data, in long format.

[`plot(**kwargs)`][psychoanalyze.fitting.FitResult.plot]
:   The [psychometric plot](plotting.md#psychometric-plots) of the data and
    fitted curves.

```python exec="on" session="fitting" source="above" result="text"
psi = result.psychometric(Block=1)
print(psi.threshold(0.75))
print(result.predict([8.0, 10.0, 12.0], Block=1))
print(result.curves(n=50).head(3))
```

```python exec="on" session="fitting" source="above" html="true"
chart = result.plot()
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Comparing sigmoid families

[`pa.compare_links`][psychoanalyze.fitting.compare_links] fits several
families to the same data and ranks them by AIC summed over blocks. It takes
the same options as `pa.fit`, such as `lam="free"`, and skips intervals for
speed:

```python exec="on" session="fitting" source="above" result="text"
families = ["logistic", "normal", "gumbel", "reverse_gumbel", "weibull", "quick"]
table = pa.compare_links(sim.trials, links=families, lam="free")
print(table.select("link", "log_lik", "aic", "delta_aic", "weight", "converged"))
```

`delta_aic` is each family's AIC minus the best, and `weight` its Akaike
weight, the relative support for it among the families compared. Differences
of a few AIC units are weak evidence; prefer the family that is conventional
in your field unless the data clearly favor another. The table also has the
summed `bic` and `n_params`. Weibull and Quick always tie: they are the same
curves with $x_0$ placed at different performance levels. A family that
cannot be fitted, such as Weibull with zero or negative intensities, is
skipped with a warning.

For uncertainty that propagates through hierarchical structure, or for prior
knowledge about the parameters, see the [Bayesian workflow](bayes.md).
