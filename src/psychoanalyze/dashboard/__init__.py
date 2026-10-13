"""The interactive dashboard, a [marimo](https://marimo.io) notebook.

Run it locally with `psychoanalyze app` (or `marimo run` on
[`APP_PATH`][psychoanalyze.dashboard.APP_PATH]). The same notebook is exported
to WebAssembly for the website, where it runs entirely in the browser;
`scripts/export_dashboard.py` builds that export.

The notebook stays thin: its building blocks live in
[`psychoanalyze.dashboard.controls`][psychoanalyze.dashboard.controls], where
they are tested like the rest of the library.
"""

from pathlib import Path

APP_PATH = Path(__file__).with_name("app.py")
"""Location of the dashboard notebook."""

__all__ = ["APP_PATH"]
