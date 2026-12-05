# Threshold analyses

Fitted thresholds are the input to further questions: how discrimination
thresholds grow with intensity, how detection thresholds trade current
against pulse width, and how thresholds change over weeks and months.
[`psychoanalyze.analysis`][psychoanalyze.analysis] answers them, and this page
works through each on the nerve-cuff data bundled with the package (see
[Datasets](../datasets.md)).

## Weber's law

Weber's law says that the just-noticeable difference $\Delta I$, the smallest
change from a standard intensity $I$ that a subject can detect, grows in
proportion to the standard:

$$
\Delta I = k\,I,
$$

where $k$ is the *Weber fraction*. Real data often follow the "near miss to
Weber's law", a power law with an exponent $\beta$ near 1, and near threshold a
constant floor $c$ can matter. [`weber.fit`][psychoanalyze.analysis.weber.fit]
fits any of the three by least squares:

| `model` | Relation | Fitted as |
| --- | --- | --- |
| `"power"` (default) | $\Delta I = k\,I^{\beta}$ | a line on log–log axes, $\log \Delta I = \log k + \beta \log I$ |
| `"linear"` | $\Delta I = k\,I$ | a line through the origin |
| `"affine"` | $\Delta I = k\,I + c$ | a line with an intercept |

The discrimination dataset has a difference threshold for each block, in
nanocoulombs of charge. Taking one monkey's amplitude-discrimination blocks:

```python exec="on" session="analyses" source="above" result="text"
import polars as pl
import psychoanalyze as pa

weber = pa.datasets.nerve_cuff_weber(dimension="Amp")
jnd = weber.filter((pl.col("Subject") == "Y") & (pl.col("threshold") > 0))
power = pa.analysis.weber.fit(jnd)
linear = pa.analysis.weber.fit(jnd, model="linear")
fits = pl.DataFrame([power.to_dict(), linear.to_dict()])
columns = ["model", "k", "k_ci_low", "k_ci_high", "β", "β_ci_low", "β_ci_high", "R²"]
print(fits.select(columns))
```

A power law needs positive values, so the example keeps positive thresholds
only; given non-positive ones, the fit drops them with a warning and counts
them in `dropped`. An exponent whose interval includes 1 is consistent with
Weber's law, and then the linear model's `k` is the Weber fraction.
[`weber_fraction`][psychoanalyze.analysis.weber.weber_fraction] adds the
fraction $\Delta I / I$ of every row as a column, and
[`WeberFit.predict`][psychoanalyze.analysis.weber.WeberFit.predict] evaluates a
fit at any standard.

[`pa.plot.weber`][psychoanalyze.plot.analysis.weber] draws the thresholds with
their intervals (here the dataset's 90% intervals) and the fit. With a
power-law fit it adds a dashed line for pure Weber's law that meets the fit at
the geometric mean of the standards, so you can see where the two part ways:

```python exec="on" session="analyses" source="above" html="true"
chart = pa.plot.weber(
    jnd, power, log_log=True, x_title="Standard charge (nC)", y_title="JND (nC)"
)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

[`fit_groups`][psychoanalyze.analysis.weber.fit_groups] fits every group
separately, skipping groups with fewer than `min_points` usable rows (3 by
default). `pa.plot.weber` also takes a dictionary of fits keyed by the values
of its `color` column and draws each in its group's color.

```python exec="on" session="analyses" source="above" result="text"
everyone = pa.datasets.nerve_cuff_weber().filter(pl.col("threshold") > 0)
groups = pa.analysis.weber.fit_groups(everyone, ["Subject", "Dimension"])
print(groups.select("Subject", "Dimension", "k", "β", "β_ci_low", "β_ci_high", "n"))
```

## Strength–duration curves {#strength-duration-curves}

Shorter electrical pulses need more current to reach threshold. Two classic
models describe the trade-off between the threshold current $I$ and the pulse
width $PW$:

Weiss (hyperbolic)
:   $I = I_{rh}\,(1 + \tau / PW)$, linear in $1/PW$ and fitted by least
    squares.

Lapicque (exponential)
:   $I = I_{rh} / \big(1 - e^{-PW/\tau_m}\big)$ with $\tau = \tau_m \ln 2$,
    fitted by nonlinear least squares.

The *rheobase* $I_{rh}$ is the threshold for very long pulses and the
*chronaxie* $\tau$ the pulse width at which the threshold doubles.

Points on the curve come from detection blocks of one session: blocks that
varied the amplitude at a fixed pulse width give a threshold current at that
width, and blocks that varied the pulse width at a fixed amplitude give a
threshold width at that current.
[`from_fits`][psychoanalyze.analysis.strength_duration.from_fits] turns fitted
blocks with `Dimension` and `Fixed` columns into those pairs:

```python exec="on" session="analyses" source="above" result="text"
detection = pa.datasets.nerve_cuff_detection()
session = detection.filter(
    (pl.col("Subject") == "U")
    & (pl.col("Date") == pl.date(2017, 1, 5))
    & (pl.col("Active Channels") == 15)
    & (pl.col("Return Channels") == 128)
)
fits = pa.fit(session, gamma="free", lam="free").params
conditions = session.select("Subject", "Block", "Dimension", "Fixed").unique()
blocks = fits.join(conditions, on=["Subject", "Block"]).filter(pl.col("converged"))
pairs = pa.analysis.strength_duration.from_fits(blocks)
print(pairs.head())
```

[`strength_duration.fit`][psychoanalyze.analysis.strength_duration.fit] fits
either model to the pairs:

```python exec="on" session="analyses" source="above" result="text"
weiss = pa.analysis.strength_duration.fit(pairs)
lapicque = pa.analysis.strength_duration.fit(pairs, model="lapicque")
table = pl.DataFrame([weiss.to_dict(), lapicque.to_dict()])
columns = ["model", "Irh", "Irh_ci_low", "Irh_ci_high", "τ", "τ_ci_low", "τ_ci_high"]
print(table.select(columns))
print(table.select("model", "R²", "charge_threshold", "n"))
```

The two models fit these data about equally well but put the chronaxie far
apart, so report which model a chronaxie comes from. When the unconstrained Weiss fit
would give a negative rheobase or chronaxie, it is refitted with both
constrained to be non-negative and `at_bound` is true; its intervals are then
unavailable. A fit also offers
[`predict`][psychoanalyze.analysis.strength_duration.StrengthDurationFit.predict],
the threshold [`charge`][psychoanalyze.analysis.strength_duration.StrengthDurationFit.charge]
(current times pulse width), and
[`charge_threshold`][psychoanalyze.analysis.strength_duration.StrengthDurationFit.charge_threshold],
the minimum charge approached by very short pulses.
[`fit_groups`][psychoanalyze.analysis.strength_duration.fit_groups] fits every
group that has at least two pulse widths.

[`pa.plot.strength_duration`][psychoanalyze.plot.analysis.strength_duration]
draws the pairs on a log pulse-width axis with the fitted curve, a horizontal
rule at the rheobase, and a vertical rule at the chronaxie:

```python exec="on" session="analyses" source="above" html="true"
chart = pa.plot.strength_duration(pairs, weiss)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Thresholds over time

Implanted interfaces change: thresholds drift as tissue encapsulates an
electrode, and subjects learn.
[`thresholds_over_time`][psychoanalyze.analysis.longitudinal.thresholds_over_time]
places block thresholds on a time axis and summarizes them per subject and
day, and [`trend`][psychoanalyze.analysis.longitudinal.trend] fits a line to
each subject's course.

Compare like with like: thresholds depend on the stimulus, so take blocks with
the same pulse width and electrode configuration.

```python exec="on" session="analyses" source="above" result="text"
amplitude = pa.datasets.nerve_cuff_detection(dimension="Amp").filter(
    (pl.col("Fixed") == 200)
    & (pl.col("Active Channels") == 15)
    & (pl.col("Return Channels") == 16)
)
fits = pa.fit(amplitude, gamma="free", lam="free").params
days = amplitude.select("Subject", "Block", "Date", "Days").unique()
dated = fits.join(days, on=["Subject", "Block"]).filter(pl.col("converged"))
over_time = pa.analysis.longitudinal.thresholds_over_time(dated)
trend = pa.analysis.longitudinal.trend(over_time)
print(over_time.head())
print(trend.select("Subject", "slope", "slope_ci_low", "slope_ci_high", "p_value", "n"))
```

`thresholds_over_time` needs either a `Days` column or a `Date` column with
reference dates, given as one date for everyone, a dictionary by subject, or a
table; blocks without a day are left out. Monkey Z's implant date is not
recorded, so its blocks drop out here. For each subject and day it reports the
mean threshold, the standard deviation, the number of blocks, and a confidence
interval: a $t$ interval across the day's blocks or, for a day with a single
block, that block's own interval. `trend` reports each subject's change per
day (`slope`) with its interval and a two-sided p-value, skipping subjects
with fewer than three days.

```py
over_time = pa.analysis.longitudinal.thresholds_over_time(
    blocks_with_dates, reference=pa.datasets.IMPLANT_DATES
)
```

[`pa.plot.thresholds_over_time`][psychoanalyze.plot.analysis.thresholds_over_time]
draws the daily means with their intervals and each subject's trend line. Its
vertical axis fits the means, so intervals from single blocks can run off the
chart:

```python exec="on" session="analyses" source="above" html="true"
chart = pa.plot.thresholds_over_time(over_time, trend=trend, y_title="Threshold (μA)")
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Differences between conditions

Does a cue, a drug, or an electrode configuration shift one subject's
threshold? [`threshold_test`][psychoanalyze.analysis.conditions.threshold_test]
answers with a likelihood-ratio test of two logistic models of data in two or
more conditions: one threshold for every condition, against one per condition.
Both share one slope and hold the guess and lapse rates fixed, at 0.5 and 0.02
by default for two-alternative forced choice. The statistic, twice the
log-likelihood ratio, is calibrated by a parametric bootstrap: it is
recomputed on data simulated from the fitted shared-threshold model, so the
p-value does not lean on the $\chi^2$ approximation, which is poor with few
trials. The data need a `Condition` column and may be trials or counts:

```python exec="on" session="analyses" source="above" result="text"
from psychoanalyze.analysis import conditions

counts = pl.DataFrame(
    {
        "Intensity": [-2, -1, 0, 1, 2] * 2,
        "Hits": [62, 73, 84, 93, 99, 55, 68, 75, 91, 98],
        "n trials": [100] * 10,
        "Condition": ["A"] * 5 + ["B"] * 5,
    }
)
result = conditions.threshold_test(counts, simulations=999, seed=0)
print(result)
```

The p-value is $(1 + r)/(1 + n)$, where $r$ of the $n$ simulations reach the
observed statistic, so 999 simulations resolve p-values down to 0.001.
`at_boundary` reports whether a fit to the observed data ended at a parameter
bound, and `bootstrap_boundary_count` how many simulated fits did; boundary
fits, typical of data without a rising part, make the test less reliable. The
test takes one subject at a time. To pool subjects, estimate the guess and
lapse rates, or measure how large the shift is, use the Bayesian
[condition fits](bayes.md#comparing-conditions).

The [`weber`](cli.md#weber) and [`strength-duration`](cli.md#strength-duration)
commands run the first two analyses from the command line, and the dashboard's
analyses panel runs the first three on the bundled data (see the [dashboard
guide](../dashboard/index.md)).
