"""Yes/no ICMS detection trials and cells with interleaved catch trials.

Raw detection logs record each trial's outcome in `Result`:

| `Result` | Trial type | Response | Signal-detection |
| --- | --- | --- | --- |
| 0 | stimulus | "no" | miss |
| 1 | stimulus | "yes" | hit |
| 2 | catch (no stim) | "yes" | false alarm |
| 3 | catch (no stim) | "no" | correct rejection |

Catch trials pin down the guess (false-alarm) rate directly. Folding them into
the stimulus trials as misses, which `Result == 1` binarization does, caps the
apparent hit rate near 50% and corrupts every asymptote estimate.

[`load_detection_cells`][psychoanalyze.data.detection.load_detection_cells]
prepares the bundled
[`nerve_cuff_detection`][psychoanalyze.datasets.nerve_cuff_detection] dataset
into binomial cells and block metadata ready for hierarchical modeling.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import polars as pl

from psychoanalyze import datasets

if TYPE_CHECKING:
    import numpy as np

STIMULUS_CODES = (0, 1)
CATCH_CODES = (2, 3)
YES_CODES = (1, 2)

DEFAULT_CONDITION = {"Width1": 200.0, "Freq1": 50.0}
DEFAULT_DURATIONS = (200.0, 500.0, 750.0)


def score_trials(raw: pl.DataFrame, intensity_col: str = "Amp1") -> pl.DataFrame:
    """Add `Intensity` and binary yes/no `Result` without scoring catches as misses.

    A catch trial delivers no stimulus, so it is scored at intensity 0 whatever
    amplitude was logged, and a "yes" on it (false alarm) is a 1. Stimulus
    trials keep their logged amplitude, with hits as 1 and misses as 0.
    """
    catch = pl.col("Result").is_in(list(CATCH_CODES))
    return raw.with_columns(
        pl.when(catch)
        .then(0.0)
        .otherwise(pl.col(intensity_col).cast(pl.Float64))
        .alias("Intensity"),
        pl.col("Result").is_in(list(YES_CODES)).cast(pl.Int64).alias("Result"),
    )


def load_raw(path: str | Path | None = None) -> pl.DataFrame:
    """Read a raw trial CSV (or `data/trials.csv` when `path` is `None`).

    Raises:
        FileNotFoundError: If no raw CSV exists at `path`. Use
            [`load_detection_cells`][psychoanalyze.data.detection.load_detection_cells]
            for the bundled Arrow dataset.
    """
    source = Path(path) if path is not None else Path("data/trials.csv")
    if not source.is_file():
        msg = (
            f"Raw trial log not found at {source}. "
            "Pass an explicit path or use `load_detection_cells()` for the bundled "
            "`nerve_cuff_detection` dataset."
        )
        raise FileNotFoundError(msg)
    df = pl.read_csv(source)
    if "Monkey" in df.columns and "Subject" not in df.columns:
        df = df.rename({"Monkey": "Subject"})
    return df


def load_detection_trials(
    path: str | Path | None = None,
    width_us: float = DEFAULT_CONDITION["Width1"],
    freq_hz: float = DEFAULT_CONDITION["Freq1"],
    durations_ms: tuple[float, ...] = DEFAULT_DURATIONS,
) -> pl.DataFrame:
    """Return detection trials (no reference stimulus) for one pulse-train condition.

    Columns: `Subject`, `Date`, `Duration`, `Electrode`, `Amplitude`, `Catch`,
    `Yes`, `BlockKey`, `Trial ID`. `Electrode` names the stimulating and return
    channel bitmasks (`A15·R128`). A block is one subject × date × train
    duration × electrode configuration. About a fifth of sessions interleave
    several configurations whose thresholds differ, so a date alone does not
    define one curve.
    """
    raw = load_raw(path)
    return (
        raw.filter(
            (pl.col("Amp2") == 0)
            & (pl.col("Width1") == width_us)
            & (pl.col("Freq1") == freq_hz)
            & pl.col("Dur1").is_in(list(durations_ms))
            & pl.col("Result").is_in([*STIMULUS_CODES, *CATCH_CODES]),
        )
        .with_columns(
            pl.col("Subject").cast(pl.Utf8),
            pl.col("Date").cast(pl.Utf8),
            pl.col("Dur1").alias("Duration"),
            pl.col("Amp1").alias("Amplitude"),
            pl.col("Result").is_in(list(CATCH_CODES)).alias("Catch"),
            pl.col("Result").is_in(list(YES_CODES)).cast(pl.Int64).alias("Yes"),
            pl.format("A{}·R{}", "Active Channels", "Return Channels").alias(
                "Electrode"
            ),
        )
        .with_columns(
            pl.format(
                "{}|{}|{}|{}",
                "Subject",
                "Date",
                pl.col("Duration").cast(pl.Int64),
                "Electrode",
            ).alias("BlockKey"),
        )
        .select(
            [
                "Subject",
                "Date",
                "Duration",
                "Electrode",
                "Amplitude",
                "Catch",
                "Yes",
                "BlockKey",
                "Trial ID",
            ],
        )
        .sort(["Subject", "Date", "Duration", "Electrode", "Trial ID"])
    )


def _index_blocks_and_cells(
    block_stats: pl.DataFrame,
    raw_cells: pl.DataFrame,
    *,
    min_stim_trials: int,
    min_levels: int,
    min_catch_trials: int,
    min_group_blocks: int,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Filter blocks, assign contiguous indices, and align binomial cells."""
    filtered = (
        block_stats.filter(
            (pl.col("n_stim") >= min_stim_trials)
            & (pl.col("n_levels") >= min_levels)
            & (pl.col("n_catch") >= min_catch_trials),
        )
        .with_columns(
            pl.format(
                "{} {}ms {}",
                "Subject",
                pl.col("Duration").cast(pl.Int64),
                "Electrode",
            ).alias("Group"),
        )
        .filter(pl.len().over("Group") >= min_group_blocks)
        .sort(["Subject", "Duration", "Electrode", "Date"])
    )
    keep = filtered["BlockKey"].to_list()
    subjects = sorted(filtered["Subject"].unique().to_list())
    groups = filtered["Group"].unique(maintain_order=True).to_list()
    blocks = filtered.with_columns(
        pl.int_range(pl.len()).alias("block_idx"),
        pl.col("Subject")
        .replace_strict(
            {s: i for i, s in enumerate(subjects)},
            return_dtype=pl.Int64,
        )
        .alias("subject_idx"),
        pl.col("Group")
        .replace_strict(
            {g: i for i, g in enumerate(groups)},
            return_dtype=pl.Int64,
        )
        .alias("group_idx"),
        pl.format(
            "{} {} {}ms {}",
            "Subject",
            "Date",
            pl.col("Duration").cast(pl.Int64),
            "Electrode",
        ).alias("Label"),
    )
    cells = (
        raw_cells.filter(pl.col("BlockKey").is_in(keep))
        .join(
            blocks.select(["BlockKey", "block_idx", "Subject", "subject_idx"]),
            on="BlockKey",
        )
        .with_columns(
            pl.col("Amplitude").cast(pl.Float64),
            pl.col("n").cast(pl.Int64),
            pl.col("y").cast(pl.Int64),
            pl.col("Catch").cast(pl.Boolean),
        )
        .sort(["block_idx", "Catch", "Amplitude"])
        .with_row_index("cell_idx")
    )
    return cells, blocks


def aggregate_cells(
    trials: pl.DataFrame,
    min_stim_trials: int = 20,
    min_levels: int = 3,
    min_catch_trials: int = 5,
    min_group_blocks: int = 3,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Aggregate trial-level rows into binomial cells and a block table.

    Each block contributes one cell per stimulus amplitude plus one catch cell
    (`Catch` true, amplitude 0). Binomial counts are sufficient statistics for
    the trial-level Bernoulli likelihood, so the posterior is unchanged.

    Blocks with too few stimulus trials, amplitude levels, or catch trials to
    constrain a curve are dropped, as are groups (subject × duration ×
    electrode) with fewer than `min_group_blocks` sessions left, since a group
    mean and its session-to-session spread need several sessions.
    """
    stim = trials.filter(~pl.col("Catch"))
    catch = trials.filter(pl.col("Catch"))
    block_stats = trials.group_by(
        ["BlockKey", "Subject", "Date", "Duration", "Electrode"]
    ).agg(
        (~pl.col("Catch")).sum().cast(pl.Int64).alias("n_stim"),
        pl.col("Catch").sum().cast(pl.Int64).alias("n_catch"),
        pl.col("Amplitude").filter(~pl.col("Catch")).n_unique().alias("n_levels"),
    )
    stim_cells = (
        stim.group_by(["BlockKey", "Amplitude"])
        .agg(pl.len().alias("n"), pl.col("Yes").sum().alias("y"))
        .with_columns(pl.lit(value=False).alias("Catch"))
    )
    catch_cells = (
        catch.group_by("BlockKey")
        .agg(pl.len().alias("n"), pl.col("Yes").sum().alias("y"))
        .with_columns(pl.lit(0.0).alias("Amplitude"), pl.lit(value=True).alias("Catch"))
        .select(stim_cells.columns)
    )
    return _index_blocks_and_cells(
        block_stats,
        pl.concat([stim_cells, catch_cells]),
        min_stim_trials=min_stim_trials,
        min_levels=min_levels,
        min_catch_trials=min_catch_trials,
        min_group_blocks=min_group_blocks,
    )


def cells_from_points(
    points: pl.DataFrame,
    *,
    width_us: float | None = DEFAULT_CONDITION["Width1"],
    freq_hz: float | None = DEFAULT_CONDITION["Freq1"],
    durations_ms: tuple[float, ...] | None = DEFAULT_DURATIONS,
    min_stim_trials: int = 20,
    min_levels: int = 3,
    min_catch_trials: int = 5,
    min_group_blocks: int = 3,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Convert aggregated detection points into pooling cells and block metadata.

    Accepts the schema returned by
    [`nerve_cuff_detection`][psychoanalyze.datasets.nerve_cuff_detection] and
    returns the same `(cells, blocks)` structure as
    [`aggregate_cells`][psychoanalyze.data.detection.aggregate_cells].
    """
    df = points
    if "Dimension" in df.columns:
        df = df.filter(pl.col("Dimension") == "Amp")
    if width_us is not None and "Fixed" in df.columns:
        df = df.filter(pl.col("Fixed") == width_us)
    if freq_hz is not None and "Frequency" in df.columns:
        df = df.filter(pl.col("Frequency") == freq_hz)
    if durations_ms is not None and "Duration" in df.columns:
        df = df.filter(pl.col("Duration").is_in(list(durations_ms)))

    prepared = df.with_columns(
        pl.col("Subject").cast(pl.Utf8),
        pl.col("Date").cast(pl.Utf8),
        pl.col("Duration").cast(pl.Float64),
        pl.format("A{}·R{}", "Active Channels", "Return Channels").alias("Electrode"),
    ).with_columns(
        pl.format(
            "{}|{}|{}|{}",
            "Subject",
            "Date",
            pl.col("Duration").cast(pl.Int64),
            "Electrode",
        ).alias("BlockKey"),
    )
    block_stats = prepared.group_by(
        ["BlockKey", "Subject", "Date", "Duration", "Electrode"]
    ).agg(
        pl.col("n trials")
        .filter(~pl.col("Catch"))
        .sum()
        .cast(pl.Int64)
        .alias("n_stim"),
        pl.col("n trials")
        .filter(pl.col("Catch"))
        .sum()
        .cast(pl.Int64)
        .alias("n_catch"),
        pl.col("Intensity").filter(~pl.col("Catch")).n_unique().alias("n_levels"),
    )
    raw_cells = prepared.select(
        "BlockKey",
        pl.col("Intensity").cast(pl.Float64).alias("Amplitude"),
        pl.col("n trials").cast(pl.Int64).alias("n"),
        pl.col("Hits").cast(pl.Int64).alias("y"),
        pl.col("Catch").cast(pl.Boolean),
    )
    return _index_blocks_and_cells(
        block_stats,
        raw_cells,
        min_stim_trials=min_stim_trials,
        min_levels=min_levels,
        min_catch_trials=min_catch_trials,
        min_group_blocks=min_group_blocks,
    )


def load_detection_cells(
    *,
    width_us: float | None = DEFAULT_CONDITION["Width1"],
    freq_hz: float | None = DEFAULT_CONDITION["Freq1"],
    durations_ms: tuple[float, ...] | None = DEFAULT_DURATIONS,
    min_stim_trials: int = 20,
    min_levels: int = 3,
    min_catch_trials: int = 5,
    min_group_blocks: int = 3,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Load the bundled nerve-cuff detection dataset as pooling cells and blocks."""
    points = datasets.nerve_cuff_detection(dimension="Amp", catch=True)
    return cells_from_points(
        points,
        width_us=width_us,
        freq_hz=freq_hz,
        durations_ms=durations_ms,
        min_stim_trials=min_stim_trials,
        min_levels=min_levels,
        min_catch_trials=min_catch_trials,
        min_group_blocks=min_group_blocks,
    )


def thin_cells(
    cells: pl.DataFrame,
    train_fraction: float,
    rng: np.random.Generator,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Randomly split every cell's trials into train and test counts.

    Each trial goes to the training set with probability `train_fraction`,
    so the split is equivalent to subsampling trials before aggregation. Both
    outputs keep every cell (possibly with `n == 0`) so indices stay aligned.
    """
    n = cells["n"].to_numpy()
    y = cells["y"].to_numpy()
    n_train = rng.binomial(n, train_fraction)
    y_train = rng.hypergeometric(ngood=y, nbad=n - y, nsample=n_train)
    train = cells.with_columns(pl.Series("n", n_train), pl.Series("y", y_train))
    test = cells.with_columns(pl.Series("n", n - n_train), pl.Series("y", y - y_train))
    return train, test


__all__ = [
    "CATCH_CODES",
    "DEFAULT_CONDITION",
    "DEFAULT_DURATIONS",
    "STIMULUS_CODES",
    "YES_CODES",
    "aggregate_cells",
    "cells_from_points",
    "load_detection_cells",
    "load_detection_trials",
    "load_raw",
    "score_trials",
    "thin_cells",
]
