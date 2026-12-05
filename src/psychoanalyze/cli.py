"""Command-line interface for PsychoAnalyze.

Run `psychoanalyze --help` for the command list. Every command reads and writes
the formats supported by [`psychoanalyze.data.io`][psychoanalyze.data.io]
(CSV, TSV, Parquet, JSON, NDJSON, ZIP, DuckDB), inferred from file extensions.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, cast

import numpy as np
import polars as pl
import typer

import psychoanalyze
from psychoanalyze.data import io as pa_io
from psychoanalyze.data import points as pa_points
from psychoanalyze.data import psychopy
from psychoanalyze.schemas import GROUP_KEYS, SCHEMAS, SchemaError

if TYPE_CHECKING:
    from psychoanalyze.bayes import BayesFit
    from psychoanalyze.fitting import ParamSpec

app = typer.Typer(
    name="psychoanalyze",
    help="Interactive data simulation and analysis for psychophysics.",
    no_args_is_help=True,
    rich_markup_mode="markdown",
)


class CIChoice(StrEnum):
    """Interval methods for `fit`."""

    wald = "wald"
    bootstrap = "bootstrap"
    none = "none"


class Method(StrEnum):
    """Adaptive procedures."""

    staircase = "staircase"
    weighted = "weighted"
    psi = "psi"


class BayesMethod(StrEnum):
    """Posterior computation for `bayes`."""

    auto = "auto"
    grid = "grid"
    mcmc = "mcmc"


Output = Annotated[
    Path | None,
    typer.Option(
        "--output", "-o", help="Write the result here (format from extension)."
    ),
]
Link = Annotated[
    str,
    typer.Option(help="Sigmoid family: logit, probit, cloglog, weibull, quick, ..."),
]
Rate = Annotated[
    str,
    typer.Option(help="Fixed value, `free`, or `low,high` bounds."),
]
Seed = Annotated[int | None, typer.Option(help="Random seed for reproducibility.")]


def _rate(text: str) -> ParamSpec:
    value = text.strip().lower()
    if value == "free":
        return "free"
    if "," in value:
        low, high = (float(part) for part in value.split(",", 1))
        return (low, high)
    return float(value)


ESTIMATE_COLUMNS = (
    "Source",
    *GROUP_KEYS,
    "x0",
    "x0_ci_low",
    "x0_ci_high",
    "k",
    "k_ci_low",
    "k_ci_high",
    "gamma",
    "lambda",
    "converged",
    "p_gof",
)
"""Columns of a parameter table printed to the terminal (files get them all)."""


def _show(df: pl.DataFrame, output: Path | None) -> None:
    if output is not None:
        pa_io.write(df, output)
        typer.echo(f"Wrote {df.height} rows to {output}")
        return
    with pl.Config(tbl_rows=40, tbl_cols=20, tbl_width_chars=160, fmt_str_lengths=40):
        typer.echo(df)


def _show_params(df: pl.DataFrame, output: Path | None) -> None:
    """Show the key estimates on screen, or write the full table to `output`."""
    if output is None:
        df = df.select(c for c in ESTIMATE_COLUMNS if c in df.columns)
    _show(df, output)


def _read(path: Path) -> pl.DataFrame:
    """Read a data file, converting a PsychoPy wide export to trials."""
    try:
        df = pa_io.read(path)
        if not psychopy.is_wide(df.columns):
            return df
        trials = psychopy.read(path)
    except (OSError, ValueError, KeyError) as exc:
        typer.secho(f"Could not read {path}: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"Read PsychoPy export {path}: {trials.height} trials", err=True)
    return trials


@app.callback()
def main() -> None:
    """Interactive data simulation and analysis for psychophysics."""


@app.command()
def version() -> None:
    """Print the installed PsychoAnalyze version."""
    typer.echo(psychoanalyze.__version__)


@app.command()
def simulate(
    x0: Annotated[float, typer.Option(help="Population threshold.")] = 0.0,
    k: Annotated[float, typer.Option(help="Population slope.")] = 1.0,
    gamma: Annotated[float, typer.Option(help="Guess rate.")] = 0.0,
    lam: Annotated[float, typer.Option(help="Lapse rate.")] = 0.0,
    link: Link = "logistic",
    levels: Annotated[int, typer.Option(help="Number of stimulus levels.")] = 7,
    trials_per_level: Annotated[
        int, typer.Option(help="Trials per level per block.")
    ] = 20,
    blocks: Annotated[int, typer.Option(help="Blocks per subject.")] = 1,
    subjects: Annotated[int, typer.Option(help="Number of subjects.")] = 1,
    block_sd: Annotated[float, typer.Option(help="Between-block threshold SD.")] = 0.0,
    subject_sd: Annotated[
        float, typer.Option(help="Between-subject threshold SD.")
    ] = 0.0,
    seed: Seed = None,
    output: Output = None,
    truth: Annotated[
        Path | None, typer.Option(help="Also write the generating parameters here.")
    ] = None,
) -> None:
    """Simulate a method-of-constant-stimuli experiment."""
    sim = psychoanalyze.simulate(
        psychoanalyze.Psychometric(x0=x0, k=k, gamma=gamma, lam=lam, link=link),
        levels=levels,
        trials_per_level=trials_per_level,
        n_blocks=blocks,
        subjects=subjects,
        block_spread=block_sd,
        subject_spread=subject_sd,
        seed=seed,
    )
    if truth is not None:
        pa_io.write(sim.truth, truth)
    _show(sim.trials, output)


@app.command()
def validate(
    path: Annotated[Path, typer.Argument(help="Data file to check.")],
    schema: Annotated[
        str, typer.Option(help=f"One of: {', '.join(SCHEMAS)}.")
    ] = "trials",
) -> None:
    """Check a file against the data contract."""
    df = _read(path)
    if schema not in SCHEMAS:
        typer.secho(f"Unknown schema {schema!r}", fg=typer.colors.RED, err=True)
        raise typer.Exit(2)
    try:
        valid = SCHEMAS[schema].validate(df)
    except SchemaError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    columns = ", ".join(valid.columns)
    typer.secho(
        f"{path}: valid {schema} data ({valid.height} rows, columns: {columns})",
        fg=typer.colors.GREEN,
    )


@app.command()
def points(
    path: Annotated[Path, typer.Argument(help="Trial data.")],
    ci: Annotated[
        str,
        typer.Option(help="wilson, jeffreys, clopper-pearson, agresti-coull, wald."),
    ] = "wilson",
    output: Output = None,
) -> None:
    """Aggregate trials into points with binomial confidence intervals."""
    try:
        result = pa_points.from_trials(_read(path), ci=cast("pa_points.CIMethod", ci))
    except SchemaError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    _show(result, output)


@app.command()
def fit(
    paths: Annotated[
        list[Path], typer.Argument(help="One or more trial or point files.")
    ],
    link: Link = "logistic",
    gamma: Rate = "0",
    lam: Rate = "0",
    ci: Annotated[CIChoice, typer.Option(help="Interval method.")] = CIChoice.wald,
    n_boot: Annotated[int, typer.Option(help="Bootstrap replicates.")] = 200,
    seed: Seed = None,
    output: Output = None,
    plot: Annotated[
        Path | None, typer.Option(help="Save a psychometric plot (svg/png/pdf/html).")
    ] = None,
) -> None:
    """Fit a psychometric function to every block by maximum likelihood."""
    frames = []
    last = None
    for path in paths:
        try:
            result = psychoanalyze.fit(
                _read(path),
                link=link,
                gamma=_rate(gamma),
                lam=_rate(lam),
                ci=None if ci is CIChoice.none else ci.value,  # type: ignore[arg-type]
                n_boot=n_boot,
                seed=seed,
            )
        except (SchemaError, ValueError) as exc:
            typer.secho(f"{path}: {exc}", fg=typer.colors.RED, err=True)
            raise typer.Exit(1) from exc
        params = result.params
        if len(paths) > 1:
            params = params.with_columns(pl.lit(path.name).alias("Source"))
        frames.append(params)
        last = result
    combined = pl.concat(frames, how="diagonal_relaxed")
    if plot is not None and last is not None:
        psychoanalyze.plot.save(last.plot(), plot)
        typer.echo(f"Saved plot to {plot}")
    _show_params(combined, output)


@app.command()
def compare(
    path: Annotated[Path, typer.Argument(help="Trial or point data.")],
    links: Annotated[
        str, typer.Option(help="Comma-separated families.")
    ] = "logistic,normal,gumbel,weibull",
    gamma: Rate = "0",
    lam: Rate = "0",
    output: Output = None,
) -> None:
    """Compare sigmoid families by AIC and BIC."""
    table = psychoanalyze.compare_links(
        _read(path),
        links=[name.strip() for name in links.split(",") if name.strip()],
        gamma=_rate(gamma),
        lam=_rate(lam),
    )
    _show(table, output)


@app.command()
def plot(
    path: Annotated[Path, typer.Argument(help="Trial or point data.")],
    output: Annotated[
        Path, typer.Option("--output", "-o", help="svg, png, pdf, html, or json.")
    ],
    link: Link = "logistic",
    gamma: Rate = "0",
    lam: Rate = "0",
    log_x: Annotated[bool, typer.Option(help="Log intensity axis.")] = False,
    title: Annotated[str | None, typer.Option(help="Chart title.")] = None,
) -> None:
    """Fit and plot psychometric functions."""
    result = psychoanalyze.fit(
        _read(path), link=link, gamma=_rate(gamma), lam=_rate(lam), ci=None
    )
    psychoanalyze.plot.use_theme()
    chart = psychoanalyze.plot.psychometric(
        fit=result, x_scale="log" if log_x else "linear", title=title, interactive=False
    )
    psychoanalyze.plot.save(chart, output)
    typer.echo(f"Saved plot to {output}")


@app.command()
def adaptive(
    method: Annotated[Method, typer.Option(help="Adaptive procedure.")] = Method.psi,
    x0: Annotated[float, typer.Option(help="Simulated observer's threshold.")] = 0.0,
    k: Annotated[float, typer.Option(help="Simulated observer's slope.")] = 1.0,
    gamma: Annotated[
        float, typer.Option(help="Simulated observer's guess rate.")
    ] = 0.0,
    lam: Annotated[float, typer.Option(help="Simulated observer's lapse rate.")] = 0.0,
    link: Link = "logistic",
    trials: Annotated[int, typer.Option(help="Number of trials.")] = 100,
    low: Annotated[float, typer.Option(help="Lowest stimulus level.")] = -4.0,
    high: Annotated[float, typer.Option(help="Highest stimulus level.")] = 4.0,
    start: Annotated[
        float | None, typer.Option(help="Staircase start (default: high).")
    ] = None,
    step: Annotated[float, typer.Option(help="Staircase step size.")] = 0.5,
    target: Annotated[float, typer.Option(help="Weighted staircase target.")] = 0.75,
    seed: Seed = None,
    output: Output = None,
) -> None:
    """Run an adaptive procedure against a simulated observer."""
    observer = psychoanalyze.Psychometric(x0=x0, k=k, gamma=gamma, lam=lam, link=link)
    proc: psychoanalyze.adaptive.Procedure
    if method is Method.psi:
        proc = psychoanalyze.adaptive.PsiMethod(
            levels=np.linspace(low, high, 41), gamma=gamma, link=link
        )
    elif method is Method.weighted:
        proc = psychoanalyze.adaptive.Staircase.weighted(
            start=high if start is None else start, step=step, target=target
        )
    else:
        proc = psychoanalyze.adaptive.Staircase.transformed(
            start=high if start is None else start, step=step, n_down=3
        )
    history = psychoanalyze.adaptive.run(proc, observer, trials, seed=seed)
    estimate = ", ".join(f"{key}={value:.4g}" for key, value in proc.estimate().items())
    typer.echo(f"{method.value}: {estimate}", err=output is None)
    _show(history, output)


def _prior_value(text: str) -> str | float:
    """A number (fixed value) or prior notation such as `Beta(1, 19)`."""
    try:
        return float(text)
    except ValueError:
        return text


def _warn_problems(result: BayesFit) -> None:
    """Print convergence and posterior predictive problems to stderr."""
    problems = list(result.diagnose().warnings)
    failed = result.ppc_pvalues().filter(pl.col("verdict") == "FAIL")
    problems += [
        f"posterior predictive {row['statistic']} p = {row['p_value']:.3f}: "
        "the model may not fit these data"
        for row in failed.iter_rows(named=True)
    ]
    for problem in problems:
        typer.secho(f"⚠ {problem}", fg=typer.colors.YELLOW, err=True)


def _priors(entries: list[str] | None) -> dict[str, str | float]:
    priors: dict[str, str | float] = {}
    for entry in entries or []:
        name, sep, value = entry.partition("=")
        if not sep or not name.strip() or not value.strip():
            typer.secho(
                f"Expected NAME=PRIOR (e.g. x0='Normal(100, 50)'), got {entry!r}",
                fg=typer.colors.RED,
                err=True,
            )
            raise typer.Exit(2)
        priors[name.strip()] = _prior_value(value.strip())
    return priors


@app.command()
def bayes(
    path: Annotated[Path, typer.Argument(help="Trial or point data.")],
    method: Annotated[
        BayesMethod,
        typer.Option(
            help="`mcmc` (PyMC; needs the `bayes` extra), `grid` (exact, per block), "
            "or `auto` (mcmc when PyMC is installed)."
        ),
    ] = BayesMethod.auto,
    link: Link = "logistic",
    pooling: Annotated[
        str, typer.Option(help="mcmc: `partial` (hierarchical), `none`, or `complete`.")
    ] = "partial",
    likelihood: Annotated[
        str, typer.Option(help="mcmc: `binomial` or `beta-binomial`.")
    ] = "binomial",
    prior: Annotated[
        list[str] | None,
        typer.Option(
            "--prior",
            help="A prior as NAME=PRIOR, e.g. `x0='Normal(100, 50)'` or "
            "`k='LogNormal(0, 1)'` (repeatable).",
        ),
    ] = None,
    gamma: Annotated[
        str,
        typer.Option(help="Guess rate: a fixed value or a prior like `Beta(1, 9)`."),
    ] = "0",
    lam: Annotated[
        str, typer.Option(help="Lapse rate: a fixed value or a prior.")
    ] = "Beta(1, 19)",
    draws: Annotated[int, typer.Option(help="mcmc: draws per chain.")] = 1000,
    tune: Annotated[int, typer.Option(help="mcmc: tuning steps per chain.")] = 1000,
    chains: Annotated[int, typer.Option(help="mcmc: number of chains.")] = 4,
    seed: Seed = None,
    output: Output = None,
    report: Annotated[
        Path | None, typer.Option(help="mcmc: write a Markdown workflow report here.")
    ] = None,
    netcdf: Annotated[
        Path | None, typer.Option(help="mcmc: save all samples to this NetCDF file.")
    ] = None,
    plot: Annotated[
        Path | None,
        typer.Option(help="Save psychometric curves with credible bands here."),
    ] = None,
) -> None:
    """Fit psychometric functions by Bayesian inference.

    Prints posterior means with 95% credible intervals for every block. With
    `mcmc`, also checks convergence and posterior predictive fit.
    """
    import importlib.util  # noqa: PLC0415

    from psychoanalyze import bayes as pa_bayes  # noqa: PLC0415

    data = _read(path)
    priors = _priors(prior)
    use_mcmc = method is BayesMethod.mcmc or (
        method is BayesMethod.auto and importlib.util.find_spec("pymc") is not None
    )
    try:
        if use_mcmc:
            result = pa_bayes.fit(
                data,
                link=link,
                pooling=pooling,
                likelihood=likelihood,
                priors=priors,
                gamma=_prior_value(gamma),
                lam=_prior_value(lam),
                draws=draws,
                tune=tune,
                chains=chains,
                seed=seed,
            )
            params = result.params()
            _warn_problems(result)
            if report is not None:
                report.write_text(result.report(), encoding="utf-8")
                typer.echo(f"Wrote report to {report}", err=True)
            if netcdf is not None:
                result.to_netcdf(netcdf)
                typer.echo(f"Saved samples to {netcdf}", err=True)
        else:
            if report is not None or netcdf is not None:
                typer.secho(
                    "--report and --netcdf need --method mcmc",
                    fg=typer.colors.RED,
                    err=True,
                )
                raise typer.Exit(2)
            result = pa_bayes.fit_grid(
                data,
                link=link,
                priors=priors,
                gamma=_prior_value(gamma),
                lam=_prior_value(lam),
            )
            params = result.params
    except ImportError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    except (SchemaError, ValueError, TypeError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    if plot is not None:
        psychoanalyze.plot.save(
            psychoanalyze.plot.psychometric(fit=result, interactive=False), plot
        )
        typer.echo(f"Saved plot to {plot}", err=True)
    _show_params(params, output)


@app.command("app")
def dashboard(
    edit: Annotated[
        bool, typer.Option(help="Open the notebook in the marimo editor.")
    ] = False,
    port: Annotated[int | None, typer.Option(help="Port to serve on.")] = None,
    headless: Annotated[
        bool, typer.Option(help="Serve without opening a browser.")
    ] = False,
) -> None:
    """Open the interactive dashboard in the browser (needs the `app` extra)."""
    import importlib.util  # noqa: PLC0415
    import subprocess  # noqa: PLC0415
    import sys  # noqa: PLC0415

    from psychoanalyze.dashboard import APP_PATH  # noqa: PLC0415

    if importlib.util.find_spec("marimo") is None:
        typer.secho(
            "The dashboard needs marimo: pip install 'psychoanalyze[app]'",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(1)
    command = [sys.executable, "-m", "marimo", "edit" if edit else "run", str(APP_PATH)]
    if port is not None:
        command += ["--port", str(port)]
    if headless:
        command.append("--headless")
    raise typer.Exit(subprocess.call(command))  # noqa: S603


datasets_app = typer.Typer(
    help="Real data bundled with PsychoAnalyze.", no_args_is_help=True
)
app.add_typer(datasets_app, name="datasets")


@datasets_app.command("list")
def datasets_list() -> None:
    """List the bundled datasets."""
    from psychoanalyze import datasets  # noqa: PLC0415

    for dataset in datasets.DATASETS.values():
        typer.secho(dataset.name, bold=True)
        typer.echo(f"  {dataset.description}")
    typer.echo(f"\nSource: {datasets.CITATION}")


@datasets_app.command("export")
def datasets_export(
    name: Annotated[str, typer.Argument(help="Dataset name (see `datasets list`).")],
    output: Output = None,
) -> None:
    """Write a bundled dataset to a file (or print it)."""
    from psychoanalyze import datasets  # noqa: PLC0415

    try:
        df = datasets.load(name)
    except KeyError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(2) from exc
    _show(df, output)


def _group_columns(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


@app.command()
def weber(
    path: Annotated[Path, typer.Argument(help="JND table (standard and threshold).")],
    model: Annotated[str, typer.Option(help="power, linear, or affine.")] = "power",
    by: Annotated[str, typer.Option(help="Comma-separated grouping columns.")] = "",
    standard: Annotated[
        str, typer.Option(help="Standard-intensity column.")
    ] = "Standard",
    jnd: Annotated[
        str, typer.Option(help="Just-noticeable-difference column.")
    ] = "threshold",
    output: Output = None,
    plot: Annotated[Path | None, typer.Option(help="Save a Weber plot.")] = None,
) -> None:
    """Fit Weber's law (or its near-miss power law) to JND estimates."""
    from psychoanalyze.analysis import weber as pa_weber  # noqa: PLC0415

    df = _read(path)
    kind = cast("pa_weber.Model", model)
    groups = _group_columns(by)
    if groups:
        table = pa_weber.fit_groups(df, groups, model=kind, standard=standard, jnd=jnd)
    else:
        result = pa_weber.fit(df, model=kind, standard=standard, jnd=jnd)
        table = pl.DataFrame([result.to_dict()])
        if plot is not None:
            chart = psychoanalyze.plot.weber(
                df, result, standard=standard, jnd=jnd, log_log=model == "power"
            )
            psychoanalyze.plot.save(chart, plot)
    _show(table, output)


@app.command("strength-duration")
def strength_duration(
    path: Annotated[Path, typer.Argument(help="Pulse widths and threshold currents.")],
    model: Annotated[str, typer.Option(help="weiss or lapicque.")] = "weiss",
    by: Annotated[str, typer.Option(help="Comma-separated grouping columns.")] = "",
    pulse_width: Annotated[
        str, typer.Option(help="Pulse-width column.")
    ] = "Pulse Width",
    threshold: Annotated[
        str, typer.Option(help="Threshold-current column.")
    ] = "threshold",
    output: Output = None,
    plot: Annotated[
        Path | None, typer.Option(help="Save a strength-duration plot.")
    ] = None,
) -> None:
    """Fit a strength-duration curve (rheobase and chronaxie)."""
    from psychoanalyze.analysis import strength_duration as pa_sd  # noqa: PLC0415

    df = _read(path)
    kind = cast("pa_sd.Model", model)
    groups = _group_columns(by)
    try:
        if groups:
            table = pa_sd.fit_groups(
                df, groups, model=kind, pulse_width=pulse_width, threshold=threshold
            )
        else:
            result = pa_sd.fit(
                df, model=kind, pulse_width=pulse_width, threshold=threshold
            )
            table = pl.DataFrame([result.to_dict()])
            if plot is not None:
                chart = psychoanalyze.plot.strength_duration(
                    df, result, pulse_width=pulse_width, threshold=threshold
                )
                psychoanalyze.plot.save(chart, plot)
    except ValueError as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(1) from exc
    _show(table, output)


if __name__ == "__main__":  # pragma: no cover
    app()
