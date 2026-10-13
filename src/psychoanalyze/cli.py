"""Command-line interface for PsychoAnalyze."""

import typer

import psychoanalyze

app = typer.Typer(
    name="psychoanalyze",
    help="Interactive data simulation and analysis for psychophysics.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """Interactive data simulation and analysis for psychophysics."""


@app.command()
def version() -> None:
    """Print the installed PsychoAnalyze version."""
    typer.echo(psychoanalyze.__version__)
