# Plots

Every chart in PsychoAnalyze is an [Altair](https://altair-viz.github.io)
chart. Charts display themselves in Jupyter, marimo, and VS Code notebooks,
accept Altair's methods for further styling, and save to SVG, PNG, PDF, HTML,
or Vega-Lite JSON.

## Psychometric plots

[`pa.plot.psychometric`][psychoanalyze.plot.core.psychometric] draws observed
points with their binomial intervals, fitted curves, and a rule at each
threshold. [`FitResult.plot`][psychoanalyze.fitting.FitResult.plot] calls it
with the fit's points and curves and passes its options along:

```python exec="on" session="plotting" source="above" html="true"
import polars as pl
import psychoanalyze as pa

population = {"x0": 10.0, "k": 0.8, "lam": 0.02}
sim = pa.simulate(population, subjects=2, n_blocks=3, subject_spread=1.5, seed=4)
result = pa.fit(sim.trials, lam="free")
chart = result.plot()
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

Blocks are colored by subject when there are several subjects, and otherwise
by block. In a notebook the chart is interactive: drag to pan, scroll to zoom,
hover for values, and click a legend entry to highlight its series.

| Option | Effect |
| --- | --- |
| `points` | Observed points, or trials to aggregate. Defaults to the fit's points. |
| `fit` | A [`FitResult`][psychoanalyze.fitting.FitResult]; a Bayesian [grid](bayes.md#exact-grid-posteriors) or [PyMC](bayes.md#hierarchical-models) fit, drawn with credible bands; or a table of curves with `Intensity` and `psi` (and hierarchy keys). |
| `band` | A table of bands with `Intensity`, `lower`, and `upper`. `False` hides a Bayesian fit's bands. |
| `truth` | Generating parameters per block, such as `sim.truth`, drawn as dashed curves. |
| `blocks` | Labels of the blocks to show, such as `["A · 0"]`. Colors stay with their blocks. |
| `color`, `domain` | The column to color by, and a fixed list of its values so colors never change when blocks are filtered. |
| `x_scale` | `"linear"` or `"log"`. A log axis drops intensities that are not positive. |
| `units` | `"raw"` intensities or `"z"` scores computed from the points. |
| `error_bars`, `thresholds`, `size_by_n` | Show binomial intervals, threshold rules, and point areas scaled by the number of trials (when counts vary). All on by default. |
| `title`, `x_title`, `width`, `height` | Labels and size in pixels; `"container"` fills the available width or height. |
| `interactive` | Pan and zoom. Turn it off for static exports and side-by-side layouts. |

Showing a few blocks, with the parameters that generated them:

```python exec="on" session="plotting" source="above" html="true"
chart = result.plot(blocks=["A · 0", "B · 0"], truth=sim.truth, title="Two blocks")
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

A log intensity axis suits intensities that span a wide range and the
families defined on log intensity, such as Weibull:

```python exec="on" session="plotting" source="above" html="true"
observer = pa.Psychometric(x0=20.0, k=3.0, link="weibull")
weibull = pa.simulate(observer, levels=[5, 8, 12, 18, 27, 40, 60], seed=5)
fit = pa.fit(weibull.trials, link="weibull")
chart = fit.plot(x_scale="log", x_title="Amplitude (μA)", error_bars=False)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

With `units="z"`, the axis shows intensities as z-scores relative to the
plotted points, 0 being their mean intensity and each unit one standard
deviation:

```python exec="on" session="plotting" source="above" html="true"
chart = result.plot(units="z", thresholds=False, height=260)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

To draw a function without data, pass a table of curves as `fit`;
[Psychometric functions](psychometric.md) does this to compare guess and lapse
rates.

## More charts

| Chart | Function | Example |
| --- | --- | --- |
| Shapes of the sigmoid families | [`link_functions`][psychoanalyze.plot.core.link_functions] | [Psychometric functions](psychometric.md#sigmoid-families) |
| Deviance residuals of a fit | [`residuals`][psychoanalyze.plot.core.residuals] | [Maximum likelihood](fitting.md#residuals) |
| Estimates against true values | [`recovery`][psychoanalyze.plot.core.recovery] | [Simulation](simulation.md#parameter-recovery) |
| Cumulative distribution of a column | [`ecdf`][psychoanalyze.plot.core.ecdf] | below |
| Intensity track of an adaptive run | [`staircase`][psychoanalyze.plot.adaptive.staircase] | [Adaptive procedures](adaptive.md#staircases) |
| Psi-method estimates trial by trial | [`convergence`][psychoanalyze.plot.adaptive.convergence] | [Adaptive procedures](adaptive.md#the-psi-method) |
| Weber's law | [`weber`][psychoanalyze.plot.analysis.weber] | [Threshold analyses](analyses.md#webers-law) |
| Strength–duration curve | [`strength_duration`][psychoanalyze.plot.analysis.strength_duration] | [Threshold analyses](analyses.md#strength-duration-curves) |
| Thresholds over time | [`thresholds_over_time`][psychoanalyze.plot.analysis.thresholds_over_time] | [Threshold analyses](analyses.md#thresholds-over-time) |
| Priors, traces, posteriors, and checks | [`pa.plot.bayes`][psychoanalyze.plot.bayes] | [Bayesian workflow](bayes.md#plots) |

For example, the distribution of fitted thresholds by subject:

```python exec="on" session="plotting" source="above" html="true"
chart = pa.plot.ecdf(result.params, "threshold", color="Subject")
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Colors and the theme

Series colors come from [`PALETTE`][psychoanalyze.plot.theme.PALETTE], eight
colors assigned in a fixed order and checked for color-vision deficiencies.
Colors follow the series, not its rank: the psychometric plot fixes its color
domain to every block in the data, so hiding blocks never repaints the rest.
[`color_scale`][psychoanalyze.plot.theme.color_scale] gives your own Altair
charts the same palette over a domain you choose.

The charts use Altair's default look unless you opt in to the PsychoAnalyze
theme with [`use_theme`][psychoanalyze.plot.theme.use_theme], which applies to
every chart rendered afterwards in the session. Altair switches back with
`alt.theme.enable("default")`:

```python exec="on" session="plotting" source="above" html="true"
import altair as alt

pa.plot.use_theme()
chart = result.plot(blocks=["A · 0", "B · 0"], title="With the PsychoAnalyze theme")
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
alt.theme.enable("default")
```

## Customizing with Altair

Charts accept Altair's methods, such as `properties` for size and title or
`configure_axis` for fonts, and combine with other Altair charts. Layer a
reference line with `+`:

```python exec="on" session="plotting" source="above" html="true"
reference = pl.DataFrame({"y": [0.75]})
rule = alt.Chart(reference).mark_rule(strokeDash=[4, 4]).encode(y="y:Q")
chart = result.plot(blocks=["A · 0"]) + rule
chart = chart.properties(title="75% yes").configure_axis(labelFontSize=12)
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

To place psychometric plots side by side with `|` or `&`, turn off
`interactive` in each, since two zoomable plots cannot share one figure:

```py
left = result.plot(blocks=["A · 0"], interactive=False)
right = result.plot(blocks=["B · 0"], interactive=False)
chart = left | right
```

## Saving charts

[`pa.plot.save`][psychoanalyze.plot.export.save] writes a chart, inferring the
format from the extension, and
[`pa.plot.to_bytes`][psychoanalyze.plot.export.to_bytes] returns the file's
contents, for example for a web app:

```py
pa.plot.save(chart, "fit.svg")
pa.plot.save(chart, "fit.png", scale=3)  # pixel density of PNG files
pa.plot.save(chart, "fit.html")  # an interactive page
svg = pa.plot.to_bytes(chart, "svg")
```

| Format | Extension | Needs |
| --- | --- | --- |
| SVG, PNG, PDF | `.svg`, `.png`, `.pdf` | the `export` extra (`vl-convert-python`) |
| HTML (interactive) | `.html` | nothing extra |
| Vega-Lite JSON | `.json` | nothing extra |

Without the `export` extra, static formats raise an `ImportError` that names
the extra to install. PNG files are rendered at `scale` times the chart's size
in pixels (2 by default). The [`fit`](cli.md#fit), [`plot`](cli.md#plot), and
[`bayes`](cli.md#bayes) commands save charts from the command line.
