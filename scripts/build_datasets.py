"""Derive the bundled datasets in `src/psychoanalyze/datasets/` from `data/`.

The raw files come from the nerve-cuff stimulation experiments described in
Schlichenmeyer et al. (2022), J. Neural Eng. 19 066009,
https://doi.org/10.1088/1741-2552/ac9e76:

- `data/trials.csv`: every trial (subject, date, stimulus parameters of the
  test and reference pulses, electrode configuration, outcome code).
- `data/weber_curves.csv`: discrimination thresholds fitted per block.

Run from the repository root:

    uv run python scripts/build_datasets.py
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data"
OUT = ROOT / "src" / "psychoanalyze" / "datasets"

# Implantation dates, recovered from weber_curves.csv as Date - Day.
IMPLANT_DATES = {"U": dt.date(2016, 6, 24), "Y": dt.date(2016, 3, 11)}

SESSION = [
    "Subject",
    "Date",
    "Active Channels",
    "Return Channels",
    "Frequency",
    "Duration",
]
MIN_LEVELS = 3


def _with_days(df: pl.DataFrame) -> pl.DataFrame:
    implants = pl.DataFrame(
        {
            "Subject": list(IMPLANT_DATES),
            "Implant": list(IMPLANT_DATES.values()),
        }
    )
    return (
        df.join(implants, on="Subject", how="left")
        .with_columns(
            (pl.col("Date") - pl.col("Implant"))
            .dt.total_days()
            .cast(pl.Int64)
            .alias("Days")
        )
        .drop("Implant")
    )


def load_trials() -> pl.DataFrame:
    trials = pl.read_csv(RAW / "trials.csv", try_parse_dates=True)
    return trials.rename(
        {"Monkey": "Subject", "Freq1": "Frequency", "Dur1": "Duration"}
    ).filter(pl.col("Amp2") == 0)


def _modulated_points(
    stim: pl.DataFrame, *, varied: str, fixed: str, dimension: str
) -> pl.DataFrame:
    """Points for blocks that vary one stimulus dimension at a fixed other one."""
    keys = [*SESSION, fixed]
    blocks = (
        stim.group_by(keys)
        .agg(pl.col(varied).n_unique().alias("n_levels"))
        .filter(pl.col("n_levels") >= MIN_LEVELS)
        .drop("n_levels")
    )
    return (
        stim.join(blocks, on=keys, how="semi")
        .group_by([*keys, varied])
        .agg(
            pl.len().cast(pl.Int64).alias("n trials"),
            pl.col("Result").sum().cast(pl.Int64).alias("Hits"),
        )
        .rename({fixed: "Fixed", varied: "Intensity"})
        .with_columns(
            pl.lit(dimension).alias("Dimension"), pl.lit(value=False).alias("Catch")
        )
    )


def detection_points(trials: pl.DataFrame) -> pl.DataFrame:
    """Points of every detection block, with each session's catch-trial rate.

    Outcome codes: 0 miss, 1 hit, 2 false alarm, 3 correct rejection. Catch
    trials (codes 2-3) are pooled per session and electrode configuration and
    added to each of that session's blocks as an intensity-0 point.
    """
    stim = trials.filter(pl.col("Result").is_in([0, 1]))
    amp = _modulated_points(stim, varied="Amp1", fixed="Width1", dimension="Amp")
    width = _modulated_points(stim, varied="Width1", fixed="Amp1", dimension="Width")
    points = pl.concat([amp, width], how="diagonal_relaxed")
    catch = (
        trials.filter(pl.col("Result").is_in([2, 3]))
        .group_by(SESSION)
        .agg(
            pl.len().cast(pl.Int64).alias("n trials"),
            (pl.col("Result") == 2).sum().cast(pl.Int64).alias("Hits"),  # noqa: PLR2004
        )
    )
    block_keys = [*SESSION, "Dimension", "Fixed"]
    blocks = points.select(block_keys).unique()
    catch_points = blocks.join(catch, on=SESSION, how="inner").with_columns(
        pl.lit(0.0).alias("Intensity"), pl.lit(value=True).alias("Catch")
    )
    points = pl.concat([points, catch_points], how="diagonal_relaxed")
    ids = (
        blocks.sort(block_keys)
        .with_row_index("Block")
        .with_columns(pl.col("Block").cast(pl.Int64))
    )
    points = points.join(ids, on=block_keys, how="left")
    columns = [
        "Subject",
        "Date",
        "Days",
        "Block",
        "Dimension",
        "Fixed",
        "Active Channels",
        "Return Channels",
        "Frequency",
        "Duration",
        "Catch",
        "Intensity",
        "n trials",
        "Hits",
    ]
    return (
        _with_days(points)
        .select(columns)
        .with_columns(
            pl.col("Intensity").cast(pl.Float64), pl.col("Fixed").cast(pl.Float64)
        )
        .sort(
            ["Subject", "Date", "Block", "Catch", "Intensity"],
            descending=[False, False, False, True, False],
        )
    )


def weber_thresholds() -> pl.DataFrame:
    """Discrimination thresholds, one row per fitted discrimination block."""
    raw = pl.read_csv(RAW / "weber_curves.csv", infer_schema_length=None)
    raw = raw.with_columns(pl.col("Date").str.strptime(pl.Date, "%m/%d/%Y"))
    to_charge = pl.col("Fixed_Param_Value") / 1000
    reference = pl.col("Reference Charge (nC)").cast(pl.Float64)
    df = raw.select(
        pl.col("Monkey").alias("Subject"),
        "Date",
        pl.col("Dimension"),
        pl.col("Reference Amplitude (μA)").cast(pl.Float64),
        pl.col("Reference Pulse Width (μs)").cast(pl.Float64),
        reference.alias("Standard"),
        pl.col("Threshold_Charge_nC").alias("Threshold Charge (nC)"),
        pl.col("Difference Threshold (nC)").alias("threshold"),
        # The raw CI columns are named for their tail: CI_95 is the lower bound.
        (pl.col("location_CI_95") * to_charge - reference).alias("ci_low"),
        (pl.col("location_CI_5") * to_charge - reference).alias("ci_high"),
        pl.col("Weber_Fraction").alias("Weber fraction"),
        pl.col("width").alias("Width parameter"),
        pl.col("gamma"),
        pl.col("lambda"),
    )
    return _with_days(df).sort(["Subject", "Date", "Dimension", "Standard"])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    detection = detection_points(load_trials())
    weber = weber_thresholds()
    # Uncompressed Arrow IPC: polars reads it in the browser (Pyodide) without
    # pyarrow, unlike Parquet, and the wheel's zip compression keeps it small.
    for name, frame in (
        ("nerve_cuff_detection", detection),
        ("nerve_cuff_weber", weber),
    ):
        path = OUT / f"{name}.arrow"
        frame.write_ipc(path, compression="uncompressed")
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KiB")
    print(
        f"detection: {detection.height} points in "
        f"{detection.get_column('Block').n_unique()} blocks; weber: {weber.height} rows"
    )


if __name__ == "__main__":
    main()
