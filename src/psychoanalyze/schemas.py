"""Data contract: canonical column names, table schemas, and validation.

PsychoAnalyze organizes psychophysical data as a hierarchy in which each level
aggregates the one below it:

1. **Trials**: one row per stimulus presentation (`Intensity`, `Result`).
2. **Points**: counts per stimulus level (`n trials`, `Hits`, `Hit Rate`).
3. **Blocks**: one fitted psychometric function per block (`x0`, `k`, ...).
4. **Sessions** and **subjects**: longitudinal groupings of blocks.

The schemas here mirror `data-contract.odcs.yaml` at the repository root; a test
keeps the two in sync.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

import polars as pl

SUBJECT = "Subject"
SESSION = "Session"
DATE = "Date"
DAYS = "Days"
BLOCK = "Block"
TRIAL = "Trial"
INTENSITY = "Intensity"
RESULT = "Result"
N_TRIALS = "n trials"
HITS = "Hits"
HIT_RATE = "Hit Rate"
CI_LOW = "ci_low"
CI_HIGH = "ci_high"

GROUP_KEYS: tuple[str, ...] = (SUBJECT, SESSION, BLOCK)
"""Hierarchy keys, outermost first. Present keys define a block's identity."""

LogicalType = Literal["integer", "number", "boolean", "string", "date", "key"]

type FrameLike = Any
"""Any table input: a polars or pandas DataFrame, a polars LazyFrame, a PyArrow
table, a mapping of column names to values, or a sequence of row mappings."""


@dataclass(frozen=True, slots=True)
class Field:
    """One column in a table schema.

    Attributes:
        name: Canonical column name.
        logical_type: `integer`, `number`, `boolean`, `string`, `date`, or `key`
            (an integer or string identifier kept as-is).
        required: Whether the column must be present.
        description: What the column holds.
        aliases: Alternative names to accept and rename (case-insensitive).
        minimum: Smallest allowed value, if any.
        maximum: Largest allowed value, if any.
        allowed: Exhaustive set of allowed values, if any.
        hint: Advice appended to validation errors for this column.
    """

    name: str
    logical_type: LogicalType
    required: bool = True
    description: str = ""
    aliases: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    allowed: tuple[Any, ...] | None = None
    hint: str = ""


class SchemaError(ValueError):
    """Raised when a table does not satisfy its schema.

    Attributes:
        schema: Name of the schema that failed.
        missing: Required columns that were not found.
        problems: Human-readable descriptions of every other violation.
    """

    def __init__(
        self,
        schema: str,
        *,
        missing: Sequence[str] = (),
        problems: Sequence[str] = (),
        columns: Sequence[str] = (),
    ) -> None:
        """Collect every violation into one readable message."""
        self.schema = schema
        self.missing = list(missing)
        self.problems = list(problems)
        lines = [f"Invalid {schema} data:"]
        lines += [f"  • missing required column {name!r}" for name in self.missing]
        lines += [f"  • {problem}" for problem in self.problems]
        if columns:
            lines.append(f"Found columns: {', '.join(map(str, columns))}")
        super().__init__("\n".join(lines))


def _canonical(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


@dataclass(frozen=True, slots=True)
class Schema:
    """A table schema: an ordered collection of fields."""

    name: str
    description: str
    fields: tuple[Field, ...] = field(default_factory=tuple)

    @property
    def names(self) -> list[str]:
        """All column names, in order."""
        return [f.name for f in self.fields]

    @property
    def required(self) -> list[str]:
        """Names of required columns."""
        return [f.name for f in self.fields if f.required]

    def __getitem__(self, name: str) -> Field:
        """Look up a field by canonical name."""
        for f in self.fields:
            if f.name == name:
                return f
        raise KeyError(name)

    def rename_aliases(self, df: pl.DataFrame) -> pl.DataFrame:
        """Rename columns that match a field name or alias case-insensitively.

        Renaming happens only when exactly one column matches, so ambiguous
        inputs are left untouched for validation to report.
        """
        columns = list(df.columns)
        mapping: dict[str, str] = {}
        for f in self.fields:
            if f.name in columns:
                continue
            wanted = {_canonical(f.name), *(_canonical(a) for a in f.aliases)}
            matches = [
                c for c in columns if _canonical(c) in wanted and c not in mapping
            ]
            if len(matches) == 1:
                mapping[matches[0]] = f.name
        return df.rename(mapping) if mapping else df

    def validate(self, data: FrameLike, *, aliases: bool = True) -> pl.DataFrame:
        """Coerce and validate a table, raising one error listing every problem.

        Args:
            data: A polars or pandas DataFrame, a mapping of columns, or any
                object `polars.DataFrame` accepts.
            aliases: Rename recognized alternative column names first.

        Returns:
            A polars DataFrame with canonical names and coerced dtypes. Extra
            columns are preserved.

        Raises:
            SchemaError: If required columns are missing or values are invalid.
        """
        df = as_polars(data)
        if aliases:
            df = self.rename_aliases(df)
        missing = [name for name in self.required if name not in df.columns]
        problems: list[str] = []
        casts: list[pl.Expr] = []
        failed: set[str] = set()
        for f in self.fields:
            if f.name not in df.columns:
                continue
            expr, problem = _coerce(df, f)
            if problem:
                problems.append(problem)
                failed.add(f.name)
                continue
            casts.append(expr)
        if casts:
            df = df.with_columns(casts)
        for f in self.fields:
            if f.name in df.columns and f.name not in failed:
                problems.extend(_check_values(df, f))
        if missing or problems:
            raise SchemaError(
                self.name, missing=missing, problems=problems, columns=df.columns
            )
        return df


Coerced = tuple[pl.Expr, str | None]


def _to_number(series: pl.Series) -> Coerced:
    col, dtype = pl.col(series.name), series.dtype
    if dtype == pl.String:
        if _parses(series, pl.Float64):
            return col.str.strip_chars().cast(pl.Float64), None
        return col, f"column {series.name!r} must be numeric"
    if dtype.is_numeric() or dtype in {pl.Boolean, pl.Null}:
        return col.cast(pl.Float64), None
    return col, f"column {series.name!r} must be numeric, found {dtype}"


def _to_integer(series: pl.Series) -> Coerced:
    col, dtype = pl.col(series.name), series.dtype
    if dtype.is_float():
        values = series.drop_nulls()
        if (values != values.round(0)).any():
            return col, f"column {series.name!r} must hold whole numbers"
        return col.cast(pl.Int64), None
    if dtype.is_integer() or dtype in {pl.Boolean, pl.Null}:
        return col.cast(pl.Int64), None
    if dtype == pl.String and _parses(series, pl.Int64):
        return col.str.strip_chars().cast(pl.Int64), None
    return col, f"column {series.name!r} must hold integers, found {dtype}"


def _to_boolean(series: pl.Series) -> Coerced:
    col = pl.col(series.name)
    if series.dtype == pl.Boolean:
        return col, None
    if series.dtype.is_numeric() and set(series.drop_nulls().unique().to_list()) <= {
        0,
        1,
    }:
        return col.cast(pl.Boolean), None
    return col, f"column {series.name!r} must be boolean (or 0/1)"


def _to_string(series: pl.Series) -> Coerced:
    return pl.col(series.name).cast(pl.String), None


def _to_date(series: pl.Series) -> Coerced:
    col, dtype = pl.col(series.name), series.dtype
    if dtype == pl.Date:
        return col, None
    if isinstance(dtype, pl.Datetime):
        return col.dt.date(), None
    if dtype == pl.String:
        parsed = series.str.to_date(strict=False)
        if parsed.null_count() > series.null_count():
            return col, f"column {series.name!r} has values that are not dates"
        return col.str.to_date(strict=False), None
    return col, f"column {series.name!r} must hold dates, found {dtype}"


def _to_key(series: pl.Series) -> Coerced:
    col = pl.col(series.name)
    if series.dtype.is_float():
        values = series.drop_nulls()
        if (values == values.round(0)).all():
            return col.cast(pl.Int64), None
    return col, None


_COERCERS = {
    "number": _to_number,
    "integer": _to_integer,
    "boolean": _to_boolean,
    "string": _to_string,
    "date": _to_date,
    "key": _to_key,
}


def _coerce(df: pl.DataFrame, f: Field) -> Coerced:
    try:
        return _COERCERS[f.logical_type](df.get_column(f.name))
    except pl.exceptions.PolarsError as exc:  # pragma: no cover - defensive
        return pl.col(f.name), f"column {f.name!r} could not be converted: {exc}"


def _parses(series: pl.Series, dtype: pl.DataType | type[pl.DataType]) -> bool:
    parsed = series.str.strip_chars().cast(dtype, strict=False)
    return parsed.null_count() == series.null_count()


def _check_values(df: pl.DataFrame, f: Field) -> list[str]:
    series = df.get_column(f.name)
    problems: list[str] = []
    hint = f" ({f.hint})" if f.hint else ""
    if f.required and series.null_count():
        problems.append(f"column {f.name!r} has {series.null_count()} missing values")
    values = series.drop_nulls()
    if not len(values):
        return problems
    if f.allowed is not None:
        bad = sorted(set(values.unique().to_list()) - set(f.allowed))
        if bad:
            allowed = ", ".join(map(str, f.allowed))
            shown = ", ".join(map(str, bad[:5]))
            problems.append(
                f"column {f.name!r} must be one of {{{allowed}}}; found {shown}{hint}"
            )
    if values.dtype.is_numeric() and (f.minimum is not None or f.maximum is not None):
        numbers = values.cast(pl.Float64).to_numpy()
        low, high = float(numbers.min()), float(numbers.max())
        if f.minimum is not None and low < f.minimum:
            problems.append(f"column {f.name!r} must be ≥ {f.minimum:g}; found {low:g}")
        if f.maximum is not None and high > f.maximum:
            problems.append(
                f"column {f.name!r} must be ≤ {f.maximum:g}; found {high:g}"
            )
    return problems


def as_polars(data: FrameLike) -> pl.DataFrame:
    """Convert a DataFrame-like object to a polars DataFrame.

    Accepts polars DataFrames and LazyFrames, pandas DataFrames, PyArrow tables,
    mappings of columns, and sequences of row mappings.
    """
    if isinstance(data, pl.DataFrame):
        return data
    if isinstance(data, pl.LazyFrame):
        return data.collect()
    module = type(data).__module__
    if module.startswith("pandas"):
        frame = data.reset_index() if _has_named_index(data) else data
        return pl.from_pandas(frame)
    if module.startswith("pyarrow"):
        result = pl.from_arrow(data)
        return result if isinstance(result, pl.DataFrame) else result.to_frame()
    if isinstance(data, Mapping):
        return pl.DataFrame(dict(data))
    if isinstance(data, Iterable) and not isinstance(data, str | bytes):
        return pl.DataFrame(list(data))
    msg = f"cannot convert {type(data).__name__} to a DataFrame"
    raise TypeError(msg)


def _has_named_index(frame: Any) -> bool:  # noqa: ANN401
    names = getattr(frame.index, "names", [None])
    return any(name is not None for name in names)


def group_keys(df: pl.DataFrame, keys: Sequence[str] = GROUP_KEYS) -> list[str]:
    """Hierarchy keys present in `df`, outermost first."""
    return [key for key in keys if key in df.columns]


_SUBJECT = Field(
    SUBJECT,
    "string",
    required=False,
    description="Subject (participant, animal) identifier.",
    aliases=("monkey", "participant", "observer", "subject_id", "animal"),
)
_SESSION = Field(
    SESSION,
    "key",
    required=False,
    description="Session identifier, unique within a subject.",
    aliases=("session_id", "SessionID"),
)
_DATE = Field(DATE, "date", required=False, description="Calendar date of the session.")
_BLOCK = Field(
    BLOCK,
    "key",
    required=False,
    description="Block identifier: trials sharing one psychometric function.",
    aliases=("block_id", "BlockID"),
)

TRIALS = Schema(
    "trials",
    "One row per stimulus presentation.",
    (
        _SUBJECT,
        _SESSION,
        _DATE,
        _BLOCK,
        Field(
            TRIAL,
            "integer",
            required=False,
            description="Trial number within the block, in presentation order.",
            aliases=("trial_id", "Trial ID", "TrialID", "trial_number"),
        ),
        Field(
            INTENSITY,
            "number",
            description="Stimulus intensity on the modulated dimension.",
            aliases=("x", "stimulus", "magnitude", "stimulus magnitude", "level"),
        ),
        Field(
            RESULT,
            "integer",
            description="Binary response: 1 for yes/hit/correct, 0 otherwise.",
            aliases=("response", "correct", "outcome", "y", "detected"),
            allowed=(0, 1),
            hint=(
                "decode multi-code outcomes such as 0-3 with "
                "psychoanalyze.data.trials.decode_results"
            ),
        ),
    ),
)

POINTS = Schema(
    "points",
    "Trial counts aggregated by stimulus intensity.",
    (
        _SUBJECT,
        _SESSION,
        _DATE,
        _BLOCK,
        Field(INTENSITY, "number", description="Stimulus intensity.", aliases=("x",)),
        Field(
            N_TRIALS,
            "integer",
            description="Number of trials at this intensity.",
            aliases=("n", "n_trials", "trials", "N"),
            minimum=1,
        ),
        Field(
            HITS,
            "integer",
            description="Number of yes/correct responses.",
            aliases=("hits", "k", "successes", "n_correct"),
            minimum=0,
        ),
        Field(
            HIT_RATE,
            "number",
            required=False,
            description="Hits divided by n trials.",
            aliases=("hit_rate", "p", "proportion", "p_correct"),
            minimum=0,
            maximum=1,
        ),
        Field(CI_LOW, "number", required=False, description="Lower confidence bound."),
        Field(CI_HIGH, "number", required=False, description="Upper confidence bound."),
    ),
)

BLOCKS = Schema(
    "blocks",
    "Fitted psychometric-function parameters, one row per block.",
    (
        _SUBJECT,
        _SESSION,
        _DATE,
        _BLOCK,
        Field("x0", "number", description="Threshold (location) of F."),
        Field("k", "number", description="Slope of F.", minimum=0),
        Field("gamma", "number", description="Guess rate.", minimum=0, maximum=1),
        Field("lambda", "number", description="Lapse rate.", minimum=0, maximum=1),
        Field(
            "threshold",
            "number",
            required=False,
            description="Threshold; equals -intercept / slope.",
        ),
        Field("intercept", "number", required=False, description="GLM intercept."),
        Field("slope", "number", required=False, description="GLM slope."),
        Field("link", "string", required=False, description="Sigmoid family."),
    ),
)

SESSIONS = Schema(
    "sessions",
    "Experimental sessions with their position in time.",
    (
        _SUBJECT,
        _SESSION,
        Field(DATE, "date", description="Calendar date of the session."),
        Field(
            DAYS,
            "integer",
            required=False,
            description="Days since a reference date such as implantation.",
            aliases=("day", "days since implant", "Days Since Implant"),
        ),
    ),
)

LONGITUDINAL = Schema(
    "longitudinal",
    "Thresholds summarized over time.",
    (
        _SUBJECT,
        Field(DAYS, "number", description="Time axis (days)."),
        Field("threshold_mean", "number", description="Mean threshold."),
        Field("threshold_ci_low", "number", description="Lower confidence bound."),
        Field("threshold_ci_high", "number", description="Upper confidence bound."),
        Field("n_blocks", "integer", description="Blocks contributing to the mean."),
    ),
)

JND = Schema(
    "jnd",
    "Just-noticeable differences measured at several standard intensities.",
    (
        _SUBJECT,
        Field("Standard", "number", description="Standard (reference) intensity."),
        Field("threshold", "number", description="Difference threshold (JND)."),
        Field(
            "Weber fraction",
            "number",
            required=False,
            description="Threshold divided by standard.",
        ),
    ),
)

PW_THRESHOLDS = Schema(
    "pw_thresholds",
    "Detection thresholds measured at several pulse widths.",
    (
        _SUBJECT,
        Field(
            "Pulse Width",
            "number",
            description="Pulse width of the stimulus.",
            aliases=("pw", "pulse_width", "width"),
            minimum=0,
        ),
        Field("threshold", "number", description="Threshold current."),
    ),
)

SCHEMAS: dict[str, Schema] = {
    schema.name: schema
    for schema in (TRIALS, POINTS, BLOCKS, SESSIONS, LONGITUDINAL, JND, PW_THRESHOLDS)
}


def validate(data: FrameLike, schema: str | Schema = "trials") -> pl.DataFrame:
    """Validate `data` against a named schema.

    Args:
        data: Any DataFrame-like object.
        schema: A schema name (`"trials"`, `"points"`, `"blocks"`, ...) or
            [`Schema`][psychoanalyze.schemas.Schema].

    Returns:
        The coerced polars DataFrame.

    Raises:
        SchemaError: If the data violates the schema.
    """
    resolved = SCHEMAS[schema] if isinstance(schema, str) else schema
    return resolved.validate(data)
