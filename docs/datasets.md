# Datasets

PsychoAnalyze ships real data to learn the package on and to reproduce
published analyses. They come from three rhesus macaques (U, Y, and Z)
implanted with multi-channel cuff electrodes on the median or ulnar nerve, who
reported electrical stimuli in detection and discrimination tasks for up to two
years after implantation.[^1]

[^1]: Schlichenmeyer TC, et al. (2022). Detection and discrimination of
    electrical stimuli from an upper limb cuff electrode in *M. mulatta*.
    *Journal of Neural Engineering* 19, 066009.
    <https://doi.org/10.1088/1741-2552/ac9e76>

Please cite that paper when you use these data. The citation is also available
as `pa.datasets.CITATION`.

## Detection

[`nerve_cuff_detection`][psychoanalyze.datasets.nerve_cuff_detection] holds
detection points for 635 blocks, one row per block and stimulus level. Each
block varied either the stimulus amplitude (`Dimension` is `Amp`, intensities
in μA) or the pulse width (`Width`, in μs) while the other was held at
`Fixed`. Every block also has a catch-trial point at intensity 0, whose
yes-rate is the false-alarm rate, an estimate of the guess rate; pass
`catch=False` to leave those out.

```python exec="on" session="datasets" source="above" result="text"
import polars as pl
import psychoanalyze as pa

detection = pa.datasets.nerve_cuff_detection(dimension="Amp")
print(
    detection.select(
        "Subject", "Date", "Days", "Block", "Fixed", "Intensity", "n trials", "Hits"
    ).head()
)
```

| Column | Meaning |
| --- | --- |
| `Subject` | Monkey: `U`, `Y`, or `Z` |
| `Date`, `Days` | Session date and days since implantation (null for Z, whose implant date is not recorded) |
| `Block` | Block number |
| `Dimension`, `Fixed` | The modulated dimension (`Amp` or `Width`) and the other dimension's value |
| `Active Channels`, `Return Channels` | Electrode configuration |
| `Frequency`, `Duration` | Pulse-train frequency (Hz) and duration (ms) |
| `Catch` | Whether the row is the block's catch-trial point |
| `Intensity`, `n trials`, `Hits` | Stimulus level and response counts |

Fit a block like any other points table:

```python exec="on" session="datasets" source="above" html="true"
monkey_u = detection.filter(pl.col("Subject") == "U")
block = monkey_u.filter(pl.col("Block") == monkey_u["Block"][0])
result = pa.fit(block, gamma="free", lam="free")
chart = result.plot(x_title="Amplitude (μA)")
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```

## Discrimination

[`nerve_cuff_weber`][psychoanalyze.datasets.nerve_cuff_weber] holds the
difference thresholds of 309 discrimination blocks, in which the monkeys
compared a stimulus with a standard of known charge. Each row has the standard
(`Standard`, nC), the difference threshold (`threshold`, nC) with its 90%
interval (`ci_low`, `ci_high`), the `Weber fraction`, and the fitted
psychometric parameters. [Threshold analyses](guide/analyses.md) fits Weber's
law to them.

```python exec="on" session="datasets" source="above" result="text"
weber = pa.datasets.nerve_cuff_weber()
print(
    weber.select(
        "Subject", "Dimension", "Standard", "threshold", "Weber fraction"
    ).head()
)
```

## From the command line

```console
$ psychoanalyze datasets list
$ psychoanalyze datasets export nerve_cuff_weber --output weber.csv
```

## Provenance

`scripts/build_datasets.py` derives both tables from the raw trial log in the
repository's `data/` directory and stores them as Arrow IPC files, which polars
reads natively, including in the browser.
