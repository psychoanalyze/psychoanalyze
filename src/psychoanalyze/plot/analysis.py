"""Plots for threshold analyses: Weber, strength-duration, thresholds over time."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Literal

import altair as alt
import numpy as np
import polars as pl

from psychoanalyze.plot.core import _color_encoding, default_color
from psychoanalyze.plot.theme import (
    INK_SECONDARY,
    LINE_WIDTH,
    MUTED,
    POINT_SIZE,
    SURFACE,
    clean,
    color_scale,
)
from psychoanalyze.schemas import as_polars

if TYPE_CHECKING:
    from collections.abc import Sequence

    from psychoanalyze.analysis.strength_duration import StrengthDurationFit
    from psychoanalyze.analysis.weber import WeberFit
    from psychoanalyze.schemas import FrameLike

Axis = Literal["linear", "log"]


def _scale(kind: Axis, **options: Any) -> alt.Scale:
    """A scale of `kind` without zero; `zero` only applies to linear scales."""
    if kind == "linear":
        options.setdefault("zero", False)
    return alt.Scale(type=kind, **options)


def _scatter(
    df: pl.DataFrame,
    x: str,
    y: str,
    *,
    color: str | None,
    domain: Sequence[object] | None,
    x_scale: Axis,
    y_scale: Axis,
    tooltip: list[alt.Tooltip],
    ci: tuple[str, str] | None,
    y_domain: Sequence[float] | None = None,
) -> list[alt.Chart]:
    y_scale_spec = (
        _scale(y_scale, domain=list(y_domain))
        if y_domain is not None
        else _scale(y_scale)
    )
    x_enc = alt.X(f"{x}:Q", title=x, scale=_scale(x_scale, nice=False))
    y_enc = alt.Y(f"{y}:Q", title=y, scale=y_scale_spec)
    layers: list[alt.Chart] = []
    if ci is not None and ci[0] in df.columns:
        bounds = df
        if y_scale == "log":
            bounds = df.with_columns(
                pl.when(pl.col(c) > 0).then(pl.col(c)).otherwise(None).alias(c)
                for c in ci
            )
        layers.append(
            alt.Chart(bounds)
            .mark_rule(strokeWidth=1.5, opacity=0.5, clip=True)
            .encode(
                x=x_enc,
                y=alt.Y(f"{ci[0]}:Q", scale=y_scale_spec),
                y2=f"{ci[1]}:Q",
                color=_color_encoding(color, domain),
            )
        )
    layers.append(
        alt.Chart(df)
        .mark_circle(size=POINT_SIZE, stroke=SURFACE, strokeWidth=1.5, opacity=0.9)
        .encode(x=x_enc, y=y_enc, color=_color_encoding(color, domain), tooltip=tooltip)
    )
    return layers


def weber(
    data: FrameLike,
    fit: WeberFit | Mapping[Any, WeberFit] | None = None,
    *,
    standard: str = "Standard",
    jnd: str = "threshold",
    color: str | None = None,
    domain: Sequence[object] | None = None,
    log_log: bool = False,
    weber_line: bool = True,
    x_title: str = "Standard intensity",
    y_title: str = "ΔI (JND)",
    width: int | str = 460,
    height: int | str = 320,
) -> alt.LayerChart:
    """Just-noticeable differences against standard intensity.

    Draws the JND estimates (with their intervals when `ci_low`/`ci_high` are
    present), the fitted relation, and, for a power-law fit, the pure Weber line
    $\\Delta I = kI$ through the geometric center of the data for reference.

    Args:
        data: JND table with standard intensities and thresholds.
        fit: A fit from
            [`psychoanalyze.analysis.weber.fit`][psychoanalyze.analysis.weber.fit],
            or fits keyed by the values of `color` (e.g. one per subject), each
            drawn in its group's color.
        standard: Column of standard intensities.
        jnd: Column of just-noticeable differences.
        color: Column to color by; defaults to `Subject` when several.
        domain: Stable color domain.
        log_log: Use log scales on both axes (non-positive values are hidden).
        weber_line: Draw the reference Weber line with a power-law fit.
        x_title: X axis title.
        y_title: Y axis title.
        width: Chart width.
        height: Chart height.
    """
    df = clean(as_polars(data))
    if log_log:
        df = df.filter((pl.col(standard) > 0) & (pl.col(jnd) > 0))
    color_field = color if color is not None else default_color(df)
    scale: Axis = "log" if log_log else "linear"
    tooltip = [
        alt.Tooltip(f"{standard}:Q", format=".3~g"),
        alt.Tooltip(f"{jnd}:Q", title="JND", format=".3~g"),
    ]
    if color_field:
        tooltip.insert(0, alt.Tooltip(f"{color_field}:N"))
    if "Weber fraction" in df.columns:
        tooltip.append(alt.Tooltip("Weber fraction:Q", format=".3f"))
    layers = _scatter(
        df,
        standard,
        jnd,
        color=color_field,
        domain=domain,
        x_scale=scale,
        y_scale=scale,
        tooltip=tooltip,
        ci=("ci_low", "ci_high"),
    )
    fits: dict[Any, WeberFit] = (
        dict(fit) if isinstance(fit, Mapping) else {} if fit is None else {None: fit}
    )
    if fits:
        fit_label = f"fit ({next(iter(fits.values())).model})"
        lines = []
        for group, one in fits.items():
            rows = (
                df
                if group is None or not color_field
                else df.filter(pl.col(color_field) == group)
            )
            xs = rows.get_column(standard).drop_nulls().to_numpy()
            positive = xs[xs > 0]
            lo, hi = (
                (float(positive.min()), float(positive.max()))
                if positive.size
                else (1e-3, 1.0)
            )
            grid = np.geomspace(lo, hi, 100)
            parts = [
                pl.DataFrame(
                    {standard: grid, jnd: one.predict(grid), "Model": fit_label}
                )
            ]
            if weber_line and one.model == "power":
                center = (
                    float(np.exp(np.mean(np.log(positive)))) if positive.size else 1.0
                )
                k_equiv = one.k * center ** (one.beta - 1)
                parts.append(
                    pl.DataFrame(
                        {standard: grid, jnd: k_equiv * grid, "Model": "Weber's law"}
                    )
                )
            frame = pl.concat(parts)
            if group is not None and color_field:
                frame = frame.with_columns(pl.lit(group).alias(color_field))
            lines.append(frame)
        curve = clean(pl.concat(lines, how="diagonal_relaxed"))
        if log_log:
            curve = curve.filter(pl.col(jnd) > 0)
        grouped = color_field is not None and color_field in curve.columns
        layers.append(
            alt.Chart(curve)
            .mark_line(strokeWidth=LINE_WIDTH)
            .encode(
                x=alt.X(f"{standard}:Q", scale=_scale(scale)),
                y=alt.Y(f"{jnd}:Q", scale=_scale(scale)),
                strokeDash=alt.StrokeDash(
                    "Model:N",
                    scale=alt.Scale(
                        domain=[fit_label, "Weber's law"], range=[[1, 0], [6, 4]]
                    ),
                    title="Model",
                ),
                color=(
                    alt.Color(
                        f"{color_field}:N",
                        scale=color_scale(domain),
                        legend=alt.Legend(title=color_field, symbolOpacity=1),
                    )
                    if grouped
                    else alt.value(INK_SECONDARY)
                ),
                detail=f"{color_field}:N" if grouped else alt.Undefined,
            )
        )
    chart = alt.layer(*layers).properties(width=width, height=height)
    return _titled(chart, x_title, y_title)


def _titled(chart: alt.LayerChart, x_title: str, y_title: str) -> alt.LayerChart:
    """Set axis titles on every layer so Vega-Lite does not merge field names."""
    layers = []
    for layer in chart.layer:
        enc = layer.encoding
        x = getattr(enc, "x", alt.Undefined)
        y = getattr(enc, "y", alt.Undefined)
        if x is not alt.Undefined:
            x.title = x_title
        if y is not alt.Undefined:
            y.title = y_title
        layers.append(layer)
    return alt.layer(*layers).properties(width=chart.width, height=chart.height)


def strength_duration(
    data: FrameLike,
    fit: StrengthDurationFit | None = None,
    *,
    pulse_width: str = "Pulse Width",
    threshold: str = "threshold",
    color: str | None = None,
    domain: Sequence[object] | None = None,
    x_scale: Axis = "log",
    markers: bool = True,
    x_title: str = "Pulse width (μs)",
    y_title: str = "Threshold current (μA)",
    width: int | str = 460,
    height: int | str = 320,
) -> alt.LayerChart:
    """Threshold current against pulse width with a fitted strength-duration curve.

    With a fit, draws the curve, a horizontal rule at the rheobase, and a vertical
    rule at the chronaxie (where the curve reaches twice the rheobase).

    Args:
        data: Pulse-width thresholds (see
            [`from_fits`][psychoanalyze.analysis.strength_duration.from_fits]).
        fit: A strength-duration fit from
            [`fit`][psychoanalyze.analysis.strength_duration.fit].
        pulse_width: Pulse-width column.
        threshold: Threshold-current column.
        color: Column to color by; defaults to `Subject` when several.
        domain: Stable color domain.
        x_scale: `log` (default) or `linear` pulse-width axis.
        markers: Draw rheobase and chronaxie markers.
        x_title: X axis title.
        y_title: Y axis title.
        width: Chart width.
        height: Chart height.
    """
    df = clean(as_polars(data)).filter(pl.col(pulse_width) > 0)
    color_field = color if color is not None else default_color(df)
    tooltip = [
        alt.Tooltip(f"{pulse_width}:Q", format=".3~g"),
        alt.Tooltip(f"{threshold}:Q", title="Threshold", format=".3~g"),
    ]
    if color_field:
        tooltip.insert(0, alt.Tooltip(f"{color_field}:N"))
    if "Dimension" in df.columns:
        tooltip.append(alt.Tooltip("Dimension:N", title="Modulated"))
    layers = _scatter(
        df,
        pulse_width,
        threshold,
        color=color_field,
        domain=domain,
        x_scale=x_scale,
        y_scale="linear",
        tooltip=tooltip,
        ci=None,
    )
    if fit is not None:
        xs = df.get_column(pulse_width).to_numpy()
        lo = min(float(xs.min()), fit.chronaxie) * 0.8
        hi = max(float(xs.max()), fit.chronaxie) * 1.2
        grid = np.geomspace(lo, hi, 200)
        curve = pl.DataFrame({pulse_width: grid, threshold: fit.predict(grid)})
        x_enc = alt.X(f"{pulse_width}:Q", scale=_scale(x_scale, nice=False))
        layers.append(
            alt.Chart(curve)
            .mark_line(strokeWidth=LINE_WIDTH, color=INK_SECONDARY)
            .encode(x=x_enc, y=alt.Y(f"{threshold}:Q", scale=alt.Scale(zero=False)))
        )
        if markers:
            marks = pl.DataFrame(
                {
                    "label": [
                        f"Rheobase {fit.rheobase:.3g}",
                        f"Chronaxie {fit.chronaxie:.3g}",
                    ],
                    "y": [fit.rheobase, None],
                    "x": [None, fit.chronaxie],
                }
            )
            layers.append(
                alt.Chart(marks.filter(pl.col("y").is_not_null()))
                .mark_rule(color=MUTED, strokeWidth=1, strokeDash=[4, 4])
                .encode(y="y:Q", tooltip=["label:N"])
            )
            layers.append(
                alt.Chart(marks.filter(pl.col("x").is_not_null()))
                .mark_rule(color=MUTED, strokeWidth=1, strokeDash=[4, 4])
                .encode(
                    x=alt.X("x:Q", scale=alt.Scale(type=x_scale)), tooltip=["label:N"]
                )
            )
    chart = alt.layer(*layers).properties(width=width, height=height)
    return _titled(chart, x_title, y_title)


def thresholds_over_time(
    data: FrameLike,
    *,
    x: str = "Days",
    y: str = "threshold_mean",
    ci: tuple[str, str] = ("threshold_ci_low", "threshold_ci_high"),
    trend: FrameLike | None = None,
    color: str | None = None,
    domain: Sequence[object] | None = None,
    x_scale: Axis = "linear",
    x_title: str = "Days since implant",
    y_title: str = "Threshold",
    width: int | str = 560,
    height: int | str = 300,
) -> alt.LayerChart:
    """Thresholds over time, colored by subject, with intervals and trends.

    Args:
        data: Output of
            [`thresholds_over_time`][psychoanalyze.analysis.longitudinal.thresholds_over_time].
        x: Time column.
        y: Value column.
        ci: Lower and upper interval columns.
        trend: Output of [`trend`][psychoanalyze.analysis.longitudinal.trend]
            to draw one regression line per subject.
        color: Column to color by; defaults to `Subject`.
        domain: Stable color domain.
        x_scale: `linear` or `log` time axis.
        x_title: X axis title.
        y_title: Y axis title.
        width: Chart width.
        height: Chart height.
    """
    df = clean(as_polars(data))
    if x_scale == "log":
        df = df.filter(pl.col(x) > 0)
    color_field = (
        color if color is not None else ("Subject" if "Subject" in df.columns else None)
    )
    tooltip = [
        alt.Tooltip(f"{x}:Q"),
        alt.Tooltip(f"{y}:Q", title="Mean threshold", format=".3~g"),
    ]
    if "n_blocks" in df.columns:
        tooltip.append(alt.Tooltip("n_blocks:Q", title="Blocks"))
    if color_field:
        tooltip.insert(0, alt.Tooltip(f"{color_field}:N"))
    if ci[0] in df.columns:
        tooltip += [
            alt.Tooltip(f"{ci[0]}:Q", title="CI low", format=".3~g"),
            alt.Tooltip(f"{ci[1]}:Q", title="CI high", format=".3~g"),
        ]
    # Fit the axis to the means: single-block intervals can be enormous and
    # would otherwise flatten the time course. Rules clip at the plot edge.
    values = df.get_column(y).drop_nulls().to_numpy()
    y_domain = None
    if values.size:
        low, high = float(values.min()), float(values.max())
        pad = 0.1 * (high - low) if high > low else max(abs(high), 1.0) * 0.1
        y_domain = [low - pad, high + pad]
    layers = _scatter(
        df,
        x,
        y,
        color=color_field,
        domain=domain,
        x_scale=x_scale,
        y_scale="linear",
        tooltip=tooltip,
        ci=ci,
        y_domain=y_domain,
    )
    lines = (
        _trend_lines(df, trend, x=x, y=y, color=color_field)
        if trend is not None
        else None
    )
    if lines is not None:
        layers.append(
            alt.Chart(lines)
            .mark_line(strokeWidth=LINE_WIDTH, opacity=0.8, clip=True)
            .encode(
                x=alt.X(f"{x}:Q", scale=_scale(x_scale)),
                y=alt.Y(
                    f"{y}:Q",
                    scale=alt.Scale(
                        zero=False,
                        domain=alt.Undefined if y_domain is None else y_domain,
                    ),
                ),
                color=_color_encoding(color_field, domain),
            )
        )
    chart = alt.layer(*layers).properties(width=width, height=height)
    return _titled(chart, x_title, y_title)


def _trend_lines(
    df: pl.DataFrame, trend: FrameLike, *, x: str, y: str, color: str | None
) -> pl.DataFrame | None:
    """Evaluate per-group regression lines over each group's observed time span."""
    lines = []
    for row in as_polars(trend).iter_rows(named=True):
        part = df if color is None else df.filter(pl.col(color) == row.get(color))
        if not part.height:
            continue
        span = part.get_column(x).cast(pl.Float64).to_numpy()
        xs = np.linspace(span.min(), span.max(), 50)
        line = pl.DataFrame({x: xs, y: row["intercept"] + row["slope"] * xs})
        if color:
            line = line.with_columns(pl.lit(row[color]).alias(color))
        lines.append(line)
    return pl.concat(lines) if lines else None
