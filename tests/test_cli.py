from typer.testing import CliRunner

import psychoanalyze
from psychoanalyze.cli import app

runner = CliRunner()


def test_version_prints_installed_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == psychoanalyze.__version__
