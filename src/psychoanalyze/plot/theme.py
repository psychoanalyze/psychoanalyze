"""Chart styling: a validated categorical palette and an optional Altair theme.

The categorical palette is assigned in fixed order and was checked for
color-vision-deficiency separation; the first three slots stay distinguishable
even when every pair is on screen (scatter plots). Colors follow the entity, not
its rank: pass a stable `domain` so filtering never repaints the remaining
series.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import altair as alt
import polars as pl

if TYPE_CHECKING:
    from collections.abc import Sequence

PALETTE: tuple[str, ...] = (
    "#2a78d6",  # blue
    "#eb6834",  # orange
    "#1baf7a",  # aqua
    "#eda100",  # yellow
    "#e87ba4",  # magenta
    "#008300",  # green
    "#4a3aa7",  # violet
    "#e34948",  # red
)
"""Categorical series colors, in assignment order."""

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'

LINE_WIDTH = 2
POINT_SIZE = 70
BAND_OPACITY = 0.15

THEME_NAME = "psychoanalyze"


def clean(df: pl.DataFrame) -> pl.DataFrame:
    """Replace NaN and infinities with null so chart data serializes to valid JSON."""
    floats = [name for name, dtype in df.schema.items() if dtype.is_float()]
    if not floats:
        return df
    return df.with_columns(
        pl.when(pl.col(name).is_finite()).then(pl.col(name)).otherwise(None).alias(name)
        for name in floats
    )


def color_scale(domain: Sequence[Any] | None = None) -> alt.Scale:
    """Categorical color scale over a stable domain."""
    if domain is None:
        return alt.Scale(range=list(PALETTE))
    return alt.Scale(domain=list(domain), range=list(PALETTE))


def _config() -> dict[str, Any]:
    axis = {
        "domainColor": AXIS,
        "gridColor": GRID,
        "gridWidth": 1,
        "tickColor": AXIS,
        "labelColor": INK_SECONDARY,
        "titleColor": INK_SECONDARY,
        "labelFont": FONT,
        "titleFont": FONT,
        "titleFontWeight": "normal",
        "labelFontSize": 11,
        "titleFontSize": 12,
    }
    return {
        "background": SURFACE,
        "font": FONT,
        "view": {"stroke": None},
        "axis": axis,
        "legend": {
            "labelColor": INK_SECONDARY,
            "titleColor": INK_SECONDARY,
            "labelFont": FONT,
            "titleFont": FONT,
            "titleFontWeight": "normal",
        },
        "title": {"color": INK, "font": FONT, "fontSize": 14, "anchor": "start"},
        "range": {"category": list(PALETTE)},
        "line": {
            "strokeWidth": LINE_WIDTH,
            "strokeCap": "round",
            "strokeJoin": "round",
        },
        "point": {"size": POINT_SIZE, "filled": True},
        "circle": {"size": POINT_SIZE},
    }


@alt.theme.register(THEME_NAME, enable=False)
def _theme() -> alt.theme.ThemeConfig:
    config: Any = _config()
    return alt.theme.ThemeConfig(config=config)


def use_theme() -> None:
    """Enable the PsychoAnalyze Altair theme for all charts in this session."""
    alt.theme.enable(THEME_NAME)
