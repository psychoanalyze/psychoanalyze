# Chart and fits

The center column shows the data and how the model fits them. From top to
bottom, it holds:

1. A title for the mode: **Simulation results**, **Batch analysis**, or
   **Online session**.
2. A label in italics naming the data, such as *Standard (yes–no) observer ·
   constant stimuli (balanced) · seed 2024*, the uploaded file names, or the
   example session.
3. Messages about the data: red for uploaded files that were rejected, blue
   for notes such as decoded result codes.
4. In the Online mode, the session controls (see
   [Online](input.md#online)).
5. The equation, the chart options, and the psychometric chart.
6. In the Simulation mode, the trial-by-trial replay.

## The equation

The equation above the chart is the psychometric function every fit uses:

$$
\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x)
$$

where $F$ is the sigmoid of the chosen link function with threshold $x_0$ and
slope $k$, $\gamma$ is the guess rate, and $\lambda$ the lapse rate. With
**Show F(x)** ticked in the input column, the equation also writes out $F(x)$
for the chosen family:

```python exec="on" session="dashboard-viz"
from psychoanalyze.dashboard import controls
from psychoanalyze.links import get_link

print("| Link function | $F(x)$ |")
print("| --- | --- |")
for label, name in controls.LINKS.items():
    print(f"| {label} | ${get_link(name).equation}$ |")
```

[Psychometric functions](../guide/psychometric.md) describes the families.

## Chart options

Under the equation, a row of controls changes how the chart looks without
changing the fits:

| Control | Shows | Default |
| --- | --- | --- |
| **Intensity axis** | **Linear**, **Log**, or **z-score** intensities | Linear |
| **Error bars** | The 95% Wilson confidence interval of each hit rate | On |
| **Thresholds** | A vertical rule at each fitted threshold, rising to the curve | On |
| **Credible band** | The 90% credible band around each fitted curve | On |
| **True curves** | The dashed curves that generated simulated data | On |

**Credible band** appears only when a Bayesian method fitted the data, and
**True curves** only for simulations. The **Log** axis leaves out intensities
of 0 or less, such as catch trials at intensity 0. The **z-score** axis
standardizes intensities by the mean and standard deviation of the data's
intensities, and its title reads "Intensity (z-score)".

## Reading the chart

- Each point is the hit rate, the proportion of yes responses, at one
  intensity in one block. When points hold different numbers of trials,
  larger points hold more.
- Each block has its own color. With several subjects, colors mark the
  subjects instead.
- Solid curves are the fits. Dashed curves, labeled "true" in the legend, are
  the functions that generated simulated data.
- Hover over a point, a curve, or a threshold rule to see its values: a
  point's intensity, hit rate, counts, and interval; a curve's $\psi(x)$; a
  threshold's value and slope.
- Click a legend entry to highlight that block or subject; the others fade.
- Scroll to zoom, drag to pan, and double-click to reset the view.
- Save the chart as SVG or PNG from its **⋯** menu, or use **Download plot**
  in the output column (see [Downloads](output.md#downloads)).

## Fitting methods

**Fit** in the input column chooses how the blocks are fitted. Every method
reports each block's threshold, slope, guess rate, and lapse rate, with 95%
intervals for the estimated ones, so the chart, the block table, and the
downloads read the same way whichever you choose.

| Method | How it fits | Curve band | Where |
| --- | --- | --- | --- |
| **Maximum likelihood** | Maximizes each block's binomial likelihood on its own. Intervals are 95% Wald confidence intervals, and the block table adds a goodness-of-fit p-value. | None | Everywhere; the default in the Simulation and Batch modes |
| **Bayesian · grid** | Computes each block's exact posterior on a grid of parameter values, on its own. Estimates are posterior means with 95% credible intervals. | 90% credible band | Everywhere, including the browser; the default in the Online mode |
| **Bayesian · hierarchical (PyMC)** | Samples one model of all blocks with NUTS. Block thresholds and slopes are partially pooled toward population values, with thresholds nested in subjects when there are several; free guess and lapse rates are shared by all blocks; the likelihood is binomial. Estimates are posterior means with 95% credible intervals. | 90% credible band | Where PyMC is installed (the `bayes` extra); waits for **Sample posterior** |

The Bayesian methods use priors scaled to the tested intensities: a normal
prior on the threshold, centered on the tested range with half the range as
its standard deviation, and a log-normal prior on the slope. The priors you can
type in the [Bayesian workflow](analyses.md#bayesian-workflow) tab apply only
in that tab. [Maximum likelihood](../guide/fitting.md) and [Bayesian
workflow](../guide/bayes.md) in the user guide explain the methods in depth.

### Guess and lapse rates

Each rate is either estimated or fixed, as set in the input column (see
[Model](input.md#model)). Maximum likelihood estimates a free rate along with
the threshold and slope. The Bayesian methods give a free guess rate a
Beta(1, 9) prior, with mean 0.1, and a free lapse rate a Beta(1, 19) prior,
with mean 0.05. A fixed rate is held at its value.

- Fix the guess rate at chance in forced-choice tasks: 0.5 with two
  alternatives, 0.25 with four.
- Estimate the lapse rate when the observer may lapse: a lapse rate fixed at 0
  lets a few missed strong stimuli distort the threshold and slope.
- Estimate the guess rate when catch trials measure the false-alarm rate, as
  in the example data.

Every free rate needs more trials to pin down and makes fitting slower.

### Hierarchical fits with PyMC

1. Set **Fit** to **Bayesian · hierarchical (PyMC)**.
2. Adjust the **Sampler settings** if you like (see [Model](input.md#model)).
3. Press **Sample posterior**.

Until you press the button, a message reads "Press **Sample posterior** to fit
the hierarchical model with NUTS. Results are cached, so repeated runs are
instant." Sampling uses a fixed seed, so the same data and settings give the
same samples. Each fit is saved as a NetCDF file in
`__marimo__/cache/psychoanalyze`, under the directory you started the
dashboard from, keyed by the data, the model, the sampler settings, and the
PsychoAnalyze version; delete that directory to clear the cache.
[`FitCache`][psychoanalyze.bayes.cache.FitCache] manages it.

When you change an input the fit uses, such as the data, the link function, or
a rate, the fit clears and waits for **Sample posterior** again; when you press
it, settings you have sampled before load from the cache at once. The model's
structure is
fixed here; the [Bayesian workflow](analyses.md#bayesian-workflow) tab
samples other structures and checks the fit.

### When there is no fit

Instead of a fit, a gray message explains what is missing, and the status line
adds "(not fitted)":

| Message | Meaning |
| --- | --- |
| No data to fit. | There are no data, or fewer than three trials. |
| Record a few responses to fit a curve. | The online session has fewer than three responses. |
| Press **Sample posterior** to fit the hierarchical model with NUTS. … | The PyMC method waits for its button. |
| Could not fit these data: … | The fit failed; the message gives the reason, for example that the Weibull family needs positive intensities. |

## Selecting blocks

The block table in the output column (see [Per-block
estimates](output.md#per-block-estimates)) doubles as a selector. Its label
reads "Select blocks to focus the plot and downloads (none selected = all)."
Tick the blocks you want to focus on:

- the psychometric chart shows only the ticked blocks, each keeping its color;
- **Mean threshold** and **Median slope** summarize only them;
- the recovery chart compares only them with the truth;
- data downloads hold only their points and block fits, while the trials
  table keeps every trial.

Untick every block to show them all again. The table shows ten blocks per
page.

## Trial-by-trial replay

In the Simulation mode, the **Trial-by-trial replay** section under the chart
shows how the estimate of one block builds up as its trials come in. Choose a
**Block** and drag **Trial**, which runs from 1 to the number of trials in the
longest block. The replay then shows:

- that trial's intensity and outcome, "hit ✓" in green or "miss ✗" in yellow;
- the posterior mean and standard deviation of the threshold and slope after
  that trial, as "Posterior: x₀ = … ± …, k = … ± …";
- a chart of the trials so far, with the posterior mean curve, its 90%
  credible band, and the block's true curve, dashed.

Trials appear in the order they were presented, which is random for the
constant-stimuli designs. The replay fits a grid posterior with the link
function and the guess and lapse rates from the input column, giving a free
rate the same prior as the Bayesian fits. It lists the blocks of the current
fit, so with **Bayesian · hierarchical (PyMC)** it waits until you have
sampled. [`replay`][psychoanalyze.dashboard.controls.replay] computes the same
replay in Python.
