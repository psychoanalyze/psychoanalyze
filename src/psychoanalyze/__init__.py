"""PsychoAnalyze: interactive data simulation and analysis for psychophysics."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("psychoanalyze")
except PackageNotFoundError:  # pragma: no cover - running from a source tree
    __version__ = "0.0.0"

__all__ = ["__version__"]
