# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.25",
#     "psychoanalyze[app]",
# ]
# ///
"""PsychoAnalyze dashboard.

Simulate, upload, or record psychophysics data and analyse it: psychometric
fits by maximum likelihood or Bayesian inference, adaptive procedures, and
Weber, strength-duration, and longitudinal analyses of real data.

Run it with `psychoanalyze app` or `marimo run app.py`.
"""

import marimo

__generated_with = "0.25.1"
app = marimo.App(width="full", app_title="PsychoAnalyze", css_file="dashboard.css")


@app.cell(hide_code=True)
def _(ctl, dataset, fit_method, fitted, input_mode, link, mo, online_session, pa):
    _logo = """<svg width="40" height="40" viewBox="0 0 32 32" role="img"
      aria-label="PsychoAnalyze">
      <path d="M3 27 C 13 27, 14 5, 29 5" fill="none" stroke="#2a78d6"
        stroke-width="3" stroke-linecap="round"/>
      <circle cx="7" cy="25.5" r="2.6" fill="#eb6834"/>
      <circle cx="16" cy="16" r="2.6" fill="#eb6834"/>
      <circle cx="25" cy="6.5" r="2.6" fill="#eb6834"/>
    </svg>"""
    _method = {v: k for k, v in ctl.METHODS.items()}[fit_method.value]
    _status = [f"<b>Mode:</b> {input_mode.value}"]
    if input_mode.value == "Online":
        _status.append(f"trial {len(online_session.responses) + 1}")
    _status += [
        f"{dataset.n_blocks} block{'s' if dataset.n_blocks != 1 else ''}",
        f"{dataset.n_trials} trials",
        f"{_method} · {pa.get_link(link.value).label}"
        + ("" if fitted else " (not fitted)"),
    ]
    mo.vstack(
        [
            mo.hstack(
                [
                    mo.hstack(
                        [
                            mo.Html(_logo),
                            mo.md(
                                "# PsychoAnalyze\n"
                                "Interactive data simulation and analysis "
                                "for psychophysics"
                            ),
                        ],
                        justify="start",
                        align="center",
                        gap=1,
                    ),
                    mo.md(
                        f"[Docs]({ctl.DOCS_URL}) · [GitHub]({ctl.REPO_URL}) · "
                        f"[Paper]({ctl.PAPER_URL}) · v{pa.__version__}"
                    ),
                ],
                align="center",
            ),
            mo.Html(f"<div class='pa-status'>{' · '.join(_status)}</div>"),
        ]
    )
    return


@app.cell(hide_code=True)
def _(center_panel, input_panel, mo, output_panel):
    mo.Html(
        "<div class='pa-columns'>"
        f"<div>{input_panel}</div><div>{center_panel}</div><div>{output_panel}</div>"
        "</div>"
    )
    return


@app.cell(hide_code=True)
def _(
    batch_free,
    batch_rates,
    ctl,
    dataset,
    fit_method,
    input_mode,
    link,
    mo,
    online_free,
    online_rates,
    sample_button,
    sampler,
    sim_free,
    sim_params,
):
    # Placed right after the panels so its progress shows next to them.
    _free, _fixed = {
        "Simulation": (sim_free, sim_params),
        "Batch": (batch_free, batch_rates),
        "Online": (online_free, online_rates),
    }[input_mode.value]
    fit_rates = {
        name: None if _free.value[name] else float(_fixed.value[name])
        for name in ctl.RATES
    }
    fitted, fit_message = None, None
    _enough = dataset.data is not None and dataset.n_trials >= 3
    if not _enough:
        fit_message = (
            "Record a few responses to fit a curve."
            if input_mode.value == "Online"
            else "No data to fit."
        )
    elif fit_method.value == "pymc" and not sample_button.value:
        fit_message = (
            "Press **Sample posterior** to fit the hierarchical model with NUTS. "
            "Results are cached, so repeated runs are instant."
        )
    else:
        _sample = None
        if fit_method.value == "pymc":
            _cache = ctl.fit_cache()
            _settings = sampler.value

            def _sample(data, **options):
                return _cache.fit(
                    data,
                    draws=int(_settings["draws"]),
                    tune=int(_settings["tune"]),
                    chains=int(_settings["chains"]),
                    target_accept=float(_settings["target_accept"]),
                    seed=1,
                    **options,
                )

        try:
            with mo.status.spinner(title="Fitting…"):
                fitted = ctl.fit(
                    dataset.data,
                    method=fit_method.value,
                    link=link.value,
                    sample=_sample,
                    **fit_rates,
                )
        except Exception as exc:  # noqa: BLE001 - shown to the user
            fit_message = f"Could not fit these data: {exc}"
    return fit_message, fit_rates, fitted


@app.cell(hide_code=True)
def _(
    about_panel,
    adaptive_panel,
    bayes_panel,
    conditions_panel,
    contract_panel,
    get_tab,
    links_panel,
    mo,
    sd_panel,
    set_tab,
    time_panel,
    weber_panel,
):
    analysis_tabs = mo.ui.tabs(
        {
            "Bayesian workflow": bayes_panel,
            "Conditions": conditions_panel,
            "Adaptive procedures": adaptive_panel,
            "Link functions": links_panel,
            "Weber's law": weber_panel,
            "Strength–duration": sd_panel,
            "Thresholds over time": time_panel,
            "Data contract": contract_panel,
            "About": about_panel,
        },
        value=get_tab(),
        on_change=set_tab,
    )
    mo.vstack([mo.md("## Analyses"), analysis_tabs])
    return (analysis_tabs,)


@app.cell(hide_code=True)
def _():
    import altair as alt
    import marimo as mo
    import polars as pl

    import psychoanalyze as pa
    from psychoanalyze.dashboard import controls as ctl
    from psychoanalyze.plot import bayes as bplot

    pa.plot.use_theme()
    _ = alt.data_transformers.disable_max_rows()
    return bplot, ctl, mo, pa, pl


@app.cell(hide_code=True)
def _(mo):
    get_tab, set_tab = mo.state("Bayesian workflow")
    return get_tab, set_tab


@app.cell(hide_code=True)
def _(mo):
    input_mode = mo.ui.tabs(
        {
            "Simulation": mo.md("Simulate an experiment with a model observer."),
            "Batch": mo.md("Analyse your data files or the bundled example sessions."),
            "Online": mo.md(
                "Record responses live while an adaptive procedure picks "
                "each intensity."
            ),
        },
        value="Simulation",
    )
    return (input_mode,)


@app.cell(hide_code=True)
def _(ctl, mo):
    preset = mo.ui.dropdown(
        options=list(ctl.PRESETS),
        value="Standard (yes–no)",
        label="Preset",
        full_width=True,
    )
    return (preset,)


@app.cell(hide_code=True)
def _(ctl, mo, preset):
    _p = ctl.PRESETS[preset.value]
    _ranges = _p.ranges()
    _values = _p.values()
    sim_params = mo.ui.dictionary(
        {
            name: mo.ui.slider(
                *_ranges[name],
                value=_values[name],
                label=ctl.LABELS[name],
                show_value=True,
                debounce=True,
                full_width=True,
            )
            for name in ctl.PARAMETERS
        }
    )
    sim_free = mo.ui.dictionary(
        {
            name: mo.ui.switch(value=name in _p.free, label="estimate")
            for name in ctl.RATES
        }
    )
    return sim_free, sim_params


@app.cell(hide_code=True)
def _(ctl, link, mo, pa, preset):
    # Families on a log axis vary thresholds multiplicatively, in log units.
    _spread = ctl.PRESETS[preset.value].spread_max(link.value)
    _units = " (log units)" if pa.get_link(link.value).log_x else ""
    sim_spread = mo.ui.dictionary(
        {
            "block_sd": mo.ui.slider(
                0.0,
                _spread,
                step=_spread / 50,
                value=0.0,
                label=f"between blocks{_units}",
                show_value=True,
                full_width=True,
            ),
            "subject_sd": mo.ui.slider(
                0.0,
                _spread,
                step=_spread / 50,
                value=0.0,
                label=f"between subjects{_units}",
                show_value=True,
                full_width=True,
            ),
        }
    )
    return (sim_spread,)


@app.cell(hide_code=True)
def _(ctl, mo, preset):
    link = mo.ui.dropdown(
        options=ctl.LINKS,
        value={v: k for k, v in ctl.LINKS.items()}[ctl.PRESETS[preset.value].link],
        label="Link function",
        full_width=True,
    )
    return (link,)


@app.cell(hide_code=True)
def _(mo):
    show_f = mo.ui.checkbox(label="Show F(x)", value=False)
    return (show_f,)


@app.cell(hide_code=True)
def _(ctl, input_mode, mo):
    # Online sessions start with a handful of trials, where the grid posterior
    # is well behaved and maximum likelihood is not.
    fit_method = mo.ui.dropdown(
        options=ctl.methods(),
        value="Bayesian · grid"
        if input_mode.value == "Online"
        else "Maximum likelihood",
        label="Fit",
        full_width=True,
    )
    return (fit_method,)


@app.cell(hide_code=True)
def _(ctl, mo):
    sim_design = mo.ui.dictionary(
        {
            "sampling": mo.ui.dropdown(
                options=ctl.SAMPLING,
                value="Constant stimuli (balanced)",
                label="Sampling",
                full_width=True,
            ),
            "levels": mo.ui.slider(
                3,
                15,
                value=7,
                label="Intensity levels",
                show_value=True,
                full_width=True,
            ),
            "trials_per_block": mo.ui.slider(
                10,
                500,
                step=10,
                value=140,
                label="Trials per block",
                show_value=True,
                debounce=True,
                full_width=True,
            ),
            "n_blocks": mo.ui.slider(
                1,
                12,
                value=3,
                label="Blocks per subject",
                show_value=True,
                full_width=True,
            ),
            "subjects": mo.ui.slider(
                1, 6, value=1, label="Subjects", show_value=True, full_width=True
            ),
        }
    )
    resample = mo.ui.button(
        value=0,
        on_click=lambda count: count + 1,
        label="🎲 New sample",
        tooltip="Draw new random trials with the same settings",
    )
    return resample, sim_design


@app.cell(hide_code=True)
def _(ctl, mo):
    upload = mo.ui.file(
        filetypes=list(ctl.UPLOAD_TYPES),
        multiple=True,
        kind="area",
        label=(
            "Drop trial or point files: CSV, TSV, Parquet, JSON, ZIP, or DuckDB, "
            "or PsychoPy exports. Data stays on this machine."
        ),
    )
    psychopy_columns = mo.ui.dictionary(
        {
            field: mo.ui.text(placeholder="found by name", label=field)
            for field in ("Subject", "Block", "Intensity", "Result", "Condition")
        }
    )
    example_subject = mo.ui.dropdown(
        options={"Monkey U": "U", "Monkey Y": "Y", "Monkey Z": "Z"},
        value="Monkey U",
        label="Subject",
    )
    example_dimension = mo.ui.dropdown(
        options=ctl.DIMENSIONS, value="Amplitude", label="Modulated"
    )
    batch_rates = mo.ui.dictionary(
        {
            "gamma": mo.ui.number(0.0, 0.5, 0.01, value=0.0, label="or fix at"),
            "lam": mo.ui.number(0.0, 0.2, 0.005, value=0.0, label="or fix at"),
        }
    )
    batch_free = mo.ui.dictionary(
        {
            "gamma": mo.ui.switch(value=True, label="estimate γ"),
            "lam": mo.ui.switch(value=True, label="estimate λ"),
        }
    )
    return (
        batch_free,
        batch_rates,
        example_dimension,
        example_subject,
        psychopy_columns,
        upload,
    )


@app.cell(hide_code=True)
def _(ctl, example_dimension, example_subject, mo):
    _sessions = ctl.example_sessions(example_subject.value, example_dimension.value)
    example_session = mo.ui.dropdown(
        options=_sessions,
        value=ctl.busiest_session(example_subject.value, example_dimension.value),
        label="Session",
        searchable=True,
        full_width=True,
    )
    return (example_session,)


@app.cell(hide_code=True)
def _(ctl, mo):
    online_settings = mo.ui.dictionary(
        {
            "procedure": mo.ui.dropdown(
                options=ctl.PROCEDURES,
                value="Psi (Bayesian adaptive)",
                label="Procedure",
                full_width=True,
            ),
            "low": mo.ui.number(value=-4.0, label="Lowest intensity"),
            "high": mo.ui.number(value=4.0, label="Highest intensity"),
            "step": mo.ui.number(value=0.5, start=0.0001, label="Staircase step"),
            "max_trials": mo.ui.number(
                start=5, stop=1000, step=5, value=60, label="Stop after (trials)"
            ),
        }
    )
    # Fixed by default, as the procedure assumes: estimating them needs many
    # trials, and each response would wait for a slow four-parameter fit.
    online_rates = mo.ui.dictionary(
        {
            "gamma": mo.ui.number(0.0, 0.5, 0.01, value=0.0, label="fixed at"),
            "lam": mo.ui.number(0.0, 0.2, 0.005, value=0.0, label="fixed at"),
        }
    )
    online_free = mo.ui.dictionary(
        {
            "gamma": mo.ui.switch(value=False, label="estimate γ"),
            "lam": mo.ui.switch(value=False, label="estimate λ"),
        }
    )
    return online_free, online_rates, online_settings


@app.cell(hide_code=True)
def _(ctl, mo):
    get_session, set_session = mo.state(ctl.Session())
    return get_session, set_session


@app.cell(hide_code=True)
def _(ctl, link, online_free, online_rates, online_settings, set_session):
    _s = online_settings.value
    _rates = {
        name: 0.0 if online_free.value[name] else float(online_rates.value[name])
        for name in ctl.RATES
    }
    # A new procedure (and an empty session) whenever its settings change.
    set_session(
        ctl.Session(
            ctl.Settings(
                procedure=_s["procedure"],
                low=float(_s["low"]),
                high=float(_s["high"]),
                step=float(_s["step"]),
                link=link.value,
                gamma=_rates["gamma"],
                lam=_rates["lam"],
                max_trials=int(_s["max_trials"]),
            )
        )
    )
    return


@app.cell(hide_code=True)
def _(get_session):
    online_session = get_session()
    return (online_session,)


@app.cell(hide_code=True)
def _(mo, set_session):
    def _respond(detected):
        def click(count):
            set_session(lambda session: session.record(detected))
            return count + 1

        return click

    def _undo(count):
        set_session(lambda session: session.undo())
        return count + 1

    def _restart(count):
        set_session(lambda session: session.restart())
        return count + 1

    respond_yes = mo.ui.button(
        value=0,
        on_click=_respond(True),
        label="Yes · detected",
        kind="success",
        keyboard_shortcut="Alt-Y",
        tooltip="Record a detection (Alt+Y)",
    )
    respond_no = mo.ui.button(
        value=0,
        on_click=_respond(False),
        label="No · not detected",
        kind="danger",
        keyboard_shortcut="Alt-N",
        tooltip="Record a miss (Alt+N)",
    )
    respond_undo = mo.ui.button(
        value=0,
        on_click=_undo,
        label="Undo",
        keyboard_shortcut="Alt-Z",
        tooltip="Remove the last response (Alt+Z)",
    )
    respond_restart = mo.ui.button(
        value=0, on_click=_restart, label="Start over", tooltip="Clear all responses"
    )
    return respond_no, respond_restart, respond_undo, respond_yes


@app.cell(hide_code=True)
async def _(
    ctl,
    example_dimension,
    example_session,
    example_subject,
    input_mode,
    link,
    online_session,
    pl,
    preset,
    psychopy_columns,
    resample,
    sim_design,
    sim_params,
    sim_spread,
    upload,
):
    if input_mode.value == "Simulation":
        _d = sim_design.value
        _seed = 2024 + resample.value
        _sampling = {v: k for k, v in ctl.SAMPLING.items()}[_d["sampling"]]
        _sim = ctl.simulate(
            sim_params.value,
            link=link.value,
            levels=int(_d["levels"]),
            trials_per_block=int(_d["trials_per_block"]),
            n_blocks=int(_d["n_blocks"]),
            subjects=int(_d["subjects"]),
            block_sd=float(sim_spread.value["block_sd"]),
            subject_sd=float(sim_spread.value["subject_sd"]),
            sampling=_d["sampling"],
            seed=_seed,
        )
        dataset = ctl.Dataset(
            _sim.trials,
            f"{preset.value} observer · {_sampling.lower()} · seed {_seed}",
            truth=_sim.truth.with_columns(pl.lit(link.value).alias("link")),
        )
    elif input_mode.value == "Batch" and upload.value:
        if ctl.IN_BROWSER and any(
            f.name.lower().endswith(".duckdb") for f in upload.value
        ):
            # The browser installs DuckDB (and Arrow, to read it) on first use.
            await ctl.ensure("duckdb")
            await ctl.ensure("pyarrow")
        _columns = {
            field: source.strip()
            for field, source in psychopy_columns.value.items()
            if source.strip()
        }
        _uploads = [
            (f.name, ctl.read_upload(f.name, f.contents, _columns))
            for f in upload.value
        ]
        dataset = ctl.Dataset(
            ctl.combine(_uploads),
            ", ".join(name for name, _ in _uploads),
            notes=tuple(note for _, up in _uploads for note in up.notes),
            errors=tuple(
                f"**{name}**: {up.error}" for name, up in _uploads if up.error
            ),
        )
    elif input_mode.value == "Batch":
        dataset = ctl.Dataset(
            ctl.example_points(
                example_subject.value, example_dimension.value, example_session.value
            ),
            f"Example data · monkey {example_subject.value} · {example_session.value}",
            notes=(
                (
                    "Peripheral nerve cuff stimulation in macaques "
                    "(Schlichenmeyer et al., 2022). Intensity 0 holds the session's "
                    "catch trials, so γ is the false-alarm rate."
                ),
            ),
        )
    else:
        dataset = ctl.Dataset(
            online_session.trials() if online_session.responses else None,
            "Online session",
        )
    return (dataset,)


@app.cell(hide_code=True)
def _(mo):
    sampler = mo.ui.dictionary(
        {
            "draws": mo.ui.number(100, 5000, 100, value=1000, label="draws"),
            "tune": mo.ui.number(100, 5000, 100, value=1000, label="tune"),
            "chains": mo.ui.number(1, 8, 1, value=4, label="chains"),
            "target_accept": mo.ui.number(
                0.8, 0.999, 0.005, value=0.95, label="target accept"
            ),
        }
    )
    sample_button = mo.ui.run_button(label="Sample posterior", kind="success")
    return sample_button, sampler


@app.cell(hide_code=True)
def _(ctl, dataset, fitted, mo, pl):
    _table = (
        ctl.block_table(fitted.params, dataset.truth)
        if fitted is not None
        else pl.DataFrame({"Series": []}, schema={"Series": pl.String})
    )
    _formats = {
        name: "{:.3g}" for name, dtype in _table.schema.items() if dtype.is_float()
    }
    block_picker = mo.ui.table(
        _table,
        selection="multi",
        page_size=10,
        format_mapping=_formats,
        show_column_summaries=False,
        show_download=False,
        label="Select blocks to focus the plot and downloads (none selected = all).",
    )
    return (block_picker,)


@app.cell(hide_code=True)
def _(block_picker, ctl):
    chosen_blocks = ctl.selected_blocks(block_picker.value)
    return (chosen_blocks,)


@app.cell(hide_code=True)
def _(mo):
    x_scale = mo.ui.radio(
        options={"Linear": "linear", "Log": "log", "z-score": "z"},
        value="Linear",
        inline=True,
        label="Intensity axis",
    )
    chart_layers = mo.ui.dictionary(
        {
            "error_bars": mo.ui.checkbox(value=True, label="Error bars"),
            "thresholds": mo.ui.checkbox(value=True, label="Thresholds"),
            "band": mo.ui.checkbox(value=True, label="Credible band"),
            "truth": mo.ui.checkbox(value=True, label="True curves"),
        }
    )
    return chart_layers, x_scale


@app.cell(hide_code=True)
def _(chart_layers, chosen_blocks, dataset, fitted, pa, x_scale):
    psychometric_chart = None
    if dataset.points is not None and not dataset.points.is_empty():
        _show = chart_layers.value
        psychometric_chart = pa.plot.psychometric(
            dataset.points,
            fit=fitted.result if fitted is not None else None,
            band=None if _show["band"] else False,
            truth=dataset.truth if _show["truth"] else None,
            blocks=chosen_blocks,
            x_scale="log" if x_scale.value == "log" else "linear",
            units="z" if x_scale.value == "z" else "raw",
            error_bars=_show["error_bars"],
            thresholds=_show["thresholds"],
            width="container",
            height=380,
        )
    return (psychometric_chart,)


@app.cell(hide_code=True)
def _(ctl, link, mo, show_f):
    equation = mo.md(f"$${ctl.equation(link.value, expanded=show_f.value)}$$")
    return (equation,)


@app.cell(hide_code=True)
def _(ctl, dataset, fitted, mo):
    replay_block = mo.ui.dropdown(
        options=ctl.labels(fitted.params) if fitted is not None else [],
        value=ctl.labels(fitted.params)[0] if fitted is not None else None,
        label="Block",
    )
    _n = 2
    if dataset.data is not None and "Trial" in dataset.data.columns:
        _keys = [k for k in ("Subject", "Block") if k in dataset.data.columns]
        _sizes = dataset.data.group_by(_keys).len() if _keys else None
        _n = max(
            2,
            int(_sizes.get_column("len").max())
            if _sizes is not None
            else dataset.data.height,
        )
    replay_trial = mo.ui.slider(
        1, _n, value=1, label="Trial", show_value=True, full_width=True
    )
    return replay_block, replay_trial


@app.cell(hide_code=True)
def _(ctl, dataset, fit_rates, link, mo, pa, replay_block, replay_trial):
    replay_view = mo.md("Simulate data to replay a block trial by trial.")
    if (
        dataset.data is not None
        and dataset.truth is not None
        and replay_block.value is not None
    ):
        _trials = ctl.block_data(dataset.data, replay_block.value)
        _replay = ctl.replay(
            _trials,
            replay_trial.value,
            link=link.value,
            **ctl.rate_priors(fit_rates),
        )
        _truth = ctl.block_data(dataset.truth, replay_block.value).drop("Series")
        _chart = pa.plot.psychometric(
            _replay.points,
            fit=_replay.curve,
            band=_replay.curve,
            truth=_truth.drop("Subject", "Block", strict=False),
            thresholds=False,
            width="container",
            height=260,
            interactive=False,
        )
        _t = _replay.trial
        _hit = bool(_t["Result"])
        _est = _replay.estimate
        replay_view = mo.vstack(
            [
                mo.callout(
                    mo.md(
                        f"**Trial {replay_trial.value}**: "
                        f"intensity {_t['Intensity']:.3g} → "
                        f"{'hit ✓' if _hit else 'miss ✗'}  \n"
                        f"Posterior: x₀ = {_est['x0']:.3g} ± {_est['x0_sd']:.2g}, "
                        f"k = {_est['k']:.3g} ± {_est['k_sd']:.2g}"
                    ),
                    kind="success" if _hit else "warn",
                ),
                _chart,
            ]
        )
    return (replay_view,)


@app.cell(hide_code=True)
def _(online_session, pa):
    online_history = None
    online_chart = None
    if online_session.responses:
        online_history = online_session.history()
        online_chart = pa.plot.staircase(online_history, width="container", height=200)
    return online_chart, online_history


@app.cell(hide_code=True)
def _(
    batch_free,
    batch_rates,
    ctl,
    example_dimension,
    example_session,
    example_subject,
    fit_method,
    input_mode,
    link,
    mo,
    online_free,
    online_rates,
    online_settings,
    preset,
    psychopy_columns,
    resample,
    sample_button,
    sampler,
    show_f,
    sim_design,
    sim_free,
    sim_params,
    sim_spread,
    upload,
):
    def _rate_row(name):
        return mo.hstack(
            [sim_params[name], sim_free[name]], widths=[4, 1], align="center"
        )

    if input_mode.value == "Simulation":
        _mode_controls = [
            preset,
            mo.md(ctl.PRESETS[preset.value].description).style(
                {"font-size": "0.85rem"}
            ),
            mo.md("**Observer**"),
            sim_params["x0"],
            sim_params["k"],
            _rate_row("gamma"),
            _rate_row("lam"),
            mo.md("**Design**"),
            sim_design["sampling"],
            # Adaptive procedures choose their own intensities.
            *(
                [sim_design["levels"]]
                if sim_design.value["sampling"] in ("balanced", "random")
                else []
            ),
            sim_design["trials_per_block"],
            sim_design["n_blocks"],
            sim_design["subjects"],
            mo.md("Threshold spread"),
            sim_spread["block_sd"],
            sim_spread["subject_sd"],
            resample,
        ]
    elif input_mode.value == "Batch":
        _mode_controls = [
            upload,
            mo.md(
                "Trials need **Intensity** and **Result** (0/1, or 0–3 codes); "
                "points need **Intensity**, **Hits**, and **n trials**. "
                "Optional keys: **Subject**, **Session**, **Block**."
            ).style({"font-size": "0.85rem"}),
            mo.accordion(
                {
                    "PsychoPy column mapping": mo.vstack(
                        [
                            mo.md(
                                "PsychoPy trial-by-trial exports are converted to "
                                "trials, finding each column by its usual name. "
                                "Name a source column here to choose it instead, "
                                "for example **Result** `detect.corr` or "
                                "**Condition** `cue`. A mapping treats every "
                                "uploaded file as a PsychoPy export."
                            ).style({"font-size": "0.85rem"}),
                            *psychopy_columns.elements.values(),
                        ]
                    )
                }
            ),
            mo.md("**Or explore the example data**" if not upload.value else ""),
            *(
                [example_subject, example_dimension, example_session]
                if not upload.value
                else []
            ),
        ]
    else:
        _mode_controls = [
            online_settings["procedure"],
            mo.hstack([online_settings["low"], online_settings["high"]]),
            mo.hstack([online_settings["step"], online_settings["max_trials"]]),
        ]
    _free, _fixed = (
        (online_free, online_rates)
        if input_mode.value == "Online"
        else (batch_free, batch_rates)
    )
    _rates = (
        []
        if input_mode.value == "Simulation"
        else [
            mo.md("**Guess and lapse rates**"),
            *(
                [
                    mo.md(
                        "Fixed by default, as the procedure assumes. Estimating "
                        "them needs many trials and slows each update."
                    ).style({"font-size": "0.85rem"})
                ]
                if input_mode.value == "Online"
                else []
            ),
            mo.hstack([_free["gamma"], _fixed["gamma"]], widths=[1, 1], align="center"),
            mo.hstack([_free["lam"], _fixed["lam"]], widths=[1, 1], align="center"),
        ]
    )
    _pymc = (
        [
            mo.accordion(
                {
                    "Sampler settings": mo.vstack(
                        [
                            mo.hstack([sampler["draws"], sampler["tune"]]),
                            mo.hstack([sampler["chains"], sampler["target_accept"]]),
                        ]
                    )
                }
            ),
            sample_button,
        ]
        if fit_method.value == "pymc"
        else []
    )
    input_panel = mo.vstack(
        [
            input_mode,
            *_mode_controls,
            mo.md("---\n**Model**"),
            link,
            show_f,
            *_rates,
            fit_method,
            *_pymc,
        ],
        gap=0.6,
    )
    return (input_panel,)


@app.cell(hide_code=True)
def _(
    chart_layers,
    ctl,
    dataset,
    equation,
    fit_message,
    fitted,
    input_mode,
    mo,
    online_chart,
    online_session,
    psychometric_chart,
    replay_block,
    replay_trial,
    replay_view,
    respond_no,
    respond_restart,
    respond_undo,
    respond_yes,
    x_scale,
):
    _titles = {
        "Simulation": "## Simulation results",
        "Batch": "## Batch analysis",
        "Online": "## Online session",
    }
    _parts = [mo.md(_titles[input_mode.value]), mo.md(f"*{dataset.label}*")]
    _parts += [mo.callout(mo.md(error), kind="danger") for error in dataset.errors]
    _parts += [mo.callout(mo.md(note), kind="info") for note in dataset.notes]
    if input_mode.value == "Online":
        _done = online_session.finished
        _n = len(online_session.responses)
        _next = (
            "Stopping rule met: the session is complete."
            if _done
            else f"Present intensity **{online_session.next_intensity():.4g}**, "
            "then record the response."
        )
        _estimate = (
            ctl.describe_estimate(online_session.estimate())
            if _n
            else "no responses yet"
        )
        _parts += [
            mo.hstack(
                [
                    mo.stat(
                        f"{online_session.next_intensity():.4g}"
                        if not _done
                        else "done",
                        label="Next intensity",
                        caption=f"trial {_n + 1}",
                        bordered=True,
                    ),
                    mo.stat(_n, label="Responses", bordered=True),
                ],
                justify="start",
                gap=1,
            ),
            mo.md(_next),
            mo.hstack(
                [respond_yes, respond_no, respond_undo, respond_restart],
                justify="start",
                gap=0.5,
            ),
            mo.Html(
                "<div class='pa-keys'><b>Mode: Online</b> · keys "
                "<kbd>Alt</kbd>+<kbd>Y</kbd> yes · <kbd>Alt</kbd>+<kbd>N</kbd> no · "
                "<kbd>Alt</kbd>+<kbd>Z</kbd> undo (when no button has focus)</div>"
            ),
            mo.md(f"Current estimate: {_estimate}"),
        ]
        if online_chart is not None:
            _parts.append(online_chart)
    _toggles = [chart_layers["error_bars"], chart_layers["thresholds"]]
    if fitted is not None and fitted.band is not None:
        _toggles.append(chart_layers["band"])
    if dataset.truth is not None:
        _toggles.append(chart_layers["truth"])
    _parts += [
        equation,
        x_scale,
        mo.hstack(_toggles, gap=1, justify="start", wrap=True),
    ]
    if fit_message:
        _parts.append(mo.callout(mo.md(fit_message), kind="neutral"))
    if psychometric_chart is not None:
        _parts.append(psychometric_chart)
    if input_mode.value == "Simulation":
        _parts.append(
            mo.accordion(
                {
                    "Trial-by-trial replay": mo.vstack(
                        [
                            mo.hstack([replay_block, replay_trial], widths=[1, 3]),
                            replay_view,
                        ]
                    )
                }
            )
        )
    center_panel = mo.vstack(_parts, gap=0.75)
    return (center_panel,)


@app.cell(hide_code=True)
def _(
    chosen_blocks,
    condition_comparison,
    condition_config,
    condition_fit,
    ctl,
    data_format,
    dataset,
    fit_method,
    fit_rates,
    fitted,
    input_mode,
    link,
    mo,
    pa,
    sampler,
    threshold_table,
):
    _fmt = data_format.value
    _single = False
    _sampled = fit_method.value == "pymc" or condition_fit is not None

    def _tables():
        return {
            "trials": ctl.only(dataset.data, chosen_blocks)
            if dataset.data is not None and "Result" in dataset.data.columns
            else None,
            "points": ctl.only(dataset.points, chosen_blocks),
            "blocks": ctl.only(fitted.params, chosen_blocks)
            if fitted is not None
            else None,
            "condition_contrasts": pa.bayes.conditions.contrasts(condition_fit)
            if condition_fit is not None
            else None,
            "condition_comparison": condition_comparison,
            "threshold_tests": threshold_table,
            "analysis": ctl.analysis_record(
                source=dataset.label,
                mode=input_mode.value,
                link=link.value,
                method=fit_method.value,
                rates=fit_rates,
                sampler=sampler.value if _sampled else None,
                conditions=condition_config if condition_fit is not None else None,
            ),
        }

    _name = ctl.export_name(_fmt, prefix=f"{ctl.stamp()}_psychoanalyze", single=_single)
    if _fmt == "duckdb" and ctl.IN_BROWSER:

        async def _data():
            await ctl.ensure("duckdb")
            await ctl.ensure("pyarrow")
            return ctl.export_tables(_tables(), _fmt, zip_single=True).data

    else:

        def _data():
            return ctl.export_tables(_tables(), _fmt, zip_single=True).data

    data_download = mo.download(
        data=_data,
        filename=_name,
        mimetype=ctl.MIMETYPES["duckdb" if _fmt == "duckdb" else "zip"],
        label="Download data",
        disabled=dataset.data is None,
    )
    return (data_download,)


@app.cell(hide_code=True)
def _(ctl, mo):
    data_format = mo.ui.dropdown(
        options=ctl.DATA_FORMATS, value="CSV (zip)", label="Data format"
    )
    chart_format = mo.ui.dropdown(
        options=ctl.CHART_FORMATS, value="SVG", label="Plot format"
    )
    return chart_format, data_format


@app.cell(hide_code=True)
def _(chart_format, ctl, mo, psychometric_chart):
    if not ctl.can_export_charts():
        chart_download = mo.md(
            "Save the plot from its **⋯** menu (SVG or PNG). PDF export needs a "
            "local install: `pip install 'psychoanalyze[export]'`."
        ).style({"font-size": "0.85rem"})
    else:
        _fmt = chart_format.value
        chart_download = mo.download(
            data=lambda: ctl.export_chart(psychometric_chart, _fmt).data,
            filename=f"{ctl.stamp()}_psychometric.{_fmt}",
            mimetype=ctl.MIMETYPES[_fmt],
            label="Download plot",
            disabled=psychometric_chart is None,
        )
    return (chart_download,)


@app.cell(hide_code=True)
def _(chosen_blocks, ctl, dataset, fitted, mo, pa):
    from psychoanalyze.data.blocks import recovery as _recovery

    recovery_chart = None
    if fitted is not None and dataset.truth is not None:
        _params = ctl.only(fitted.params, chosen_blocks)
        _truth = ctl.only(dataset.truth, chosen_blocks)
        if _params is not None and not _params.is_empty():
            _table = _recovery(
                _params.drop("Series", strict=False),
                _truth.drop("Series", strict=False),
                parameters=("x0", "k"),
            )
            if not _table.is_empty():
                # One panel per row: two side by side overflow the column.
                recovery_chart = pa.plot.recovery(
                    _table, columns=1, width=200, height=130
                )
    _stats = []
    if fitted is not None:
        _params = ctl.only(fitted.params, chosen_blocks)
        _stats = [
            mo.stat(
                f"{_params.get_column('x0').mean():.3g}",
                label="Mean threshold",
                caption=f"{_params.height} block{'s' if _params.height != 1 else ''}",
                bordered=True,
            ),
            mo.stat(
                f"{_params.get_column('k').median():.3g}",
                label="Median slope",
                bordered=True,
            ),
        ]
    block_summary = mo.vstack(
        [mo.hstack(_stats, justify="start", gap=0.5)] if _stats else []
    )
    return block_summary, recovery_chart


@app.cell(hide_code=True)
def _(
    block_picker,
    block_summary,
    chart_download,
    chart_format,
    ctl,
    data_download,
    data_format,
    mo,
    recovery_chart,
):
    _parts = [mo.md("## Blocks"), block_summary, block_picker]
    if recovery_chart is not None:
        _parts += [
            mo.md("**Recovery**: estimates against the simulated truth"),
            recovery_chart,
        ]
    _parts += [
        mo.md("## Download"),
        mo.hstack([data_format, data_download], align="end", justify="start"),
        mo.md(
            "Trials, points, and block fits for the selected blocks. "
            "CSV, JSON, and Parquet come zipped; DuckDB holds all tables."
        ).style({"font-size": "0.85rem"}),
        mo.hstack(
            [chart_format, chart_download]
            if ctl.can_export_charts()
            else [chart_download],
            align="end",
            justify="start",
        ),
    ]
    output_panel = mo.vstack(_parts, gap=0.75)
    return (output_panel,)


@app.cell(hide_code=True)
def _(mo):
    prior_inputs = mo.ui.dictionary(
        {
            "x0": mo.ui.text(
                value="",
                placeholder="default: Normal(range center, half range)",
                label="Threshold prior",
                full_width=True,
            ),
            "k": mo.ui.text(
                value="",
                placeholder="default: LogNormal scaled to the range",
                label="Slope prior",
                full_width=True,
            ),
        }
    )
    return (prior_inputs,)


@app.cell(hide_code=True)
def _(pa, prior_inputs):
    prior_error = None
    _given = {name: text for name, text in prior_inputs.value.items() if text.strip()}
    try:
        workflow_priors = pa.bayes.Priors.from_dict(_given)
        workflow_priors.validate()
    except (ValueError, TypeError) as exc:
        workflow_priors, prior_error = pa.bayes.Priors(), str(exc)
    return prior_error, workflow_priors


@app.cell(hide_code=True)
def _(ctl, fitted, mo):
    _labels = ctl.labels(fitted.params) if fitted is not None else []
    bayes_block = mo.ui.dropdown(
        options=_labels,
        value=_labels[0] if _labels else None,
        label="Block",
    )
    return (bayes_block,)


@app.cell(hide_code=True)
def _(
    bayes_block,
    bplot,
    ctl,
    dataset,
    fit_rates,
    link,
    mo,
    pa,
    prior_error,
    workflow_priors,
):
    from dataclasses import replace as _replace

    grid_view = mo.md("Fit some data to explore its posterior.")
    if dataset.points is not None and bayes_block.value is not None:
        _block = ctl.block_data(dataset.points, bayes_block.value)
        _rates = ctl.rate_priors(fit_rates)
        _priors = _replace(workflow_priors, gamma=_rates["gamma"], lam=_rates["lam"])
        try:
            _curves = ctl.prior_curves(
                _block,
                link=link.value,
                priors=_priors,
                gamma=_rates["gamma"],
                lam=_rates["lam"],
            )
            _posterior = pa.bayes.GridPosterior(
                _block.get_column("Intensity"),
                _block.get_column("n trials"),
                _block.get_column("Hits"),
                link=link.value,
                priors=_priors,
            )
            _summary = _posterior.summary(0.95)
            _rows = [
                {
                    "Parameter": label,
                    "Mean": _summary[key],
                    "SD": _summary[f"{key}_sd"],
                    "2.5%": _summary[f"{key}_ci_low"],
                    "97.5%": _summary[f"{key}_ci_high"],
                }
                for key, label in (
                    ("x0", "Threshold x₀"),
                    ("k", "Slope k"),
                    ("gamma", "Guess rate γ"),
                    ("lambda", "Lapse rate λ"),
                )
            ]
            grid_view = mo.vstack(
                [
                    mo.md(
                        "**1 · Prior predictive check.** Curves drawn from the priors "
                        "should cover plausible psychometric functions for these "
                        "intensities, rising across the tested range."
                    ),
                    bplot.spaghetti(_curves, _block, width="container", height=240),
                    mo.md(
                        "**2 · Posterior.** Exact grid posterior of this block "
                        "(solid) against its prior (dashed)."
                    ),
                    bplot.grid_marginals(_posterior, width=170, height=120),
                    mo.ui.table(
                        _rows,
                        selection=None,
                        format_mapping=dict.fromkeys(
                            ("Mean", "SD", "2.5%", "97.5%"), "{:.3g}"
                        ),
                        show_column_summaries=False,
                        show_download=False,
                    ),
                    mo.md(
                        "Priors: "
                        + ", ".join(
                            f"{k} ~ {v}"
                            for k, v in _posterior.priors.describe().items()
                            # The grid has no population-level parameters.
                            if k in ("x0", "k", "gamma", "lambda")
                        )
                    ),
                ]
            )
        except (ValueError, TypeError) as exc:
            grid_view = mo.callout(
                mo.md(f"Could not compute the posterior: {exc}"), kind="danger"
            )
    if prior_error:
        grid_view = mo.vstack(
            [mo.callout(mo.md(prior_error), kind="danger"), grid_view]
        )
    return (grid_view,)


@app.cell(hide_code=True)
def _(ctl, mo):
    pymc_ok = ctl.installed("pymc")
    workflow_model = mo.ui.dictionary(
        {
            "pooling": mo.ui.dropdown(
                options={
                    "Partial (hierarchical)": "partial",
                    "None (independent blocks)": "none",
                    "Complete (one curve)": "complete",
                },
                value="Partial (hierarchical)",
                label="Pooling",
            ),
            "slope": mo.ui.dropdown(
                options={
                    "Per block": "block",
                    "Per subject": "subject",
                    "Shared": "shared",
                },
                value="Per block",
                label="Slopes",
            ),
            "likelihood": mo.ui.dropdown(
                options={
                    "Binomial": "binomial",
                    "Beta-binomial (overdispersed)": "beta-binomial",
                },
                value="Binomial",
                label="Likelihood",
            ),
        }
    )
    workflow_run = mo.ui.run_button(
        label="Run the workflow", kind="success", disabled=not pymc_ok
    )
    compare_run = mo.ui.run_button(label="Compare pooling", disabled=not pymc_ok)
    sensitivity_run = mo.ui.run_button(
        label="Check prior sensitivity", disabled=not pymc_ok
    )
    return compare_run, pymc_ok, sensitivity_run, workflow_model, workflow_run


@app.cell(hide_code=True)
def _(
    ctl,
    dataset,
    fit_rates,
    link,
    mo,
    sampler,
    workflow_model,
    workflow_priors,
    workflow_run,
):
    workflow_fit, workflow_error = None, None
    if workflow_run.value and dataset.data is not None:
        _cache = ctl.fit_cache()
        _settings = sampler.value
        _rates = {
            name: ctl.RATE_PRIORS[name] if value is None else value
            for name, value in fit_rates.items()
        }
        try:
            with mo.status.spinner(title="Sampling with NUTS…"):
                workflow_fit, _ = _cache.fit(
                    dataset.data,
                    link=link.value,
                    priors=workflow_priors,
                    draws=int(_settings["draws"]),
                    tune=int(_settings["tune"]),
                    chains=int(_settings["chains"]),
                    target_accept=float(_settings["target_accept"]),
                    seed=1,
                    **_rates,
                    **workflow_model.value,
                )
        except Exception as exc:  # noqa: BLE001 - shown to the user
            workflow_error = str(exc)
    return workflow_error, workflow_fit


@app.cell(hide_code=True)
def _(bplot, ctl, mo, pa, workflow_error, workflow_fit):
    if workflow_error:
        workflow_view = mo.callout(
            mo.md(f"Sampling failed: {workflow_error}"), kind="danger"
        )
    elif workflow_fit is None:
        workflow_view = mo.md(
            "Press **Run the workflow** to sample the posterior with NUTS, then "
            "check convergence, posterior predictions, and shrinkage."
        )
    else:
        _diag = workflow_fit.diagnose()
        _checks = workflow_fit.ppc_pvalues()
        # Maximum likelihood with the same rates fixed or estimated, for the
        # forest plot's reference.
        _priors = workflow_fit.spec.priors
        _mle = pa.fit(
            workflow_fit.design.points.drop("Series"),
            link=workflow_fit.spec.link,
            **{
                name: value if isinstance(value, int | float) else "free"
                for name, value in (("gamma", _priors.gamma), ("lam", _priors.lam))
            },
        )
        _sections = {
            "3 · Convergence": mo.vstack(
                [
                    mo.callout(
                        mo.md(
                            "No convergence problems."
                            if _diag.ok
                            else "\n".join(f"- {w}" for w in _diag.warnings)
                        ),
                        kind="success" if _diag.ok else "warn",
                    ),
                    bplot.trace(workflow_fit, max_draws=200, width=480),
                ]
            ),
            "4 · Posterior": mo.vstack(
                [
                    bplot.posterior(workflow_fit, "x0", width="container"),
                    bplot.forest(workflow_fit.params(), reference=_mle.params),
                ]
                + (
                    [bplot.shrinkage(workflow_fit.shrinkage())]
                    if workflow_fit.spec.pooling == "partial"
                    else []
                )
            ),
            "5 · Posterior predictive check": mo.vstack(
                [
                    mo.ui.table(
                        _checks,
                        selection=None,
                        show_column_summaries=False,
                        show_download=False,
                    ),
                    bplot.posterior_predictive(workflow_fit),
                ]
            ),
            "Report and samples": mo.hstack(
                [
                    mo.download(
                        data=workflow_fit.report().encode(),
                        filename="psychoanalyze-report.md",
                        mimetype="text/markdown",
                        label="Report (Markdown)",
                    ),
                    mo.download(
                        data=lambda: ctl.netcdf_bytes(workflow_fit),
                        filename="psychoanalyze-samples.nc",
                        mimetype="application/x-netcdf",
                        label="Samples (NetCDF)",
                    ),
                ],
                justify="start",
            ),
        }
        workflow_view = mo.accordion(
            _sections, multiple=True, expanded=["3 · Convergence"]
        )
    return (workflow_view,)


@app.cell(hide_code=True)
def _(
    bplot,
    compare_run,
    ctl,
    dataset,
    fit_rates,
    link,
    mo,
    pa,
    sampler,
    sensitivity_run,
    workflow_model,
    workflow_priors,
):
    comparison_view = None
    if (compare_run.value or sensitivity_run.value) and dataset.data is not None:
        _cache = ctl.fit_cache()
        _settings = {
            "draws": int(sampler.value["draws"]),
            "tune": int(sampler.value["tune"]),
            "chains": int(sampler.value["chains"]),
            "seed": 1,
        }
        _rates = {
            name: ctl.RATE_PRIORS[name] if value is None else value
            for name, value in fit_rates.items()
        }
        # The model chosen above, so the comparison and the sensitivity check
        # are about the model being fitted (and reuse its cached samples).
        _model = {
            "link": link.value,
            "priors": workflow_priors,
            **workflow_model.value,
            **_rates,
        }
        try:
            if compare_run.value:
                with mo.status.spinner(title="Fitting three pooling structures…"):
                    _fits = {
                        name: _cache.fit(
                            dataset.data,
                            **{**_model, "pooling": name},
                            target_accept=float(sampler.value["target_accept"]),
                            **_settings,
                        )[0]
                        for name in ("partial", "none", "complete")
                    }
                    _table = pa.bayes.compare(_fits)
                comparison_view = mo.vstack(
                    [
                        mo.md(
                            "Expected log predictive density by leave-one-out "
                            "cross-validation (higher is better)."
                        ),
                        bplot.compare(_table),
                        mo.ui.table(
                            pa.bayes.elpd_difference_z(_table),
                            selection=None,
                            show_column_summaries=False,
                            show_download=False,
                        ),
                    ]
                )
            else:
                with mo.status.spinner(
                    title="Refitting with wider and narrower priors…"
                ):
                    _result = pa.bayes.sensitivity(
                        dataset.data, scales=(0.5, 1.0, 2.0), **_model, **_settings
                    )
                comparison_view = mo.vstack(
                    [
                        mo.callout(
                            mo.md(
                                "Estimates are robust to the threshold prior's width."
                                if _result.robust
                                else "Some estimates move with the prior's width: "
                                "the data alone do not pin them down."
                            ),
                            kind="success" if _result.robust else "warn",
                        ),
                        bplot.sensitivity(_result),
                    ]
                )
        except Exception as exc:  # noqa: BLE001 - shown to the user
            comparison_view = mo.callout(mo.md(f"Failed: {exc}"), kind="danger")
    return (comparison_view,)


@app.cell(hide_code=True)
def _(
    bayes_block,
    compare_run,
    comparison_view,
    grid_view,
    mo,
    prior_inputs,
    pymc_ok,
    sampler,
    sensitivity_run,
    workflow_model,
    workflow_run,
    workflow_view,
):
    _intro = mo.md(
        "The Bayesian workflow (Gelman et al., 2020) checks a model at every step: "
        "**priors** against plausible data, the **sampler** for convergence, the "
        "**fit** against the observed data, **alternative models** against each "
        "other, and the conclusions against the **prior's** influence."
    )
    _pymc = (
        mo.vstack(
            [
                mo.md("### Hierarchical model (PyMC)"),
                mo.hstack(list(workflow_model.elements.values()), justify="start"),
                # The same settings as the Fit menu's PyMC option.
                mo.accordion(
                    {
                        "Sampler settings": mo.hstack(
                            list(sampler.elements.values()), justify="start"
                        )
                    }
                ),
                mo.hstack(
                    [workflow_run, compare_run, sensitivity_run], justify="start"
                ),
                workflow_view,
                comparison_view if comparison_view is not None else mo.md(""),
            ]
        )
        if pymc_ok
        else mo.callout(
            mo.md(
                "Hierarchical models need PyMC, which does not run in the browser. "
                "Install PsychoAnalyze locally with "
                "`pip install 'psychoanalyze[bayes,app]'` and run `psychoanalyze app` "
                "to sample, diagnose, compare, and check sensitivity."
            ),
            kind="info",
        )
    )
    bayes_panel = mo.vstack(
        [
            _intro,
            mo.hstack(
                [prior_inputs["x0"], prior_inputs["k"], bayes_block],
                widths=[2, 2, 1],
                align="end",
            ),
            mo.md("### Per-block posterior (grid)"),
            grid_view,
            _pymc,
        ],
        gap=1,
    )
    return (bayes_panel,)


@app.cell(hide_code=True)
def _(ctl, mo):
    condition_pymc = ctl.installed("pymc")
    condition_text = mo.ui.text_area(
        value=ctl.DEFAULT_CONDITION_SETTINGS,
        label="Model settings (JSON)",
        rows=16,
        full_width=True,
    )
    condition_compare = mo.ui.checkbox(
        label="Also compare shared and separate thresholds (PSIS-LOO)"
    )
    condition_run = mo.ui.run_button(
        label="Fit conditions", kind="success", disabled=not condition_pymc
    )
    threshold_settings = mo.ui.dictionary(
        {
            "guess": mo.ui.number(0.0, 0.99, 0.01, value=0.5, label="guess rate"),
            "lapse": mo.ui.number(0.0, 0.5, 0.005, value=0.02, label="lapse rate"),
            "simulations": mo.ui.number(19, 9999, 10, value=199, label="simulations"),
        }
    )
    threshold_run = mo.ui.run_button(label="Run the test")
    return (
        condition_compare,
        condition_pymc,
        condition_run,
        condition_text,
        threshold_run,
        threshold_settings,
    )


@app.cell(hide_code=True)
def _(
    condition_compare,
    condition_run,
    condition_text,
    ctl,
    dataset,
    mo,
    pa,
    sampler,
):
    condition_fit, condition_comparison = None, None
    condition_config, condition_error = None, None
    if ctl.has_conditions(dataset.data):
        _count = dataset.data.get_column(ctl.CONDITION).drop_nulls().n_unique()
        try:
            condition_config = ctl.condition_settings(condition_text.value, _count)
        except ValueError as exc:
            condition_error = str(exc)
    if condition_run.value and condition_config is not None:
        _s = sampler.value
        _options = {
            "draws": int(_s["draws"]),
            "tune": int(_s["tune"]),
            "chains": int(_s["chains"]),
            "target_accept": float(_s["target_accept"]),
            "seed": 1,
        }
        _model = pa.bayes.conditions
        try:
            with mo.status.spinner(title="Sampling the condition model…"):
                if condition_compare.value:
                    _fits = {
                        name: _model.fit(
                            dataset.data, config=config, log_likelihood=True, **_options
                        )
                        for name, config in _model.threshold_configs(
                            condition_config
                        ).items()
                    }
                    condition_comparison = _model.compare(_fits)
                    condition_fit = _fits[
                        "Separate thresholds"
                        if condition_config.threshold.mode == "separate"
                        else "Shared threshold"
                    ]
                else:
                    condition_fit = _model.fit(
                        dataset.data, config=condition_config, **_options
                    )
        except Exception as exc:  # noqa: BLE001 - shown to the user
            condition_error = f"Sampling failed: {exc}"
    return condition_comparison, condition_config, condition_error, condition_fit


@app.cell(hide_code=True)
def _(ctl, dataset, mo, threshold_run, threshold_settings):
    threshold_table, threshold_error = None, None
    if threshold_run.value and ctl.has_conditions(dataset.data):
        _s = threshold_settings.value
        try:
            with mo.status.spinner(title="Simulating under shared thresholds…"):
                threshold_table = ctl.threshold_tests(
                    dataset.data,
                    guess=float(_s["guess"]),
                    lapse=float(_s["lapse"]),
                    simulations=int(_s["simulations"]),
                )
        except Exception as exc:  # noqa: BLE001 - shown to the user
            threshold_error = str(exc)
    return threshold_error, threshold_table


@app.cell(hide_code=True)
def _(
    condition_compare,
    condition_comparison,
    condition_error,
    condition_fit,
    condition_pymc,
    condition_run,
    condition_text,
    ctl,
    dataset,
    mo,
    pa,
    threshold_error,
    threshold_run,
    threshold_settings,
    threshold_table,
):
    def _table(frame):
        return mo.ui.table(
            frame,
            selection=None,
            show_column_summaries=False,
            show_download=False,
            format_mapping={
                c: "{:.4g}" for c, t in frame.schema.items() if t.is_float()
            },
        )

    _intro = mo.md(
        "Compare thresholds between experimental conditions measured in the same "
        "subjects, such as with and without a cue. The threshold is each curve's "
        "midpoint, and the first condition in sorted order is the reference."
    )
    if not ctl.has_conditions(dataset.data):
        conditions_panel = mo.vstack(
            [
                _intro,
                mo.callout(
                    mo.md(
                        "The current data have no **Condition** column with two or "
                        "more labels. In **Batch**, upload trials or points with "
                        "one; for a PsychoPy export, name its condition column "
                        "under **PsychoPy column mapping**."
                    ),
                    kind="info",
                ),
            ]
        )
    else:
        _bayes = [
            mo.md("### Bayesian condition fit (PyMC)"),
            mo.md(
                "The defaults describe two-alternative forced choice: separate "
                "thresholds, a shared slope and lapse rate, the guess rate fixed at "
                "0.5, and a baseline offset per subject. Edit the settings to "
                "share, separate, or fix each parameter (`mode`), or change the "
                "curve `family`. Sampling uses the **Sampler settings** of the "
                "**Model** section."
            ).style({"font-size": "0.9rem"}),
            condition_text,
            condition_compare,
        ]
        if condition_pymc:
            _bayes.append(condition_run)
        else:
            _bayes.append(
                mo.callout(
                    mo.md(
                        "Condition fits need PyMC, which does not run in the "
                        "browser. Install PsychoAnalyze locally with "
                        "`pip install 'psychoanalyze[bayes,app]'`. The "
                        "likelihood-ratio test below runs here."
                    ),
                    kind="info",
                )
            )
        if condition_error:
            _bayes.append(mo.callout(mo.md(condition_error), kind="danger"))
        if condition_fit is not None:
            _model = pa.bayes.conditions
            _contrasts = _model.contrasts(condition_fit).rename(
                {
                    "condition": "Condition",
                    "reference": "Reference",
                    "median": "Difference",
                    "lower": "5%",
                    "upper": "95%",
                    "p_positive": "P(difference > 0)",
                }
            )
            _problems = ctl.condition_problems(_model.diagnostics(condition_fit))
            _bayes += [
                mo.md(
                    "**Threshold differences from the reference**: posterior "
                    "median and 90% credible interval, in stimulus units."
                ),
                _table(_contrasts),
                mo.callout(
                    mo.md(
                        "No convergence problems."
                        if not _problems
                        else "\n".join(f"- {p}" for p in _problems)
                    ),
                    kind="success" if not _problems else "warn",
                ),
                ctl.condition_chart(dataset.data, condition_fit),
            ]
            if condition_comparison is not None:
                _bayes += [
                    mo.md(
                        "**Shared or separate thresholds?** Ranked by expected log "
                        "predictive density (ELPD), higher is better; "
                        "`elpd_diff` is the difference from the best and `dse` its "
                        "standard error."
                    ),
                    _table(condition_comparison),
                ]
        elif condition_pymc and not condition_error:
            _bayes.append(
                mo.md("Press **Fit conditions** to sample the model with NUTS.")
            )
        _test = [
            mo.md("### Likelihood-ratio test"),
            mo.md(
                "For each subject, tests one logistic threshold for every condition "
                "against one per condition, with a shared slope and fixed guess and "
                "lapse rates, calibrated by simulating from the shared-threshold fit."
            ).style({"font-size": "0.9rem"}),
            mo.hstack(list(threshold_settings.elements.values()), justify="start"),
            threshold_run,
        ]
        if threshold_error:
            _test.append(mo.callout(mo.md(threshold_error), kind="danger"))
        if threshold_table is not None:
            _test.append(_table(threshold_table))
        conditions_panel = mo.vstack([_intro, *_bayes, *_test], gap=1)
    return (conditions_panel,)


@app.cell(hide_code=True)
def _(ctl, mo):
    adaptive_controls = mo.ui.dictionary(
        {
            "procedure": mo.ui.dropdown(
                options=ctl.PROCEDURES,
                value="Psi (Bayesian adaptive)",
                label="Procedure",
            ),
            "trials": mo.ui.slider(
                10, 300, step=10, value=80, label="Trials", show_value=True
            ),
        }
    )
    adaptive_rerun = mo.ui.button(
        value=0, on_click=lambda count: count + 1, label="🎲 Run again"
    )
    return adaptive_controls, adaptive_rerun


@app.cell(hide_code=True)
def _(adaptive_controls, adaptive_rerun, ctl, link, mo, pa, sim_params):
    _p = sim_params.value
    _observer = pa.Psychometric(
        x0=_p["x0"], k=_p["k"], gamma=_p["gamma"], lam=_p["lam"], link=link.value
    )
    _low, _high = _observer.range(0.005, 0.995)
    _procedure = ctl.Settings(
        procedure=adaptive_controls.value["procedure"],
        low=_low,
        high=_high,
        step=(_high - _low) / 16,
        link=link.value,
        gamma=_p["gamma"],
    ).make()
    _history = pa.adaptive.run(
        _procedure,
        _observer,
        int(adaptive_controls.value["trials"]),
        seed=adaptive_rerun.value,
    )
    _estimate = _procedure.estimate()
    _charts = [pa.plot.staircase(_history, threshold=_observer.x0, width="container")]
    if "x0_mean" in _history.columns:
        _charts.append(
            pa.plot.convergence(_history, truth=_observer.x0, width="container")
        )
    adaptive_panel = mo.vstack(
        [
            mo.md(
                "An adaptive procedure chooses each trial's intensity from the "
                "responses so far. Here it tests the simulation's observer (set in "
                "the Simulation panel): compare how quickly each procedure homes "
                "in on the threshold."
            ),
            mo.hstack(
                [
                    adaptive_controls["procedure"],
                    adaptive_controls["trials"],
                    adaptive_rerun,
                ],
                justify="start",
                align="end",
            ),
            mo.hstack(
                [
                    mo.stat(
                        f"{_observer.x0:.3g}", label="True threshold", bordered=True
                    ),
                    *[
                        mo.stat(value, label=label, bordered=True)
                        for label, value in ctl.estimate_stats(_estimate)
                    ],
                ],
                justify="start",
                wrap=True,
            ),
            *_charts,
        ],
        gap=1,
    )
    return (adaptive_panel,)


@app.cell(hide_code=True)
def _(ctl, dataset, fit_rates, mo, pa):
    links_panel = mo.vstack(
        [
            mo.md(
                "Each family maps intensity to detection probability differently. "
                "All curves share the same threshold and slope at threshold."
            ),
            pa.plot.link_functions(width="container"),
        ]
    )
    if dataset.data is not None and dataset.n_trials >= 3:
        _positive = bool((dataset.points.get_column("Intensity") > 0).all())
        _links = [
            name
            for name in ctl.LINKS.values()
            if _positive or not pa.links.get_link(name).log_x
        ]
        try:
            _table = pa.compare_links(
                dataset.data,
                links=_links,
                gamma="free" if fit_rates["gamma"] is None else fit_rates["gamma"],
                lam="free" if fit_rates["lam"] is None else fit_rates["lam"],
            )
            links_panel = mo.vstack(
                [
                    links_panel,
                    mo.md(
                        "**Which family fits the current data best?** Lower AIC and "
                        "BIC are better."
                        + (
                            ""
                            if _positive
                            else " Weibull and Quick need positive intensities."
                        )
                    ),
                    mo.ui.table(
                        _table,
                        selection=None,
                        show_column_summaries=False,
                        show_download=False,
                        format_mapping={
                            c: "{:.4g}"
                            for c, t in _table.schema.items()
                            if t.is_float()
                        },
                    ),
                ]
            )
        except Exception as exc:  # noqa: BLE001 - shown to the user
            links_panel = mo.vstack(
                [
                    links_panel,
                    mo.callout(mo.md(f"Comparison failed: {exc}"), kind="warn"),
                ]
            )
    return (links_panel,)


@app.cell(hide_code=True)
def _(ctl, mo):
    weber_controls = mo.ui.dictionary(
        {
            "dimension": mo.ui.dropdown(
                options=ctl.DIMENSIONS, value="Amplitude", label="Modulated"
            ),
            "model": mo.ui.dropdown(
                options={
                    "Near-miss power law": "power",
                    "Weber's law (proportional)": "linear",
                    "Affine (Weber plus constant)": "affine",
                },
                value="Near-miss power law",
                label="Model",
            ),
            "subjects": mo.ui.multiselect(
                options=["U", "Y"], value=["Y"], label="Subjects"
            ),
            "log": mo.ui.checkbox(value=True, label="Log–log axes"),
        }
    )
    return (weber_controls,)


@app.cell(hide_code=True)
def _(mo, pa, pl, weber_controls):
    import warnings as _warnings

    from psychoanalyze.analysis import weber as _weber

    _c = weber_controls.value
    _data = pa.datasets.nerve_cuff_weber(dimension=_c["dimension"]).filter(
        pl.col("Subject").is_in(_c["subjects"] or ["Y"])
    )
    with _warnings.catch_warnings(record=True) as _caught:
        _warnings.simplefilter("always")
        _table = _weber.fit_groups(_data, ["Subject"], model=_c["model"])
        _fits = {
            subject: _weber.fit(
                _data.filter(pl.col("Subject") == subject), model=_c["model"]
            )
            for subject in _table.get_column("Subject").to_list()
        }
    _chart = pa.plot.weber(
        _data,
        _fits,
        color="Subject",
        domain=["U", "Y"],
        log_log=_c["log"],
        x_title="Reference charge (nC)",
        y_title="Difference threshold ΔQ (nC)",
        width="container",
    )
    weber_panel = mo.vstack(
        [
            mo.md(
                "Weber's law says the just-noticeable difference grows in proportion "
                "to the reference intensity (ΔI = k·I). Here, difference thresholds "
                "for electrical stimulation charge, from the same macaques."
            ),
            mo.hstack(
                list(weber_controls.elements.values()), justify="start", align="end"
            ),
            _chart,
            mo.ui.table(
                _table,
                selection=None,
                show_column_summaries=False,
                show_download=False,
                format_mapping={
                    c: "{:.3g}" for c, t in _table.schema.items() if t.is_float()
                },
            ),
            *[
                mo.md(f"*{message}*").style({"font-size": "0.85rem"})
                for message in dict.fromkeys(str(w.message) for w in _caught)
            ],
        ],
        gap=1,
    )
    return (weber_panel,)


@app.cell(hide_code=True)
def _(mo):
    sd_subject = mo.ui.dropdown(
        options={"Monkey U": "U", "Monkey Y": "Y", "Monkey Z": "Z"},
        value="Monkey U",
        label="Subject",
    )
    sd_model = mo.ui.dropdown(
        options={
            "Weiss (linear charge)": "weiss",
            "Lapicque (exponential)": "lapicque",
        },
        value="Weiss (linear charge)",
        label="Model",
    )
    return sd_model, sd_subject


@app.cell(hide_code=True)
def _(ctl, mo, sd_subject):
    sd_session = mo.ui.dropdown(
        options=ctl.strength_duration_sessions(sd_subject.value),
        value=ctl.busiest_strength_duration_session(sd_subject.value),
        label="Session and electrodes",
        full_width=True,
    )
    return (sd_session,)


@app.cell(hide_code=True)
def _(ctl, mo, pa, pl, sd_model, sd_session, sd_subject):
    from psychoanalyze.analysis import strength_duration as _sd

    sd_panel_body = mo.md("No session with enough pulse widths for this subject.")
    if sd_session.value is not None:
        _date, _active, _return = sd_session.value
        _points = ctl.example_points(sd_subject.value, date=_date).filter(
            pl.col("Active Channels") == _active, pl.col("Return Channels") == _return
        )
        _fits = ctl.fit_example(_points)
        _pairs = _sd.from_fits(_fits)
        try:
            _fit = _sd.fit(_pairs, model=sd_model.value)
            _d = _fit.to_dict()
            sd_panel_body = mo.vstack(
                [
                    mo.hstack(
                        [
                            mo.stat(
                                f"{_d['Irh']:.3g} μA",
                                label="Rheobase",
                                caption=ctl.interval_text(
                                    _d["Irh_ci_low"], _d["Irh_ci_high"]
                                ),
                                bordered=True,
                            ),
                            mo.stat(
                                f"{_d['τ']:.3g} μs",
                                label="Chronaxie",
                                caption=ctl.interval_text(
                                    _d["τ_ci_low"], _d["τ_ci_high"]
                                ),
                                bordered=True,
                            ),
                            mo.stat(f"{_d['R²']:.2f}", label="R²", bordered=True),
                        ],
                        justify="start",
                    ),
                    pa.plot.strength_duration(_pairs, _fit, width="container"),
                ]
            )
        except ValueError as exc:
            sd_panel_body = mo.callout(mo.md(f"Could not fit: {exc}"), kind="warn")
    sd_panel = mo.vstack(
        [
            mo.md(
                "Shorter pulses need more current: thresholds trace a "
                "strength–duration curve with a **rheobase** (the current needed "
                "for very long pulses) and a **chronaxie** (the pulse width at "
                "twice rheobase). Each session's blocks are fitted first, then "
                "the curve is fitted to their thresholds."
            ),
            mo.hstack([sd_subject, sd_model], justify="start"),
            sd_session,
            sd_panel_body,
        ],
        gap=1,
    )
    return (sd_panel,)


@app.cell(hide_code=True)
def _(mo):
    time_controls = mo.ui.dictionary(
        {
            "subjects": mo.ui.multiselect(
                options=["U", "Y", "Z"], value=["U", "Y"], label="Subjects"
            ),
            "fixed": mo.ui.dropdown(
                options={
                    "200 μs pulses": 200.0,
                    "100 μs pulses": 100.0,
                    "50 μs pulses": 50.0,
                },
                value="200 μs pulses",
                label="Amplitude blocks at",
            ),
        }
    )
    time_run = mo.ui.run_button(label="Fit every session", kind="success")
    return time_controls, time_run


@app.cell(hide_code=True)
def _(ctl, mo, pa, pl, time_controls, time_run):
    from psychoanalyze.analysis import longitudinal as _longitudinal

    time_body = mo.md(
        "Press **Fit every session** to fit all amplitude blocks of the chosen "
        "subjects (a few seconds locally, longer in the browser)."
    )
    if time_run.value:
        _c = time_controls.value
        _points = ctl.example_points(dimension="Amp").filter(
            pl.col("Subject").is_in(_c["subjects"] or ["U"]),
            pl.col("Fixed") == _c["fixed"],
        )
        _n = _points.get_column("Block").n_unique()
        with mo.status.progress_bar(
            total=_n, title="Fitting blocks", remove_on_exit=True
        ) as _bar:
            _fits = ctl.fit_example(_points, progress=_bar.update)
        _over = _longitudinal.thresholds_over_time(ctl.with_days(_fits))
        _trend = _longitudinal.trend(_over)
        time_body = mo.vstack(
            [
                pa.plot.thresholds_over_time(
                    _over,
                    trend=_trend,
                    y_title="Threshold amplitude (μA)",
                    width="container",
                ),
                mo.ui.table(
                    _trend,
                    selection=None,
                    show_column_summaries=False,
                    show_download=False,
                    format_mapping={
                        c: "{:.3g}" for c, t in _trend.schema.items() if t.is_float()
                    },
                ),
                mo.md(
                    "Days count from implantation (from the first session for "
                    "monkey Z, whose implant date is unknown)."
                ).style({"font-size": "0.85rem"}),
            ]
        )
    time_panel = mo.vstack(
        [
            mo.md(
                "Do thresholds drift over months of implantation? Each session's "
                "blocks are fitted, averaged per day, and a linear trend is fitted "
                "per subject."
            ),
            mo.hstack(
                [time_controls["subjects"], time_controls["fixed"], time_run],
                justify="start",
                align="end",
            ),
            time_body,
        ],
        gap=1,
    )
    return (time_panel,)


@app.cell(hide_code=True)
def _(ctl, mo):
    contract_schema = mo.ui.dropdown(
        options=ctl.schema_titles(), value="Trials", label="Table"
    )
    return (contract_schema,)


@app.cell(hide_code=True)
def _(contract_schema, ctl, mo, pa):
    contract_panel = mo.vstack(
        [
            mo.md(
                "Every table PsychoAnalyze reads or writes follows a data contract "
                "(Open Data Contract Standard, `data-contract.odcs.yaml`). Column "
                "names are matched case-insensitively, and common aliases are "
                "renamed on input."
            ),
            contract_schema,
            mo.md(pa.schemas.SCHEMAS[contract_schema.value].description),
            mo.ui.table(
                ctl.contract(contract_schema.value),
                selection=None,
                show_column_summaries=False,
                show_download=False,
                wrapped_columns=["Description"],
            ),
        ],
        gap=1,
    )
    return (contract_panel,)


@app.cell(hide_code=True)
def _(ctl, mo, pa):
    _where = (
        "This copy runs entirely in your browser (WebAssembly): no data leave "
        "your machine."
        if ctl.IN_BROWSER
        else "This copy runs on your machine."
    )
    about_panel = mo.md(
        f"""
**PsychoAnalyze {pa.__version__}** is an open-source Python library and dashboard for
psychophysics: simulating experiments, fitting psychometric functions by maximum
likelihood or Bayesian inference, running adaptive procedures, and analysing
thresholds across sessions.

- Documentation: [{ctl.DOCS_URL}]({ctl.DOCS_URL})
- Source code and issues: [{ctl.REPO_URL}]({ctl.REPO_URL})
- Install: `pip install psychoanalyze`, or `pip install 'psychoanalyze[all]'` for
  Bayesian models, the dashboard, and figure export; run the dashboard locally with
  `psychoanalyze app`.

The example data come from {pa.datasets.CITATION}

{_where}
"""
    )
    return (about_panel,)


if __name__ == "__main__":
    app.run()
