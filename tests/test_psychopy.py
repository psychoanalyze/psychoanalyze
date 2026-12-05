import io
import zipfile

import polars as pl
import pytest
from polars.testing import assert_frame_equal
from typer.testing import CliRunner

from psychoanalyze.cli import app
from psychoanalyze.data import psychopy

WIDE = (
    b"participant,block,thisIntensity,key_resp.corr,routine,psychopyVersion\n"
    b"001,one,0.25,True,trial,2025.2.1\n"
    b"001,two,0.5,0,trial,2025.2.1\n"
    b"002,one,1.5,1.0,trial,2025.2.1\n"
    b"002,one,,,thanks,2025.2.1\n"
)


@pytest.mark.parametrize("extension", ["csv", "tsv", "txt", "zip"])
def test_reads_wide_exports(extension):
    contents = WIDE
    if extension in {"tsv", "txt"}:
        contents = WIDE.replace(b",", b"\t")
    elif extension == "zip":
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("experiment.csv", WIDE)
        contents = buffer.getvalue()

    assert_frame_equal(
        psychopy.read(contents, filename=f"experiment.{extension}"),
        pl.DataFrame(
            {
                # Identifiers are text, so leading zeros survive.
                "Subject": ["001", "001", "002"],
                "Block": ["one", "two", "one"],
                "Intensity": [0.25, 0.5, 1.5],
                "Result": [1, 0, 1],
            }
        ),
    )


def test_numeric_block_labels_become_integers():
    data = b"participant,blocks.thisN,intensity,resp.corr\nA,1,0.5,1\nA,2,0.7,0\n"
    trials = psychopy.read(data, filename="run.csv", columns={"Block": "blocks.thisN"})
    assert trials["Block"].to_list() == [1, 2]
    assert trials["Block"].dtype == pl.Int64


def test_missing_subject_and_block_get_defaults():
    trials = psychopy.read(b"intensity,resp.corr\n1,1\n2,0\n", filename="run.csv")
    assert trials["Subject"].to_list() == ["All", "All"]
    assert trials["Block"].to_list() == [0, 0]


def test_mapping_chooses_among_several_correctness_columns():
    data = b"staircase.intensity,contrast,first.corr,second.corr\n1,0.2,0,1\n"
    with pytest.raises(ValueError, match="Multiple PsychoPy columns match Result"):
        psychopy.read(data, filename="run.csv")
    trials = psychopy.read(
        data,
        filename="run.csv",
        columns={"Intensity": "contrast", "Result": "second.corr"},
    )
    assert trials.row(0) == ("All", 0, 0.2, 1)


def test_mapping_rejects_unknown_fields_and_columns():
    with pytest.raises(ValueError, match="Unknown trial fields: Stimulus"):
        psychopy.resolve_columns(["a"], {"Stimulus": "a"})
    with pytest.raises(ValueError, match="'contrast' for Intensity was not found"):
        psychopy.resolve_columns(["a"], {"Intensity": "contrast"})


@pytest.mark.parametrize("result", [b"", b"0.5", b"2", b"left"])
def test_incomplete_trials_are_rejected_not_counted_as_misses(result):
    data = b"intensity,key_resp.corr\n1," + result + b"\n"
    with pytest.raises(ValueError, match="lack a valid intensity, binary correctness"):
        psychopy.read(data, filename="run.csv")


def test_condition_labels_are_kept():
    data = b"participant,level,key_resp.corr,cue\n01,1,0,no cue\n01,2,1,cue\n"
    trials = psychopy.read(data, filename="run.csv", columns={"Condition": "cue"})
    assert trials["Condition"].to_list() == ["no cue", "cue"]


def test_detects_wide_exports_but_not_native_trials():
    assert psychopy.is_wide(["participant", "thisIntensity", "key_resp.corr"])
    assert psychopy.is_wide(["intensity", "resp.corr", "psychopyVersion"])
    assert not psychopy.is_wide(["Subject", "Block", "Intensity", "Result"])
    assert not psychopy.is_wide(["Intensity", "n trials", "Hits"])


def test_cli_fits_a_wide_export(tmp_path):
    path = tmp_path / "experiment.csv"
    rows = [
        f"S1,{level},{int(level > 3 or (level == 3 and trial % 2 == 0))}"
        for level in range(1, 6)
        for trial in range(10)
    ]
    path.write_text("participant,thisIntensity,key_resp.corr\n" + "\n".join(rows))
    result = CliRunner().invoke(app, ["fit", str(path), "--ci", "none"])
    assert result.exit_code == 0, result.output
    assert "Read PsychoPy export" in result.output
    assert "S1" in result.output
