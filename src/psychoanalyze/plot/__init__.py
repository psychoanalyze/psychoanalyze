"""Altair charts for psychophysics.

All functions return Altair charts that render in notebooks, marimo, and the
dashboard, and export with [`save`][psychoanalyze.plot.export.save].

- [`psychometric`][psychoanalyze.plot.core.psychometric]: points, fitted curves,
  thresholds, and credible bands, with linear/log/z-score axes.
- [`link_functions`][psychoanalyze.plot.core.link_functions]: sigmoid shapes.
- [`residuals`][psychoanalyze.plot.core.residuals],
  [`recovery`][psychoanalyze.plot.core.recovery],
  [`ecdf`][psychoanalyze.plot.core.ecdf]: diagnostics.
- [`staircase`][psychoanalyze.plot.adaptive.staircase],
  [`convergence`][psychoanalyze.plot.adaptive.convergence]: adaptive runs.
- [`weber`][psychoanalyze.plot.analysis.weber],
  [`strength_duration`][psychoanalyze.plot.analysis.strength_duration],
  [`thresholds_over_time`][psychoanalyze.plot.analysis.thresholds_over_time]:
  threshold analyses.
- [`bayes`][psychoanalyze.plot.bayes]: prior and posterior predictive checks,
  posterior densities, traces, forest and shrinkage plots, and model
  comparison for the Bayesian workflow.
"""

from psychoanalyze.plot import bayes
from psychoanalyze.plot.adaptive import convergence, staircase
from psychoanalyze.plot.analysis import strength_duration, thresholds_over_time, weber
from psychoanalyze.plot.core import (
    default_color,
    ecdf,
    link_functions,
    psychometric,
    recovery,
    residuals,
)
from psychoanalyze.plot.export import save, to_bytes
from psychoanalyze.plot.theme import PALETTE, color_scale, use_theme

__all__ = [
    "PALETTE",
    "bayes",
    "color_scale",
    "convergence",
    "default_color",
    "ecdf",
    "link_functions",
    "psychometric",
    "recovery",
    "residuals",
    "save",
    "staircase",
    "strength_duration",
    "thresholds_over_time",
    "to_bytes",
    "use_theme",
    "weber",
]
