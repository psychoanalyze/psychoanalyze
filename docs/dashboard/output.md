# Outputs

The right column summarizes the fitted blocks and saves the results:
**Blocks** comes first, then **Download**.

## Per-block estimates

Once the data are fitted, two figures summarize the blocks: **Mean
threshold**, the average threshold x₀, with the number of blocks under it, and
**Median slope**. Both follow the [block selection](viz.md#selecting-blocks).

The block table under them has one row per block, with numbers rounded to
three significant digits:

| Column | Meaning |
| --- | --- |
| **Block** | The block's keys joined by " · ": `0` for block 0, `A · 0` for block 0 of subject A, `U · 123` in the example data |
| **x₀** | The threshold estimate |
| **x₀ 95% interval** | The threshold's 95% confidence interval (maximum likelihood) or credible interval (Bayesian fits) |
| **k** | The slope estimate |
| **γ**, **λ** | The guess and lapse rates, estimated or fixed |
| **Trials** | The number of trials in the block |
| **Fit p** | Maximum likelihood only: the goodness-of-fit p-value, from the deviance against a model that fits every point exactly; small values flag a poor fit |
| **true x₀**, **true k** | Simulations only: the threshold and slope that generated the block |

Tick rows to [select blocks](viz.md#selecting-blocks). The table keeps to
these columns so that it fits the column; the `blocks` table in the data
download holds every column of the fit, such as the standard errors or
posterior standard deviations, the intervals of every parameter, and, for
maximum likelihood, the deviance, AIC, and BIC.
[`block_table`][psychoanalyze.dashboard.controls.block_table] builds the
table from a fit.

## Parameter recovery

For simulated data, **Recovery** compares the estimates with the simulated
truth, in one panel for the threshold and one for the slope. Each block is a
point at its true value (horizontal) and its estimate (vertical), with the
estimate's 95% interval, and a line marks where the two are equal. Points on
the line are recovered exactly, and intervals that cross it contain the true
value. The panels follow the block selection.

!!! tip "Spread the thresholds"

    With the default settings every block has the same true parameters, so
    the points stack at one true value. Raise **between blocks** under
    **Threshold spread** in the input column to give each block its own true
    threshold and see whether the estimates follow it.

## Downloads

### Data

Choose a **Data format** and press **Download data**. The download holds the
data, the results, and the settings that produced them:

| Table | Contents | Included |
| --- | --- | --- |
| `trials` | One row per trial | When the data are trials: simulations, trial uploads, and online sessions |
| `points` | Trial and hit counts per intensity, with hit rates and 95% Wilson intervals | Always |
| `blocks` | The fit of each block | When the data are fitted |
| `condition_contrasts` | Each condition's threshold difference from the reference | After a fit in the [Conditions](analyses.md#conditions) tab |
| `condition_comparison` | Shared and separate thresholds ranked by PSIS-LOO | After a fit with the comparison ticked |
| `threshold_tests` | Each subject's likelihood-ratio test | After **Run the test** |
| `analysis` | The settings: PsychoAnalyze version, data source, mode, link function, fit method, guess and lapse rates, and the sampler and condition-model settings when PyMC sampled | Always |

The `points` and `blocks` tables hold only the selected blocks, or every block
when none is selected; the `trials` table always holds every trial.

| **Data format** | Download |
| --- | --- |
| **CSV (zip)** | A ZIP archive with `trials.csv`, `points.csv`, and `blocks.csv` |
| **JSON** | A ZIP archive with one JSON file of records per table |
| **Parquet** | A ZIP archive with one Parquet file per table |
| **DuckDB** | One DuckDB database holding the `trials`, `points`, and `blocks` tables |

The default is **CSV (zip)**. File names start with a timestamp, such as
`2026-10-13_1430_psychoanalyze.zip`. In the browser, the first DuckDB download
installs DuckDB, which takes a moment; locally, DuckDB needs the `io` extra.
**Download data** is unavailable while there are no data.

A downloaded ZIP or DuckDB file that holds trials can go back into the Batch
upload area. In Python, [`read`][psychoanalyze.data.io.read] returns the
trials and [`read_tables`][psychoanalyze.data.io.read_tables] every table:

```py
import psychoanalyze as pa

trials = pa.read("2026-10-13_1430_psychoanalyze.zip")
tables = pa.data.io.read_tables("2026-10-13_1430_psychoanalyze.zip")
blocks = tables["blocks"]
```

### Chart

Choose a **Plot format**, **SVG** (the default), **PNG**, or **PDF**, and press
**Download plot** to save the psychometric chart as it stands, with its axis,
layers, and block selection. The file is named like
`2026-10-13_1430_psychometric.svg`, and PNG images are rendered at twice the
chart's size.

Rendering these files needs the `export` extra. Without it, which is always
the case in the browser, the format menu and button give way to a note: "Save
the plot from its **⋯** menu (SVG or PNG). PDF export needs a local install:
`pip install 'psychoanalyze[export]'`."

### Bayesian workflow

The **Bayesian workflow** tab offers two more downloads once it has sampled a
hierarchical model: a Markdown report and every sample as NetCDF. See [Run the
workflow](analyses.md#run-the-workflow).
