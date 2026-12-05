# Psychometric functions

A psychometric function gives the probability of a "yes" (or correct) response
as a function of stimulus intensity $x$:

$$
\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x;\,x_0, k)
$$

Threshold $x_0$
:   The location of the sigmoid $F$: where the steep part of the curve lies.

Slope $k$
:   How steeply $F$ rises around the threshold. Larger is steeper; $k$ must be
    positive.

Guess rate $\gamma$
:   The lower asymptote: how often the subject says yes to a stimulus too weak
    to detect. It is 0.5 in a two-alternative forced-choice task and the
    false-alarm rate in a yes/no task.

Lapse rate $\lambda$
:   One minus the upper asymptote: how often the subject misses a stimulus
    that should be obvious, through inattention or a slip of the finger.

Both rates lie in $[0, 1)$ and must sum to less than 1, and $F$ is one of the
[sigmoid families](#sigmoid-families) below.

## The `Psychometric` class

[`Psychometric`][psychoanalyze.psychometric.Psychometric] holds the four
parameters and the family, and evaluates $\psi$ when called:

```python exec="on" session="psychometric" source="above" result="text"
import psychoanalyze as pa

psi = pa.Psychometric(x0=2.0, k=1.5, gamma=0.5, lam=0.02)
print(psi)
print(psi([1.0, 2.0, 3.0]))
```

Instances are immutable and validate their parameters, so a negative slope or
rates that sum to 1 raise a `ValueError` immediately.
[`replace`][psychoanalyze.psychometric.Psychometric.replace] returns a modified
copy, and [`from_dict`][psychoanalyze.psychometric.Psychometric.from_dict]
builds one from a mapping that may use common names such as `threshold`,
`slope`, `guess_rate`, or `lapse`. [`to_dict`][psychoanalyze.psychometric.Psychometric.to_dict]
returns the parameters under the column names of fitted tables (`lambda` rather
than `lam`).

The guess and lapse rates squeeze the sigmoid between its asymptotes:

```python exec="on" session="psychometric" source="above" html="true"
import numpy as np
import polars as pl

x = np.linspace(-1, 5, 200)
functions = {
    "γ = 0, λ = 0": psi.replace(gamma=0.0, lam=0.0),
    "γ = 0.5, λ = 0": psi.replace(lam=0.0),
    "γ = 0.5, λ = 0.1": psi.replace(lam=0.1),
}
curves = pl.concat(
    pl.DataFrame({"Intensity": x, "psi": f(x), "Function": name})
    for name, f in functions.items()
)
chart = pa.plot.psychometric(fit=curves, color="Function")
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Thresholds at any performance level

[`threshold()`][psychoanalyze.psychometric.Psychometric.threshold] without an
argument returns $x_0$. Given a probability, it returns the intensity at which
$\psi$ reaches it, which is how you report, say, a 75% threshold:

```python exec="on" session="psychometric" source="above" result="text"
print(psi.threshold())  # x0
print(psi(2.0))  # ψ at x0
print(psi.threshold(0.75))  # intensity where ψ = 0.75
print(psi.threshold(0.4))  # below the guess rate: not reached
print(psi.slope_at(2.0))  # dψ/dx at x0
```

[`inverse`][psychoanalyze.psychometric.Psychometric.inverse] does the same for
arrays and returns NaN for probabilities outside $(\gamma, 1 - \lambda)$, which
$\psi$ never reaches. [`inverse_f`][psychoanalyze.psychometric.Psychometric.inverse_f]
inverts the sigmoid $F$ alone, ignoring guessing and lapsing, and
[`slope_at`][psychoanalyze.psychometric.Psychometric.slope_at] gives the
derivative $d\psi/dx$.

At the threshold, $\psi(x_0) = \gamma + (1 - \gamma - \lambda)\,F(x_0)$. In
the families with $F(x_0) = 0.5$ (see the [table](#sigmoid-families) below), a
two-alternative forced-choice function without lapses ($\gamma = 0.5$,
$\lambda = 0$) passes through 75% at $x_0$, the classic forced-choice
threshold. With lapses, or with a family whose $F(x_0)$ differs, report
`threshold(p)` at a fixed performance level when comparing conditions.

### Choosing stimulus levels

[`range`][psychoanalyze.psychometric.Psychometric.range] gives the intensities
at which $F$ reaches two probabilities (1% and 99% by default), and
[`levels`][psychoanalyze.psychometric.Psychometric.levels] spaces `n` levels
between 5% and 95%, a sensible starting design for the method of constant
stimuli. [`sample`][psychoanalyze.psychometric.Psychometric.sample] draws hit
counts at those levels:

```python exec="on" session="psychometric" source="above" result="text"
levels = psi.levels(5)
print(levels)
print(psi.sample(levels, n=20, rng=0))
```

[`latex`][psychoanalyze.psychometric.Psychometric.latex] writes the function
with its values substituted, for reports:

```python exec="on" session="psychometric" source="above" result="text"
print(psi.latex())
```

## Sigmoid families

Every family is a cumulative distribution function $G$ on a standardized axis

$$
z = k\,\big(t(x) - t(x_0)\big) + c, \qquad F(x) = G(z),
$$

where $t$ is the identity, or the natural logarithm for families defined on log
intensity, and $c$ is a constant that some families add. So $x_0$ is the
location and $k$ the slope in every family:

| Family | $F(x)$ | Axis | $F(x_0)$ | Also called |
| --- | --- | --- | --- | --- |
| `logistic` | $1 / \big(1 + e^{-k(x - x_0)}\big)$ | linear | 0.5 | `logit` |
| `normal` | $\Phi\big(k(x - x_0)\big)$ | linear | 0.5 | `probit`, `gaussian`, `cumulative_normal`, `norm` |
| `gumbel` | $1 - \exp\big(-e^{k(x - x_0)}\big)$ | linear | 0.632 | `cloglog`, `log_weibull` |
| `reverse_gumbel` | $\exp\big(-e^{-k(x - x_0)}\big)$ | linear | 0.368 | `loglog` |
| `hyperbolic_secant` | $\frac{2}{\pi}\arctan\big(e^{\frac{\pi}{2}k(x - x_0)}\big)$ | linear | 0.5 | `hsec`, `sech` |
| `weibull` | $1 - \exp\big(-(x / x_0)^{k}\big)$ | log | 0.632 | |
| `quick` | $1 - 2^{-(x / x_0)^{k}}$ | log | 0.5 | |

Anywhere a family is expected, such as `link=` in [`pa.fit`](fitting.md),
you can use a name or alias in any case, with spaces or hyphens for
underscores. [`pa.get_link`][psychoanalyze.links.get_link] resolves one to a
[`Link`][psychoanalyze.links.Link], [`links.available`][psychoanalyze.links.available]
lists the canonical names, and an unknown name raises a `ValueError` that
lists every option:

```python exec="on" session="psychometric" source="above" result="text"
for name in pa.links.available():
    family = pa.get_link(name)
    axis = "log" if family.log_x else "linear"
    level = family.f_at_threshold
    print(f"{name:>17}: {family.label}, {axis} axis, F(x0) = {level:.3f}")
print(pa.get_link("Probit").name)
```

The Weibull and Quick families are defined on log intensity. They need
positive intensities and a positive threshold, space default stimulus levels
geometrically, and treat spreads and priors on the threshold in log units. The
Weibull family is the Gumbel family on a log axis, and the Quick family is the
Weibull family with $x_0$ moved to the 50% point, so the two describe the same
curves.

[`pa.plot.link_functions`][psychoanalyze.plot.core.link_functions] draws the
families with the same threshold and the same steepness at the threshold, so
only their tails differ:

```python exec="on" session="psychometric" source="above" html="true"
chart = pa.plot.link_functions()
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

Because $F(x_0)$ differs between families, $x_0$ marks a different
performance level in each. Compare families by their thresholds at a common
level instead:

```python exec="on" session="psychometric" source="above" result="text"
for name in ["logistic", "normal", "gumbel", "weibull"]:
    f = pa.Psychometric(x0=2.0, k=1.5, link=name)
    print(f"{name:>8}: ψ(x0) = {f(2.0):.3f}, 75% threshold = {f.threshold(0.75):.3f}")
```

To choose a family for your data, compare their fits with
[`pa.compare_links`](fitting.md#comparing-sigmoid-families).

## GLM conversions

Without guessing and lapsing, the logistic, normal, and Gumbel families are
binomial generalized linear models with the logit, probit, and complementary
log-log links: $G^{-1}(p) = \beta_0 + \beta_1\,t(x)$. The slope is
$\beta_1 = k$ and the intercept $\beta_0 = c - k\,t(x_0)$; these three
families have $c = 0$ and a linear axis, so their threshold is
$x_0 = -\beta_0 / \beta_1$.
[`intercept`][psychoanalyze.psychometric.Psychometric.intercept],
[`slope`][psychoanalyze.psychometric.Psychometric.slope], and
[`scale`][psychoanalyze.psychometric.Psychometric.scale] (the spread
$\sigma = 1/k$ of the location-scale form) convert one way, and
[`from_glm`][psychoanalyze.psychometric.Psychometric.from_glm] the other, for
example to reuse coefficients from statsmodels or R:

```python exec="on" session="psychometric" source="above" result="text"
logistic = pa.Psychometric(x0=2.0, k=1.5)
print(logistic.intercept, logistic.slope, logistic.scale)
print(pa.Psychometric.from_glm(intercept=-3.0, slope=1.5, link="probit"))
```

For the log-axis families $t(x) = \ln x$, so a Weibull function's intercept is
$-k \ln x_0$. The functions in [`psychoanalyze.params`][psychoanalyze.params]
convert between the GLM and location-scale parameterizations directly, and
every fitted parameter table includes `threshold`, `intercept`, and `slope`
columns.
