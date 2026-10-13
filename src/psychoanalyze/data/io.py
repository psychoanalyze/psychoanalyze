"""Read and write psychophysics tables.

Supported formats:

| Format | Read | Write | Tables |
| --- | --- | --- | --- |
| `csv`, `tsv` | yes | yes | one |
| `parquet` | yes | yes | one |
| `json` (records), `ndjson` | yes | yes | one |
| `zip` (archive of CSV or Parquet files) | yes | yes | many |
| `duckdb` (requires the `io` extra) | yes | yes | many |

Everything works on in-memory bytes as well as paths, so browser uploads and
downloads use the same functions.
"""

from __future__ import annotations

import io
import json
import re
import tempfile
import zipfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import IO, Any, Literal

import polars as pl

from psychoanalyze.schemas import as_polars

_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

Format = Literal["csv", "tsv", "parquet", "json", "ndjson", "zip", "duckdb"]

FORMATS: dict[str, str] = {
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "parquet": "application/vnd.apache.parquet",
    "json": "application/json",
    "ndjson": "application/x-ndjson",
    "zip": "application/zip",
    "duckdb": "application/vnd.duckdb",
}
"""Supported formats and their MIME types."""

_EXTENSIONS: dict[str, Format] = {
    ".csv": "csv",
    ".txt": "csv",
    ".tsv": "tsv",
    ".tab": "tsv",
    ".parquet": "parquet",
    ".pq": "parquet",
    ".json": "json",
    ".ndjson": "ndjson",
    ".jsonl": "ndjson",
    ".zip": "zip",
    ".duckdb": "duckdb",
    ".db": "duckdb",
}

Source = str | Path | bytes | bytearray | IO[bytes]
Tables = pl.DataFrame | Mapping[str, Any]


def detect_format(filename: str | Path) -> Format:
    """Infer a format from a file name's extension."""
    suffix = Path(str(filename)).suffix.lower()
    try:
        return _EXTENSIONS[suffix]
    except KeyError:
        options = ", ".join(sorted(_EXTENSIONS))
        msg = f"cannot infer the format of {filename!r}; expected one of {options}"
        raise ValueError(msg) from None


def _load(source: Source, filename: str | None) -> tuple[bytes, str | None]:
    if isinstance(source, bytes | bytearray):
        return bytes(source), filename
    if isinstance(source, str | Path):
        path = Path(source)
        return path.read_bytes(), filename or path.name
    data = source.read()
    name = filename or getattr(source, "name", None)
    return data, str(name) if name else None


def _read_single(data: bytes, fmt: Format) -> pl.DataFrame:
    buffer = io.BytesIO(data)
    match fmt:
        case "csv" | "tsv":
            return pl.read_csv(
                buffer,
                separator="\t" if fmt == "tsv" else ",",
                try_parse_dates=True,
                infer_schema_length=10_000,
            )
        case "parquet":
            return pl.read_parquet(buffer)
        case "ndjson":
            return pl.read_ndjson(buffer)
        case "json":
            payload = json.loads(data.decode("utf-8"))
            if isinstance(payload, Mapping) and "data" in payload:
                payload = payload["data"]
            if isinstance(payload, Mapping):
                return pl.DataFrame(dict(payload))
            return pl.DataFrame(payload)
        case _:  # pragma: no cover - dispatched elsewhere
            msg = f"{fmt} is not a single-table format"
            raise ValueError(msg)


def _zip_members(data: bytes) -> dict[str, pl.DataFrame]:
    tables: dict[str, pl.DataFrame] = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            name = Path(info.filename)
            if info.is_dir() or name.name.startswith((".", "__")):
                continue
            try:
                fmt = detect_format(name.name)
            except ValueError:
                continue
            if fmt in {"zip", "duckdb"}:
                continue
            tables[name.stem] = _read_single(archive.read(info), fmt)
    return tables


def _duckdb_tables(data: bytes) -> dict[str, pl.DataFrame]:
    import duckdb  # noqa: PLC0415

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "data.duckdb"
        path.write_bytes(data)
        con = duckdb.connect(str(path), read_only=True)
        try:
            names = [row[0] for row in con.execute("SHOW TABLES").fetchall()]
            return {name: con.table(name).pl() for name in names}
        finally:
            con.close()


def read_tables(
    source: Source,
    *,
    filename: str | None = None,
    format: Format | None = None,  # noqa: A002
) -> dict[str, pl.DataFrame]:
    """Read every table from a source.

    Single-table formats return one entry keyed by the file stem (or `"data"`).

    Args:
        source: Path, bytes, or binary file object.
        filename: Name used to infer the format when `source` is bytes.
        format: Explicit format, overriding inference.

    Returns:
        Mapping from table name to DataFrame.
    """
    data, name = _load(source, filename)
    fmt = format or (detect_format(name) if name else None)
    if fmt is None:
        msg = "pass `filename=` or `format=` when reading raw bytes"
        raise ValueError(msg)
    if fmt == "zip":
        return _zip_members(data)
    if fmt == "duckdb":
        return _duckdb_tables(data)
    stem = Path(name).stem if name else "data"
    return {stem: _read_single(data, fmt)}


def read(
    source: Source,
    *,
    filename: str | None = None,
    format: Format | None = None,  # noqa: A002
    table: str = "trials",
) -> pl.DataFrame:
    """Read one table from a path, bytes, or binary file object.

    Archives and databases may hold several tables; `table` picks one by name,
    falling back to the only table present.

    Examples:
        >>> data = b"Intensity,Result\\n1.0,0\\n2.0,1\\n"
        >>> read(data, filename="trials.csv").shape
        (2, 2)
    """
    tables = read_tables(source, filename=filename, format=format)
    if table in tables:
        return tables[table]
    if len(tables) == 1:
        return next(iter(tables.values()))
    available = ", ".join(tables) or "none"
    msg = f"no table named {table!r}; available tables: {available}"
    raise KeyError(msg)


def _as_tables(tables: Tables) -> dict[str, pl.DataFrame]:
    if isinstance(tables, pl.DataFrame):
        return {"data": tables}
    return {name: as_polars(frame) for name, frame in tables.items()}


def _parquet_bytes(frame: pl.DataFrame) -> bytes:
    buffer = io.BytesIO()
    frame.write_parquet(buffer)
    return buffer.getvalue()


def _json_bytes(frame: pl.DataFrame) -> bytes:
    rows = _finite_or_null(frame).to_dicts()
    return json.dumps(rows, default=str, allow_nan=False).encode()


_SINGLE_WRITERS: dict[str, Callable[[pl.DataFrame], bytes]] = {
    "csv": lambda frame: frame.write_csv().encode(),
    "tsv": lambda frame: frame.write_csv(separator="\t").encode(),
    "parquet": _parquet_bytes,
    "json": _json_bytes,
    "ndjson": lambda frame: frame.write_ndjson().encode(),
}


def _zip_bytes(frames: Mapping[str, pl.DataFrame]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, frame in frames.items():
            archive.writestr(f"{name}.csv", frame.write_csv())
    return buffer.getvalue()


def to_bytes(tables: Tables, format: Format = "csv") -> bytes:  # noqa: A002
    """Serialize one or more tables.

    Args:
        tables: A DataFrame, or a mapping from table name to DataFrame.
        format: Output format. `zip` and `duckdb` hold several tables; the other
            formats need exactly one.

    Returns:
        The encoded file contents.
    """
    frames = _as_tables(tables)
    if format == "zip":
        return _zip_bytes(frames)
    if format == "duckdb":
        return _to_duckdb(frames)
    if format not in _SINGLE_WRITERS:
        msg = f"unsupported format {format!r}"
        raise ValueError(msg)
    if len(frames) != 1:
        msg = f"{format} holds one table; use 'zip' or 'duckdb' for {len(frames)}"
        raise ValueError(msg)
    return _SINGLE_WRITERS[format](next(iter(frames.values())))


def _finite_or_null(frame: pl.DataFrame) -> pl.DataFrame:
    """JSON has no NaN or infinity; store them as null."""
    floats = [name for name, dtype in frame.schema.items() if dtype.is_float()]
    return frame.with_columns(
        pl.when(pl.col(name).is_finite()).then(pl.col(name)).otherwise(None).alias(name)
        for name in floats
    )


def _to_duckdb(frames: Mapping[str, pl.DataFrame]) -> bytes:
    try:
        import duckdb  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - depends on extras
        msg = "DuckDB export needs the `io` extra: pip install 'psychoanalyze[io]'"
        raise ImportError(msg) from exc
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "psychoanalyze.duckdb"
        con = duckdb.connect(str(path))
        try:
            for name, frame in frames.items():
                if not _IDENTIFIER.fullmatch(name):
                    msg = (
                        f"table name {name!r} must start with a letter and contain "
                        "only letters, digits, or underscores"
                    )
                    raise ValueError(msg)
                con.from_arrow(frame.to_arrow()).create(name)
        finally:
            con.close()
        return path.read_bytes()


def write(tables: Tables, path: str | Path, *, format: Format | None = None) -> Path:  # noqa: A002
    """Write tables to `path`, inferring the format from its extension."""
    target = Path(path)
    fmt = format or detect_format(target)
    target.write_bytes(to_bytes(tables, fmt))
    return target


def filename(stem: str, format: Format) -> str:  # noqa: A002
    """File name with the conventional extension for a format."""
    return f"{stem}.{format}"
