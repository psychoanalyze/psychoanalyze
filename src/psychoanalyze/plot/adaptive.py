"""Plots for adaptive procedures."""

from __future__ import annotations

from typing import TYPE_CHECKING

import altair as alt
import polars as pl

from psychoanalyze.plot.theme import (
    BAND_OPACITY,
    INK_SECONDARY,
    LINE_WIDTH,
    MUTED,
    PALETTE,
    POINT_SIZE,
    SURFACE,
    clean,
)
from psychoanalyze.schemas import INTENSITY, RESULT, TRIAL, as_polars

if TYPE_CHECKING:
    from psychoanalyze.schemas import FrameLike


def staircase(
    trials: FrameLike,
    *,
    threshold: float | None = None,
    log_y: bool = False,
    width: int | str = 520,
    height: int | str = 260,
) -> alt.LayerChart:
    """Intensity track of an adaptive run.

    Filled dots are yes responses, hollow dots no responses; ringed dots mark
    reversals when the history has a `Reversal` column.

    Args:
        trials: Trial history from an adaptive procedure.
        threshold: Optional threshold estimate drawn as a horizontal rule.
        log_y: Use a log intensity axis.
        width: Chart width.
        height: Chart height.
    """
    df = clean(as_polars(trials)).with_columns(
        pl.when(pl.col(RESULT) == 1)
        .then(pl.lit("yes"))
        .otherwise(pl.lit("no"))
        .alias("Response")
    )
    y_scale = alt.Scale(type="log" if log_y else "linear", zero=False)
    y = alt.Y(f"{INTENSITY}:Q", title=INTENSITY, scale=y_scale)
    track = (
        alt.Chart(df)
        .mark_line(interpolate="step-after", strokeWidth=1.5, color=MUTED)
        .encode(x=alt.X(f"{TRIAL}:Q", title="Trial"), y=y)
    )
    dots = (
        alt.Chart(df)
        .mark_point(size=POINT_SIZE, strokeWidth=2, filled=False, opacity=1)
        .encode(
            x=f"{TRIAL}:Q",
            y=y,
            stroke=alt.value(PALETTE[0]),
            fill=alt.Fill(
                "Response:N",
                scale=alt.Scale(domain=["yes", "no"], range=[PALETTE[0], SURFACE]),
                title="Response",
            ),
            tooltip=[
                f"{TRIAL}:Q",
                alt.Tooltip(f"{INTENSITY}:Q", format=".3~g"),
                "Response:N",
            ],
        )
    )
    layers: list[alt.Chart] = [track, dots]
    if "Reversal" in df.columns:
        layers.append(
            alt.Chart(df.filter(pl.col("Reversal")))
            .mark_point(
                size=POINT_SIZE * 3, strokeWidth=1.5, color=PALETTE[1], filled=False
            )
            .encode(
                x=f"{TRIAL}:Q",
                y=y,
                tooltip=[alt.Tooltip(f"{TRIAL}:Q", title="Reversal at")],
            )
        )
    if threshold is not None:
        layers.append(
            alt.Chart(pl.DataFrame({INTENSITY: [threshold]}))
            .mark_rule(color=INK_SECONDARY, strokeWidth=1)
            .encode(
                y=y,
                tooltip=[
                    alt.Tooltip(f"{INTENSITY}:Q", title="Threshold", format=".3~g")
                ],
            )
        )
    return alt.layer(*layers).properties(width=width, height=height)


def convergence(
    trials: FrameLike,
    *,
    truth: float | None = None,
    parameter: str = "x0",
    width: int | str = 520,
    height: int | str = 220,
) -> alt.LayerChart:
    """Posterior mean ± 1 SD of a parameter after each trial of a Psi run.

    Args:
        trials: Trial history from [`PsiMethod`][psychoanalyze.adaptive.PsiMethod].
        truth: The simulated observer's true value, drawn as a rule.
        parameter: `x0` or `k`.
        width: Chart width.
        height: Chart height.
    """
    df = clean(as_polars(trials)).with_columns(
        (pl.col(f"{parameter}_mean") - pl.col(f"{parameter}_sd")).alias("lower"),
        (pl.col(f"{parameter}_mean") + pl.col(f"{parameter}_sd")).alias("upper"),
    )
    x = alt.X(f"{TRIAL}:Q", title="Trial")
    label = "Threshold x₀" if parameter == "x0" else "Slope k"
    band = (
        alt.Chart(df)
        .mark_area(opacity=BAND_OPACITY, color=PALETTE[0])
        .encode(
            x=x,
            y=alt.Y("lower:Q", title=label, scale=alt.Scale(zero=False)),
            y2="upper:Q",
        )
    )
    line = (
        alt.Chart(df)
        .mark_line(strokeWidth=LINE_WIDTH, color=PALETTE[0])
        .encode(
            x=x,
            y=f"{parameter}_mean:Q",
            tooltip=[
                f"{TRIAL}:Q",
                alt.Tooltip(
                    f"{parameter}_mean:Q", title="Posterior mean", format=".3~g"
                ),
                alt.Tooltip(f"{parameter}_sd:Q", title="Posterior SD", format=".3~g"),
            ],
        )
    )
    layers: list[alt.Chart] = [band, line]
    if truth is not None:
        layers.append(
            alt.Chart(pl.DataFrame({"truth": [truth]}))
            .mark_rule(color=INK_SECONDARY, strokeWidth=1)
            .encode(y="truth:Q", tooltip=[alt.Tooltip("truth:Q", title="True value")])
        )
    return alt.layer(*layers).properties(width=width, height=height)
