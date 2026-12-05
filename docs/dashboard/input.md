# Inputs

The left column decides what the dashboard analyzes and how. Its tabs set the
mode, which the status line at the top repeats as **Mode**:

| Tab | What it does | Center column title |
| --- | --- | --- |
| **Simulation** | "Simulate an experiment with a model observer." | Simulation results |
| **Batch** | "Analyse your data files or the bundled example sessions." | Batch analysis |
| **Online** | "Record responses live while an adaptive procedure picks each intensity." | Online session |

Under the mode's own controls, a **Model** section chooses the link function,
the guess and lapse rates, and the fitting method for whatever data the mode
provides. Each mode keeps its settings while you visit the others, but
switching modes resets **Fit** to the mode's default.

## Simulation

The Simulation mode draws trials from a model observer whose parameters you
set, then fits them. Because the true parameters are known, the chart can show
the curves that generated the data, and the output column can show how well
the fit recovers them.

### Presets

**Preset** picks an observer to start from, and a short description of it
appears under the menu. Choosing a preset sets all four parameter sliders and
their ranges, the **estimate** switches, and the link function at once, and it
sets the threshold spread back to 0, so choose the preset first and adjust the
sliders afterwards.

```python exec="on" session="dashboard-input"
from psychoanalyze.dashboard import controls

families = {name: label for label, name in controls.LINKS.items()}
symbols = {"gamma": "γ", "lam": "λ"}
print("| Preset | Observer | x₀, k, γ, λ | Link | Estimated | x₀ slider | k slider |")
print("| --- | --- | --- | --- | --- | --- | --- |")
for name, preset in controls.PRESETS.items():
    values = ", ".join(f"{value:g}" for value in preset.values().values())
    free = [symbols[rate] for rate in controls.RATES if rate in preset.free]
    unit = f" {preset.units}" if preset.units else ""
    x_low, x_high = preset.x0_range
    k_low, k_high = preset.k_range
    print(
        f"| {name} | {preset.description} | {values} | {families[preset.link]} "
        f"| {', '.join(free) or 'neither'} | {x_low:g} to {x_high:g}{unit} "
        f"| {k_low:g} to {k_high:g} |"
    )
```

The default is **Standard (yes–no)**.

### Observer

Four sliders under **Observer** set the simulated observer's psychometric
function, $\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x)$:

| Slider | Parameter | Range |
| --- | --- | --- |
| **Threshold x₀** | Location of the curve | Set by the preset |
| **Slope k** | Steepness at threshold | Set by the preset |
| **Guess rate γ** | Yes rate far below threshold | 0 to 0.5 |
| **Lapse rate λ** | Rate of missing far above threshold | 0 to 0.2 |

The fit always estimates the threshold and the slope. An **estimate** switch
beside each rate slider decides what the fit does with that rate: switched on,
the fit estimates it; switched off, the fit holds it at the slider's value,
the true rate. The presets switch on the rates their tasks need, such as the
lapse rate for **Yes–no with lapses**, and hold the guess rate of forced-choice
tasks at chance.

### Design

| Control | Range | Default |
| --- | --- | --- |
| **Sampling** | See below | Constant stimuli (balanced) |
| **Intensity levels** | 3 to 15 | 7 |
| **Trials per block** | 10 to 500, in steps of 10 | 140 |
| **Blocks per subject** | 1 to 12 | 3 |
| **Subjects** | 1 to 6 | 1 |

**Sampling** chooses how each trial's intensity is picked:

| Option | Intensities |
| --- | --- |
| **Constant stimuli (balanced)** | Every level is presented equally often, in random order. Each level gets **Trials per block** divided by **Intensity levels** trials, rounded down, so 140 trials over 7 levels give 20 per level. |
| **Constant stimuli (random)** | Each trial's level is drawn at random, so a block has exactly **Trials per block** trials but unequal counts per level. |
| **Psi (Bayesian adaptive)** | The Psi method tests each block's observer, choosing every intensity from 41 candidates where the observer's sigmoid $F$ rises from 0.5% to 99.5%. |
| **3-down/1-up staircase** | A staircase starts at the top of that range, steps down after three yes responses in a row and up after each no, with steps of a sixteenth of the range. |

The constant-stimuli levels are spread evenly across the observer's dynamic
range, widened when thresholds vary between blocks or subjects. The adaptive
designs choose their own intensities, so **Intensity levels** has no effect on
them.

With more than one subject, the trials gain a `Subject` column, the subjects
are named `A`, `B`, and so on, and blocks are labeled with both keys, such as
`A · 0`. Every subject gets **Blocks per subject** blocks.

### Threshold spread

Real thresholds drift between blocks and differ between subjects. Two sliders
under **Threshold spread** add that variability:

- **between blocks**: the standard deviation of block thresholds around their
  subject's threshold;
- **between subjects**: the standard deviation of subject thresholds around
  the observer's threshold.

Both run from 0 to a quarter of the threshold slider's range, 0 to 2 for most
presets. For the **Weibull** and **Quick** link functions, the spread is in
log units. Each block's true threshold and slope appear in the block table as
**true x₀** and **true k**.

### Seeds and new samples

Every simulation uses the seed 2024 plus the number of times you have pressed
**New sample** ("Draw new random trials with the same settings"). The same
settings and seed always give the same trials, so you can return to a
configuration and get identical data. The label above the chart names the
preset, the sampling design, and the seed, for example *Standard (yes–no)
observer · constant stimuli (balanced) · seed 2024*.

[`controls.simulate`][psychoanalyze.dashboard.controls.simulate] runs the same
simulations in Python.

## Batch

The Batch mode analyzes data files you upload or, until you upload any, the
example sessions that ship with PsychoAnalyze.

### Uploading files

Drop files on the area labeled "Drop trial or point files: CSV, TSV, Parquet,
JSON, ZIP, or DuckDB, or PsychoPy exports. Data stays on this machine.", or
click it to browse. You
can choose several files at once. Once files are loaded, the area reports how
many, and **Click to clear files.** removes them and brings back the example
data. A new upload replaces the files you uploaded before, so choose all the
files you want to analyze together in one go.

| Format | Extension | Notes |
| --- | --- | --- |
| CSV, TSV | `.csv`, `.tsv`, `.txt` | A header row with the column names |
| Parquet | `.parquet` | |
| JSON | `.json` | A list of records, or an object of columns |
| NDJSON | `.ndjson` | One record per line |
| ZIP | `.zip` | An archive of CSV, TSV, Parquet, JSON, or NDJSON files |
| DuckDB | `.duckdb` | A database; needs the `io` extra when you run the dashboard locally |

A ZIP archive or DuckDB database may hold several tables: the dashboard reads
the one named `trials`, or the only one there is. A ZIP or DuckDB file
downloaded from the dashboard can therefore go straight back in, as long as it
holds trials.

### Trials or points

The note under the upload area sums up what a file needs:

> Trials need **Intensity** and **Result** (0/1, or 0–3 codes); points need
> **Intensity**, **Hits**, and **n trials**. Optional keys: **Subject**,
> **Session**, **Block**.

A file with hit and trial counts is read as points, one row per intensity;
anything else is read as trials, one row per stimulus presentation. Each
combination of the optional keys is one block, fitted with its own
psychometric function. Column names are matched case-insensitively, and common
aliases are renamed, so `x` or `stimulus` become `Intensity` and `response` or
`detected` become `Result`. The **Data contract** tab lists every column and
alias, and [Data](../guide/data.md) explains the data contract in full.

### Result codes 0–3

Behavioral rigs often log one code per outcome. When a `Result` column holds
only the codes 0 to 3, with at least one 2 or 3, the dashboard decodes it into
yes and no responses:

| Code | Outcome | Stimulus | Response |
| --- | --- | --- | --- |
| 0 | Miss | Present | No |
| 1 | Hit | Present | Yes |
| 2 | False alarm | Absent (catch trial) | Yes |
| 3 | Correct rejection | Absent (catch trial) | No |

Catch trials, codes 2 and 3, move to intensity 0 whatever intensity was
logged, so their yes rate, the false-alarm rate, anchors the guess rate: keep
**estimate γ** on to use it. A note in the center column says that the codes
were decoded, and the data keep the original codes in a `Code` column beside
the new `Outcome` and `Catch` columns.
[`read_upload`][psychoanalyze.dashboard.controls.read_upload] does the
decoding:

```python exec="on" session="dashboard-input" source="above" result="text"
from psychoanalyze.dashboard import controls

rig = b"""Block,Intensity,Result
0,1.0,0
0,2.0,1
0,3.0,1
0,2.0,2
0,3.0,3
"""
upload = controls.read_upload("rig.csv", rig)
print(upload.notes[0])
print(upload.data)
```

Name the column `Result` for the codes to be decoded. Under an alias such as
`response`, codes 2 and 3 are rejected, because a result must otherwise be 0
or 1.

### PsychoPy exports

A trial-by-trial export from [PsychoPy](https://psychopy.org), Builder's CSV or
Coder's `saveAsWideText()` as CSV or tab-separated text, goes straight into the
upload area. The dashboard recognizes it by PsychoPy's column names and
converts it to trials as
[`psychopy.read`](../guide/data.md#psychopy-exports) does: it finds the
participant, block, intensity, correctness, and condition columns by their
usual names, keeps identifiers such as `001` as text, skips rows without a
trial, and rejects trials missing their intensity or correctness. A note in
the center column names the column it used for each field:

```python exec="on" session="dashboard-input" source="above" result="text"
export = b"""participant,cue,thisIntensity,key_resp.corr,psychopyVersion
001,cued,0.5,True,2025.2.1
001,uncued,0.5,False,2025.2.1
,,,,2025.2.1
"""
upload = controls.read_upload("experiment.csv", export, {"Condition": "cue"})
print(upload.notes[0])
print(upload.data)
```

When an experiment names its stimulus variable differently, records more than
one correctness column, or has a condition column, open **PsychoPy column
mapping** under the upload area and type the source column of any field:
**Subject**, **Block**, **Intensity**, **Result**, or **Condition**. Fields
left empty are found by name. A mapping treats every uploaded file as a
PsychoPy export, so clear it before uploading other files. Export `.psydat`
files and spreadsheets as trial-by-trial CSV from PsychoPy first.

### Several files at once

When you upload several files, the dashboard stacks the ones it accepts. It
renumbers each file's blocks so that blocks from different files stay apart,
treating a file without a `Block` column as one block, and it adds a `Source`
column with the name of the file each row came from. The label above the
chart lists the file names.

### Validation messages

A file that cannot be read, or that breaks the data contract, is left out,
and a red message in the center column names it and explains why. The other
files are still analyzed. A file without an `Intensity` column, for example,
is rejected like this:

```python exec="on" session="dashboard-input" source="above" result="text"
rejected = controls.read_upload("no-intensity.csv", b"Block,Result\n0,1\n0,0\n")
print(rejected.error)
```

A file that cannot be parsed at all, such as a damaged Parquet file, gets a
message that starts with "Could not read" and the file name.

### Example data

Until you upload files, **Or explore the example data** offers the detection
sessions of the nerve-cuff stimulation study that ships with PsychoAnalyze
(see [Datasets](../datasets.md)):

| Control | Options | Default |
| --- | --- | --- |
| **Subject** | Monkey U, Monkey Y, Monkey Z | Monkey U |
| **Modulated** | Amplitude, Pulse width | Amplitude |
| **Session** | The subject's sessions for that dimension, oldest first; type to search | The session with the most blocks |

**Modulated** chooses whether the blocks varied the current amplitude (in μA)
at a fixed pulse width, or the pulse width (in μs) at a fixed amplitude. Each
session is labeled with its date, its number of blocks, and the fixed values
it tested, such as `2017-01-05 · 9 blocks · 100, 150, 200, 250, 300, 350, 400,
450, 500 μs`. Monkey Z was tested with amplitude modulation only, so it has no
pulse-width sessions.

The example data are points, labeled by subject and block, such as `U · 123`.
Every block includes its catch trials at intensity 0, as a note in the center
column reminds you: "Intensity 0 holds the session's catch trials, so γ is the
false-alarm rate." Keep **estimate γ** on to fit the false-alarm rate.

## Online

The Online mode runs a live session: an adaptive procedure suggests each
intensity, you present it, and you record whether the observer detected it.
The dashboard refits the psychometric function after every response.

### Procedure and settings

| Control | Default | Meaning |
| --- | --- | --- |
| **Procedure** | Psi (Bayesian adaptive) | The adaptive procedure, below |
| **Lowest intensity** | −4 | The lowest intensity the procedure may suggest |
| **Highest intensity** | 4 | The highest intensity the procedure may suggest |
| **Staircase step** | 0.5 | The step size of both staircases |
| **Stop after (trials)** | 60 | The stopping rule, from 5 to 1000 in steps of 5 |

| Procedure | How it picks intensities | Current estimate |
| --- | --- | --- |
| **Psi (Bayesian adaptive)** | Picks, from 41 evenly spaced intensities between the lowest and highest, the one expected to tell the most about threshold and slope. For **Weibull** and **Quick** with a positive lowest intensity, the candidates are spaced on a log scale. | Threshold x₀ and slope k, as posterior mean ± SD |
| **3-down/1-up staircase** | Starts at the highest intensity, steps down after three yes responses in a row and up after each no. Converges on about 79% yes. | Threshold (the mean intensity at reversals, leaving out the first two when there are more than four), target P(yes), and the number of reversals |
| **Weighted up/down** | Starts at the highest intensity, steps down one step after each yes and up three steps after each no. Converges on 75% yes. | As for the staircase |

The staircases never go beyond the lowest and highest intensities. The Psi
procedure models the observer with the link function from the **Model**
section and with fixed guess and lapse rates. The Online mode has its own
**Guess and lapse rates** controls for them, separate from the Batch mode's:
both rates are fixed at 0 by default, as the note there explains: "Fixed by
default, as the procedure assumes. Estimating them needs many trials and slows
each update." Change a **fixed at** value to model, say, a known guess rate.
Switching **estimate γ** or **estimate λ** on makes the fit of your responses
estimate that rate, while the procedure assumes 0 for it.

!!! warning "Changing a setting starts a new session"

    Changing the procedure, any of its settings, the link function, or the
    Online mode's guess and lapse rates replaces the session with an empty
    one, and the responses recorded so far are lost. Choosing a preset in the
    Simulation tab does the same, because it resets the link function.
    Download the data from the output column first if you need them.
    Switching to another mode and back keeps the session.

### Recording responses

The session runs in the center column. Two figures show the **Next
intensity**, with the number of the trial it is for, and the number of
**Responses** so far, followed by the instruction "Present intensity …, then
record the response."

1. Present the suggested intensity to the observer.
2. Record the response with **Yes · detected** (++alt+y++) or **No · not
   detected** (++alt+n++).
3. Wait for the next intensity to appear, then repeat until the stopping
   rule is met.

!!! tip "One press per response"

    Record each response only after the next intensity appears. Presses made
    while the dashboard is still updating can be combined into one, so a
    quick double press records a single response. Estimating the guess or
    lapse rate makes each update slower, which is one reason they are fixed
    by default.

**Undo** (++alt+z++) removes the last response. The procedure is rebuilt from
the remaining responses, so its next suggestion is exactly what it was before
that response. **Start over** clears every response at once, without asking
for confirmation, and keeps the settings. A hint bar under the buttons lists
the shortcuts; see [Keyboard shortcuts](index.md#keyboard-shortcuts) for when
they work.

Under the hint bar, "Current estimate:" reports the procedure's estimate after
each response. From the first response on, a chart tracks the intensity of
every trial: filled dots are yes responses, hollow dots no responses, and
rings mark the staircases' reversals.

After **Stop after (trials)** responses, the dashboard reports "Stopping rule
met: the session is complete." and **Next intensity** reads "done". Further
yes and no presses are ignored, while **Undo** still removes the last
response.

Once there are three responses, the dashboard fits the psychometric function,
by default with **Bayesian · grid**, which behaves well with few trials, and
with the guess and lapse rates set in the Online mode. The responses form a
single block, `0`, with `Trial`, `Intensity`, and `Result` columns; download
them from the output column. In Python,
[`controls.Session`][psychoanalyze.dashboard.controls.Session] records
sessions the same way.

## Model

The **Model** section under the mode's controls applies to every mode.

**Link function** sets the sigmoid family $F$: **Logistic**, **Cumulative
normal**, **Gumbel**, **Reverse Gumbel**, **Hyperbolic secant**, **Weibull**,
or **Quick**. The preset sets its default, **Logistic** for every preset but
**Contrast detection (Weibull)**. Weibull and Quick are defined on log
intensity and need positive intensities, so they cannot fit data with catch
trials at intensity 0. **Show F(x)** writes out $F(x)$ for the chosen family
in the equation above the chart; see [The equation](viz.md#the-equation).

**Guess and lapse rates**, in the Batch and Online modes, has a switch and a
number for each rate. With **estimate γ** or **estimate λ** on, the fit
estimates the rate; switched off, the fit holds it at the number next to the
switch, from 0 to 0.5 for γ and from 0 to 0.2 for λ. The two modes keep
separate settings with different defaults:

| Mode | Switches | Number | Default |
| --- | --- | --- | --- |
| Batch | **estimate γ**, **estimate λ** | **or fix at** | Both rates estimated |
| Online | **estimate γ**, **estimate λ** | **fixed at** | Both rates fixed at 0 |

The Simulation mode puts its switches beside the rate sliders instead, and a
fixed rate takes the slider's value.

**Fit** chooses the fitting method; [Fitting
methods](viz.md#fitting-methods) compares them:

| Method | Default in | Available |
| --- | --- | --- |
| **Maximum likelihood** | Simulation and Batch | Everywhere |
| **Bayesian · grid** | Online | Everywhere |
| **Bayesian · hierarchical (PyMC)** | | Where PyMC is installed (the `bayes` extra) |

With **Bayesian · hierarchical (PyMC)**, a **Sampler settings** section and a
**Sample posterior** button appear under the menu:

| Setting | Range | Default |
| --- | --- | --- |
| **draws** | 100 to 5000, in steps of 100 | 1000 |
| **tune** | 100 to 5000, in steps of 100 | 1000 |
| **chains** | 1 to 8 | 4 |
| **target accept** | 0.8 to 0.999 | 0.95 |

The PyMC runs in the [Bayesian workflow](analyses.md#bayesian-workflow) tab
use these settings too, even when **Fit** is set to another method and the
section is hidden.
