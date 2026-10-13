import polars as pl
import pytest
from typer.testing import CliRunner

import psychoanalyze
from psychoanalyze.cli import app

runner = CliRunner()


@pytest.fixture
def trials_file(tmp_path, trials):
    path = tmp_path / "trials.csv"
    trials.write_csv(path)
    return path


def test_version_prints_installed_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == psychoanalyze.__version__


def test_simulate_writes_trials_and_truth(tmp_path):
    out, truth = tmp_path / "sim.parquet", tmp_path / "truth.csv"
    result = runner.invoke(
        app,
        [
            "simulate",
            "--x0",
            "2",
            "--k",
            "3",
            "--blocks",
            "2",
            "--seed",
            "1",
            "-o",
            str(out),
            "--truth",
            str(truth),
        ],
    )
    assert result.exit_code == 0, result.output
    assert pl.read_parquet(out).get_column("Block").n_unique() == 2
    assert pl.read_csv(truth).height == 2


def test_validate_reports_success_and_failure(tmp_path, trials_file):
    assert runner.invoke(app, ["validate", str(trials_file)]).exit_code == 0
    bad = tmp_path / "bad.csv"
    pl.DataFrame({"Block": [1], "Result": [2]}).write_csv(bad)
    result = runner.invoke(app, ["validate", str(bad)])
    assert result.exit_code == 1
    assert "Intensity" in result.output


def test_unreadable_file_exits_with_usage_error(tmp_path):
    result = runner.invoke(app, ["points", str(tmp_path / "missing.csv")])
    assert result.exit_code == 2


def test_points_and_fit(tmp_path, trials_file):
    points = tmp_path / "points.csv"
    assert (
        runner.invoke(app, ["points", str(trials_file), "-o", str(points)]).exit_code
        == 0
    )
    fits, figure = tmp_path / "fits.json", tmp_path / "fit.html"
    result = runner.invoke(
        app,
        ["fit", str(points), "--lam", "free", "-o", str(fits), "--plot", str(figure)],
    )
    assert result.exit_code == 0, result.output
    assert psychoanalyze.read(fits).height == 4
    assert figure.read_text().startswith("<!DOCTYPE html>")


def test_fit_several_files_adds_a_source_column(tmp_path, trials_file):
    second = tmp_path / "second.csv"
    second.write_bytes(trials_file.read_bytes())
    out = tmp_path / "fits.csv"
    result = runner.invoke(
        app, ["fit", str(trials_file), str(second), "--ci", "none", "-o", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert pl.read_csv(out).get_column("Source").n_unique() == 2


def test_compare_and_plot(tmp_path, trials_file):
    result = runner.invoke(
        app, ["compare", str(trials_file), "--links", "logit,probit"]
    )
    assert result.exit_code == 0, result.output
    assert "logistic" in result.output
    figure = tmp_path / "plot.json"
    assert (
        runner.invoke(app, ["plot", str(trials_file), "-o", str(figure)]).exit_code == 0
    )
    assert figure.exists()


@pytest.mark.parametrize("method", ["psi", "staircase", "weighted"])
def test_adaptive_runs(tmp_path, method):
    out = tmp_path / f"{method}.csv"
    result = runner.invoke(
        app,
        [
            "adaptive",
            "--method",
            method,
            "--trials",
            "25",
            "--seed",
            "1",
            "-o",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    assert pl.read_csv(out).height == 25


def test_datasets_list_and_export(tmp_path):
    listing = runner.invoke(app, ["datasets", "list"])
    assert listing.exit_code == 0
    assert "nerve_cuff_detection" in listing.output
    out = tmp_path / "weber.parquet"
    assert (
        runner.invoke(
            app, ["datasets", "export", "nerve_cuff_weber", "-o", str(out)]
        ).exit_code
        == 0
    )
    assert pl.read_parquet(out).height == 309
    assert runner.invoke(app, ["datasets", "export", "missing"]).exit_code == 2


def test_weber_command(tmp_path):
    data = tmp_path / "jnd.csv"
    pl.DataFrame(
        {
            "Standard": [10.0, 20.0, 40.0, 80.0],
            "threshold": [1.0, 2.1, 3.9, 8.2],
            "Subject": "A",
        }
    ).write_csv(data)
    figure = tmp_path / "weber.json"
    result = runner.invoke(app, ["weber", str(data), "--plot", str(figure)])
    assert result.exit_code == 0, result.output
    assert figure.exists()
    grouped = runner.invoke(
        app, ["weber", str(data), "--by", "Subject", "--model", "linear"]
    )
    assert grouped.exit_code == 0, grouped.output


def test_strength_duration_command(tmp_path):
    data = tmp_path / "sd.csv"
    pw = [50.0, 100.0, 200.0, 400.0]
    pl.DataFrame(
        {"Pulse Width": pw, "threshold": [100 * (1 + 150 / w) for w in pw]}
    ).write_csv(data)
    out = tmp_path / "sd.json"
    result = runner.invoke(app, ["strength-duration", str(data), "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert psychoanalyze.read(out).get_column("τ").item() == pytest.approx(150.0)
    bad = tmp_path / "bad.csv"
    pl.DataFrame({"Pulse Width": [100.0], "threshold": [1.0]}).write_csv(bad)
    assert runner.invoke(app, ["strength-duration", str(bad)]).exit_code == 1
