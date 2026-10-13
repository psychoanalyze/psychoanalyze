"""Real psychophysics data bundled with PsychoAnalyze.

The datasets come from three rhesus macaques (U, Y, Z) implanted with
multi-channel cuff electrodes on the median or ulnar nerve, who reported
electrical stimuli in detection and discrimination tasks for up to two years
after implantation:

> Schlichenmeyer TC, et al. (2022). Detection and discrimination of electrical
> stimuli from an upper limb cuff electrode in *M. mulatta*. *Journal of
> Neural Engineering* 19, 066009. https://doi.org/10.1088/1741-2552/ac9e76

`scripts/build_datasets.py` derives them from the raw trial log in `data/`.

Examples:
    >>> import psychoanalyze as pa
    >>> points = pa.datasets.nerve_cuff_detection(dimension="Amp")
    >>> points.columns[:4]
    ['Subject', 'Date', 'Days', 'Block']
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from importlib import resources
from typing import Literal

import polars as pl

CITATION = (
    "Schlichenmeyer TC, et al. (2022). Detection and discrimination of electrical "
    "stimuli from an upper limb cuff electrode in M. mulatta. Journal of Neural "
    "Engineering 19, 066009. https://doi.org/10.1088/1741-2552/ac9e76"
)

IMPLANT_DATES: dict[str, dt.date] = {
    "U": dt.date(2016, 6, 24),
    "Y": dt.date(2016, 3, 11),
}
"""Implantation dates (subject Z's is not recorded in the bundled data)."""

Dimension = Literal["Amp", "Width"]


@dataclass(frozen=True, slots=True)
class Dataset:
    """Metadata for a bundled dataset."""

    name: str
    filename: str
    description: str


DATASETS: dict[str, Dataset] = {
    dataset.name: dataset
    for dataset in (
        Dataset(
            "nerve_cuff_detection",
            "nerve_cuff_detection.arrow",
            "Detection points for 635 blocks (amplitude or pulse width modulated), "
            "with each session's catch-trial false-alarm rate at intensity 0.",
        ),
        Dataset(
            "nerve_cuff_weber",
            "nerve_cuff_weber.arrow",
            "Difference thresholds from 309 discrimination blocks with the fitted "
            "psychometric parameters and 90% intervals.",
        ),
    )
}


def load(name: str) -> pl.DataFrame:
    """Load a bundled dataset by name (one of the keys of `DATASETS`)."""
    try:
        dataset = DATASETS[name]
    except KeyError:
        options = ", ".join(DATASETS)
        msg = f"unknown dataset {name!r}; choose one of: {options}"
        raise KeyError(msg) from None
    # Arrow IPC files, which polars also reads in the browser (Pyodide).
    source = resources.files(__package__).joinpath(dataset.filename)
    with source.open("rb") as handle:
        return pl.read_ipc(handle.read())


def nerve_cuff_detection(
    *,
    dimension: Dimension | None = None,
    catch: bool = True,
) -> pl.DataFrame:
    """Detection data as points, one row per block and stimulus level.

    Columns: `Subject`, `Date`, `Days` (since implantation; null for Z),
    `Block`, `Dimension` (`Amp` or `Width`), `Fixed` (the other dimension's
    value), `Active Channels`, `Return Channels`, `Frequency` (Hz), `Duration`
    (ms), `Catch`, `Intensity` (μA or μs), `n trials`, and `Hits`.

    Args:
        dimension: Keep only amplitude- (`"Amp"`) or width- (`"Width"`)
            modulated blocks.
        catch: Include each block's catch-trial point at intensity 0, whose
            yes-rate is the false-alarm rate (an estimate of the guess rate).
    """
    df = load("nerve_cuff_detection")
    if dimension is not None:
        df = df.filter(pl.col("Dimension") == dimension)
    if not catch:
        df = df.filter(~pl.col("Catch"))
    return df


def nerve_cuff_weber(*, dimension: Dimension | None = None) -> pl.DataFrame:
    """Discrimination data: difference thresholds against standard charge.

    Columns: `Subject`, `Date`, `Days`, `Dimension`, `Reference Amplitude (μA)`,
    `Reference Pulse Width (μs)`, `Standard` (reference charge, nC),
    `Threshold Charge (nC)`, `threshold` (difference threshold, nC), `ci_low`,
    `ci_high`, `Weber fraction`, and the fitted `Width parameter`, `gamma`,
    and `lambda`.
    """
    df = load("nerve_cuff_weber")
    if dimension is not None:
        df = df.filter(pl.col("Dimension") == dimension)
    return df


__all__ = [
    "CITATION",
    "DATASETS",
    "IMPLANT_DATES",
    "Dataset",
    "load",
    "nerve_cuff_detection",
    "nerve_cuff_weber",
]
