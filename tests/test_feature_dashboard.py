"""Steps for features/dashboard.feature."""

import io
import zipfile

import polars as pl
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

import psychoanalyze as pa
from psychoanalyze.dashboard import controls as ctl

scenarios("dashboard.feature")


def _bytes(frame: pl.DataFrame, fmt: str) -> bytes:
    buffer = io.BytesIO()
    if fmt == "parquet":
        frame.write_parquet(buffer)
    else:
        frame.write_csv(buffer)
    return buffer.getvalue()


@when("the dashboard runs with its default settings")
def run_dashboard(ctx):
    pytest.importorskip("marimo")
    from psychoanalyze.dashboard.app import app

    _, ctx["defs"] = app.run()


@then(parsers.parse("it should show a simulated dataset with {blocks:d} blocks"))
def default_dataset(ctx, blocks):
    dataset = ctx["defs"]["dataset"]
    assert dataset.truth is not None
    assert dataset.n_blocks == blocks


@then("every block should be fitted")
def default_fit(ctx):
    fitted = ctx["defs"]["fitted"]
    assert fitted is not None
    assert fitted.params["converged"].all()


@then("the psychometric plot should be drawn")
def default_plot(ctx):
    assert ctx["defs"]["psychometric_chart"].to_dict()["layer"]


@given(
    parsers.parse(
        'I have trial data with columns "Subject", "Block", "Intensity", "Result"'
    )
)
def upload_trials(ctx):
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=2, subjects=2, seed=21)
    ctx["frame"] = sim.trials.select("Subject", "Block", "Intensity", "Result")


@given(parsers.parse('I have trial data missing the "{column}" column'))
def missing_column(ctx, column):
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, seed=22)
    ctx["frame"] = sim.trials.drop(column)


@given("trials coded 0 to 3 for misses, hits, false alarms, and correct rejections")
def coded(ctx):
    ctx["frame"] = pl.DataFrame(
        {
            "Block": [0] * 6,
            "Intensity": [10.0, 20.0, 30.0, 40.0, 5.0, 5.0],
            "Result": [0, 1, 1, 1, 2, 3],
        }
    )


@when(parsers.parse('I upload the dataset in "{fmt}" format'))
def upload(ctx, fmt):
    ctx["upload"] = ctl.read_upload(f"data.{fmt}", _bytes(ctx["frame"], fmt))


@then("the dataset should be accepted")
def accepted(ctx):
    assert ctx["upload"].ok, ctx["upload"].error


@then("trials should be available for analysis")
def analysable(ctx):
    fit = pa.fit(ctx["upload"].data)
    assert fit.params.height == 4


@then("I should see a schema validation error")
def schema_error(ctx):
    assert not ctx["upload"].ok
    assert ctx["upload"].error.startswith("Invalid trials data")


@then(parsers.parse('the error should list "{column}" as required'))
def lists_missing(ctx, column):
    assert ctx["upload"].missing == (column,)
    assert f"missing required column '{column}'" in ctx["upload"].error


@given("two files of trials with blocks numbered from 0")
def two_files(ctx):
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=2, seed=23)
    data = sim.trials.write_csv().encode()
    ctx["uploads"] = [
        (name, ctl.read_upload(name, data)) for name in ("a.csv", "b.csv")
    ]


@when("I upload both files")
def upload_both(ctx):
    ctx["combined"] = ctl.combine(ctx["uploads"])


@then("their blocks should be kept apart")
def apart(ctx):
    assert ctx["combined"]["Block"].n_unique() == 4


@then("each block should name the file it came from")
def sources(ctx):
    per_block = ctx["combined"].group_by("Block").agg(pl.col("Source").n_unique())
    assert (per_block["Source"] == 1).all()
    assert set(ctx["combined"]["Source"]) == {"a.csv", "b.csv"}
    # The block table the dashboard shows names each fitted block's file.
    table = ctl.block_table(ctl.fit(ctx["combined"]).params)
    assert table["Source"].to_list() == ["a.csv", "a.csv", "b.csv", "b.csv"]


@then("false alarms should count as yes responses at intensity 0")
def false_alarms(ctx):
    data = ctx["upload"].data
    catch = data.filter(pl.col("Catch"))
    assert catch["Intensity"].to_list() == [0.0, 0.0]
    assert catch["Result"].to_list() == [1, 0]


@then("I should be told how the codes were read")
def notes(ctx):
    assert any("0–3" in note for note in ctx["upload"].notes)


@given(parsers.parse('the "{name}" preset'))
def preset(ctx, name):
    ctx["preset"] = ctl.PRESETS[name]


@when(parsers.parse("I simulate {blocks:d} blocks with {trials:d} trials each"))
def simulate(ctx, blocks, trials):
    p = ctx["preset"]
    sim = ctl.simulate(
        p.values(), link=p.link, n_blocks=blocks, trials_per_block=trials, seed=24
    )
    ctx["trials"] = sim.trials
    rates = {name: None if name in p.free else getattr(p, name) for name in ctl.RATES}
    ctx["fitted"] = ctl.fit(sim.trials, link=p.link, **rates)


@then(
    parsers.parse('I should get trial data with columns "Intensity", "Result", "Block"')
)
def trial_columns(ctx):
    assert {"Intensity", "Result", "Block"} <= set(ctx["trials"].columns)


@then(parsers.parse("the guess rate should be held fixed at {value:g} in the fit"))
def fixed_guess(ctx, value):
    assert (ctx["fitted"].params["gamma"] == value).all()


@given(parsers.parse('the link function is "{label}"'))
def link_function(ctx, label):
    ctx["link"] = ctl.LINKS[label]


@when("I show F(x)")
def show(ctx):
    ctx["equation"] = ctl.equation(ctx["link"], expanded=True)


@when("I hide F(x)")
def hide(ctx):
    ctx["equation"] = ctl.equation(ctx["link"], expanded=False)


@then("the equation should include the Weibull function")
def weibull_shown(ctx):
    assert r"(x / x_0)^{k}" in ctx["equation"]


@then("the equation should show only psi(x)")
def psi_only(ctx):
    assert ctx["equation"] == r"\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x)"


@given(parsers.parse('the "{name}" parameter is locked at {value:g}'))
def locked(ctx, name, value):
    ctx["current"] = {"x0": 1.0, "k": 1.0, "gamma": 0.0, "lam": 0.0, name: value}
    ctx["locked"] = {name}


@when(parsers.parse('I apply the "{name}" preset'))
def apply(ctx, name):
    ctx["preset"] = ctl.PRESETS[name]
    ctx["values"] = ctl.apply_preset(ctx["current"], ctx["preset"], ctx["locked"])


@then(parsers.parse('the "{name}" value should remain {value:g}'))
def remains(ctx, name, value):
    assert ctx["values"][name] == value


@then(parsers.parse('the "{name}" value should take the preset\'s value'))
def takes_preset(ctx, name):
    assert ctx["values"][name] == getattr(ctx["preset"], name)


@given(parsers.parse("I have fitted psychometric curves for {blocks:d} blocks"))
def fitted_curves(ctx, blocks):
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=blocks, seed=25)
    ctx["trials"] = sim.trials
    ctx["fitted"] = ctl.fit(sim.trials)


@given(
    parsers.parse(
        "I have fitted psychometric curves for {blocks:d} blocks with the Bayesian grid"
    )
)
def fitted_grid(ctx, blocks):
    sim = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=blocks, seed=26)
    ctx["trials"] = sim.trials
    ctx["fitted"] = ctl.fit(sim.trials, method="grid")


@when(parsers.parse("I select {count:d} blocks in the output panel"))
def select(ctx, count):
    table = ctl.block_table(ctx["fitted"].params)
    ctx["chosen"] = ctl.selected_blocks(table.head(count))


@then("only the selected blocks should be in the plot")
def plot_selection(ctx):
    spec = pa.plot.psychometric(
        fit=ctx["fitted"].result, blocks=ctx["chosen"]
    ).to_dict()
    rows = [
        row for data in spec["datasets"].values() for row in data if "Series" in row
    ]
    assert {row["Series"] for row in rows} == set(ctx["chosen"])


@then("only the selected blocks should be in the downloads")
def download_selection(ctx):
    tables = {
        "trials": ctl.only(ctx["trials"], ctx["chosen"]),
        "points": ctl.only(ctl.summarize(ctx["trials"]), ctx["chosen"]),
        "blocks": ctl.only(ctx["fitted"].params, ctx["chosen"]),
    }
    export = ctl.export_tables(tables, "csv", zip_single=True)
    archive = zipfile.ZipFile(io.BytesIO(export.data))
    blocks = pl.read_csv(archive.read("blocks.csv"))
    assert blocks.height == len(ctx["chosen"])
    trials = pl.read_csv(archive.read("trials.csv"))
    assert trials["Block"].n_unique() == len(ctx["chosen"])


@when(parsers.parse('I export the data as "{label}"'))
def export_data(ctx, label):
    fmt = ctl.DATA_FORMATS[label]
    if fmt == "duckdb":
        pytest.importorskip("duckdb")
        pytest.importorskip("pyarrow")
    tables = {
        "trials": ctx["trials"],
        "points": ctl.summarize(ctx["trials"]),
        "blocks": ctx["fitted"].params,
    }
    ctx["export"] = ctl.export_tables(tables, fmt, zip_single=True)
    ctx["fmt"] = fmt


@then(
    parsers.parse(
        'I should get a "{extension}" file holding the trials, points, and blocks'
    )
)
def holds_tables(ctx, extension):
    export = ctx["export"]
    assert export.filename.endswith(f".{extension}")
    if extension == "zip":
        names = zipfile.ZipFile(io.BytesIO(export.data)).namelist()
        assert names == [
            f"{name}.{ctx['fmt']}" for name in ("trials", "points", "blocks")
        ]
    else:
        tables = pa.data.io.read_tables(export.data, filename=export.filename)
        assert set(tables) == {"trials", "points", "blocks"}


@when(parsers.parse('I export the plot as "{label}"'))
def export_plot(ctx, label):
    pytest.importorskip("vl_convert")
    chart = pa.plot.psychometric(fit=ctx["fitted"].result)
    ctx["export"] = ctl.export_chart(chart, ctl.CHART_FORMATS[label])


@then(parsers.parse('I should get a "{extension}" file'))
def chart_file(ctx, extension):
    export = ctx["export"]
    assert export.filename.endswith(f".{extension}")
    signatures = {"svg": b"<svg", "png": b"\x89PNG", "pdf": b"%PDF"}
    assert export.data.startswith(signatures[extension])


@when("I render the psychometric plot")
def render(ctx):
    ctx["spec"] = pa.plot.psychometric(fit=ctx["fitted"].result).to_dict()


@then("a credible band should appear around each fitted curve")
def credible_band(ctx):
    areas = [layer for layer in ctx["spec"]["layer"] if layer["mark"]["type"] == "area"]
    assert len(areas) == 1
    rows = ctx["spec"]["datasets"][areas[0]["data"]["name"]]
    assert {row["Series"] for row in rows} == {"0", "1", "2", "3"}


@then("the credible band should represent a 90% interval")
def ninety(ctx):
    area = next(
        layer for layer in ctx["spec"]["layer"] if layer["mark"]["type"] == "area"
    )
    rows = ctx["spec"]["datasets"][area["data"]["name"]]
    expected = ctx["fitted"].result.curves(prob=0.9)
    assert [row["upper"] for row in rows] == pytest.approx(expected["upper"].to_list())


@then("I should be able to zoom and pan the plot")
def zoom(ctx):
    params = ctx["spec"].get("params", [])
    assert any(param.get("bind") == "scales" for param in params)


@then("hovering a point should show its values")
def hover(ctx):
    points = next(
        layer for layer in ctx["spec"]["layer"] if layer["mark"]["type"] == "circle"
    )
    fields = {tip["field"] for tip in points["encoding"]["tooltip"]}
    assert {"Intensity", "Hit Rate", "n trials"} <= fields


@given("I have a dataset and sampler settings")
def cache_dataset(ctx, tmp_path):
    pytest.importorskip("pymc")
    ctx["trials"] = pa.simulate({"x0": 0.0, "k": 2.0}, n_blocks=2, seed=27).trials
    ctx["cache"] = ctl.fit_cache(tmp_path / "cache")
    ctx["settings"] = {"draws": 100, "tune": 100, "chains": 1, "seed": 2}


@when("I run a Bayesian fit")
@when("I run the same Bayesian fit again")
def run_cached(ctx):
    ctx["result"], ctx["from_cache"] = ctx["cache"].fit(
        ctx["trials"], **ctx["settings"]
    )


@then("fit artifacts should be cached locally")
def cached(ctx):
    assert not ctx["from_cache"]
    assert list(ctx["cache"].directory.glob("fit-*.nc"))


@then("cached artifacts should be reused")
def reused(ctx):
    assert ctx["from_cache"]
