"""The dashboard notebook and the building blocks it is made of."""

import asyncio
import io
import re
import subprocess
import sys
import zipfile

import polars as pl
import pytest
from typer.testing import CliRunner

import psychoanalyze as pa
from psychoanalyze.cli import app as cli
from psychoanalyze.dashboard import APP_PATH
from psychoanalyze.dashboard import controls as ctl


def test_presets_are_valid_observers():
    for name, preset in ctl.PRESETS.items():
        ranges = preset.ranges()
        low, high, step = ranges["x0"]
        assert low <= preset.x0 <= high, name
        assert ranges["k"][0] <= preset.k <= ranges["k"][1], name
        assert 0 < step < high - low
        assert preset.free <= {"gamma", "lam"}
        assert preset.psychometric()(preset.x0) == pytest.approx(
            preset.gamma + (1 - preset.gamma - preset.lam) * 0.5, abs=0.1
        )


def test_locked_parameters_keep_their_values():
    current = {"x0": 1.5, "k": 3.0, "gamma": 0.3, "lam": 0.01}
    preset = ctl.PRESETS["Two-alternative forced choice"]
    applied = ctl.apply_preset(current, preset, locked={"gamma"})
    assert applied["gamma"] == 0.3
    assert applied["x0"] == preset.x0
    assert applied["lam"] == preset.lam


@pytest.mark.parametrize("sampling", list(ctl.SAMPLING.values()))
def test_simulation_designs(sampling):
    sim = ctl.simulate(
        ctl.PRESETS["Standard (yes–no)"].values(),
        n_blocks=2,
        subjects=2,
        trials_per_block=42,
        sampling=sampling,
        seed=1,
    )
    trials = sim.trials
    assert trials.columns == ["Subject", "Block", "Trial", "Intensity", "Result"]
    assert trials.schema["Block"] == pl.Int64
    sizes = trials.group_by("Subject", "Block").len().get_column("len")
    assert sizes.to_list() == [42] * 4
    assert sim.truth.height == 4
    if sampling == "balanced":
        assert trials.get_column("Intensity").n_unique() == 7


def test_simulation_spreads_thresholds_between_blocks():
    values = ctl.PRESETS["Standard (yes–no)"].values()
    sim = ctl.simulate(values, n_blocks=8, block_sd=1.0, seed=3)
    assert sim.truth.get_column("x0").std() > 0.3


def test_spread_is_in_log_units_for_log_axis_families():
    weibull = ctl.PRESETS["Contrast detection (Weibull)"]
    standard = ctl.PRESETS["Standard (yes–no)"]
    assert weibull.spread_max() == 1.0
    assert standard.spread_max() == 2.0
    assert standard.spread_max("weibull") == 1.0


def test_uploads_are_validated():
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=2, seed=0)
    ok = ctl.read_upload("trials.csv", sim.trials.write_csv().encode())
    assert ok.ok
    assert ok.kind == "trials"
    missing = ctl.read_upload(
        "bad.csv", sim.trials.drop("Intensity").write_csv().encode()
    )
    assert not missing.ok
    assert missing.missing == ("Intensity",)
    assert "Intensity" in missing.error
    garbage = ctl.read_upload("junk.parquet", b"not parquet")
    assert not garbage.ok
    assert garbage.error is not None
    assert garbage.error.startswith("Could not read")


def test_coded_results_and_points_uploads():
    coded = pl.DataFrame(
        {"Block": [0] * 4, "Intensity": [1.0, 2.0, 3.0, 4.0], "Result": [0, 1, 1, 2]}
    )
    buffer = io.BytesIO()
    coded.write_parquet(buffer)
    upload = ctl.read_upload("coded.parquet", buffer.getvalue())
    assert upload.data is not None
    assert upload.notes
    catch = upload.data.filter(pl.col("Catch"))
    assert catch.get_column("Intensity").to_list() == [0.0]
    points = pa.data.points.from_trials(coded.with_columns(pl.col("Result").clip(0, 1)))
    as_points = ctl.read_upload("points.json", points.write_json().encode())
    assert as_points.kind == "points"


def test_result_codes_under_another_column_name():
    coded = pl.DataFrame({"x": [1.0, 2.0, 3.0, 4.0], "response": [0, 1, 1, 2]})
    upload = ctl.read_upload("coded.csv", coded.write_csv().encode())
    assert upload.data is not None, upload.error
    assert upload.notes
    assert set(upload.data.get_column("Result")) <= {0, 1}


def test_unreadable_formats_explain_the_missing_extra(monkeypatch):
    def needs_duckdb(*_args, **_kwargs):
        msg = "No module named 'duckdb'"
        raise ModuleNotFoundError(msg, name="duckdb")

    monkeypatch.setattr(ctl.pa_io, "read", needs_duckdb)
    upload = ctl.read_upload("session.duckdb", b"")
    assert not upload.ok
    assert upload.error is not None
    assert "duckdb" in upload.error
    assert "psychoanalyze[io]" in upload.error


def test_several_uploads_keep_blocks_apart():
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=2, seed=0)
    up = ctl.read_upload("a.csv", sim.trials.write_csv().encode())
    combined = ctl.combine([("a.csv", up), ("b.csv", up)])
    assert combined is not None
    assert combined.get_column("Block").n_unique() == 4
    assert set(combined.get_column("Source")) == {"a.csv", "b.csv"}
    assert ctl.combine([("x.csv", ctl.Upload(error="bad"))]) is None
    # Each fitted block names the file it came from.
    for method in ("mle", "grid"):
        table = ctl.block_table(ctl.fit(combined, method=method).params)
        assert table.get_column("Source").to_list() == ["a.csv"] * 2 + ["b.csv"] * 2


@pytest.mark.parametrize("method", ["mle", "grid"])
def test_fit_methods_share_one_shape(method, trials):
    fitted = ctl.fit(trials, method=method, gamma=0.0, lam=None)
    assert {"x0", "x0_ci_low", "x0_ci_high", "k", "lambda"} <= set(
        fitted.params.columns
    )
    assert fitted.params.height == 4
    assert (fitted.band is not None) == (method == "grid")
    table = ctl.block_table(fitted.params)
    assert table.columns[:3] == ["Block", "x₀", "x₀ 95% interval"]
    assert table.get_column("Block").to_list() == ["A · 0", "A · 1", "B · 0", "B · 1"]


def test_block_selection_filters_tables(trials):
    fitted = ctl.fit(trials)
    table = ctl.block_table(fitted.params)
    chosen = ctl.selected_blocks(table.head(2))
    assert chosen == ["A · 0", "A · 1"]
    assert ctl.selected_blocks(table.clear()) == []
    selected, everything = ctl.only(fitted.params, chosen), ctl.only(fitted.params, [])
    assert selected is not None
    assert everything is not None
    assert (selected.height, everything.height) == (2, 4)
    assert ctl.only(None, chosen) is None
    # Trials follow the selection too, without the labels used to match them.
    chosen_trials = ctl.only(trials, chosen)
    assert chosen_trials is not None
    assert chosen_trials.columns == trials.columns
    assert chosen_trials.height == trials.filter(pl.col("Subject") == "A").height
    chart = pa.plot.psychometric(fit=fitted.result, blocks=chosen).to_dict()
    rows = [
        row for data in chart["datasets"].values() for row in data if "Series" in row
    ]
    assert {row["Series"] for row in rows} == set(chosen)


def test_block_table_shows_the_truth():
    sim = ctl.simulate(ctl.PRESETS["Standard (yes–no)"].values(), n_blocks=2, seed=2)
    fitted = ctl.fit(sim.trials)
    table = ctl.block_table(fitted.params, sim.truth)
    assert table.get_column("true x₀").to_list() == sim.truth.get_column("x0").to_list()


@pytest.mark.parametrize("fmt", list(ctl.DATA_FORMATS.values()))
def test_data_exports(fmt, trials):
    if fmt == "duckdb":
        pytest.importorskip("duckdb")
        pytest.importorskip("pyarrow")
    points = ctl.summarize(trials)
    export = ctl.export_tables(
        {"trials": trials, "points": points}, fmt, zip_single=True
    )
    assert export.filename == ctl.export_name(fmt)
    assert export.data
    if fmt == "duckdb":
        tables = pa.data.io.read_tables(export.data, filename=export.filename)
        assert set(tables) == {"trials", "points"}
    else:
        names = zipfile.ZipFile(io.BytesIO(export.data)).namelist()
        assert names == [f"trials.{fmt}", f"points.{fmt}"]
    single = ctl.export_tables({"points": points}, fmt)
    assert single.filename in {f"points.{fmt}", "psychoanalyze.duckdb"}


def test_chart_exports(trials):
    pytest.importorskip("vl_convert")
    chart = pa.plot.psychometric(trials)
    for fmt in ctl.CHART_FORMATS.values():
        export = ctl.export_chart(chart, fmt)
        assert export.filename == f"psychometric.{fmt}"
        assert export.data
    # A chart that fills its container is exported at a fixed, readable width.
    fills = pa.plot.psychometric(trials, width="container")
    svg = ctl.export_chart(fills, "svg", width=640).data.decode()
    size = re.search(r'<svg[^>]*\swidth="([\d.]+)"', svg)
    assert size is not None
    assert float(size.group(1)) > 640


def test_prior_curves_and_replay(trials):
    curves = ctl.prior_curves(trials, gamma=0.0, lam=pa.bayes.Beta(1, 19), n_draws=10)
    assert curves.height == 10 * 80
    assert curves.get_column("psi").is_between(0, 1).all()
    block = trials.filter(pl.col("Subject") == "A", pl.col("Block") == 0)
    early = ctl.replay(block, 5)
    late = ctl.replay(block, 10_000)
    assert early.points.get_column("n trials").sum() == 5
    assert late.trial["Trial"] == block.height - 1
    assert late.estimate["x0_sd"] < early.estimate["x0_sd"]
    assert {"psi", "lower", "upper"} <= set(late.curve.columns)


def test_online_sessions_replay_exactly():
    session = ctl.Session(ctl.Settings(procedure="staircase", low=-2, high=2, step=0.5))
    first = session.next_intensity()
    session = session.record(True).record(True).record(True)
    assert session.responses[0] == (first, True)
    assert session.next_intensity() == first - 0.5
    undone = session.undo()
    assert len(undone.responses) == 2
    assert undone.next_intensity() == first
    trials = session.trials()
    assert trials.get_column("Result").to_list() == [1, 1, 1]
    assert session.restart().responses == ()


def test_online_sessions_stop():
    session = ctl.Session(ctl.Settings(procedure="psi", max_trials=3))
    for detected in (True, False, True, True):
        session = session.record(detected)
    assert session.finished
    assert len(session.responses) == 3
    stats = dict(ctl.estimate_stats(session.estimate()))
    assert set(stats) == {"Threshold x₀", "Slope k"}
    assert "±" in stats["Threshold x₀"]
    assert ctl.describe_estimate(
        {"threshold": 1.5, "target": 0.79, "reversals": 4.0}
    ) == ("Threshold 1.5, Target P(yes) 0.79, Reversals 4")


def test_example_data_helpers():
    sessions = ctl.example_sessions("U", "Amp")
    busiest = ctl.busiest_session("U", "Amp")
    assert busiest in sessions
    points = ctl.example_points("U", "Amp", sessions[busiest])
    assert points.get_column("Block").n_unique() == int(
        busiest.split(" · ")[1].split()[0]
    )
    fits = ctl.fit_example(ctl.example_points("Z"), chunk=10)
    assert fits.get_column("converged").all()
    assert ctl.with_days(fits).get_column("Days").null_count() == 0
    sd_sessions = ctl.strength_duration_sessions("U")
    assert sd_sessions
    assert all(len(value) == 3 for value in sd_sessions.values())


def test_contract_and_equations():
    table = ctl.contract("trials")
    assert {"Intensity", "Result"} <= set(table.get_column("Column"))
    assert table.filter(pl.col("Column") == "Intensity").get_column("Required").item()
    titles = ctl.schema_titles()
    assert set(titles.values()) == set(pa.schemas.SCHEMAS)
    assert "Just-noticeable differences" in titles
    assert (
        ctl.equation("logistic") == r"\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x)"
    )
    assert "x_0" in ctl.equation("weibull", expanded=True)


def test_methods_and_installs():
    assert "Maximum likelihood" in ctl.methods()
    assert ("Bayesian · hierarchical (PyMC)" in ctl.methods()) == ctl.installed("pymc")
    assert asyncio.run(ctl.ensure("polars"))
    assert not asyncio.run(ctl.ensure("surely_not_a_module"))


@pytest.mark.app
def test_cli_launches_marimo(monkeypatch):
    pytest.importorskip("marimo")
    calls = []
    monkeypatch.setattr(subprocess, "call", lambda command: calls.append(command) or 0)
    result = CliRunner().invoke(cli, ["app", "--port", "2799", "--headless"])
    assert result.exit_code == 0, result.output
    (command,) = calls
    assert command[:4] == [sys.executable, "-m", "marimo", "run"]
    assert command[4] == str(APP_PATH)
    assert command[-3:] == ["--port", "2799", "--headless"]


@pytest.mark.app
def test_notebook_passes_marimo_check():
    pytest.importorskip("marimo")
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "marimo", "check", str(APP_PATH)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.app
def test_notebook_runs_headless():
    pytest.importorskip("marimo")
    from psychoanalyze.dashboard.app import app

    _, defs = app.run()
    assert defs["dataset"].n_blocks == 3
    assert defs["fitted"] is not None
    assert defs["fit_message"] is None
    assert defs["psychometric_chart"].to_dict()
    # Online sessions fix the rates, as the procedure assumes, so each response
    # updates quickly; batch analyses estimate them.
    assert defs["online_free"].value == {"gamma": False, "lam": False}
    assert defs["batch_free"].value == {"gamma": True, "lam": True}
    for panel in (
        "input_panel",
        "center_panel",
        "output_panel",
        "bayes_panel",
        "adaptive_panel",
        "links_panel",
        "weber_panel",
        "sd_panel",
        "time_panel",
        "contract_panel",
        "about_panel",
    ):
        assert defs[panel] is not None, panel
