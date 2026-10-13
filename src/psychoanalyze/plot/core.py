"""Psychometric-function plots and fit diagnostics."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import altair as alt
import numpy as np
import polars as pl

from psychoanalyze.data import points as pa_points
from psychoanalyze.data.blocks import key_columns
from psychoanalyze.data.blocks import label as block_label
from psychoanalyze.data.views import scale as scale_values
from psychoanalyze.links import get_link
from psychoanalyze.plot.theme import (
    BAND_OPACITY,
    INK_SECONDARY,
    LINE_WIDTH,
    MUTED,
    PALETTE,
    POINT_SIZE,
    SURFACE,
    clean,
    color_scale,
)
from psychoanalyze.psychometric import Psychometric
from psychoanalyze.schemas import (
    CI_HIGH,
    CI_LOW,
    HIT_RATE,
    HITS,
    INTENSITY,
    N_TRIALS,
    as_polars,
    group_keys,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import ArrayLike

    from psychoanalyze.fitting import FitResult
    from psychoanalyze.schemas import FrameLike

XScale = Literal["linear", "log"]
Units = Literal["raw", "z"]


def _series(df: pl.DataFrame, keys: Sequence[str]) -> pl.DataFrame:
    present = [k for k in keys if k in df.columns]
    return clean(df.with_columns(block_label(df, present)))


def _true_curves(
    truth: FrameLike, reference: pl.DataFrame, keys: Sequence[str], n: int = 120
) -> pl.DataFrame:
    """Generating psychometric functions across the plotted intensity range."""
    table = as_polars(truth)
    present = [k for k in keys if k in table.columns]
    x = reference.get_column(INTENSITY).to_numpy().astype(float)
    lo, hi = float(np.nanmin(x)), float(np.nanmax(x))
    frames = []
    for row in table.iter_rows(named=True):
        psi = Psychometric.from_dict(row)
        grid = (
            np.geomspace(lo, hi, n)
            if get_link(psi.link).log_x and lo > 0
            else np.linspace(lo, hi, n)
        )
        frames.append(
            pl.DataFrame({INTENSITY: grid, "psi": psi(grid)}).with_columns(
                key_columns(present, [row[k] for k in present], table.schema)
            )
        )
    return pl.concat(frames).with_columns(pl.lit("true").alias("Curve"))


def default_color(df: pl.DataFrame) -> str | None:
    """Pick the coloring key: `Subject` when several, else `Block`, else none."""
    if "Subject" in df.columns and df.get_column("Subject").n_unique() > 1:
        return "Subject"
    for key in ("Block", "Session", "Subject"):
        if key in df.columns and df.get_column(key).n_unique() > 1:
            return key
    return None


def _color_encoding(
    field: str | None, domain: Sequence[Any] | None, *, legend: bool = True
) -> Any:  # noqa: ANN401
    if field is None:
        return alt.value(PALETTE[0])
    return alt.Color(
        f"{field}:N",
        scale=color_scale(domain),
        legend=alt.Legend(title=field, symbolOpacity=1) if legend else None,
    )


def psychometric(  # noqa: C901, PLR0912, PLR0915
    points: FrameLike | None = None,
    fit: FitResult | FrameLike | None = None,
    *,
    band: FrameLike | Literal[False] | None = None,
    truth: FrameLike | None = None,
    blocks: Sequence[str] | None = None,
    color: str | None = None,
    domain: Sequence[Any] | None = None,
    x_scale: XScale = "linear",
    units: Units = "raw",
    error_bars: bool = True,
    thresholds: bool = True,
    size_by_n: bool = True,
    title: str | None = None,
    x_title: str = INTENSITY,
    width: int | str = 480,
    height: int | str = 320,
    interactive: bool = True,
) -> alt.LayerChart:
    """Plot observed points and fitted psychometric functions.

    Args:
        points: Points or trials; trials are aggregated. Defaults to the fit's
            points when `fit` is a [`FitResult`][psychoanalyze.fitting.FitResult].
        fit: A `FitResult`; a Bayesian fit (`GridFit` or `BayesFit`), drawn
            with its credible bands; or a table of curves with `Intensity` and
            `psi` (plus hierarchy keys).
        band: Credible or confidence band: `Intensity`, `lower`, `upper` (plus
            hierarchy keys). Bayesian fits supply their own unless this is
            `False`.
        truth: Generating parameters per block (`x0`, `k`, `gamma`, `lambda`,
            optional `link`, plus hierarchy keys), drawn as dashed curves in
            each block's color.
        blocks: Block labels (as in the `Series` column) to show; all when
            omitted. Colors stay with their blocks.
        color: Column to color by; defaults to `Subject` when there are several
            subjects, otherwise `Block`.
        domain: Stable color domain, so filtering never repaints series.
        x_scale: `linear` or `log` intensity axis.
        units: `raw` intensities or `z` scores (computed from the points).
        error_bars: Draw binomial confidence intervals.
        thresholds: Draw a rule at each fitted threshold.
        size_by_n: Scale point area by the number of trials.
        title: Chart title.
        x_title: Intensity axis title.
        width: Chart width in pixels, or `"container"`.
        height: Chart height in pixels, or `"container"`.
        interactive: Enable zoom and pan.

    Returns:
        A layered Altair chart.
    """
    from psychoanalyze.fitting import FitResult  # noqa: PLC0415

    curves: pl.DataFrame | None = None
    rules: pl.DataFrame | None = None
    rule_columns = ["threshold", "x0", "k", "gamma", "lambda", "link"]
    if isinstance(fit, FitResult):
        if points is None:
            points = fit.points
        curves = fit.curves()
        rules = fit.params.select([*fit.keys, *rule_columns])
    elif fit is not None and hasattr(fit, "curves"):
        # Bayesian fits (grid or PyMC): posterior-mean curves, credible bands.
        curves = fit.curves()
        if band is None:
            band = curves
        if points is None:
            points = fit.points if hasattr(fit, "points") else fit.design.points
        params = fit.params() if callable(fit.params) else fit.params
        rules = params.select([*fit.keys, *rule_columns])
    elif fit is not None:
        curves = as_polars(fit)
    if band is False:
        band = None
    pts = pa_points.ensure(points) if points is not None else None
    frames = [f for f in (pts, curves) if f is not None]
    if not frames:
        msg = "pass points, a fit, or both"
        raise ValueError(msg)
    keys = list(dict.fromkeys(k for f in frames for k in group_keys(f)))
    color_field = color if color is not None else default_color(frames[0])
    if domain is None and color_field is not None and color_field in frames[0].columns:
        # Colors follow blocks, not their rank, when blocks are filtered.
        domain = frames[0].get_column(color_field).unique().sort().to_list()

    center = spread = None
    if units == "z":
        reference = frames[0].get_column(INTENSITY).to_numpy()
        finite = reference[np.isfinite(reference)]
        center, spread = float(np.mean(finite)), float(np.std(finite)) or 1.0

    def to_units(values: ArrayLike) -> np.ndarray:
        if units == "z":
            return scale_values(values, "z", center=center, spread=spread)
        return np.asarray(values, dtype=float)

    def chosen(df: pl.DataFrame) -> pl.DataFrame:
        return df.filter(pl.col("Series").is_in(list(blocks))) if blocks else df

    def prepare(
        df: pl.DataFrame, columns: Sequence[str] = (INTENSITY,)
    ) -> pl.DataFrame:
        out = chosen(_series(df, keys))
        out = out.with_columns(
            pl.Series(c, to_units(out.get_column(c).to_numpy()))
            for c in columns
            if c in out.columns
        )
        if x_scale == "log":
            out = out.filter(pl.col(columns[0]) > 0)
        return out

    axis_title = x_title + (" (z-score)" if units == "z" else "")
    x_enc = alt.X(
        f"{INTENSITY}:Q",
        title=axis_title,
        scale=alt.Scale(
            type="log" if x_scale == "log" else "linear", zero=False, nice=False
        ),
    )
    y_enc = alt.Y(
        f"{HIT_RATE}:Q",
        title=HIT_RATE,
        scale=alt.Scale(domain=[0, 1]),
        axis=alt.Axis(format=".0%"),
    )
    selection = (
        alt.selection_point(fields=[color_field], bind="legend")
        if color_field
        else None
    )

    def faded(base: float = 1.0) -> Any:  # noqa: ANN401
        if selection is None:
            return alt.value(base)
        return (
            alt.when(selection).then(alt.value(base)).otherwise(alt.value(base * 0.15))
        )

    # One color encoding for every layer: Vega-Lite drops a shared legend when
    # any layer disables it.
    colors = _color_encoding(color_field, domain)
    true_curves = (
        _true_curves(truth, curves if curves is not None else pts, keys)
        if truth is not None and (curves is not None or pts is not None)
        else None
    )
    dashes = (
        alt.StrokeDash(
            "Curve:N",
            scale=alt.Scale(domain=["fitted", "true"], range=[[1, 0], [6, 4]]),
            legend=alt.Legend(title=None),
        )
        if true_curves is not None
        else alt.Undefined
    )
    layers: list[alt.Chart] = []
    if band is not None:
        band_df = prepare(as_polars(band))
        layers.append(
            alt.Chart(band_df)
            .mark_area(opacity=BAND_OPACITY, interpolate="monotone")
            .encode(
                x=x_enc,
                y=alt.Y("lower:Q", scale=alt.Scale(domain=[0, 1])),
                y2="upper:Q",
                color=colors,
                detail="Series:N",
            )
        )
    if true_curves is not None:
        true_df = prepare(true_curves).rename({"psi": HIT_RATE})
        layers.append(
            alt.Chart(true_df)
            .mark_line(strokeWidth=1.5, interpolate="monotone", opacity=0.8)
            .encode(
                x=x_enc,
                y=y_enc,
                color=colors,
                detail="Series:N",
                strokeDash=dashes,
                tooltip=[
                    alt.Tooltip("Series:N", title="Block"),
                    alt.Tooltip(f"{INTENSITY}:Q", format=".3~g"),
                    alt.Tooltip(f"{HIT_RATE}:Q", title="true ψ(x)", format=".3f"),
                ],
            )
        )
    if curves is not None:
        curve_df = prepare(curves).rename({"psi": HIT_RATE})
        if true_curves is not None:
            curve_df = curve_df.with_columns(pl.lit("fitted").alias("Curve"))
        layers.append(
            alt.Chart(curve_df)
            .mark_line(
                strokeWidth=LINE_WIDTH, strokeCap="round", interpolate="monotone"
            )
            .encode(
                x=x_enc,
                y=y_enc,
                color=colors,
                detail="Series:N",
                opacity=faded(),
                strokeDash=dashes,
                tooltip=[
                    alt.Tooltip("Series:N", title="Block"),
                    alt.Tooltip(f"{INTENSITY}:Q", format=".3~g"),
                    alt.Tooltip(f"{HIT_RATE}:Q", title="ψ(x)", format=".3f"),
                ],
            )
        )
    if thresholds and rules is not None:
        rule_df = chosen(_series(rules, keys))
        rule_df = rule_df.with_columns(
            pl.Series(
                "psi_at",
                [
                    float(Psychometric.from_dict(r)(r["threshold"]))
                    for r in rule_df.iter_rows(named=True)
                ],
                dtype=pl.Float64,
            )
        )
        rule_df = rule_df.with_columns(
            pl.Series(INTENSITY, to_units(rule_df.get_column("threshold").to_numpy())),
            pl.lit(0.0).alias("baseline"),
        )
        if x_scale == "log":
            rule_df = rule_df.filter(pl.col(INTENSITY) > 0)
        layers.append(
            alt.Chart(rule_df)
            .mark_rule(strokeWidth=1, opacity=0.6)
            .encode(
                x=x_enc,
                y=alt.Y("baseline:Q", scale=alt.Scale(domain=[0, 1])),
                y2=alt.Y2("psi_at:Q"),
                color=colors,
                tooltip=[
                    alt.Tooltip("Series:N", title="Block"),
                    alt.Tooltip("threshold:Q", title="Threshold x₀", format=".3~g"),
                    alt.Tooltip("k:Q", title="Slope k", format=".3~g"),
                ],
            )
        )
    if pts is not None:
        point_df = prepare(pts)
        if error_bars and CI_LOW in point_df.columns:
            layers.append(
                alt.Chart(point_df)
                .mark_rule(strokeWidth=1.5)
                .encode(
                    x=x_enc,
                    y=alt.Y(f"{CI_LOW}:Q", scale=alt.Scale(domain=[0, 1])),
                    y2=f"{CI_HIGH}:Q",
                    color=colors,
                    opacity=faded(0.6),
                )
            )
        varies = (
            N_TRIALS in point_df.columns
            and point_df.get_column(N_TRIALS).n_unique() > 1
        )
        size = (
            alt.Size(
                f"{N_TRIALS}:Q",
                title=N_TRIALS,
                scale=alt.Scale(range=[40, 220], zero=False),
            )
            if size_by_n and varies
            else alt.value(POINT_SIZE)
        )
        tooltip = [
            alt.Tooltip("Series:N", title="Block"),
            alt.Tooltip(f"{INTENSITY}:Q", format=".3~g"),
            alt.Tooltip(f"{HIT_RATE}:Q", format=".2f"),
            alt.Tooltip(f"{HITS}:Q"),
            alt.Tooltip(f"{N_TRIALS}:Q"),
        ]
        if CI_LOW in point_df.columns:
            tooltip += [
                alt.Tooltip(f"{CI_LOW}:Q", title="CI low", format=".2f"),
                alt.Tooltip(f"{CI_HIGH}:Q", title="CI high", format=".2f"),
            ]
        point_layer = (
            alt.Chart(point_df)
            .mark_circle(stroke=SURFACE, strokeWidth=1.5, opacity=1)
            .encode(
                x=x_enc,
                y=y_enc,
                color=colors,
                size=size,
                opacity=faded(),
                tooltip=tooltip,
            )
        )
        if selection is not None:
            point_layer = point_layer.add_params(selection)
        layers.append(point_layer)
    elif selection is not None and layers:
        layers[-1] = layers[-1].add_params(selection)
    chart = alt.layer(*layers).properties(width=width, height=height)
    if title:
        chart = chart.properties(title=title)
    if interactive:
        chart = chart.interactive()
    return chart


def link_functions(
    links: Sequence[str] | None = None,
    *,
    x0: float = 1.0,
    k: float = 4.0,
    width: int | str = 420,
    height: int | str = 260,
) -> alt.Chart:
    """Compare the shapes of sigmoid families with a shared threshold and slope.

    Every family gets the same threshold `x0` and the same steepness $dF/dx$
    at the threshold as a logistic function with slope `k`, so only the tails
    differ.
    """
    from psychoanalyze.links import available  # noqa: PLC0415

    names = list(links) if links is not None else available()
    x = np.linspace(x0 * 0.05, x0 * 2.5, 300)
    reference = float(get_link("logistic").pdf(0.0)) * k
    frames = []
    for name in names:
        link = get_link(name)
        # Match dF/dx at the threshold across families so only the tails differ.
        density = float(link.pdf(link.offset))
        slope = reference / density * (x0 if link.log_x else 1.0)
        psi = Psychometric(x0=x0, k=slope, link=link.name)
        frames.append(
            pl.DataFrame({INTENSITY: x, "F(x)": psi.f(x), "Family": link.label})
        )
    data = pl.concat(frames)
    return (
        alt.Chart(data)
        .mark_line(strokeWidth=LINE_WIDTH)
        .encode(
            x=alt.X(f"{INTENSITY}:Q", title="Intensity"),
            y=alt.Y("F(x):Q", scale=alt.Scale(domain=[0, 1])),
            color=alt.Color(
                "Family:N",
                scale=color_scale([get_link(n).label for n in names]),
            ),
            tooltip=["Family:N", alt.Tooltip("F(x):Q", format=".3f")],
        )
        .properties(width=width, height=height)
    )


def residuals(fit: FitResult, *, color: str | None = None) -> alt.Chart:
    """Deviance residuals by intensity, a goodness-of-fit diagnostic."""
    keys = fit.keys
    df = _series(fit.points, keys)
    color_field = color if color is not None else default_color(df)
    zero = (
        alt.Chart(pl.DataFrame({"y": [0.0]}))
        .mark_rule(color=MUTED, strokeWidth=1)
        .encode(y="y:Q")
    )
    dots = (
        alt.Chart(df)
        .mark_circle(size=POINT_SIZE, stroke=SURFACE, strokeWidth=1.5)
        .encode(
            x=alt.X(f"{INTENSITY}:Q", scale=alt.Scale(zero=False)),
            y=alt.Y("residual:Q", title="Deviance residual"),
            color=_color_encoding(color_field, None),
            tooltip=[
                "Series:N",
                f"{INTENSITY}:Q",
                alt.Tooltip("residual:Q", format=".2f"),
            ],
        )
    )
    return alt.layer(zero, dots).properties(width=420, height=220)


def recovery(
    table: FrameLike,
    *,
    columns: int = 2,
    width: int = 220,
    height: int = 220,
) -> alt.FacetChart:
    """Estimated versus true parameters, one panel per parameter.

    Args:
        table: Output of
            [`psychoanalyze.data.blocks.recovery`][psychoanalyze.data.blocks.recovery].
        columns: Panels per row.
        width: Panel width.
        height: Panel height.
    """
    df = as_polars(table)
    keys = group_keys(df)
    varying = [
        name
        for name, part in df.partition_by("parameter", as_dict=True).items()
        if part.get_column("estimate").n_unique() > 1
        or part.get_column("true").n_unique() > 1
    ]
    labels = {
        "x0": "Threshold x₀",
        "k": "Slope k",
        "gamma": "Guess rate γ",
        "lambda": "Lapse rate λ",
    }
    df = _series(
        df.filter(pl.col("parameter").is_in([v[0] for v in varying])), keys
    ).with_columns(pl.col("parameter").replace(labels).alias("parameter"))
    has_ci = "ci_low" in df.columns
    base = alt.Chart(df)
    identity = base.mark_line(color=MUTED, strokeWidth=1).encode(
        x=alt.X(
            "true:Q",
            title="True value",
            scale=alt.Scale(zero=False),
            axis=alt.Axis(format="~g"),
        ),
        y=alt.Y(
            "true:Q",
            title="Estimate",
            scale=alt.Scale(zero=False),
            axis=alt.Axis(format="~g"),
        ),
    )
    layers = [identity]
    if has_ci:
        layers.append(
            base.mark_rule(strokeWidth=1.5, color=INK_SECONDARY, opacity=0.5).encode(
                x="true:Q", y="ci_low:Q", y2="ci_high:Q"
            )
        )
    layers.append(
        base.mark_circle(
            size=POINT_SIZE, color=PALETTE[0], stroke=SURFACE, strokeWidth=1.5
        ).encode(
            x="true:Q",
            y="estimate:Q",
            tooltip=[
                "Series:N",
                "parameter:N",
                alt.Tooltip("true:Q", format=".3~g"),
                alt.Tooltip("estimate:Q", format=".3~g"),
            ],
        )
    )
    return (
        alt.layer(*layers, data=df)
        .properties(width=width, height=height)
        .facet(facet=alt.Facet("parameter:N", title=None), columns=columns)
        .resolve_scale(x="independent", y="independent")
    )


def ecdf(
    df: FrameLike,
    column: str,
    *,
    color: str | None = None,
    domain: Sequence[Any] | None = None,
) -> alt.Chart:
    """Empirical cumulative distribution of a column (e.g. fitted thresholds)."""
    frame = clean(as_polars(df)).filter(pl.col(column).is_not_null())
    group = [color] if color else []
    frame = frame.sort([*group, column]).with_columns(
        (
            pl.int_range(1, pl.len() + 1).over(group) / pl.len().over(group)
            if group
            else pl.int_range(1, pl.len() + 1) / pl.len()
        ).alias("ECDF")
    )
    return (
        alt.Chart(frame)
        .mark_line(interpolate="step-after", strokeWidth=LINE_WIDTH)
        .encode(
            x=alt.X(f"{column}:Q", scale=alt.Scale(zero=False)),
            y=alt.Y(
                "ECDF:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format=".0%")
            ),
            color=_color_encoding(color, domain),
            tooltip=[
                alt.Tooltip(f"{column}:Q", format=".3~g"),
                alt.Tooltip("ECDF:Q", format=".0%"),
            ],
        )
        .properties(width=420, height=260)
    )
