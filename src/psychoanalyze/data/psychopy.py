"""Trials from PsychoPy's trial-by-trial ("wide") exports.

PsychoPy Builder writes a wide CSV with one row per routine repetition, and
Coder's `saveAsWideText()` writes the same table as CSV or tab-separated text
(see [PsychoPy data outputs](https://psychopy.org/general/dataOutputs.html)).
[`read`][psychoanalyze.data.psychopy.read] and
[`from_wide`][psychoanalyze.data.psychopy.from_wide] turn such a table into
trials, finding each field's column by name:

`Subject`
:   `participant`, `participant_id`, `subject_id`, or `monkey`; `All` when
    absent.

`Block`
:   `block`, `block_id`, `blocknum`, or `block_number`; `0` when absent.

`Intensity`
:   `intensity`, `thisIntensity`, `stimulus_intensity`, `level`, or a column
    ending in `.intensity`, `.thisIntensity`, or `.level`; required.

`Result`
:   `correct`, `corr`, `accuracy`, or a column ending in `.corr`; required.

`Condition`
:   `condition`, `condition_label`, or `condition_name`; left out when absent.

Pass `columns` to name the source column of any field, for custom stimulus
variables or experiments with more than one correctness column. Correctness
may be `0`/`1` or `True`/`False`. Rows with neither an intensity nor a
correctness value (instructions, breaks, thank-you screens) are skipped;
trials with only one of them are rejected rather than counted as misses.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING

import polars as pl

from psychoanalyze.data import io as pa_io
from psychoanalyze.schemas import BLOCK, INTENSITY, RESULT, SUBJECT

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

CONDITION = "Condition"

FIELDS: dict[str, tuple[str, ...]] = {
    SUBJECT: ("participant", "participant_id", "subject_id", "monkey"),
    BLOCK: ("block_id", "blocknum", "block_number"),
    INTENSITY: ("thisintensity", "stimulus_intensity", "level"),
    RESULT: ("correct", "corr", "accuracy"),
    CONDITION: ("condition_label", "condition_name"),
}
"""Trial fields and the PsychoPy column names recognized for each."""

_SUFFIXES: dict[str, tuple[str, ...]] = {
    INTENSITY: (".intensity", ".thisintensity", ".level"),
    RESULT: (".corr",),
}
_DEFAULTS: dict[str, str | int] = {SUBJECT: "All", BLOCK: 0}
_DTYPES: dict[str, type[pl.DataType]] = {SUBJECT: pl.String, BLOCK: pl.Int64}
_MISSING = ("", "none", "null", "nan")


def is_wide(names: Sequence[str]) -> bool:
    """Whether columns look like a PsychoPy export rather than PsychoAnalyze trials.

    PsychoPy marks its exports with a `psychopyVersion` column, loop
    intensities (`thisIntensity`, `*.intensity`), and keyboard correctness
    (`*.corr`).
    """
    folded = [name.strip().casefold() for name in names]
    markers = _SUFFIXES[INTENSITY] + _SUFFIXES[RESULT]
    return any(
        name in {"psychopyversion", "thisintensity"} or name.endswith(markers)
        for name in folded
    )


def _resolve(
    names: Sequence[str], field: str, overrides: Mapping[str, str]
) -> str | None:
    if field in overrides:
        source = overrides[field]
        if source in names:
            return source
        msg = f"PsychoPy column {source!r} for {field} was not found."
        raise ValueError(msg)
    if field in names:
        return field
    matches: list[str] = []
    for alias in (field.casefold(), *FIELDS[field]):
        matches = [name for name in names if name.strip().casefold() == alias]
        if matches:
            break
    else:
        suffixes = _SUFFIXES.get(field, ())
        matches = [n for n in names if n.strip().casefold().endswith(suffixes)]
    if len(matches) > 1:
        found = ", ".join(matches)
        msg = (
            f"Multiple PsychoPy columns match {field}: {found}. "
            "Choose the source column."
        )
        raise ValueError(msg)
    if matches:
        return matches[0]
    if field in _SUFFIXES:
        msg = f"No PsychoPy {field} column found. Choose the source column."
        raise ValueError(msg)
    return None


def resolve_columns(
    names: Sequence[str], columns: Mapping[str, str] | None = None
) -> dict[str, str | None]:
    """The source column of each trial field (`None` when absent).

    Args:
        names: The export's column names.
        columns: Source columns chosen for some fields, by field name.

    Raises:
        ValueError: A chosen column is missing, a field name is unknown, or the
            intensity or correctness column is missing or ambiguous.
    """
    overrides = dict(columns or {})
    if unknown := overrides.keys() - FIELDS.keys():
        msg = f"Unknown trial fields: {', '.join(sorted(unknown))}."
        raise ValueError(msg)
    return {field: _resolve(names, field, overrides) for field in FIELDS}


def _text(source: str, field: str) -> pl.Expr:
    value = pl.col(source).cast(pl.String).str.strip_chars()
    missing = _MISSING if field in _SUFFIXES else ("",)
    return pl.when(value.str.to_lowercase().is_in(missing)).then(None).otherwise(value)


def from_wide(
    data: pl.DataFrame, *, columns: Mapping[str, str] | None = None
) -> pl.DataFrame:
    """Trials from a PsychoPy wide table.

    Read the table as text first (as [`read`][psychoanalyze.data.psychopy.read]
    does) so identifiers such as `001` keep their leading zeros.

    Args:
        data: The wide table.
        columns: Source columns chosen for some fields (see
            [`resolve_columns`][psychoanalyze.data.psychopy.resolve_columns]).

    Returns:
        `Subject`, `Block`, `Intensity`, and `Result`, and `Condition` when the
        export has one. Blocks keep their labels, as integers when every label
        is a distinct whole number.

    Raises:
        ValueError: Columns cannot be resolved, or trials are incomplete.
    """
    sources = resolve_columns(data.columns, columns)
    expressions = [
        _text(source, field).alias(field)
        if source is not None
        else pl.lit(_DEFAULTS[field], dtype=_DTYPES[field]).alias(field)
        for field, source in sources.items()
        if source is not None or field in _DEFAULTS
    ]
    trials = data.select(expressions).filter(
        pl.col(INTENSITY).is_not_null() | pl.col(RESULT).is_not_null()
    )
    if trials.is_empty():
        msg = "The PsychoPy export has no trial rows with an intensity and correctness."
        raise ValueError(msg)
    trials = trials.with_columns(
        pl.col(INTENSITY).cast(pl.Float64, strict=False),
        pl.col(RESULT)
        .str.to_lowercase()
        .replace({"true": "1", "false": "0"})
        .cast(pl.Float64, strict=False),
    )
    invalid = trials.filter(
        ~pl.col(INTENSITY).is_finite().fill_null(value=False)
        | ~pl.col(RESULT).is_in([0.0, 1.0]).fill_null(value=False)
        | pl.col(SUBJECT).is_null()
        | pl.col(BLOCK).is_null()
    )
    if invalid.height:
        msg = (
            f"{invalid.height} PsychoPy trial row(s) lack a valid intensity, binary "
            "correctness (0/1 or True/False), subject, or block."
        )
        raise ValueError(msg)
    return trials.with_columns(pl.col(RESULT).cast(pl.Int64), _block(trials))


def _block(trials: pl.DataFrame) -> pl.Expr:
    """Blocks as integers when every label is a distinct whole number."""
    labels = trials.get_column(BLOCK)
    if labels.dtype != pl.String:
        return pl.col(BLOCK)
    numbers = labels.cast(pl.Int64, strict=False)
    if numbers.null_count() == 0 and numbers.n_unique() == labels.n_unique():
        return pl.col(BLOCK).cast(pl.Int64)
    return pl.col(BLOCK)


def _separator(data: bytes) -> str:
    header = data.partition(b"\n")[0].decode("utf-8-sig")
    commas = next(csv.reader([header], delimiter=","), [])
    tabs = next(csv.reader([header], delimiter="\t"), [])
    return "\t" if len(tabs) > len(commas) else ","


def _text_table(data: bytes) -> pl.DataFrame:
    return pl.read_csv(io.BytesIO(data), separator=_separator(data), infer_schema=False)


def read_table(source: pa_io.Source, *, filename: str | None = None) -> pl.DataFrame:
    """Read a PsychoPy export as text, without converting it.

    CSV and tab-separated text (`.csv`, `.tsv`, `.txt`) are read with every
    column as text and the delimiter detected from the header. A ZIP archive
    must hold exactly one such file. Other formats are read as
    [`pa.read`][psychoanalyze.data.io.read] reads them.

    Raises:
        ValueError: The file is a PsychoPy `.psydat` or spreadsheet file, or an
            archive without exactly one text table.
    """
    data, name = pa_io._load(source, filename)  # noqa: SLF001
    suffix = Path(name or "").suffix.lower()
    if suffix in {".psydat", ".xlsx", ".xls"}:
        msg = "Export trial-by-trial data from PsychoPy as a wide CSV or TSV first."
        raise ValueError(msg)
    if suffix in {".csv", ".tsv", ".txt", ".tab"}:
        return _text_table(data)
    if suffix == ".zip":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = [
                info
                for info in archive.infolist()
                if not info.is_dir()
                and not Path(info.filename).name.startswith((".", "__"))
                and Path(info.filename).suffix.lower() in {".csv", ".tsv", ".txt"}
            ]
            if len(members) != 1:
                msg = "A ZIP of a PsychoPy export must hold one CSV or TSV file."
                raise ValueError(msg)
            return _text_table(archive.read(members[0]))
    return pa_io.read(data, filename=name)


def read(
    source: pa_io.Source,
    *,
    filename: str | None = None,
    columns: Mapping[str, str] | None = None,
) -> pl.DataFrame:
    """Read trials from a PsychoPy export file, path, or bytes.

    Examples:
        >>> data = b"participant,thisIntensity,key_resp.corr\\n001,0.5,True\\n"
        >>> read(data, filename="run.csv").row(0)
        ('001', 0, 0.5, 1)
    """
    return from_wide(read_table(source, filename=filename), columns=columns)


__all__ = ["FIELDS", "from_wide", "is_wide", "read", "read_table", "resolve_columns"]
