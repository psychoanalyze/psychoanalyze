# Analyses

Below the three columns, the **Analyses** section has nine tabs. The dashboard
keeps the open tab while you work, and it opens on **Bayesian workflow**.

| Tab | Works on |
| --- | --- |
| [Bayesian workflow](#bayesian-workflow) | The current data, link function, and guess and lapse rates |
| [Conditions](#conditions) | The current data's `Condition` column |
| [Adaptive procedures](#adaptive-procedures) | The observer set in the Simulation mode |
| [Link functions](#link-functions) | The current data and guess and lapse rates |
| [Weber's law](#webers-law) | The bundled discrimination data |
| [Strength–duration](#strength-duration) | The bundled detection data |
| [Thresholds over time](#thresholds-over-time) | The bundled detection data |
| [Data contract](#data-contract) | The columns of every table PsychoAnalyze reads and writes |
| [About](#about) | This copy of the dashboard |

The bundled data come from the nerve-cuff stimulation study described in
[Datasets](../datasets.md); [Threshold analyses](../guide/analyses.md) covers
the same analyses in Python.

## Bayesian workflow

The tab follows the Bayesian workflow it introduces: "The Bayesian workflow
(Gelman et al., 2020) checks a model at every step: **priors** against
plausible data, the **sampler** for convergence, the **fit** against the
observed data, **alternative models** against each other, and the conclusions
against the **prior's** influence." Its numbered sections take these steps in
order. The first two run anywhere, including the browser; the rest sample a
hierarchical model with PyMC. [Bayesian workflow](../guide/bayes.md) in the
user guide explains each step.

### Priors

Three controls sit at the top of the tab:

| Control | Meaning |
| --- | --- |
| **Threshold prior** | The prior on the threshold x₀; empty for the default, "Normal(range center, half range)" |
| **Slope prior** | The prior on the slope k; empty for the default, "LogNormal scaled to the range" |
| **Block** | The block the grid sections show, from the current fit |

Type a prior as a distribution with its parameters, such as `Normal(0, 2)` or
`Normal(μ=0, σ=2)`. The threshold prior must be a `Normal` or `Uniform`
distribution, and the slope prior needs positive values, such as
`LogNormal(1, 0.5)`, `Gamma(2, 1)`, `HalfNormal(5)`, or `Exponential(1)`.
Priors are in the units of the data; for the **Weibull** and **Quick** link
functions, the threshold prior is on the logarithm of x₀. A prior that cannot
be read, or that has the wrong kind of distribution, shows a red message, and
the defaults apply until you fix it.

The guess and lapse rates follow the input column: a fixed rate keeps its
value, and a free one gets a Beta(1, 9) prior (guess rate) or a Beta(1, 19)
prior (lapse rate). The priors you type apply in this tab only: to the grid
posterior, to **Run the workflow**, and to **Compare pooling**. The fits in the
center column and **Check prior sensitivity** use the default priors.
[`Priors`][psychoanalyze.bayes.spec.Priors] documents the notation and the
defaults.

### Per-block posterior (grid)

This section reads "Fit some data to explore its posterior." until there is a
fitted block to show. Then it shows two steps for the block chosen in
**Block**:

**1 · Prior predictive check.** Forty psychometric curves drawn from the
priors, over the block's observed hit rates. As the caption says, they "should
cover plausible psychometric functions for these intensities, rising across
the tested range." If most curves rise outside the tested range, the priors
deserve a second look.

**2 · Posterior.** The block's exact grid posterior: one panel per estimated
parameter, with the posterior solid and the prior dashed, and a table of each
parameter's **Mean**, **SD**, and 95% interval (**2.5%** to **97.5%**). Fixed
rates are left out of the panels. A last line lists the priors in use,
including the spread and overdispersion priors that only the hierarchical
model uses.

### Hierarchical model (PyMC)

This section needs PyMC. Without it, which is always the case in the browser,
it says so: "Hierarchical models need PyMC, which does not run in the
browser. Install PsychoAnalyze locally with `pip install
'psychoanalyze[bayes,app]'` and run `psychoanalyze app` to sample, diagnose,
compare, and check sensitivity."

Three menus describe the model:

| Menu | Options | Default |
| --- | --- | --- |
| **Pooling** | **Partial (hierarchical)**: blocks share a population, nested in subjects when there are several; **None (independent blocks)**; **Complete (one curve)** | Partial (hierarchical) |
| **Slopes** | **Per block**, **Per subject**, or **Shared** by all blocks | Per block |
| **Likelihood** | **Binomial**, or **Beta-binomial (overdispersed)** for counts that vary more than a binomial allows | Binomial |

Sampling uses the **Sampler settings** of the input column, which are visible
only while **Fit** is **Bayesian · hierarchical (PyMC)**: by default 1000
draws and 1000 tuning steps in each of 4 chains, with a target acceptance rate
of 0.95. The seed is fixed, so the same settings give the same samples.

Three buttons run the PyMC steps. Their results clear when an input they use
changes; press the button again to bring them back.

#### Run the workflow

**Run the workflow** samples the model with NUTS, with the priors and rates
above. Fits are cached like those of the center column (see [Hierarchical fits
with PyMC](viz.md#hierarchical-fits-with-pymc)), so running the same model
again is instant. Until you press it, the section reads "Press **Run the
workflow** to sample the posterior with NUTS, then check convergence,
posterior predictions, and shrinkage." If sampling fails, a red message starts
with "Sampling failed:".

The results come in sections you can open side by side; the first is open:

**3 · Convergence.** Either "No convergence problems." or a list of warnings
with advice, covering R-hat above 1.01, effective sample sizes below 400,
divergent transitions, draws that hit the maximum tree depth, and low energy
(BFMI). Trace plots of the first few blocks follow, colored by chain; chains
that mixed well overlap without trends or stuck stretches.

**4 · Posterior.** The posterior density of the threshold of each of the first
six blocks; a forest plot of every block's estimate and interval beside
independent maximum-likelihood fits with the guess and lapse rates fixed at 0,
drawn hollow; and, with partial pooling, a shrinkage plot that links each
block's independent estimate to its pooled one, with the population mean
dashed. Blocks with little data move furthest.

**5 · Posterior predictive check.** A table of posterior predictive p-values
for two discrepancy measures, chi-square and deviance, with the verdict
`PASS` when the p-value lies between 0.05 and 0.95; and, for the first six
blocks, the observed hit rates against their 90% posterior predictive
intervals. Points inside an interval are filled and points outside are hollow;
about 90% of them should fall inside.

**Report and samples.** Two downloads:

| Button | File | Contents |
| --- | --- | --- |
| **Report (Markdown)** | `psychoanalyze-report.md` | The model, its priors, the sampler settings and diagnostics, the estimates, and the checks |
| **Samples (NetCDF)** | `psychoanalyze-samples.nc` | Every draw, for further analysis with ArviZ or xarray |

#### Compare pooling

**Compare pooling** fits the three pooling structures, partial, none, and
complete, with the priors and rates above and with slopes per block and a
binomial likelihood whatever the menus say. It reuses cached fits. It ranks the
models by their expected log predictive density from leave-one-out
cross-validation, "higher is better": a chart shows each model's estimate ± 1
standard error, best first, and flags estimates that are unreliable. The table
adds the difference from the best model (`elpd_diff`) with its standard error
(`dse`), the effective number of parameters (`p`), stacking weights, the
fraction of observations with high Pareto k, and `z`, the difference divided
by its standard error, where |z| above 2 marks a notable difference.

#### Check prior sensitivity

**Check prior sensitivity** refits the model with the threshold prior's spread
halved, unchanged, and doubled, and compares the posterior means. The verdict
reads "Estimates are robust to the threshold prior's width." when no estimate
moves by more than half a posterior standard deviation, and "Some estimates
move with the prior's width: the data alone do not pin them down." otherwise.
A chart shows the posterior means ± 1 standard deviation at each width; flat
lines mean robust estimates. The check starts from the default threshold
prior and the default model, partial pooling with slopes per block and a
binomial likelihood, and it samples afresh each time.

## Conditions

The tab compares thresholds between experimental conditions measured in the
same subjects, such as with and without a cue. It works on data with a
`Condition` column holding two or more labels; for a PsychoPy export, name the
condition column under [PsychoPy column mapping](input.md#psychopy-exports).
Otherwise it says so: "The current data have no **Condition** column with two
or more labels." The threshold is each curve's midpoint, and the first
condition in sorted order is the reference.
[Comparing conditions](../guide/bayes.md#comparing-conditions) and
[Differences between conditions](../guide/analyses.md#differences-between-conditions)
in the user guide explain both methods.

### Bayesian condition fit (PyMC)

**Model settings (JSON)** holds the settings of
[`ConditionFit`][psychoanalyze.bayes.conditions.ConditionFit], filled in with
its defaults for two-alternative forced choice: separate thresholds, a shared
slope and lapse rate, the guess rate fixed at 0.5, and a baseline offset per
subject. Edit any parameter's `mode` (`shared`, `separate`, or `fixed`), its
`prior` or `fixed` values, or the curve `family`. Settings that cannot be read
or are invalid show a red message. With **Also compare shared and separate
thresholds (PSIS-LOO)** ticked, the fit samples both threshold models.

**Fit conditions** samples the model with NUTS, using the **Sampler settings**
of the [Model](input.md#model) section and a fixed seed. Like the other PyMC
steps, it needs a local install with the `bayes` extra; in the browser, a note
says so and only the likelihood-ratio test runs. The results:

- **Threshold differences from the reference**: for each condition, the
  posterior median of its difference from the reference, the 5% and 95%
  quantiles, and the posterior probability that the difference is positive.
- A convergence check, "No convergence problems." or a list of divergences,
  R-hat above 1.01, or bulk effective sample sizes below 400, each with a
  remedy.
- A chart of each condition's data and its posterior median curve with a 90%
  credible band, for a subject at the population baseline.
- With the comparison ticked, **Shared or separate thresholds?**: both models
  ranked by expected log predictive density, with the difference from the best
  (`elpd_diff`), its standard error (`dse`), stacking weights, Pareto k flags,
  and each model's convergence diagnostics.

### Likelihood-ratio test

For each subject tested in two or more conditions, **Run the test** compares one
logistic threshold for every condition with one per condition, with a shared
slope and the **guess rate** and **lapse rate** fixed (0.5 and 0.02 by
default), and calibrates the statistic with **simulations** from the
shared-threshold fit (199 by default). The table lists each subject's
statistic, p-value, and whether the observed or simulated fits ended at a
parameter bound. The test needs no PyMC, so it runs in the browser too.

## Adaptive procedures

This tab compares adaptive procedures on a simulated observer: "An adaptive
procedure chooses each trial's intensity from the responses so far. Here it
tests the simulation's observer (set in the Simulation panel): compare how
quickly each procedure homes in on the threshold."

| Control | Options | Default |
| --- | --- | --- |
| **Procedure** | **Psi (Bayesian adaptive)**, **3-down/1-up staircase**, **Weighted up/down** | Psi (Bayesian adaptive) |
| **Trials** | 10 to 300, in steps of 10 | 80 |
| **Run again** | Draw new random responses | |

The observer is the one set by the Simulation mode's **Threshold x₀**,
**Slope k**, **Guess rate γ**, and **Lapse rate λ** sliders and the link
function. The tab uses their current values in every mode, but the sliders
show only in the Simulation mode. The procedures work in the range where the
observer's sigmoid $F$ rises from 0.5% to 99.5%: the staircases start at its
top and step by a sixteenth of it, and the Psi method chooses among 41
intensities in it, assuming the observer's guess rate and no lapses.

Figures show the **True threshold** and the procedure's estimate: the
threshold and slope as posterior mean ± SD for the Psi method; the threshold,
the target P(yes), and the number of reversals for the staircases. A chart
tracks every trial's intensity, with filled dots for yes responses, hollow
dots for no responses, rings at the staircases' reversals, and a line at the
true threshold. For the Psi method, a second chart shows the threshold's
posterior mean ± 1 SD after each trial approaching the true value.

The staircases converge on the intensity that gives their target yes rate,
79.4% for 3-down/1-up and 75% for weighted up/down, so their estimate need not
equal the threshold x₀. With the **Standard (yes–no)** observer, whose yes
rate at x₀ is 50%, it lands above it. [Adaptive
procedures](../guide/adaptive.md) in the user guide describes the procedures,
and the [Online](input.md#online) mode runs them with a real observer.

## Link functions

A chart compares the shapes of the seven families: "Each family maps
intensity to detection probability differently. All curves share the same
threshold and slope at threshold."

With at least three trials of data, a table answers "**Which family fits the
current data best?** Lower AIC and BIC are better." It fits every block by
maximum likelihood with each family, using the guess and lapse rates of the
input column, and sums the results over blocks:

| Column | Meaning |
| --- | --- |
| `link` | The family |
| `log_lik` | The summed log-likelihood |
| `n_params` | The number of estimated parameters over all blocks |
| `aic`, `bic` | The Akaike and Bayesian information criteria; lower is better |
| `converged` | Whether every block's fit converged |
| `delta_aic` | The difference from the lowest AIC |
| `weight` | The Akaike weight |

**Weibull** and **Quick** need positive intensities. When the data include
intensities of 0 or less, such as catch trials, they are left out and the
heading adds "Weibull and Quick need positive intensities." If the comparison
fails, a yellow message starts with "Comparison failed:".

## Weber's law

"Weber's law says the just-noticeable difference grows in proportion to the
reference intensity (ΔI = k·I). Here, difference thresholds for electrical
stimulation charge, from the same macaques."

| Control | Options | Default |
| --- | --- | --- |
| **Modulated** | **Amplitude**, **Pulse width** | Amplitude |
| **Model** | **Near-miss power law**, $\Delta I = k I^{\beta}$; **Weber's law (proportional)**, $\Delta I = k I$; **Affine (Weber plus constant)**, $\Delta I = k I + c$ | Near-miss power law |
| **Subjects** | U, Y | Y |
| **Log–log axes** | On or off | On |

With no subject chosen, the tab shows monkey Y. The chart plots each
discrimination block's difference threshold ΔQ against its reference charge,
both in nC, with each subject's fitted relation in its color; with the power
law, a line of pure proportionality through the center of the data shows how
far the fit departs from Weber's law. The table gives each subject's fit: the
Weber fraction `k`, the exponent `β`, the constant `c`, `R²`, the number of
points `n`, 95% intervals for `k` and `β`, and the number of points `dropped`
because the power law needs positive values. Warnings from the fits appear in
italics under the table.

## Strength–duration { #strength-duration }

"Shorter pulses need more current: thresholds trace a strength–duration curve
with a **rheobase** (the current needed for very long pulses) and a
**chronaxie** (the pulse width at twice rheobase). Each session's blocks are
fitted first, then the curve is fitted to their thresholds."

| Control | Options | Default |
| --- | --- | --- |
| **Subject** | Monkey U, Monkey Y, Monkey Z | Monkey U |
| **Model** | **Weiss (linear charge)**, **Lapicque (exponential)** | Weiss (linear charge) |
| **Session and electrodes** | The subject's sessions that tested at least four pulse widths or amplitudes with one electrode configuration, labeled with the date, the active and return channels, and the number of blocks | The session with the most blocks |

The tab fits every block of the session by maximum likelihood, with free guess
and lapse rates, and turns the converged fits into pairs of pulse width and
threshold current. It then fits the chosen model to the pairs and shows the
**Rheobase** in μA and the **Chronaxie** in μs, each with its 95% interval
(such as "95% CI 60.5–188"), and the **R²** of the fit, above a chart of
threshold current against pulse width with the fitted curve and markers at
the rheobase and the chronaxie. Monkey Z has no session with enough pulse
widths, so the tab reads "No session with enough pulse widths for this
subject." If the curve cannot be fitted, a yellow message starts with "Could
not fit:".

## Thresholds over time

"Do thresholds drift over months of implantation? Each session's blocks are
fitted, averaged per day, and a linear trend is fitted per subject."

| Control | Options | Default |
| --- | --- | --- |
| **Subjects** | U, Y, Z | U and Y |
| **Amplitude blocks at** | **200 μs pulses**, **100 μs pulses**, **50 μs pulses** | 200 μs pulses |

With no subject chosen, the tab uses monkey U. Fitting every session takes a
while, so it waits for **Fit every session**: "Press **Fit every session** to
fit all amplitude blocks of the chosen subjects (a few seconds locally, longer
in the browser)." A progress bar counts the blocks as they are fitted, with
free guess and lapse rates. The chart then shows each subject's mean threshold
amplitude per day, in μA, against the days since implantation, with intervals
and a fitted trend line per subject. The table gives each trend: its `slope`
with a 95% interval, the `intercept`, the `p_value` of the slope, `R²`, and
the number of days `n`. Days count from implantation, or, for monkey Z, whose
implant date is unknown, from its first session. Changing a control clears
the results until you press the button again.

## Data contract

"Every table PsychoAnalyze reads or writes follows a data contract (Open Data
Contract Standard, `data-contract.odcs.yaml`). Column names are matched
case-insensitively, and common aliases are renamed on input."

Choose a **Table** to see its description and columns: **Trials** (the
default), **Points**, **Blocks**, **Sessions**, **Longitudinal**, **Jnd**, or
**Pw_Thresholds**. For each column, the table lists its **Type**, whether it
is **Required**, a **Description**, and the aliases it **Also accepts**, such
as `stimulus` for `Intensity`. [Data](../guide/data.md) explains the data
contract.

## About

The version, a short description of PsychoAnalyze, links to this
documentation and the source code, install commands, and the citation of the
example data. Its last line says where this copy runs: "This copy runs
entirely in your browser (WebAssembly): no data leave your machine." or "This
copy runs on your machine."
