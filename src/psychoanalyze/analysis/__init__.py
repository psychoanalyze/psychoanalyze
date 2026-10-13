"""Analyses built on fitted thresholds.

- [`weber`][psychoanalyze.analysis.weber]: discrimination thresholds against
  standard intensity (Weber's law and its near-miss power law).
- [`strength_duration`][psychoanalyze.analysis.strength_duration]: threshold
  current against pulse width (Weiss and Lapicque models).
- [`longitudinal`][psychoanalyze.analysis.longitudinal]: thresholds over time
  since an intervention.
"""

from psychoanalyze.analysis import longitudinal, strength_duration, weber

__all__ = ["longitudinal", "strength_duration", "weber"]
