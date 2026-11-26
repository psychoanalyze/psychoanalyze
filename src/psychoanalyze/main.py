"""Command line interface for the installed PsychoAnalyze package."""

import argparse
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path


def app() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version", help="Print the installed version")
    commands.add_parser("marimo", help="Open the dashboard in the notebook editor")
    commands.add_parser("dash", help="Run the dashboard")
    args = parser.parse_args()
    if args.command == "version":
        print(version("psychoanalyze"))
        return 0
    mode = "edit" if args.command == "marimo" else "run"
    return subprocess.call(
        [sys.executable, "-m", "marimo", mode, Path(__file__).with_name("dashboard.py")]
    )
