"""PsychoPy uploads, condition analyses, and the analysis record in the dashboard."""

import io
import json
import zipfile

import polars as pl
import pytest

from psychoanalyze.bayes.conditions import ConditionFit
from psychoanalyze.dashboard import controls as ctl

PSYCHOPY = (
    b"participant,cue,thisIntensity,key_resp.corr,psychopyVersion\n"
    + b"".join(
        f"{subject},{cue},{level},{int(level > shift + (trial % 3))}"
        ",2025.2.1\n".encode()
        for subject in ("001", "002")
        for cue, shift in (("cued", 0), ("uncued", 1))
        for level in (1, 2, 3, 4, 5)
        for trial in range(6)
    )
    + b",,,,2025.2.1\n"
)


def converted(columns: dict[str, str] | None = None) -> pl.DataFrame:
    upload = ctl.read_upload("experiment.csv", PSYCHOPY, columns=columns)
    assert upload.data is not None, upload.error
    return upload.data


def test_psychopy_uploads_are_converted_and_say_how():
    upload = ctl.read_upload("experiment.csv", PSYCHOPY)
    assert upload.kind == "trials"
    trials = converted()
    assert trials["Subject"].unique().sort().to_list() == ["001", "002"]
    assert trials.height == 2 * 2 * 5 * 6
    (note,) = upload.notes
    assert "PsychoPy export" in note
    assert "`participant`" in note
    assert "`key_resp.corr`" in note


def test_tab_separated_text_exports_are_recognized():
    upload = ctl.read_upload("experiment.txt", PSYCHOPY.replace(b",", b"\t"))
    assert upload.data is not None, upload.error
    assert upload.data.height == 2 * 2 * 5 * 6


def test_a_column_mapping_chooses_the_source_columns():
    upload = ctl.read_upload("experiment.csv", PSYCHOPY, columns={"Condition": "cue"})
    assert "Condition from `cue`" in upload.notes[0]
    trials = converted({"Condition": "cue"})
    assert trials["Condition"].unique().sort().to_list() == ["cued", "uncued"]
    # A mapping treats the file as an export, so a wrong name is reported.
    missing = ctl.read_upload("experiment.csv", PSYCHOPY, columns={"Condition": "x"})
    assert not missing.ok
    assert "'x' for Condition was not found" in missing.error


def test_native_uploads_ignore_an_empty_mapping():
    native = b"Block,Intensity,Result\n0,1.0,0\n0,2.0,1\n"
    upload = ctl.read_upload("trials.csv", native, columns={})
    assert upload.ok
    assert upload.notes == ()


def test_conditions_are_detected():
    trials = converted({"Condition": "cue"})
    assert ctl.has_conditions(trials)
    assert not ctl.has_conditions(trials.drop("Condition"))
    one = trials.with_columns(pl.lit("cued").alias("Condition"))
    assert not ctl.has_conditions(one)
    assert not ctl.has_conditions(None)


def test_condition_settings_parse_or_explain():
    assert ctl.condition_settings(ctl.DEFAULT_CONDITION_SETTINGS) == ConditionFit()
    assert ctl.condition_settings("").family == "logistic"
    probit = ctl.condition_settings('{"family": "probit"}')
    assert probit.family == "probit"
    with pytest.raises(ValueError, match="not valid JSON"):
        ctl.condition_settings("{family: probit}")
    with pytest.raises(ValueError, match="Unknown curve family"):
        ctl.condition_settings('{"family": "cauchy"}')


def test_condition_problems_name_their_remedy():
    clean = {"max_rhat": 1.002, "min_ess_bulk": 900.0, "divergences": 0}
    assert ctl.condition_problems(clean) == []
    single_chain = {"max_rhat": None, "min_ess_bulk": 900.0, "divergences": 0}
    assert ctl.condition_problems(single_chain) == []
    problems = ctl.condition_problems(
        {"max_rhat": 1.05, "min_ess_bulk": 120.0, "divergences": 3}
    )
    assert [p.split(":")[0] for p in problems] == [
        "3 divergent transitions",
        "R-hat up to 1.050",
        "bulk ESS down to 120",
    ]


def test_threshold_tests_run_per_subject():
    trials = converted({"Condition": "cue"})
    table = ctl.threshold_tests(trials, guess=0.0, lapse=0.0, simulations=19, seed=1)
    assert table["Subject"].to_list() == ["001", "002"]
    assert table.columns == [
        "Subject",
        "statistic",
        "p_value",
        "at_boundary",
        "bootstrap_boundary_count",
    ]
    assert (table["p_value"] > 0).all()
    assert (table["p_value"] <= 1).all()


def test_analysis_record_and_export(trials):
    record = ctl.analysis_record(
        source="experiment.csv",
        mode="Batch",
        link="logistic",
        method="mle",
        rates={"gamma": None, "lam": 0.02},
        conditions=ConditionFit(),
    )
    values = dict(record.iter_rows())
    assert values["source"] == "experiment.csv"
    assert values["guess rate"] == "estimated"
    assert values["lapse rate"] == "fixed at 0.02"
    assert json.loads(values["condition settings"])["guess"]["fixed"] == 0.5
    assert values["psychoanalyze"]

    export = ctl.export_tables({"trials": trials, "analysis": record}, "csv")
    with zipfile.ZipFile(io.BytesIO(export.data)) as archive:
        assert set(archive.namelist()) == {"trials.csv", "analysis.csv"}


def test_psychopy_upload_fits_and_exports():
    """The path a PsychoPy user takes: upload, fit, and download everything."""
    upload = ctl.read_upload("experiment.csv", PSYCHOPY)
    trials = converted()
    dataset = ctl.Dataset(trials, "experiment.csv", notes=upload.notes)
    fitted = ctl.fit(trials, gamma=0.5, lam=None)
    assert fitted.params.height == 2
    export = ctl.export_tables(
        {"trials": trials, "points": dataset.points, "blocks": fitted.params},
        "csv",
    )
    with zipfile.ZipFile(io.BytesIO(export.data)) as archive:
        exported = pl.read_csv(archive.read("trials.csv"), infer_schema=False)
    assert exported.height == trials.height
    assert set(exported["Subject"]) == {"001", "002"}


@pytest.mark.slow
@pytest.mark.bayes
def test_condition_chart_draws_each_condition():
    pytest.importorskip("pymc")
    from psychoanalyze.bayes import conditions

    trials = converted({"Condition": "cue"})
    fitted = conditions.fit(
        trials,
        config=ctl.condition_settings('{"guess": {"mode": "fixed", "fixed": 0}}'),
        draws=100,
        tune=200,
        chains=2,
        seed=1,
    )
    spec = ctl.condition_chart(trials, fitted).to_dict()
    assert spec
