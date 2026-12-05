"""Hierarchical psychometric model of the thesis ICMS detection data.

Fits one generative model under three pooling regimes and tests, three ways,
whether partial pooling across sessions improves it. The heavy fits are made by
``python -m psychoanalyze.analysis.pooling`` and cached under
``results/detection_pooling``; this notebook reads those artifacts.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", app_title="Shrinkage · ICMS detection")

with app.setup:
    import json

    import altair as alt
    import arviz_stats as azs
    import marimo as mo
    import numpy as np
    import polars as pl
    import xarray as xr

    from psychoanalyze.analysis import pooling

    # Categorical slots in fixed order: the hierarchical model is the hero.
    MODEL_COLORS = {
        "partial": "#257de0",
        "none": "#f47230",
        "complete": "#00b894",
    }
    MODEL_ORDER = ["partial", "none", "complete"]
    # Subjects take slots 4, 5, and 7, so they never share a hue with a model.
    SUBJECT_COLORS = ["#f2a600", "#ee7fac", "#6a4ce2"]
    INK_2 = "#666666"


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Does pooling across sessions improve the psychometric model?

    The thesis data hold about 300 usable detection sessions from three animals (U, Y, Z).
    Many sessions are short or never reach saturation, so a curve fitted to one
    session alone is noisy. A hierarchical model lets each session borrow
    strength from the others in its group. This notebook builds that model as a
    full generative process and then tests whether the borrowing actually helps:

    1. **Out-of-sample prediction of whole trials** (PSIS-LOO),
    2. **Prediction of held-out trials when sessions are made sparser** (data thinning),
    3. **Recovery of known parameters from fake data** simulated by the fitted model.

    Each test compares the same likelihood under three priors: **no pooling**
    (each session alone), **complete pooling** (all sessions in a group
    identical), and **partial pooling** (the hierarchy).
    """)
    return


@app.cell
def _():
    results_dir = mo.notebook_dir().parent / "results" / "detection_pooling"
    _needed = [
        "cells.parquet",
        "blocks.parquet",
        "loo_compare.csv",
        "heldout_lpd.parquet",
        "recovery.parquet",
    ]
    _missing = [n for n in _needed if not (results_dir / n).exists()]
    mo.stop(
        bool(_missing),
        mo.callout(
            mo.md(
                f"Missing study artifacts: `{', '.join(_missing)}`. Run\n\n"
                "```sh\nuv run python -m psychoanalyze.analysis.pooling --out results/detection_pooling\n```\n\n"
                "from the repository root (about an hour; it resumes if interrupted).",
            ),
            kind="warn",
        ),
    )
    cells = pl.read_parquet(results_dir / "cells.parquet")
    blocks = pl.read_parquet(results_dir / "blocks.parquet")
    fits = {
        p: xr.open_datatree(results_dir / "fits" / f"full-{p}.nc")
        for p in pooling.POOLINGS
    }
    return blocks, cells, fits, results_dir


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 1 · The data and what `Result` means

    Each trial's `Result` is one of four codes. About half of every session's
    trials are **catch trials**, which deliver no stimulus. The coding below is
    inferred from the data: the mix of codes 2 and 3 does not change with the
    logged amplitude, while the share of 1 among codes 0 and 1 rises
    sigmoidally with it.

    | `Result` | trial | response | outcome |
    |---|---|---|---|
    | 0 | stimulus | no | miss |
    | 1 | stimulus | yes | hit |
    | 2 | catch | yes | false alarm |
    | 3 | catch | no | correct rejection |

    Catch trials measure the guess rate directly. Treating them as misses at
    their logged amplitude, as `Result == 1` binarization does, caps apparent
    hit rates near 50%.

    The analysis uses the dominant pulse train (200 µs, 50 Hz) at its three
    durations. About a fifth of sessions interleave several electrode
    configurations (stimulating and return channel sets), and each has its own
    threshold, so a date alone is not one curve. A **group** is a subject ×
    train duration × electrode configuration, and a **block** is one session
    within a group. Groups with fewer than three usable sessions are dropped.
    """)
    return


@app.cell
def _(blocks):
    _evidence = blocks.with_columns(
        (pl.col("n_catch") / (pl.col("n_catch") + pl.col("n_stim"))).alias(
            "catch share"
        ),
    )
    group_table = (
        _evidence.group_by("Group")
        .agg(
            pl.len().alias("sessions"),
            pl.col("n_stim").sum().alias("stimulus trials"),
            pl.col("n_stim").median().alias("median stim trials / session"),
            pl.col("n_stim").min().alias("fewest"),
            pl.col("catch share").median().round(2).alias("median catch share"),
        )
        .sort("Group")
    )
    group_table
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 2 · The generative model

    For block $b$ in group $g$, four parameters describe the curve:
    the threshold $x_{0}$, the spread $w$ relative to threshold, the guess rate $\gamma$,
    and the lapse rate $\lambda$:

    $$
    \theta_b = \big(\log x_{0,b},\ \log \tfrac{w_b}{x_{0,b}},\ \operatorname{logit}\gamma_b,\ \operatorname{logit}\lambda_b\big)
    $$

    $$
    \begin{aligned}
    \mu &\sim \mathcal N(\text{center},\ \text{sd}) && \text{population means}\\
    \tau &\sim \text{HalfNormal}(1, 0.5, 1, 1) && \text{between-group sds}\\
    m_{g} &\sim \mathcal N(\mu,\ \tau) && \text{group means}\\
    \sigma &\sim \text{HalfNormal}(0.5, 0.5, 1, 1.5) && \text{between-session sds}\\
    \theta_{b} &\sim \mathcal N\big(m_{g[b]},\ \sigma\big) && \text{each component independently}\\[4pt]
    \text{FA}_b &\sim \text{Binomial}(n^{\text{catch}}_b,\ \gamma_b)\\
    \text{hits}_{b,x} &\sim \text{Binomial}\!\big(n_{b,x},\ \gamma_b + (1-\gamma_b)(1-\lambda_b)\,\operatorname{logistic}\!\big(\tfrac{x - x_{0,b}}{w_b}\big)\big)
    \end{aligned}
    $$

    In the response model, the animal either guesses "yes" with probability
    $\gamma$, or else detects the stimulus with probability $F(x)$ and fails to
    lapse with probability $1-\lambda$. This keeps every probability in (0, 1)
    without a constraint on $\gamma + \lambda$. **No pooling** replaces all
    three upper layers with a fixed prior per block, matched to the
    hierarchy's marginal prior spread. **Complete pooling** keeps the
    population and group layers but sets every $\theta_b = m_g$.

    The population layer spans the 24 groups rather than the three animals:
    with three subjects, a subject layer would be identified almost entirely
    by its prior.

    Threshold and guess rate use a centered parameterization, because every
    session's data pin them down. Spread and lapse are non-centered, because
    curves that never saturate leave them weakly identified. A version with
    LKJ-correlated deviations sampled five times slower and found only small
    correlations (|r| < 0.2).

    ### Prior predictive check

    Before seeing data, the model should put hit rates anywhere from guessing
    to saturation, and thresholds in a plausible range of tens to about a
    thousand µA.
    """)
    return


@app.cell
def _(cells, fits):
    _prior = fits["partial"]
    _rates = (
        _prior.prior_predictive["obs"]
        .stack(sample=("chain", "draw"))
        .transpose("sample", "cell")
        .values
        / np.maximum(cells["n"].to_numpy(), 1)[None, :]
    )
    _edges = np.linspace(0.0, 1.0, 26)
    _mid = (_edges[:-1] + _edges[1:]) / 2

    def _hist(values: np.ndarray, source: str) -> pl.DataFrame:
        counts, _ = np.histogram(values, bins=_edges)
        return pl.DataFrame(
            {"rate": _mid, "share": counts / counts.sum(), "source": source}
        )

    _hist_df = pl.concat(
        [
            _hist(_rates.ravel(), "prior predictive"),
            _hist((cells["y"] / cells["n"]).to_numpy(), "observed"),
        ],
    )
    _thr = _prior.prior["threshold"].values.ravel()
    _q = np.quantile(_thr, [0.03, 0.5, 0.97])

    prior_chart = (
        alt.Chart(_hist_df)
        .mark_line(strokeWidth=2, interpolate="step")
        .encode(
            x=alt.X("rate:Q", title="P(yes) per cell"),
            y=alt.Y("share:Q", title="share of cells", axis=alt.Axis(format="%")),
            color=alt.Color(
                "source:N",
                scale=alt.Scale(
                    domain=["prior predictive", "observed"],
                    range=["#257de0", "#f47230"],
                ),
                legend=alt.Legend(title=None, orient="top"),
            ),
            tooltip=[
                "source:N",
                alt.Tooltip("rate:Q", format=".2f"),
                alt.Tooltip("share:Q", format=".1%"),
            ],
        )
        .properties(width=520, height=200)
    )
    mo.vstack(
        [
            prior_chart,
            mo.md(
                f"Prior thresholds: median **{_q[1]:.0f} µA**, 94% between "
                f"**{_q[0]:.0f}** and **{_q[2]:.0f} µA**. The prior covers the observed "
                "rates without piling up mass on implausible extremes.",
            ),
        ],
    )
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 3 · Did the samplers converge?

    All three fits use nutpie with 1000 tuning and 1000 sampling draws per
    chain. The table reports the worst R-hat and bulk ESS over the curve
    parameters and hyperparameters, the number of divergent transitions, and
    the worst Pareto *k* from PSIS-LOO.

    Poor mixing in the complete-pooling fit is a symptom of misspecification,
    not just a computational issue. One curve per group can't reproduce
    sessions that really differ, so the posterior contorts to compromise.
    It loses every predictive test by a wide margin regardless.
    """)
    return


@app.cell
def _(results_dir):
    _diag = json.loads((results_dir / "diagnostics.json").read_text())
    diag_table = pl.from_dicts(
        [{"Model": pooling.POOLING_LABELS[k], **v} for k, v in _diag.items()],
    ).with_columns(
        pl.col("max_rhat").round(3),
        pl.col("min_ess_bulk").round(0),
        pl.col("max_pareto_k").round(2),
    )
    diag_table
    return


@app.cell
def _(fits):
    _hyper = azs.summary(
        fits["partial"],
        var_names=["mu_pop", "tau_group", "sigma_session"],
        ci_prob=0.94,
        ci_kind="hdi",
        round_to=3,
    )
    mo.vstack(
        [
            mo.md(
                "**Learned hierarchy.** $\\mu$ is the population mean of each parameter on the model "
                "scale, $\\tau$ how much groups differ, and $\\sigma$ how much sessions drift within a "
                "group. A threshold $\\sigma$ of 0.4 means a typical session sits within about ×1.5 of "
                "its group's threshold.",
            ),
            mo.ui.table(
                _hyper.reset_index(names="parameter"), selection=None, page_size=12
            ),
        ],
    )
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 4 · Shrinkage, session by session

    Pick a session to see its data and the three fitted curves. Sparse,
    ambiguous sessions show the hierarchy at work: the no-pooling curve
    chases noise or stays wide, complete pooling ignores the session, and
    partial pooling sits between them, as far from the group as that
    session's own data justify.
    """)
    return


@app.cell
def _(blocks):
    _opts = {
        f"{r['Label']}  ·  {r['n_stim']} stim trials": r["block_idx"]
        for r in blocks.sort("n_stim").iter_rows(named=True)
    }
    block_picker = mo.ui.dropdown(
        options=_opts, value=next(iter(_opts)), label="Session", searchable=True
    )
    block_picker
    return (block_picker,)


@app.cell
def _(block_picker, cells, fits):
    _b = int(block_picker.value)
    _pts = cells.filter((pl.col("block_idx") == _b) & ~pl.col("Catch")).with_columns(
        (pl.col("y") / pl.col("n")).alias("Hit rate"),
    )
    _catch = cells.filter((pl.col("block_idx") == _b) & pl.col("Catch"))
    _fa = float(_catch["y"][0] / _catch["n"][0]) if len(_catch) else float("nan")
    _xmax = float(_pts["Amplitude"].max()) * 1.15
    _grid = np.linspace(0.0, _xmax, 120)
    _bands = pl.concat(
        [
            pooling.curve_band(fits[p], _b, _grid).with_columns(
                pl.lit(p).alias("Model")
            )
            for p in MODEL_ORDER
        ],
    )
    _color = alt.Color(
        "Model:N",
        scale=alt.Scale(
            domain=MODEL_ORDER, range=[MODEL_COLORS[m] for m in MODEL_ORDER]
        ),
        legend=alt.Legend(
            title=None,
            orient="top",
            labelExpr="{'partial': 'Partial pooling', 'none': 'No pooling', 'complete': 'Complete pooling'}[datum.value]",
        ),
    )
    _base = alt.Chart(_bands)
    _band = _base.mark_area(opacity=0.15).encode(
        x="Amplitude:Q", y="Low:Q", y2="High:Q", color=_color
    )
    _line = _base.mark_line(strokeWidth=2).encode(
        x=alt.X("Amplitude:Q", title="Amplitude (µA)"),
        y=alt.Y("Mean:Q", title="P(yes)", scale=alt.Scale(domain=[0, 1])),
        color=_color,
        tooltip=[
            "Model:N",
            alt.Tooltip("Amplitude:Q", format=".0f"),
            alt.Tooltip("Mean:Q", format=".2f"),
        ],
    )
    _dots = (
        alt.Chart(_pts)
        .mark_circle(color="#191919", stroke="#ffffff", strokeWidth=2)
        .encode(
            x="Amplitude:Q",
            y="Hit rate:Q",
            size=alt.Size("n:Q", title="trials", scale=alt.Scale(range=[40, 260])),
            tooltip=[
                alt.Tooltip("Amplitude:Q", format=".0f"),
                "n:Q",
                "y:Q",
                alt.Tooltip("Hit rate:Q", format=".2f"),
            ],
        )
    )
    _fa_rule = (
        alt.Chart(pl.DataFrame({"fa": [_fa]}))
        .mark_rule(strokeDash=[4, 4], color=INK_2)
        .encode(y="fa:Q")
    )
    mo.vstack(
        [
            (_band + _line + _fa_rule + _dots).properties(width=560, height=300),
            mo.md(
                f"Dashed line: this session's observed false-alarm rate on catch trials ({_fa:.0%})."
            ),
        ],
    )
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ### Every session at once

    Each arrow runs from a session's no-pooling threshold to its
    partial-pooling threshold. Both are plotted as the distance from the group
    mean, against how much data the session has. Short sessions are pulled hard
    toward their group; long ones barely move. The right panel shows the
    payoff in certainty: the hierarchical 94% interval is narrower, most of all
    where data are scarce.
    """)
    return


@app.cell
def _(blocks, results_dir):
    _summ = pl.read_parquet(results_dir / "block_summary.parquet").filter(
        pl.col("Parameter") == "threshold"
    )
    _wide = (
        _summ.select("block_idx", "Model", "Mean", "Low", "High")
        .with_columns((pl.col("High").log() - pl.col("Low").log()).alias("width"))
        .pivot(on="Model", index="block_idx", values=["Mean", "width"])
        .join(
            blocks.select("block_idx", "Group", "Subject", "Label", "n_stim"),
            on="block_idx",
        )
    )
    _gm = _wide.group_by("Group").agg(
        pl.col("Mean_complete").first().log().alias("log_group")
    )
    shrink_df = _wide.join(_gm, on="Group").with_columns(
        (pl.col("Mean_none").log() - pl.col("log_group")).alias("no pooling"),
        (pl.col("Mean_partial").log() - pl.col("log_group")).alias("partial pooling"),
        (pl.col("width_partial") / pl.col("width_none")).alias("interval ratio"),
    )
    _subjects = sorted(shrink_df["Subject"].unique().to_list())
    _gcolor = alt.Color(
        "Subject:N",
        scale=alt.Scale(domain=_subjects, range=SUBJECT_COLORS[: len(_subjects)]),
        legend=alt.Legend(orient="top", title="Subject"),
    )
    _x = alt.X(
        "n_stim:Q", scale=alt.Scale(type="log"), title="stimulus trials in session"
    )
    _arrows = (
        alt.Chart(shrink_df)
        .mark_rule(strokeWidth=1.5, opacity=0.7)
        .encode(
            x=_x,
            y=alt.Y("no pooling:Q", title="log threshold − group mean"),
            y2="partial pooling:Q",
            color=_gcolor,
        )
    )
    _heads = (
        alt.Chart(shrink_df)
        .mark_circle(size=40, stroke="#ffffff", strokeWidth=1)
        .encode(
            x=_x,
            y="partial pooling:Q",
            color=_gcolor,
            tooltip=[
                "Label:N",
                "n_stim:Q",
                alt.Tooltip("Mean_none:Q", title="no pooling (µA)", format=".0f"),
                alt.Tooltip("Mean_partial:Q", title="partial (µA)", format=".0f"),
            ],
        )
    )
    _ratio = (
        alt.Chart(shrink_df)
        .mark_circle(size=40, stroke="#ffffff", strokeWidth=1)
        .encode(
            x=_x,
            y=alt.Y(
                "interval ratio:Q",
                title="94% interval width, partial ÷ none",
                scale=alt.Scale(type="log"),
            ),
            color=_gcolor,
            tooltip=[
                "Label:N",
                "n_stim:Q",
                alt.Tooltip("interval ratio:Q", format=".2f"),
            ],
        )
    )
    _one = (
        alt.Chart(pl.DataFrame({"y": [1.0]}))
        .mark_rule(color=INK_2, strokeDash=[4, 4])
        .encode(y="y:Q")
    )
    _med = shrink_df.select(pl.col("interval ratio").median()).item()
    mo.vstack(
        [
            alt.hconcat(
                (_arrows + _heads).properties(width=330, height=280),
                (_ratio + _one).properties(width=330, height=280),
            ),
            mo.md(
                f"Median interval ratio: **{_med:.2f}**. Partial pooling's threshold interval is typically {1 - _med:.0%} narrower."
            ),
        ],
    )
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 5 · Test 1 — leave-one-trial-out prediction (PSIS-LOO)

    PSIS-LOO estimates how well each model predicts a single unseen trial.
    Because the Binomial cell likelihood gives the same posterior as the
    underlying Bernoulli trials, trial-level importance ratios are exact
    without refitting—and leaving out one trial instead of an entire amplitude
    or catch cell keeps Pareto *k* well below 0.7 on >99.99% of trials.
    Standard errors (`se`, `dse`) are clustered by session so within-session
    correlation is respected, and `weight` is the trial-weighted Bayesian
    stacking weight. Higher ELPD is better; a gap larger than twice `dse` is
    decisive.
    """)
    return


@app.cell
def _(results_dir):
    loo_table = pl.read_csv(results_dir / "loo_compare.csv")
    _cols = [
        c
        for c in [
            "Model",
            "rank",
            "elpd",
            "se",
            "p",
            "elpd_diff",
            "dse",
            "weight",
            "max_pareto_k",
            "trials_pareto_k_over_0.7",
        ]
        if c in loo_table.columns
    ]
    _round = [
        pl.col(c).round(1)
        for c in ("elpd", "se", "p", "elpd_diff", "dse")
        if c in _cols
    ] + [pl.col(c).round(3) for c in ("weight", "max_pareto_k") if c in _cols]
    loo_table = loo_table.select(_cols).with_columns(_round)
    loo_table
    return (loo_table,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 6 · Test 2 — sparser sessions, held-out trials

    Each cell's trials are split at random. The model sees a fraction (10%,
    25%, or 50%) and is scored on the rest. That emulates shorter sessions
    while keeping a large, truly unseen test set. The score is the log
    predictive density of the held-out counts, averaged over the posterior.
    The difference from partial pooling is summed per session, so its standard
    error respects that cells within a session are related.
    """)
    return


@app.cell
def _(results_dir):
    _lpd = pl.read_parquet(results_dir / "heldout_lpd.parquet")
    _per_block = _lpd.group_by(["train_fraction", "Model", "block_idx"]).agg(
        pl.col("lpd").sum(),
        pl.col("n_test").sum(),
    )
    _ref = _per_block.filter(pl.col("Model") == "partial").select(
        "train_fraction", "block_idx", pl.col("lpd").alias("ref")
    )
    heldout = (
        _per_block.join(_ref, on=["train_fraction", "block_idx"])
        .with_columns((pl.col("lpd") - pl.col("ref")).alias("diff"))
        .group_by(["train_fraction", "Model"])
        .agg(
            pl.col("lpd").sum().alias("elpd"),
            pl.col("diff").sum().alias("Δ elpd vs partial"),
            (pl.col("diff").std() * pl.len().sqrt()).alias("se"),
            pl.col("n_test").sum().alias("held-out trials"),
            pl.len().alias("sessions"),
        )
        .with_columns(
            (pl.col("Δ elpd vs partial") - 2 * pl.col("se")).alias("lo"),
            (pl.col("Δ elpd vs partial") + 2 * pl.col("se")).alias("hi"),
        )
        .sort(["train_fraction", "Model"])
    )
    _plot = heldout.filter(pl.col("Model") != "partial")
    _color = alt.Color(
        "Model:N",
        scale=alt.Scale(
            domain=MODEL_ORDER, range=[MODEL_COLORS[m] for m in MODEL_ORDER]
        ),
        legend=alt.Legend(
            title=None,
            orient="top",
            labelExpr="{'partial': 'Partial pooling', 'none': 'No pooling', 'complete': 'Complete pooling'}[datum.value]",
        ),
    )
    _x = alt.X(
        "train_fraction:Q",
        title="fraction of each session's trials used for fitting",
        axis=alt.Axis(format="%", values=[0.1, 0.25, 0.5]),
    )
    _err = (
        alt.Chart(_plot)
        .mark_rule(strokeWidth=2)
        .encode(x=_x, y="lo:Q", y2="hi:Q", color=_color)
    )
    _pts = (
        alt.Chart(_plot)
        .mark_line(point=alt.OverlayMarkDef(size=80, filled=True), strokeWidth=2)
        .encode(
            x=_x,
            y=alt.Y("Δ elpd vs partial:Q", title="Δ held-out ELPD vs partial pooling"),
            color=_color,
            tooltip=[
                "Model:N",
                "train_fraction:Q",
                alt.Tooltip("Δ elpd vs partial:Q", format=".1f"),
                alt.Tooltip("se:Q", format=".1f"),
            ],
        )
    )
    _zero = alt.Chart(pl.DataFrame({"y": [0.0]})).mark_rule(color=INK_2).encode(y="y:Q")
    mo.vstack(
        [
            (_zero + _err + _pts).properties(width=520, height=280),
            mo.md("Below zero means worse than partial pooling. Bars span ±2 SE."),
            heldout.select(
                "train_fraction",
                "Model",
                "sessions",
                "held-out trials",
                "elpd",
                "Δ elpd vs partial",
                "se",
            ),
        ],
    )
    return (heldout,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 7 · Test 3 — recovering known truth from fake data

    Real data have no ground truth. So one joint posterior draw from the fitted
    hierarchical model is taken as the "true" parameters of every session.
    Fresh responses are simulated with the real design (same amplitudes, same
    trial counts), and all three models are refit. Any accuracy gap is then
    measured against the truth, not inferred.
    """)
    return


@app.cell
def _(results_dir):
    _rec = pl.read_parquet(results_dir / "recovery.parquet")
    recovery_summary = (
        _rec.group_by(["Parameter", "Model"])
        .agg(
            (pl.col("Error") ** 2).mean().sqrt().alias("RMSE"),
            pl.col("Covered").mean().alias("94% coverage"),
            pl.col("Width").median().alias("median interval width"),
        )
        .sort(["Parameter", "Model"])
    )
    _thr = _rec.filter(pl.col("Parameter") == "log_threshold").with_columns(
        pl.col("n_stim")
        .qcut(3, labels=["sparse third", "middle third", "dense third"])
        .alias("session size"),
    )
    _by_size = _thr.group_by(["session size", "Model"]).agg(
        (pl.col("Error") ** 2).mean().sqrt().alias("RMSE")
    )
    _color = alt.Color(
        "Model:N",
        scale=alt.Scale(
            domain=MODEL_ORDER, range=[MODEL_COLORS[m] for m in MODEL_ORDER]
        ),
        legend=alt.Legend(
            title=None,
            orient="top",
            labelExpr="{'partial': 'Partial pooling', 'none': 'No pooling', 'complete': 'Complete pooling'}[datum.value]",
        ),
    )
    _bars = (
        alt.Chart(_by_size)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X(
                "session size:N",
                sort=["sparse third", "middle third", "dense third"],
                title=None,
            ),
            xOffset=alt.XOffset("Model:N", sort=MODEL_ORDER),
            y=alt.Y("RMSE:Q", title="RMSE of log threshold"),
            color=_color,
            tooltip=["session size:N", "Model:N", alt.Tooltip("RMSE:Q", format=".3f")],
        )
        .properties(width=480, height=260)
    )
    mo.vstack(
        [
            _bars,
            mo.md(
                "RMSE 0.1 on the log scale is about a 10% threshold error. Coverage near 0.94 means the intervals are honest."
            ),
            recovery_summary,
        ],
    )
    return (recovery_summary,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 8 · Calibration and prior sensitivity of the hierarchical model

    A LOO-PIT ECDF inside its envelope means the predictive distributions are
    neither over- nor under-confident. Power-scaling sensitivity asks whether
    conclusions move when the prior or likelihood is strengthened or weakened.
    A flag on a hyperparameter means the prior there matters and should be
    defended. A first version of the lapse prior (centered at 5%, sd 1) was
    flagged here, because the population lapse rate is closer to 1%. It was
    widened to a 3% center with sd 1.5, not re-centered on the estimate.
    """)
    return


@app.cell
def _(fits):
    try:
        import arviz_plots as azp

        _pc = azp.plot_loo_pit(fits["partial"], var_names=["obs"], backend="matplotlib")
        _loo_pit = mo.as_html(_pc.viz["figure"].item())
    except ImportError:
        _loo_pit = mo.callout(
            mo.md("Install `matplotlib` to render the `arviz_plots` LOO-PIT figure."),
            kind="info",
        )
    _loo_pit
    return


@app.cell
def _(fits):
    # Scale only the top-level priors. The session and group layers are part of
    # the model, and power-scaling them would perturb the hierarchy itself.
    _top = ["mu_pop", "tau_group", "sigma_session"]
    psense_table = azs.psense_summary(
        fits["partial"], var_names=_top, prior_var_names=_top
    )
    mo.ui.table(
        psense_table.reset_index(names="parameter"), selection=None, page_size=12
    )
    return


@app.cell
def _(heldout, loo_table, recovery_summary):
    def _row(df, **eq):
        out = df
        for k, v in eq.items():
            out = out.filter(pl.col(k) == v)
        return out

    _loo_best = loo_table["Model"][0]
    _h10 = heldout.filter(pl.col("train_fraction") == heldout["train_fraction"].min())
    _none10 = _row(_h10, Model="none")
    _rmse = recovery_summary.filter(pl.col("Parameter") == "log_threshold")
    _r_none = _row(_rmse, Model="none")["RMSE"].item()
    _r_part = _row(_rmse, Model="partial")["RMSE"].item()
    _cov = _row(_rmse, Model="partial")["94% coverage"].item()
    mo.md(
        f"""
        ## Verdict

        - **PSIS-LOO:** best model is **{_loo_best}**.
        - **Held-out trials at {heldout["train_fraction"].min():.0%} training data:** no pooling trails
          partial pooling by **{-_none10["Δ elpd vs partial"].item():.0f} ± {2 * _none10["se"].item():.0f}** ELPD
          (±2 SE) over {_none10["held-out trials"].item():,} unseen trials.
        - **Fake-data recovery:** threshold RMSE drops from **{_r_none:.3f}** (no pooling) to
          **{_r_part:.3f}** (partial). That's **{1 - _r_part / _r_none:.0%}** less error, with 94% intervals covering
          the truth **{_cov:.0%}** of the time.
        """,
    )
    return


if __name__ == "__main__":
    app.run()
