import io
import zipfile

import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa
from psychoanalyze.data import io as pa_io
from psychoanalyze.data import views

SINGLE = ["csv", "tsv", "parquet", "json", "ndjson"]


def test_add_views_derives_raw_log_and_z():
    df = views.add_views(pl.DataFrame({"Intensity": [1.0, 2.0, 4.0]}))
    assert df.get_column("Intensity_raw").to_list() == [1.0, 2.0, 4.0]
    assert np.allclose(df.get_column("Intensity_log").to_numpy(), np.log([1, 2, 4]))
    z = df.get_column("Intensity_z").to_numpy()
    assert z.mean() == pytest.approx(0.0)
    assert z.std() == pytest.approx(1.0)


def test_log_scale_is_nan_for_non_positive_values():
    out = views.scale([-1.0, 0.0, 1.0], "log")
    assert np.isnan(out[0]) and np.isnan(out[1]) and out[2] == 0.0


def test_unknown_scale():
    with pytest.raises(ValueError, match="unknown scale"):
        views.scale([1.0], "sqrt")  # type: ignore[arg-type]


@pytest.mark.parametrize("fmt", SINGLE)
def test_single_table_formats_round_trip(trials, fmt):
    blob = pa_io.to_bytes(trials, fmt)
    back = pa.read(blob, filename=f"trials.{fmt}")
    assert back.shape == trials.shape
    assert back.get_column("Result").to_list() == trials.get_column("Result").to_list()


@pytest.mark.parametrize("fmt", ["zip", "duckdb"])
def test_multi_table_formats_round_trip(trials, fmt):
    if fmt == "duckdb":
        pytest.importorskip("duckdb")
    points = pa.aggregate(trials)
    blob = pa_io.to_bytes({"trials": trials, "points": points}, fmt)
    tables = pa.read_tables(blob, filename=f"export.{fmt}")
    assert set(tables) == {"trials", "points"}
    assert tables["points"].height == points.height
    assert (
        pa.read(blob, filename=f"export.{fmt}", table="points").height == points.height
    )


def test_zip_member_lookup_ignores_folders_and_metadata(trials):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("__MACOSX/._trials.csv", b"junk")
        archive.writestr("nested/trials.csv", trials.write_csv())
    assert pa.read(buffer.getvalue(), filename="upload.zip").shape == trials.shape


def test_json_accepts_column_and_wrapped_layouts():
    columns = b'{"Intensity": [1.0, 2.0], "Result": [0, 1]}'
    wrapped = b'{"data": [{"Intensity": 1.0, "Result": 0}]}'
    assert pa.read(columns, format="json").shape == (2, 2)
    assert pa.read(wrapped, format="json").shape == (1, 2)


def test_write_and_read_paths(tmp_path, trials):
    path = pa.write(trials, tmp_path / "trials.parquet")
    assert pa.read(path).shape == trials.shape


def test_format_errors(trials):
    with pytest.raises(ValueError, match="cannot infer"):
        pa_io.detect_format("trials.xlsx")
    with pytest.raises(ValueError, match="filename"):
        pa.read(b"Intensity,Result\n")
    with pytest.raises(ValueError, match="holds one table"):
        pa_io.to_bytes({"a": trials, "b": trials}, "csv")
    with pytest.raises(KeyError, match="available tables"):
        pa.read(
            pa_io.to_bytes({"a": trials, "b": trials}, "zip"),
            filename="x.zip",
            table="c",
        )
