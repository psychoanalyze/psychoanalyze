# Data

PsychoAnalyze works on tables with fixed column names, its *data contract*.
Inputs can be polars or pandas DataFrames, polars LazyFrames, PyArrow tables,
dictionaries of columns, or lists of row dictionaries; outputs are always
polars DataFrames.

## The data contract

Each level of the [data model](index.md#the-data-model) has a schema:

| Schema | One row per | Required columns | Optional columns |
| --- | --- | --- | --- |
| `trials` | stimulus presentation | `Intensity`, `Result` | `Subject`, `Session`, `Date`, `Block`, `Trial` |
| `points` | block and stimulus level | `Intensity`, `n trials`, `Hits` | `Subject`, `Session`, `Date`, `Block`, `Hit Rate`, `ci_low`, `ci_high` |
| `blocks` | fitted psychometric function | `x0`, `k`, `gamma`, `lambda` | `Subject`, `Session`, `Date`, `Block`, `threshold`, `intercept`, `slope`, `link` |
| `sessions` | subject and day | `Date` | `Subject`, `Session`, `Days` |

Three more schemas describe the inputs of the
[threshold analyses](analyses.md): `jnd` (`Standard`, `threshold`),
`pw_thresholds` (`Pulse Width`, `threshold`), and `longitudinal`
(`Days`, `threshold_mean`, its interval, and `n_blocks`).

[`pa.validate`][psychoanalyze.schemas.validate] checks a table against a
schema (`"trials"` by default), renames recognized column names, converts
types, and returns the cleaned table. Extra columns are kept.

### Trials

A trial table needs the stimulus `Intensity` and the binary `Result`: 1 when
the subject said yes (detected the stimulus, or answered correctly), 0
otherwise.

| Column | Type | Meaning | Also recognized as |
| --- | --- | --- | --- |
| `Intensity` | number | Stimulus intensity on the modulated dimension | `x`, `stimulus`, `magnitude`, `stimulus magnitude`, `level` |
| `Result` | 0 or 1 (or true/false) | Yes (1) or no (0) | `response`, `correct`, `outcome`, `y`, `detected` |
| `Subject` | text | Subject (participant, animal) identifier | `monkey`, `participant`, `observer`, `subject_id`, `animal` |
| `Session` | identifier | Session, unique within a subject | `session_id`, `SessionID` |
| `Date` | date | Calendar date of the session | |
| `Block` | identifier | Trials that share one psychometric function | `block_id`, `BlockID` |
| `Trial` | integer | Trial number within the block | `trial_id`, `Trial ID`, `TrialID`, `trial_number` |

Names match regardless of case, spaces, and punctuation: `STIMULUS` and
`subject id` are recognized, `stimulus_level` is not. A column is renamed only
when exactly one column matches, so ambiguous tables are reported rather than
guessed at:

```python exec="on" session="data" source="above" result="text"
import polars as pl
import psychoanalyze as pa

raw = pl.DataFrame(
    {
        "participant": ["P1", "P1", "P1", "P2", "P2", "P2"],
        "stimulus": [0.5, 1.0, 1.5, 0.5, 1.0, 1.5],
        "response": [0, 1, 1, 0, 0, 1],
    }
)
print(pa.validate(raw))
```

### Hierarchy keys

`Subject`, `Session`, and `Block`, outermost first, are the *hierarchy keys*.
Every combination of them in a table is one block, fitted with its own
psychometric function; a table without keys is a single block. When blocks are
defined by other columns, such as experimental conditions,
[`assign_blocks`][psychoanalyze.data.trials.assign_blocks] numbers them:

```python exec="on" session="data" source="above" result="text"
conditions = raw.with_columns(
    pl.Series("Hand", ["left", "right", "left", "right", "left", "right"])
)
print(pa.data.trials.assign_blocks(conditions, by=["participant", "Hand"]))
```

Block numbers start at 0 and follow the sorted key values, so the same data
always get the same numbers. Plots and Bayesian fits label blocks by joining
their keys, as in `A · 2` for subject A, block 2;
[`with_label`][psychoanalyze.data.blocks.with_label] adds that label to any
table as a `Series` column.

### Validation errors

When a table breaks the contract, one
[`SchemaError`][psychoanalyze.schemas.SchemaError] lists every problem at once,
so you can fix them together:

```python exec="on" session="data" source="above" result="text"
broken = pl.DataFrame({"x": [1.0, 2.0, None], "outcome": [0, 1, 2]})
try:
    pa.validate(broken)
except pa.SchemaError as error:
    print(error)
```

`SchemaError` is a `ValueError`; its `missing` and `problems` attributes hold
the same findings as lists. The same check runs from the command line with
[`psychoanalyze validate`](cli.md#validate).

## Outcome codes and catch trials

Yes/no detection tasks often log one code per outcome instead of the response:
hits and misses on stimulus trials, false alarms and correct rejections on
*catch trials*, which present no stimulus. A `Result` column with these codes
fails validation, and its message points to
[`decode_results`][psychoanalyze.data.trials.decode_results]:

| Code | Outcome | Response | Catch trial |
| --- | --- | --- | --- |
| 0 | Miss | no | no |
| 1 | Hit | yes | no |
| 2 | False Alarm | yes | yes |
| 3 | Correct Rejection | no | yes |

```python exec="on" session="data" source="above" result="text"
logged = pl.DataFrame(
    {
        "Intensity": [20.0, 20.0, 40.0, 40.0, 60.0, 60.0, 40.0, 40.0],
        "Result": [0, 1, 1, 0, 1, 1, 2, 3],
    }
)
decoded = pa.data.trials.decode_results(logged)
print(decoded)
```

The decoded table keeps the original code in `Code`, labels it in `Outcome`,
marks catch trials in `Catch`, and turns `Result` into the yes/no response.
Catch trials often log the scheduled intensity even though nothing was
delivered, so their `Intensity` becomes 0 (`catch_intensity=None` keeps the
logged value). The yes-rate at intensity 0 is then the false-alarm rate, which
anchors the guess rate when you [fit](fitting.md#guess-and-lapse-rates) with
`gamma="free"`. Other coding schemes work too: pass your own `codes`, and say
which labels mean `yes` and which mark `catch` trials. Codes missing from
`codes` raise a `ValueError` rather than being dropped.

### Signal-detection measures

With catch trials decoded,
[`signal_detection`][psychoanalyze.data.trials.signal_detection] computes the
hit and false-alarm rates, sensitivity $d' = z(H) - z(F)$, and criterion
$c = -\tfrac{1}{2}\big(z(H) + z(F)\big)$ for every block (or the groups in
`by`):

```python exec="on" session="data" source="above" result="text"
sdt = pa.data.trials.signal_detection(decoded)
print(sdt.select("hits", "n_signal", "false_alarms", "n_catch", "d_prime", "criterion"))
```

A hit or false-alarm rate of exactly 0 or 1 would make $d'$ infinite, so by
default the counts get the log-linear correction (Hautus, 1995): 0.5 is added
to each count and 1 to each total before converting to $z$. Pass
`correction="none"` to use the raw rates; `hit_rate` and `fa_rate` always
report them uncorrected.

## Points

Aggregating trials gives *points*: one row per block and stimulus level with
the number of trials, the number of yes responses, the hit rate, and a binomial
confidence interval.

```python exec="on" session="data" source="above" result="text"
sim = pa.simulate({"x0": 2.0, "k": 1.5}, n_blocks=2, seed=0)
points = pa.aggregate(sim.trials)
print(points.head())
```

[`pa.aggregate`][psychoanalyze.data.points.from_trials] groups by the
hierarchy keys present (or the columns in `by`) and by `Intensity`. The
interval method is set with `ci` and its confidence with `level` (0.95 by
default); `ci=None` leaves the interval out.

| `ci` | Interval |
| --- | --- |
| `"wilson"` (default) | Wilson score interval |
| `"jeffreys"` | Bayesian interval with a Jeffreys Beta(½, ½) prior |
| `"clopper-pearson"` | Exact interval from the binomial distribution; conservative |
| `"agresti-coull"` | Wald interval after adding $z^2/2$ successes and failures (about two each at 95%) |
| `"wald"` | Normal approximation; collapses to zero width at rates of 0 and 1 |

The difference matters most at the extremes, where psychometric data often
sit:

```python exec="on" session="data" source="above" result="text"
from psychoanalyze.data.points import binomial_ci

for method in ["wilson", "jeffreys", "clopper-pearson", "agresti-coull", "wald"]:
    low, high = binomial_ci([0, 10], [20, 20], method=method)
    print(
        f"{method:>15}:  0/20 in [{low[0]:.3f}, {high[0]:.3f}]"
        f"   10/20 in [{low[1]:.3f}, {high[1]:.3f}]"
    )
```

### Points as input

You can also start from points, for example counts copied from a lab
notebook:

| Column | Requirement | Also recognized as |
| --- | --- | --- |
| `Intensity` | number | `x` |
| `n trials` | whole number, at least 1 | `n`, `n_trials`, `trials` |
| `Hits` | whole number, from 0 to `n trials` | `k`, `successes`, `n_correct` |
| `Hit Rate` | optional, from 0 to 1 | `hit_rate`, `p`, `proportion`, `p_correct` |

[`points.validate`][psychoanalyze.data.points.validate] checks them and fills in
`Hit Rate` and the interval when they are missing, and
[`trials.from_points`][psychoanalyze.data.trials.from_points] expands them back
into one row per trial. Fitting and plotting functions tell the two kinds of
table apart by their columns (a table with hit counts is points), so you can
pass either.

```python exec="on" session="data" source="above" result="text"
counts = pl.DataFrame({"x": [1.0, 2.0, 3.0], "n": [20, 20, 20], "hits": [3, 11, 18]})
print(pa.data.points.validate(counts))
```

## Blocks and sessions

Fitted parameters form the `blocks` table: one row per block with `x0`, `k`,
`gamma`, and `lambda`, plus `threshold`, `intercept`, `slope`, and `link` when
known. [`pa.fit`](fitting.md) returns it as `result.params`, with intervals
and fit statistics added, and [simulations](simulation.md) return the
generating parameters in the same shape as `sim.truth`.
[`trials.summarize`][psychoanalyze.data.trials.summarize] gives a quick view of
each block before fitting:

```python exec="on" session="data" source="above" result="text"
print(pa.data.trials.summarize(sim.trials))
```

Sessions place blocks in time.
[`sessions.from_trials`][psychoanalyze.data.sessions.from_trials] derives one
row per subject and date, numbering each subject's sessions, and
[`days_since`][psychoanalyze.data.sessions.days_since] adds the days since a
reference date: one date for everyone, a dictionary of dates by subject, or a
table of them.

```python exec="on" session="data" source="above" result="text"
import datetime as dt

dated = sim.trials.with_columns(
    pl.lit("A").alias("Subject"),
    pl.when(pl.col("Block") == 0)
    .then(pl.lit(dt.date(2024, 3, 1)))
    .otherwise(pl.lit(dt.date(2024, 3, 4)))
    .alias("Date"),
)
sessions = pa.data.sessions.from_trials(dated)
print(pa.data.sessions.days_since(sessions, {"A": "2024-02-20"}))
```

[Thresholds over time](analyses.md#thresholds-over-time) builds on these days
to follow thresholds across sessions.

## Reading and writing files

[`pa.read`][psychoanalyze.data.io.read],
[`pa.read_tables`][psychoanalyze.data.io.read_tables], and
[`pa.write`][psychoanalyze.data.io.write] infer the format from the file
extension:

| Format | Extensions | Tables per file |
| --- | --- | --- |
| CSV | `.csv`, `.txt` | one |
| TSV | `.tsv`, `.tab` | one |
| Parquet | `.parquet`, `.pq` | one |
| JSON (a list of records) | `.json` | one |
| Newline-delimited JSON | `.ndjson`, `.jsonl` | one |
| ZIP archive of CSV, TSV, Parquet, or JSON files | `.zip` | several |
| DuckDB database (needs the `io` extra) | `.duckdb`, `.db` | several |

```py
trials = pa.read("experiment.csv")
pa.write(points, "points.parquet")

# Several tables in one file: a ZIP archive or a DuckDB database.
pa.write({"trials": trials, "points": points}, "experiment.zip")
tables = pa.read_tables("experiment.zip")  # {"trials": ..., "points": ...}
points = pa.read("experiment.zip", table="points")
```

`pa.read` returns the table named by `table` (`"trials"` by default), or the
only table in the file, and otherwise raises a `KeyError` that lists the tables
it found. Pass `format=` when an extension is missing or misleading. CSV
columns that look like dates are parsed as dates, JSON files may also hold a
mapping of columns or wrap the records in `{"data": [...]}`, and JSON output
stores missing and infinite numbers as `null`. A ZIP archive is written with
one CSV file per table, and DuckDB table names must start with a letter and use
only letters, digits, and underscores.

`pa.read` and `pa.read_tables` also accept raw bytes and binary file objects,
and [`io.to_bytes`][psychoanalyze.data.io.to_bytes] serializes tables without
touching the disk; the dashboard handles uploads and downloads this way. With
bytes, give a `filename` or `format` so the format is known:

```python exec="on" session="data" source="above" result="text"
from psychoanalyze.data import io

archive = io.to_bytes({"trials": sim.trials, "points": points}, "zip")
tables = pa.read_tables(archive, format="zip")
print({name: table.shape for name, table in tables.items()})
```

### PsychoPy exports

[PsychoPy](https://psychopy.org) Builder saves a trial-by-trial CSV with one
row per routine repetition, and Coder's `saveAsWideText()` saves the same
table as CSV or tab-separated text. [`psychopy.read`][psychoanalyze.data.psychopy.read]
turns either into trials. It finds the participant, block, intensity, and
correctness columns by their usual names, such as `participant`,
`thisIntensity` or `staircase.intensity`, and a keyboard's `key_resp.corr`:

```python exec="on" session="data" source="above" result="text"
from psychoanalyze.data import psychopy

export = (
    b"participant,block,thisIntensity,key_resp.corr,psychopyVersion\n"
    b"001,practice,0.25,True,2025.2.1\n"
    b"001,practice,0.5,False,2025.2.1\n"
    b",,,,2025.2.1\n"
    b"001,main,1.5,1,2025.2.1\n"
)
print(psychopy.read(export, filename="experiment.csv"))
```

The file is read as text, so identifiers such as `001` keep their leading
zeros. Correctness may be `0`/`1` or `True`/`False`. Blocks keep their labels,
as integers when every label is a whole number; without a participant or block
column, every trial gets subject `All` or block `0`. Rows with neither an
intensity nor a correctness value, such as instruction and thank-you screens,
are skipped, but a trial with only one of them raises a `ValueError` rather
than counting as a miss.

When an experiment names its variables differently, or records more than one
correctness column, `columns` names the source column of each field:
`Subject`, `Block`, `Intensity`, `Result`, or `Condition`:

```py
trials = psychopy.read(
    "experiment.csv", columns={"Intensity": "contrast", "Result": "detect.corr"}
)
```

[`is_wide`][psychoanalyze.data.psychopy.is_wide] recognizes an export by its
column names, and the [command line](cli.md#files-and-output) and the
[dashboard](../dashboard/input.md) convert exports when they recognize one.
Convert `.psydat` files and spreadsheets to a trial-by-trial CSV in PsychoPy
first.

## Views on other scales

Intensities often span orders of magnitude, or differ in units between
subjects. [`add_views`][psychoanalyze.data.views.add_views] adds the same
column on three scales: as recorded (`_raw`), as natural logarithms (`_log`,
NaN for values that are not positive), and as z-scores (`_z`, using the
population standard deviation):

```python exec="on" session="data" source="above" result="text"
block = points.filter(pl.col("Block") == 0).select("Intensity")
print(pa.data.views.add_views(block))
```

[`scale`][psychoanalyze.data.views.scale] applies one of these transforms to an
array, optionally with your own center and spread, and
[psychometric plots](plotting.md#psychometric-plots) offer the same scales for
their intensity axis.
