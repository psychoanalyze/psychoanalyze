import json

import numpy as np
import polars as pl
import pytest

import psychoanalyze as pa


def layers(chart):
    spec = chart.to_dict()
    return spec, [
        layer["mark"]["type"] if isinstance(layer["mark"], dict) else layer["mark"]
        for layer in spec["layer"]
    ]


def test_psychometric_plot_layers_and_axes(trials):
    result = pa.fit(trials)
    spec, marks = layers(pa.plot.psychometric(fit=result))
    assert marks == ["line", "rule", "rule", "circle"]
    points = spec["layer"][-1]["encoding"]
    assert points["y"]["title"] == "Hit Rate"
    assert points["y"]["scale"]["domain"] == [0, 1]
    assert points["color"]["field"] == "Subject"
    params = spec.get("params", []) + spec["layer"][-1].get("params", [])
    assert any(p.get("bind") == "legend" for p in params)


def test_band_and_log_axis(trials):
    result = pa.fit(trials)
    x = np.linspace(0.1, 2.0, 20)
    band = pl.DataFrame(
        {"Intensity": x, "lower": np.full(20, 0.2), "upper": np.full(20, 0.6)}
    )
    spec, marks = layers(pa.plot.psychometric(fit=result, band=band, x_scale="log"))
    assert marks[0] == "area"
    assert spec["layer"][1]["encoding"]["x"]["scale"]["type"] == "log"


def test_z_units_transform_every_layer(trials):
    result = pa.fit(trials)
    spec = pa.plot.psychometric(fit=result, units="z").to_dict()
    assert spec["layer"][0]["encoding"]["x"]["title"] == "Intensity (z-score)"
    point_data = spec["datasets"][spec["layer"][-1]["data"]["name"]]
    xs = np.array([row["Intensity"] for row in point_data])
    assert xs.mean() == pytest.approx(0.0, abs=1e-9)


def test_points_only_and_single_series(small_trials):
    one = small_trials.filter(pl.col("Block") == 0)
    spec, marks = layers(pa.plot.psychometric(one))
    assert marks == ["rule", "circle"]
    assert spec["layer"][-1]["encoding"]["color"] == {"value": pa.plot.PALETTE[0]}


def test_psychometric_requires_data():
    with pytest.raises(ValueError, match="pass points"):
        pa.plot.psychometric()


def test_nan_values_serialize_as_null(simulation):
    result = pa.fit(simulation.trials, lam="free")
    table = pa.data.blocks.recovery(result.params, simulation.truth)
    text = pa.plot.recovery(table).to_json()
    assert "NaN" not in text
    json.loads(text)


@pytest.mark.parametrize("fmt", ["svg", "png", "pdf", "html", "json"])
def test_export_formats(trials, fmt, tmp_path):
    pytest.importorskip("vl_convert")
    chart = pa.plot.psychometric(fit=pa.fit(trials))
    data = pa.plot.to_bytes(chart, fmt)
    assert len(data) > 100
    path = pa.plot.save(chart, tmp_path / f"figure.{fmt}")
    assert path.read_bytes()[:4] == data[:4]


def test_save_rejects_unknown_extensions(trials, tmp_path):
    with pytest.raises(ValueError, match="cannot infer"):
        pa.plot.save(pa.plot.psychometric(trials), tmp_path / "figure.bmp")


def test_adaptive_and_diagnostic_charts(simulation):
    stair = pa.adaptive.Staircase.transformed(start=2.0, step=0.5, max_trials=30)
    history = pa.adaptive.run(stair, pa.Psychometric(), seed=0)
    assert (
        len(pa.plot.staircase(history, threshold=stair.threshold()).to_dict()["layer"])
        == 4
    )
    psi = pa.adaptive.PsiMethod(levels=np.linspace(-2, 2, 11), max_trials=20)
    run = pa.adaptive.run(psi, pa.Psychometric(), seed=0)
    assert len(pa.plot.convergence(run, truth=0.0).to_dict()["layer"]) == 3
    assert pa.plot.residuals(pa.fit(simulation.trials)).to_dict()["layer"]
    assert (
        pa.plot.link_functions(["logit", "weibull"]).to_dict()["mark"]["type"] == "line"
    )


def test_theme_registration():
    import altair as alt

    pa.plot.use_theme()
    try:
        assert alt.theme.active == "psychoanalyze"
    finally:
        alt.theme.enable("default")
