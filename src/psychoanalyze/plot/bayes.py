"""Plots for the Bayesian workflow: priors, sampling, posteriors, and checks.

Each function takes a fitted [`BayesFit`][psychoanalyze.bayes.workflow.BayesFit]
(or one of its tables) and returns an Altair chart. Charts that would otherwise
embed every posterior draw summarize or thin them first, and per-block charts
show the first few blocks unless `blocks` names the ones to show.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Literal

import altair as alt
import numpy as np
import polars as pl

from psychoanalyze.data.blocks import with_label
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
from psychoanalyze.schemas import HIT_RATE, HITS, INTENSITY, N_TRIALS, as_polars

if TYPE_CHECKING:
    from collections.abc import Sequence

    from psychoanalyze.bayes.compare import Sensitivity
    from psychoanalyze.bayes.grid import GridPosterior
    from psychoanalyze.bayes.workflow import BayesFit
    from psychoanalyze.schemas import FrameLike

LABELS = {
    "x0": "Threshold x₀",
    "threshold": "Threshold x₀",
    "k": "Slope k",
    "gamma": "Guess rate γ",
    "lam": "Lapse rate λ",
    "mu_x0": "Population threshold",
    "sigma_x0": "Between-block threshold SD",
    "x0_subject": "Subject threshold",
    "sigma_x0_subject": "Between-subject threshold SD",
    "mu_k": "Population slope",
    "sigma_log_k": "Between-block log-slope SD",
    "kappa": "Overdispersion κ",
}
"""Axis titles for model parameters."""

_ALIASES = {"lambda": "lam"}
_DASHES = alt.Scale(domain=["posterior", "prior"], range=[[1, 0], [6, 4]])
_POSITIVE = frozenset(
    {
        "k",
        "gamma",
        "lam",
        "sigma_x0",
        "sigma_x0_subject",
        "mu_k",
        "sigma_log_k",
        "kappa",
    }
)
_RATES = frozenset({"gamma", "lam"})
_LOCATIONS = frozenset({"x0", "threshold", "mu_x0", "x0_subject"})
MAX_TRACE_DRAWS = 400
"""Draws per chain kept in trace plots (Altair embeds every row)."""
MAX_TRACE_ROWS = 5000
"""Rows a trace plot embeds at most: Altair refuses larger data sets by default."""


def _name(parameter: str) -> str:
    return _ALIASES.get(parameter, parameter)


def _title(parameter: str) -> str:
    return LABELS.get(_name(parameter), parameter)


def _support(fit: BayesFit, name: str) -> tuple[float | None, float | None]:
    """Bounds of a parameter's support, so densities do not spill past them."""
    positive = name in _POSITIVE or (name in _LOCATIONS and fit.spec.link_().log_x)
    return (0.0 if positive else None, 1.0 if name in _RATES else None)


def _select_blocks(
    draws: pl.DataFrame, blocks: Sequence[str] | None, max_blocks: int
) -> pl.DataFrame:
    """Keep population rows and the chosen (or first `max_blocks`) blocks."""
    labels = draws.get_column("block").drop_nulls().unique(maintain_order=True)
    keep = list(blocks) if blocks is not None else labels.to_list()[:max_blocks]
    return draws.filter(pl.col("block").is_null() | pl.col("block").is_in(keep))


def _grid(
    values: np.ndarray, bounds: tuple[float | None, float | None], n: int = 200
) -> np.ndarray:
    lo, hi = np.quantile(values, [0.001, 0.999])
    pad = 0.15 * (hi - lo if hi > lo else max(abs(lo), 1.0))
    lower, upper = bounds
    start = lo - pad if lower is None else max(lo - pad, lower)
    stop = hi + pad if upper is None else min(hi + pad, upper)
    return np.linspace(start, stop, n)


def _kde(
    values: np.ndarray,
    grid: np.ndarray,
    bounds: tuple[float | None, float | None] = (None, None),
) -> np.ndarray:
    """Gaussian kernel density, reflected at the support bounds."""
    from scipy import stats  # noqa: PLC0415

    if values.size < 2 or np.ptp(values) == 0:  # noqa: PLR2004
        return np.zeros_like(grid)
    kde = stats.gaussian_kde(values)
    density = kde(grid)
    for bound in bounds:
        if bound is not None:
            density = density + kde(2 * bound - grid)
    return density


def _prior_density(fit: BayesFit, name: str, grid: np.ndarray) -> pl.DataFrame | None:
    """Prior density over `grid`, estimated from prior draws pooled over blocks.

    Draws reflect the prior actually used, including the population-level
    priors behind each block of a hierarchical model.
    """
    if fit.prior is None:
        return None
    draws = fit.draws([name], group="prior")
    if draws.is_empty():
        return None
    density = _kde(draws.get_column("value").to_numpy(), grid, _support(fit, name))
    return pl.DataFrame({"value": grid, "density": density, "Curve": "prior"})


def posterior(
    fit: BayesFit,
    parameter: str = "x0",
    *,
    prob: float = 0.95,
    blocks: Sequence[str] | None = None,
    max_blocks: int = 6,
    prior: bool = True,
    width: int | str = 460,
    height: int | str = 260,
) -> alt.LayerChart:
    """Posterior density of one parameter, per block when it varies by block.

    Each density shades its central `prob` interval and marks the posterior
    mean. When prior draws are available (after `sample_prior_predictive`), the
    prior density over the same range is drawn dashed: a posterior much
    narrower than its prior was determined by the data rather than the prior.

    Args:
        fit: A sampled [`BayesFit`][psychoanalyze.bayes.workflow.BayesFit].
        parameter: Parameter name: `x0`, `k`, `gamma`, `lam`, `mu_x0`, ...
        prob: Probability of the shaded interval.
        blocks: Block labels to show (default: the first `max_blocks`).
        max_blocks: Blocks shown when `blocks` is not given.
        prior: Overlay the prior density when prior draws exist.
        width: Chart width.
        height: Chart height.

    Raises:
        KeyError: The parameter has no draws (fixed, or absent from the model).
    """
    name = _name(parameter)
    draws = fit.draws([name])
    if draws.is_empty():
        msg = f"no posterior draws for {parameter!r}: fixed or not in this model"
        raise KeyError(msg)
    draws = _select_blocks(draws, blocks, max_blocks)
    bounds = _support(fit, name)
    alpha = (1 - prob) / 2
    curves, means = [], []
    for (block,), part in draws.partition_by(
        "block", as_dict=True, maintain_order=True
    ).items():
        values = part.get_column("value").to_numpy()
        grid = _grid(values, bounds)
        density = _kde(values, grid, bounds)
        low, high = np.quantile(values, [alpha, 1 - alpha])
        mean = float(values.mean())
        label = "all" if block is None else str(block)
        curves.append(
            pl.DataFrame(
                {"value": grid, "density": density, "Block": label}
            ).with_columns(
                pl.col("value").is_between(low, high).alias("inside"),
                pl.lit("posterior").alias("Curve"),
            )
        )
        means.append(
            {
                "Block": label,
                "mean": mean,
                "low": float(low),
                "high": float(high),
                "base": 0.0,
                "peak": float(np.interp(mean, grid, density)),
            }
        )
    data = pl.concat(curves)
    labels = data.get_column("Block").unique(maintain_order=True).to_list()
    # One encoding for every layer: Vega-Lite drops a shared legend when any
    # layer disables it.
    color = (
        alt.Color(
            "Block:N", scale=color_scale(labels), legend=alt.Legend(title="Block")
        )
        if len(labels) > 1
        else alt.value(PALETTE[0])
    )
    x = alt.X("value:Q", title=_title(parameter), scale=alt.Scale(zero=False))
    y = alt.Y("density:Q", title="Density")
    dash = alt.StrokeDash("Curve:N", scale=_DASHES, legend=alt.Legend(title=None))
    layers: list[alt.Chart] = [
        alt.Chart(data.filter(pl.col("inside")))
        .mark_area(opacity=BAND_OPACITY * 2)
        .encode(x=x, y=y, color=color, detail="Block:N"),
        alt.Chart(data)
        .mark_line(strokeWidth=LINE_WIDTH)
        .encode(x=x, y=y, color=color, detail="Block:N", strokeDash=dash),
        alt.Chart(pl.DataFrame(means))
        .mark_rule(strokeWidth=1.5)
        .encode(
            x="mean:Q",
            y="base:Q",
            y2="peak:Q",
            color=color,
            tooltip=[
                "Block:N",
                alt.Tooltip("mean:Q", title="Posterior mean", format=".3~g"),
                alt.Tooltip("low:Q", title=f"{prob:.0%} interval low", format=".3~g"),
                alt.Tooltip("high:Q", title=f"{prob:.0%} interval high", format=".3~g"),
            ],
        ),
    ]
    span = data.get_column("value")
    overlay = (
        _prior_density(fit, name, np.linspace(span.min(), span.max(), 200))  # type: ignore[arg-type]
        if prior
        else None
    )
    if overlay is not None:
        layers.append(
            alt.Chart(overlay)
            .mark_line(strokeWidth=1.5, color=MUTED)
            .encode(x=x, y=y, strokeDash=dash)
        )
    return alt.layer(*layers).properties(width=width, height=height)


def grid_marginals(
    posterior: GridPosterior,
    *,
    parameters: Sequence[str] = ("x0", "k", "gamma", "lam"),
    width: int = 200,
    height: int = 140,
) -> alt.FacetChart:
    """Marginal posterior densities of a grid posterior, over their priors.

    Fixed parameters are skipped. Each panel has its own axes.

    Args:
        posterior: A [`GridPosterior`][psychoanalyze.bayes.grid.GridPosterior].
        parameters: Parameters to show.
        width: Panel width.
        height: Panel height.
    """
    frames = []
    for name in parameters:
        values, probs = posterior.marginal(name)
        if values.size < 2:  # noqa: PLR2004
            continue
        density = probs / np.gradient(values)
        prior = _grid_prior(posterior, name, values)
        label = _title(name)
        frames.append(
            pl.DataFrame(
                {
                    "value": values,
                    "density": density,
                    "Curve": "posterior",
                    "Parameter": label,
                }
            )
        )
        if prior is not None:
            frames.append(
                pl.DataFrame(
                    {
                        "value": values,
                        "density": prior,
                        "Curve": "prior",
                        "Parameter": label,
                    }
                )
            )
    data = clean(pl.concat(frames))
    order = data.get_column("Parameter").unique(maintain_order=True).to_list()
    base = alt.Chart().encode(
        x=alt.X("value:Q", title=None, scale=alt.Scale(zero=False, nice=False)),
        y=alt.Y("density:Q", title="Density"),
    )
    layers = alt.layer(
        base.transform_filter(alt.datum.Curve == "posterior").mark_area(
            color=PALETTE[0], opacity=BAND_OPACITY * 2, line={"color": PALETTE[0]}
        ),
        base.transform_filter(alt.datum.Curve == "prior").mark_line(
            color=MUTED, strokeDash=[6, 4], strokeWidth=1.5
        ),
        data=data,
    )
    return (
        layers.properties(width=width, height=height)
        .facet(column=alt.Column("Parameter:N", title=None, sort=order))
        .resolve_scale(x="independent", y="independent")
    )


def _grid_prior(
    posterior: GridPosterior, name: str, values: np.ndarray
) -> np.ndarray | None:
    """Prior density of a grid parameter on the values' own scale."""
    priors = posterior.priors
    if name == "x0":
        link = posterior.link
        t = link.transform(values)
        density = priors.x0.pdf(t) if priors.x0 is not None else None
        if density is not None and link.log_x:
            density = density / values  # change of variables from log x0 to x0
        return density
    prior = getattr(priors, name, None)
    if prior is None or isinstance(prior, int | float):
        return None
    return prior.pdf(values)


def trace(
    fit: BayesFit,
    var_names: Sequence[str] = ("x0", "k"),
    *,
    blocks: Sequence[str] | None = None,
    max_blocks: int = 3,
    max_draws: int = MAX_TRACE_DRAWS,
    width: int | str = 520,
    height: int = 90,
) -> alt.FacetChart:
    """Draw-by-draw traces, one row per parameter (and block), colored by chain.

    Chains that mixed well overlap without trends or stuck stretches.

    Args:
        fit: A sampled fit.
        var_names: Parameters to trace.
        blocks: Block labels to show (default: the first `max_blocks`).
        max_blocks: Blocks shown when `blocks` is not given.
        max_draws: Draws kept per chain (evenly thinned), fewer when needed to
            keep the chart within `MAX_TRACE_ROWS` rows.
        width: Panel width.
        height: Panel height.
    """
    draws = _select_blocks(fit.draws([_name(v) for v in var_names]), blocks, max_blocks)
    n_draws = int(draws.get_column("draw").max() or 0) + 1  # type: ignore[arg-type]
    lines = draws.select("parameter", "block", "chain").n_unique()
    per_line = max(1, min(max_draws, MAX_TRACE_ROWS // max(lines, 1)))
    step = max(1, math.ceil(n_draws / per_line))
    draws = draws.filter(pl.col("draw") % step == 0).with_columns(
        pl.concat_str(
            [pl.col("parameter"), pl.col("block")], separator=" · ", ignore_nulls=True
        ).alias("Parameter"),
        (pl.col("chain") + 1).cast(pl.String).alias("Chain"),
    )
    order = draws.get_column("Parameter").unique(maintain_order=True).to_list()
    return (
        alt.Chart(draws)
        .mark_line(strokeWidth=0.8, opacity=0.75)
        .encode(
            x=alt.X("draw:Q", title="Draw"),
            y=alt.Y("value:Q", title=None, scale=alt.Scale(zero=False)),
            color=alt.Color("Chain:N", scale=color_scale()),
        )
        .properties(width=width, height=height)
        .facet(row=alt.Row("Parameter:N", title=None, sort=order))
        .resolve_scale(y="independent")
    )


def _series(table: FrameLike) -> pl.DataFrame:
    df = as_polars(table)
    return clean(df if "Series" in df.columns else with_label(df))


def forest(
    params: FrameLike,
    parameter: str = "x0",
    *,
    reference: FrameLike | None = None,
    names: tuple[str, str] = ("Bayesian", "Maximum likelihood"),
    width: int | str = 420,
) -> alt.LayerChart:
    """Estimate and interval for each block, optionally beside a second fit.

    Args:
        params: Block table from `params()` of any fit, with
            `{parameter}_ci_low` and `{parameter}_ci_high` interval columns.
        parameter: Parameter to show (`x0`, `k`, `gamma`, `lambda`, ...).
        reference: A second block table (e.g. independent maximum-likelihood
            fits), drawn hollow with its intervals offset below.
        names: Legend names for `params` and `reference`.
        width: Chart width.
    """
    frames = [_series(params).with_columns(pl.lit(names[0]).alias("Estimate"))]
    if reference is not None:
        frames.append(
            _series(reference).with_columns(pl.lit(names[1]).alias("Estimate"))
        )
    columns = [
        "Series",
        "Estimate",
        parameter,
        f"{parameter}_ci_low",
        f"{parameter}_ci_high",
    ]
    df = pl.concat(
        [f.select([c for c in columns if c in f.columns]) for f in frames],
        how="diagonal_relaxed",
    )
    order = frames[0].get_column("Series").to_list()
    domain = list(names[: len(frames)])
    y = alt.Y("Series:N", title=None, sort=order)
    offset = alt.YOffset("Estimate:N", scale=alt.Scale(domain=domain, paddingInner=0.4))
    color = alt.Color(
        "Estimate:N",
        scale=alt.Scale(domain=domain, range=list(PALETTE[: len(domain)])),
        legend=alt.Legend(title=None) if reference is not None else None,
    )
    title = _title(parameter)
    base = alt.Chart(df).encode(y=y, yOffset=offset, color=color)
    layers: list[alt.Chart] = []
    if f"{parameter}_ci_low" in df.columns:
        layers.append(
            base.mark_rule(strokeWidth=2, opacity=0.6).encode(
                x=alt.X(
                    f"{parameter}_ci_low:Q", title=title, scale=alt.Scale(zero=False)
                ),
                x2=f"{parameter}_ci_high:Q",
            )
        )
    layers.append(
        base.mark_point(size=POINT_SIZE, strokeWidth=2, opacity=1).encode(
            x=alt.X(f"{parameter}:Q", title=title, scale=alt.Scale(zero=False)),
            fill=alt.Fill(
                "Estimate:N",
                scale=alt.Scale(
                    domain=domain, range=[PALETTE[0], SURFACE][: len(domain)]
                ),
                legend=None,
            ),
            tooltip=[
                "Series:N",
                "Estimate:N",
                alt.Tooltip(f"{parameter}:Q", format=".3~g"),
                *(
                    [
                        alt.Tooltip(
                            f"{parameter}_ci_low:Q", title="low", format=".3~g"
                        ),
                        alt.Tooltip(
                            f"{parameter}_ci_high:Q", title="high", format=".3~g"
                        ),
                    ]
                    if f"{parameter}_ci_low" in df.columns
                    else []
                ),
            ],
        )
    )
    height = max(80, 24 * len(order) * (1 + 0.5 * (len(frames) - 1)))
    return alt.layer(*layers).properties(width=width, height=height)


def shrinkage(table: FrameLike, *, width: int | str = 420) -> alt.LayerChart:
    """Independent estimates pulled toward the population by partial pooling.

    Each block's independent (no-pooling) estimate is linked to its partially
    pooled posterior mean; the dashed line marks the population mean. Blocks
    with little data move furthest.

    Args:
        table: Output of
            [`BayesFit.shrinkage`][psychoanalyze.bayes.workflow.BayesFit.shrinkage].
        width: Chart width.
    """
    df = clean(as_polars(table))
    estimates = ["independent", "pooled"]
    long = df.unpivot(
        index=["Series"], on=estimates, variable_name="Estimate", value_name="value"
    )
    y = alt.Y("Series:N", title=None, sort=df.get_column("Series").to_list())
    layers: list[alt.Chart] = [
        alt.Chart(df)
        .mark_rule(strokeWidth=1.5, color=MUTED)
        .encode(
            x=alt.X("independent:Q", title="Threshold x₀", scale=alt.Scale(zero=False)),
            x2="pooled:Q",
            y=y,
        ),
        alt.Chart(long)
        .mark_point(size=POINT_SIZE, strokeWidth=2, opacity=1)
        .encode(
            x="value:Q",
            y=y,
            color=alt.Color(
                "Estimate:N",
                scale=alt.Scale(domain=estimates, range=[PALETTE[1], PALETTE[0]]),
                legend=alt.Legend(title=None),
            ),
            fill=alt.Fill(
                "Estimate:N",
                scale=alt.Scale(domain=estimates, range=[SURFACE, PALETTE[0]]),
                legend=None,
            ),
            tooltip=["Series:N", "Estimate:N", alt.Tooltip("value:Q", format=".3~g")],
        ),
    ]
    population = df.get_column("population").drop_nulls()
    if population.len():
        mean = alt.Chart(pl.DataFrame({"population": [float(population[0])]}))
        layers += [
            mean.mark_rule(color=INK_SECONDARY, strokeDash=[4, 4]).encode(
                x="population:Q",
                tooltip=[
                    alt.Tooltip("population:Q", title="Population mean", format=".3~g")
                ],
            ),
            mean.mark_text(
                align="left",
                baseline="top",
                dx=4,
                dy=2,
                color=INK_SECONDARY,
                fontSize=11,
            ).encode(
                x="population:Q", y=alt.value(0), text=alt.value("population mean")
            ),
        ]
    return alt.layer(*layers).properties(width=width, height=max(80, 24 * df.height))


def _observed(fit: BayesFit) -> pl.DataFrame:
    return with_label(fit.design.points.drop("Series"), fit.design.keys).with_columns(
        (pl.col(HITS) / pl.col(N_TRIALS)).alias(HIT_RATE)
    )


def prior_predictive(
    fit: BayesFit,
    *,
    block: str | None = None,
    n_draws: int = 40,
    observed: bool = True,
    width: int | str = 460,
    height: int | str = 300,
) -> alt.LayerChart:
    """Psychometric curves drawn from the prior, with the block's data.

    Checks the priors before sampling: curves should span plausible functions
    (rising across the tested range, neither flat nor saturated everywhere)
    without being absurd.

    Args:
        fit: A model with prior draws (`sample_prior_predictive`).
        block: Block label (default: the first block).
        n_draws: Prior draws to show.
        observed: Overlay the block's observed hit rates.
        width: Chart width.
        height: Chart height.
    """
    chosen = block if block is not None else fit.design.block_labels[0]
    curves = with_label(fit.prior_curves(n_draws=n_draws), fit.design.keys)
    points = _observed(fit).filter(pl.col("Series") == chosen) if observed else None
    return spaghetti(
        curves.filter(pl.col("Series") == chosen),
        points,
        title=f"Prior predictive curves · {chosen}",
        width=width,
        height=height,
    )


def spaghetti(
    curves: FrameLike,
    points: FrameLike | None = None,
    *,
    title: str | None = None,
    x_scale: Literal["linear", "log"] = "linear",
    width: int | str = 460,
    height: int | str = 300,
) -> alt.LayerChart:
    """Many sampled psychometric curves (e.g. from the prior) over observed data.

    Args:
        curves: `draw`, `Intensity`, and `psi`.
        points: Observed points (`Intensity` and `Hits`/`n trials` or `Hit Rate`).
        title: Chart title.
        x_scale: `linear` or `log` intensity axis.
        width: Chart width.
        height: Chart height.
    """
    x = alt.X(
        f"{INTENSITY}:Q",
        title=INTENSITY,
        scale=alt.Scale(type=x_scale, zero=False, nice=False),
    )
    y = alt.Y("psi:Q", title="P(yes)", scale=alt.Scale(domain=[0, 1]))
    layers: list[alt.Chart] = [
        alt.Chart(clean(as_polars(curves)))
        .mark_line(strokeWidth=1, opacity=0.35, color=PALETTE[0])
        .encode(x=x, y=y, detail="draw:N")
    ]
    if points is not None:
        observed = as_polars(points)
        if HIT_RATE not in observed.columns:
            observed = observed.with_columns(
                (pl.col(HITS) / pl.col(N_TRIALS)).alias(HIT_RATE)
            )
        if x_scale == "log":
            observed = observed.filter(pl.col(INTENSITY) > 0)
        tooltip = [
            alt.Tooltip(f"{INTENSITY}:Q", format=".3~g"),
            alt.Tooltip(f"{HIT_RATE}:Q", format=".2f"),
        ]
        if N_TRIALS in observed.columns:
            tooltip.append(alt.Tooltip(f"{N_TRIALS}:Q"))
        layers.append(
            alt.Chart(clean(observed))
            .mark_circle(size=POINT_SIZE, color=INK_SECONDARY, opacity=0.9)
            .encode(x=x, y=alt.Y(f"{HIT_RATE}:Q"), tooltip=tooltip)
        )
    chart = alt.layer(*layers).properties(width=width, height=height)
    return chart.properties(title=title) if title else chart


def posterior_predictive(
    fit: BayesFit,
    *,
    prob: float = 0.9,
    blocks: Sequence[str] | None = None,
    max_blocks: int = 6,
    columns: int = 3,
    width: int = 220,
    height: int = 160,
) -> alt.FacetChart:
    """Observed hit rates against posterior predictive intervals, per block.

    Bars span the central `prob` interval of replicated hit rates; observed
    points are filled inside the interval and hollow outside. Roughly `prob`
    of the points should fall inside.

    Args:
        fit: A fit with posterior predictive draws (`sample_posterior_predictive`).
        prob: Probability of the predictive interval.
        blocks: Block labels to show (default: the first `max_blocks`).
        max_blocks: Blocks shown when `blocks` is not given.
        columns: Panels per row.
        width: Panel width.
        height: Panel height.
    """
    table = fit.ppc(prob=prob)
    keep = list(blocks) if blocks is not None else fit.design.block_labels[:max_blocks]
    data = clean(table.filter(pl.col("Series").is_in(keep))).with_columns(
        pl.when(pl.col("covered"))
        .then(pl.lit("inside"))
        .otherwise(pl.lit("outside"))
        .alias("Observed")
    )
    x = alt.X(f"{INTENSITY}:Q", title=INTENSITY, scale=alt.Scale(zero=False))
    base = alt.Chart()
    layers = alt.layer(
        base.mark_rule(strokeWidth=6, opacity=0.3, color=PALETTE[0]).encode(
            x=x,
            y=alt.Y("pp_low:Q", title=HIT_RATE, scale=alt.Scale(domain=[0, 1])),
            y2="pp_high:Q",
        ),
        base.mark_tick(color=PALETTE[0], thickness=2, size=12).encode(
            x=x, y="pp_mean:Q"
        ),
        base.mark_point(size=POINT_SIZE, strokeWidth=2, color=INK_SECONDARY).encode(
            x=x,
            y=f"{HIT_RATE}:Q",
            fill=alt.Fill(
                "Observed:N",
                scale=alt.Scale(
                    domain=["inside", "outside"], range=[INK_SECONDARY, SURFACE]
                ),
                legend=alt.Legend(title=f"Observed vs {prob:.0%} interval"),
            ),
            tooltip=[
                alt.Tooltip(f"{INTENSITY}:Q", format=".3~g"),
                alt.Tooltip(f"{HIT_RATE}:Q", title="Observed", format=".2f"),
                alt.Tooltip("pp_mean:Q", title="Predicted", format=".2f"),
                alt.Tooltip("pp_low:Q", title="low", format=".2f"),
                alt.Tooltip("pp_high:Q", title="high", format=".2f"),
            ],
        ),
        data=data,
    )
    return layers.properties(width=width, height=height).facet(
        facet=alt.Facet("Series:N", title=None, sort=keep), columns=columns
    )


def compare(table: FrameLike, *, width: int | str = 420) -> alt.LayerChart:
    """Expected log predictive density (± 1 SE) of each model, best first.

    Models whose estimate is unreliable (the table's `warning` column, e.g.
    many Pareto k above 0.7) are flagged with a warning label.

    Args:
        table: Output of [`compare`][psychoanalyze.bayes.compare.compare].
        width: Chart width.
    """
    df = clean(as_polars(table)).with_columns(
        (pl.col("elpd") - pl.col("se")).alias("low"),
        (pl.col("elpd") + pl.col("se")).alias("high"),
    )
    y = alt.Y("model:N", title=None, sort=df.get_column("model").to_list())
    tooltip = [
        "model:N",
        alt.Tooltip("elpd:Q", title="ELPD", format=".1f"),
        alt.Tooltip("se:Q", title="SE", format=".1f"),
        alt.Tooltip("elpd_diff:Q", title="Difference from best", format=".1f"),
        alt.Tooltip("weight:Q", title="Weight", format=".2f"),
    ]
    if "bad_k_fraction" in df.columns:
        tooltip.append(
            alt.Tooltip(
                "bad_k_fraction:Q", title="Share of Pareto k > 0.7", format=".0%"
            )
        )
    layers: list[alt.Chart] = [
        alt.Chart(df)
        .mark_rule(strokeWidth=2, color=PALETTE[0], opacity=0.6)
        .encode(
            x=alt.X(
                "low:Q", title="ELPD (higher is better)", scale=alt.Scale(zero=False)
            ),
            x2="high:Q",
            y=y,
        ),
        alt.Chart(df)
        .mark_circle(size=POINT_SIZE * 1.4, color=PALETTE[0], opacity=1)
        .encode(x="elpd:Q", y=y, tooltip=tooltip),
    ]
    if "warning" in df.columns and df.get_column("warning").any():
        layers.append(
            alt.Chart(df.filter(pl.col("warning")))
            .mark_text(align="left", dx=6, dy=-10, color=INK_SECONDARY, fontSize=11)
            .encode(
                x="high:Q",
                y=y,
                text=alt.value("⚠ unreliable estimate"),
                tooltip=tooltip,
            )
        )
    return alt.layer(*layers).properties(width=width, height=max(60, 32 * df.height))


def sensitivity(
    result: Sensitivity,
    *,
    max_estimates: int = 6,
    width: int | str = 420,
    height: int | str = 260,
) -> alt.LayerChart:
    """Posterior means (± 1 SD) as the threshold prior is narrowed and widened.

    Flat lines mean the estimates are robust to the prior's spread.

    Args:
        result: Output of [`sensitivity`][psychoanalyze.bayes.compare.sensitivity].
        max_estimates: Estimates (parameter and block pairs) shown.
        width: Chart width.
        height: Chart height.
    """
    df = clean(result.table).with_columns(
        pl.concat_str(
            [pl.col("parameter"), pl.col("block")], separator=" · ", ignore_nulls=True
        ).alias("Estimate"),
        (pl.col("mean") - pl.col("sd")).alias("low"),
        (pl.col("mean") + pl.col("sd")).alias("high"),
    )
    labels = (
        df.get_column("Estimate").unique(maintain_order=True).to_list()[:max_estimates]
    )
    df = df.filter(pl.col("Estimate").is_in(labels))
    color = (
        alt.Color("Estimate:N", scale=color_scale(labels))
        if len(labels) > 1
        else alt.value(PALETTE[0])
    )
    scales = sorted(df.get_column("scale").unique().to_list())
    x = alt.X(
        "scale:Q",
        title="Threshold prior spread × scale",
        scale=alt.Scale(
            type="log", domain=[scales[0] / 1.3, scales[-1] * 1.3], nice=False
        ),
        axis=alt.Axis(values=scales, format="~g", grid=False),
    )
    return alt.layer(
        alt.Chart(df)
        .mark_rule(strokeWidth=1.5, opacity=0.5)
        .encode(
            x=x,
            y=alt.Y("low:Q", title="Posterior mean ± SD", scale=alt.Scale(zero=False)),
            y2="high:Q",
            color=color,
        ),
        alt.Chart(df)
        .mark_line(strokeWidth=LINE_WIDTH, point=True)
        .encode(
            x=x,
            y="mean:Q",
            color=color,
            tooltip=[
                "Estimate:N",
                alt.Tooltip("scale:Q", title="Scale"),
                alt.Tooltip("prior:N", title="Prior"),
                alt.Tooltip("mean:Q", title="Mean", format=".3~g"),
                alt.Tooltip("sd:Q", title="SD", format=".3~g"),
            ],
        ),
    ).properties(width=width, height=height)


__all__ = [
    "LABELS",
    "MAX_TRACE_DRAWS",
    "MAX_TRACE_ROWS",
    "compare",
    "forest",
    "grid_marginals",
    "posterior",
    "posterior_predictive",
    "prior_predictive",
    "sensitivity",
    "shrinkage",
    "spaghetti",
    "trace",
]
