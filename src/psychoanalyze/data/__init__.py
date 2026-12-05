"""Data-hierarchy utilities: trials → points → blocks → sessions.

Submodules:

- [`trials`][psychoanalyze.data.trials]: validation, outcome decoding, block ids,
  and signal-detection measures.
- [`points`][psychoanalyze.data.points]: aggregation by stimulus level with
  binomial confidence intervals.
- [`blocks`][psychoanalyze.data.blocks]: block labels, summaries, and
  parameter-recovery tables.
- [`sessions`][psychoanalyze.data.sessions]: days since a reference date and
  longitudinal summaries.
- [`views`][psychoanalyze.data.views]: raw, log, and z-scored views of a column.
- [`io`][psychoanalyze.data.io]: reading and writing CSV, Parquet, JSON, ZIP,
  and DuckDB.
- [`psychopy`][psychoanalyze.data.psychopy]: trials from PsychoPy's
  trial-by-trial exports.
- [`detection`][psychoanalyze.data.detection]: yes/no detection trials and
  binomial cells with catch trials for hierarchical pooling studies.
"""

from psychoanalyze.data import (
    blocks,
    detection,
    io,
    points,
    psychopy,
    sessions,
    trials,
    views,
)

__all__ = [
    "blocks",
    "detection",
    "io",
    "points",
    "psychopy",
    "sessions",
    "trials",
    "views",
]
