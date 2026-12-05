# Dashboard

The dashboard simulates, loads, or records psychophysics data and analyzes
them without code. It fits psychometric functions by maximum likelihood or
Bayesian inference, checks how well a fit recovers simulated parameters, runs
adaptive procedures, and downloads every table and chart. It is a
[marimo](https://marimo.io) notebook built from the same functions as the
library, so its results match what you get in Python.

[Open the dashboard](https://psychoanalyze.github.io/psychoanalyze/app/){ .md-button .md-button--primary }

## Open the dashboard

=== "In your browser"

    The [hosted dashboard](https://psychoanalyze.github.io/psychoanalyze/app/)
    runs entirely in your browser with WebAssembly. There is nothing to
    install, and the files you upload never leave your machine. On the first
    visit, the browser downloads Python and the packages the dashboard needs,
    which takes a while; the dashboard appears once they have loaded.

=== "On your machine"

    Install the `app` extra and start the dashboard from the command line:

    ```console
    $ pip install 'psychoanalyze[app]'
    $ psychoanalyze app
    ```

    The command serves the notebook with `marimo run` and opens it in your
    browser. It takes three options:

    | Option | Effect |
    | --- | --- |
    | `--edit` | Open the notebook in the marimo editor, with its code, instead of as an app |
    | `--port` | Serve on this port |
    | `--headless` | Serve without opening a browser |

    To get every feature described below, install everything:
    `pip install 'psychoanalyze[all]'`.

### Browser and local copies

Both copies run the same notebook, but some features need packages that only a
local installation can provide:

| Feature | In the browser | On your machine |
| --- | --- | --- |
| Hierarchical fits with PyMC | Not available: PyMC does not run in the browser | Needs the `bayes` extra |
| **Download plot** as SVG, PNG, or PDF | Not available: save SVG or PNG from the chart's **⋯** menu instead | Needs the `export` extra; without it, use the **⋯** menu as in the browser |
| DuckDB files | DuckDB is installed the first time you download data as DuckDB | Need the `io` extra |
| Cached PyMC fits | Not applicable | Kept in `__marimo__/cache/psychoanalyze` under the directory you started the dashboard from |

Where PyMC is missing, the **Fit** menu leaves out **Bayesian · hierarchical
(PyMC)**, and the **Bayesian workflow** tab explains how to install it. Long
computations, such as fitting every session in **Thresholds over time**, take
longer in the browser. The **About** tab says which copy you are using.

## Layout

The page has a header, three columns, and a row of analysis tabs.

The **header** holds the title; links to this documentation, the GitHub
repository, and the paper the example data come from; and the version. Under
it, a status line summarizes what the dashboard is showing:

> **Mode:** Simulation · 3 blocks · 420 trials · Maximum likelihood · logistic

It names the current mode (Simulation, Batch, or Online), then, in the Online
mode, the number of the trial about to be recorded, and then the number of
blocks and trials, the fitting method, and the link function. "(not fitted)"
follows the link function while there is no fit.

The **three columns** hold the inputs, the chart, and the outputs:

| Column | Holds | Guide |
| --- | --- | --- |
| Left | The mode tabs, the controls of the current mode, and the model: link function, guess and lapse rates, and fitting method | [Inputs](input.md) |
| Center | The data's label and messages, the online-session controls, the equation, the chart options, the psychometric chart, and the trial-by-trial replay | [Chart and fits](viz.md) |
| Right | Summary statistics, the block table, parameter recovery, and downloads | [Outputs](output.md) |

When the browser window is 1100 pixels wide or less, the columns stack into
one, inputs first.

Below the columns, the **Analyses** tabs take the current data or the bundled
datasets further: **Bayesian workflow**, **Conditions**, **Adaptive
procedures**, **Link functions**, **Weber's law**, **Strength–duration**,
**Thresholds over time**, **Data contract**, and **About**. See
[Analyses](analyses.md).

The dashboard is reactive: when you change a control, everything that depends
on it is recomputed. Computations that take long wait for a button instead:
**Sample posterior**, **Run the workflow**, **Compare pooling**, **Check prior
sensitivity**, and **Fit every session**. Their results clear when an input
they use changes; press the button again to bring them back.

## Keyboard shortcuts

The Online mode, in which you record responses while an adaptive procedure
picks each intensity, has three shortcuts:

| Keys | Action | Button |
| --- | --- | --- |
| ++alt+y++ | Record a yes response | **Yes · detected** |
| ++alt+n++ | Record a no response | **No · not detected** |
| ++alt+z++ | Remove the last response | **Undo** |

They work only in the Online mode, where a hint bar under the response buttons
lists them beside the mode:

> **Mode: Online** · keys ++alt+y++ yes · ++alt+n++ no · ++alt+z++ undo (when no button has focus)

The buttons' tooltips repeat the keys. The Simulation and Batch modes have no
shortcuts. [Recording responses](input.md#recording-responses) walks through a
session.

!!! warning "Keep focus off buttons and fields"

    The shortcuts are ignored while keyboard focus is on a button or in a
    text field, number field, or dropdown, so typing a setting never records a
    response. In many browsers, clicking a button with the mouse leaves focus
    on it: after clicking **Yes · detected**, for example, click an empty part
    of the page before you use the keys again.

## A first session

1. Open the dashboard. It starts in the **Simulation** mode with the
   **Standard (yes–no)** preset: three blocks of 140 trials from an observer
   with threshold 0 and slope 2, fitted by maximum likelihood with a logistic
   function.
2. Drag **Threshold x₀** or **Slope k** in the left column. The trials are
   simulated again, refitted, and redrawn; the dashed true curves show the
   functions that generated them.
3. Choose the **Two-alternative forced choice** preset. The curves now start
   at 50% correct, and the fit holds the guess rate at 0.5 while it estimates
   the lapse rate.
4. Tick a block in the block table on the right. The chart, the summary
   statistics, and the downloads focus on the ticked blocks.
5. Set **Fit** to **Bayesian · grid** to add 90% credible bands, then look at
   the **Bayesian workflow** tab below the columns, which checks the priors
   and shows one block's posterior.
6. Switch to the **Batch** tab to explore a session of the bundled example
   data, or drop your own data files.
7. Under **Download**, save the data as zipped CSV files, and save the chart
   with **Download plot** or from the chart's **⋯** menu.

## In this guide

- [Inputs](input.md): simulating, uploading data and PsychoPy exports,
  exploring the example data, recording online sessions, and choosing the
  model.
- [Chart and fits](viz.md): the psychometric chart, the fitting methods,
  selecting blocks, and the trial-by-trial replay.
- [Outputs](output.md): per-block estimates, parameter recovery, and
  downloads.
- [Analyses](analyses.md): the Bayesian workflow, condition comparisons,
  adaptive procedures, link functions, Weber's law, strength–duration curves,
  and thresholds over time.

The logic behind the dashboard lives in
[`psychoanalyze.dashboard.controls`](../api/dashboard.md), where you can reuse
it in your own code.
