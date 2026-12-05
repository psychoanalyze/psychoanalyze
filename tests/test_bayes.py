"""Priors, model specifications, grid posteriors, and Bayesian plots (no PyMC)."""

import math
import sys

import numpy as np
import polars as pl
import pytest
from scipy import stats
from typer.testing import CliRunner

import psychoanalyze as pa
from psychoanalyze import bayes
from psychoanalyze.bayes import priors as pr
from psychoanalyze.bayes.spec import ModelSpec, Priors
from psychoanalyze.cli import app
from psychoanalyze.plot import bayes as bplot

runner = CliRunner()

PRIORS = [
    (pr.Normal(1.0, 2.0), stats.norm(1, 2)),
    (pr.Uniform(-1.0, 3.0), stats.uniform(-1, 4)),
    (pr.LogNormal(0.5, 0.8), stats.lognorm(s=0.8, scale=math.exp(0.5))),
    (pr.HalfNormal(2.0), stats.halfnorm(scale=2)),
    (pr.Gamma(2.0, 0.5), stats.gamma(2, scale=2)),
    (pr.Exponential(3.0), stats.expon(scale=1 / 3)),
    (pr.Beta(1.0, 19.0), stats.beta(1, 19)),
]


@pytest.mark.parametrize(("prior", "frozen"), PRIORS, ids=lambda p: type(p).__name__)
def test_prior_densities_match_scipy(prior, frozen):
    x = np.linspace(0.05, 0.95, 7)
    np.testing.assert_allclose(prior.logpdf(x), frozen.logpdf(x))
    np.testing.assert_allclose(prior.pdf(x), frozen.pdf(x))
    np.testing.assert_allclose(prior.interval(0.9), frozen.interval(0.9))
    assert prior.mean == pytest.approx(frozen.mean())
    assert prior.sd == pytest.approx(frozen.std())


@pytest.mark.parametrize(
    "prior", [p for p, _ in PRIORS], ids=lambda p: type(p).__name__
)
def test_notation_round_trips(prior):
    assert pr.parse(str(prior)) == prior


def test_parse_accepts_positional_named_and_greek_arguments():
    assert pr.parse("normal(100, 50)") == pr.Normal(100, 50)
    assert pr.parse("Normal(mu=100, sd=50)") == pr.Normal(100, 50)
    assert pr.parse("Normal(μ=-1.5, σ=0.5)") == pr.Normal(-1.5, 0.5)
    assert pr.parse("Beta(α=1, β=9)") == pr.Beta(1, 9)
    assert pr.parse("Uniform(low=-1, high=1)") == pr.Uniform(-1, 1)
    assert pr.parse("Exponential(lambda=2)") == pr.Exponential(2)
    assert pr.coerce(0.02) == 0.02
    assert pr.coerce("HalfNormal(1)") == pr.HalfNormal(1)


@pytest.mark.parametrize(
    "text",
    [
        "Normal",
        "Cauchy(0, 1)",
        "Normal(0, 1, 2)",
        "Normal(tau=1)",
        "Normal(0, 0)",
        "HalfNormal(-1)",
        "Uniform(1, 0)",
        "Beta(1, nan)",
        "Gamma(2, 1e999)",
    ],
)
def test_parse_rejects_invalid_priors(text):
    with pytest.raises(ValueError):
        pr.parse(text)


def test_rescaling_is_a_change_of_variables():
    assert pr.Normal(10.0, 4.0).shift_scale(6.0, 2.0) == pr.Normal(2.0, 2.0)
    assert pr.Uniform(0.0, 4.0).shift_scale(2.0, 2.0) == pr.Uniform(-1.0, 1.0)
    base = pr.LogNormal(0.0, 1.0)
    assert base.times(3.0).mean == pytest.approx(3 * base.mean)
    assert pr.HalfNormal(1.0).times(2.0) == pr.HalfNormal(2.0)
    assert pr.Gamma(2.0, 1.0).times(2.0).mean == pytest.approx(4.0)
    assert pr.Exponential(1.0).times(5.0).mean == pytest.approx(5.0)
    assert pr.Uniform(1.0, 3.0).times(2.0) == pr.Uniform(2.0, 6.0)


def test_samples_follow_the_prior():
    draws = pr.Gamma(2.0, 0.5).sample(20_000, rng=0)
    assert draws.mean() == pytest.approx(4.0, rel=0.03)
    assert draws.min() > 0
    assert pr.Beta(1, 19).sample((3, 4), rng=1).shape == (3, 4)


def test_priors_from_dict_resolves_aliases_and_numbers():
    priors = Priors.from_dict(
        {
            "threshold": "Normal(1, 2)",
            "slope": "LogNormal(0, 1)",
            "lambda": 0.02,
            "gamma": "Beta(1, 9)",
        }
    )
    assert priors.x0 == pr.Normal(1, 2)
    assert priors.k == pr.LogNormal(0, 1)
    assert priors.lam == 0.02
    assert priors.gamma == pr.Beta(1, 9)


def test_default_priors_scale_with_the_tested_range():
    narrow = Priors().resolved(np.array([0.0, 1.0]))
    wide = Priors().resolved(np.array([0.0, 100.0]))
    assert narrow.x0 == pr.Normal(0.5, 0.5)
    assert wide.x0 == pr.Normal(50.0, 50.0)
    assert isinstance(wide.k, pr.LogNormal)
    assert isinstance(narrow.k, pr.LogNormal)
    assert wide.k.mu == pytest.approx(narrow.k.mu - math.log(100))
    assert wide.x0_sd == pr.HalfNormal(25.0)
    kept = Priors(x0=pr.Normal(3, 1)).resolved(np.array([0.0, 1.0]))
    assert kept.x0 == pr.Normal(3, 1)
    assert set(kept.describe()) >= {"x0", "k", "lambda"}
    assert Priors(gamma=0.5).describe()["gamma"] == "fixed at 0.5"


def test_incompatible_priors_are_rejected():
    with pytest.raises(TypeError, match="threshold"):
        Priors(x0=pr.HalfNormal(1)).validate()
    with pytest.raises(TypeError, match="slope"):
        Priors(k=pr.Normal(0, 1)).validate()
    with pytest.raises(TypeError, match="Beta"):
        Priors(lam=pr.HalfNormal(0.1)).validate()
    with pytest.raises(ValueError, match="lam"):
        Priors(lam=1.5).validate()
    with pytest.raises(ValueError, match="pooling"):
        ModelSpec(pooling="sometimes")  # type: ignore[arg-type]


def test_model_spec_labels():
    assert ModelSpec().label() == "logistic, partial pooling"
    spec = ModelSpec(link="weibull", pooling="none", likelihood="beta-binomial")
    assert spec.label() == "weibull, none pooling, beta-binomial"
    assert spec.link_().log_x


@pytest.fixture(scope="module")
def replicated():
    """Twenty blocks from the same observer (x0=1, k=3), to check calibration."""
    return pa.simulate({"x0": 1.0, "k": 3.0}, n_blocks=20, trials_per_level=30, seed=7)


def test_grid_credible_intervals_are_calibrated(replicated):
    result = bayes.fit_grid(replicated.trials, lam=0.0)
    params = result.params
    assert params.height == 20
    covered = params.filter(
        (pl.col("x0_ci_low") <= 1.0) & (pl.col("x0_ci_high") >= 1.0)
    ).height
    assert covered >= 16
    assert params.get_column("x0").mean() == pytest.approx(1.0, abs=0.1)
    assert params.get_column("k").median() == pytest.approx(3.0, rel=0.35)
    assert (params.get_column("x0_ci_low") < params.get_column("x0")).all()
    assert (params.get_column("x0") < params.get_column("x0_ci_high")).all()


def test_grid_fit_matches_maximum_likelihood_with_lots_of_data():
    sim = pa.simulate({"x0": 2.0, "k": 2.0}, trials_per_level=400, seed=11)
    grid = bayes.fit_grid(sim.trials, lam=0.0, resolution="fine")
    mle = pa.fit(sim.trials)
    assert grid.params["x0"][0] == pytest.approx(mle.params["x0"][0], abs=0.05)
    assert grid.params["k"][0] == pytest.approx(mle.params["k"][0], rel=0.1)


def test_grid_curves_keep_key_dtypes(trials):
    result = bayes.fit_grid(trials)
    curves = result.curves(n=25)
    assert curves.columns == ["Subject", "Block", "Intensity", "psi", "lower", "upper"]
    assert curves.schema["Block"] == trials.schema["Block"]
    assert curves.height == 4 * 25
    assert (
        (curves["lower"] <= curves["psi"]) & (curves["psi"] <= curves["upper"])
    ).all()
    joined = curves.join(result.params, on=["Subject", "Block"])
    assert joined.height == curves.height
    psis = result.psychometrics()
    assert set(psis) == {("A", 0), ("A", 1), ("B", 0), ("B", 1)}


def test_grid_posterior_marginals_and_samples():
    sim = pa.simulate({"x0": 0.5, "k": 4.0, "lam": 0.03}, trials_per_level=50, seed=2)
    points = pa.data.points.from_trials(sim.trials)
    posterior = bayes.GridPosterior(
        points["Intensity"], points["n trials"], points["Hits"], resolution="coarse"
    )
    for name in ("x0", "k", "gamma", "lam"):
        values, probs = posterior.marginal(name)
        assert probs.sum() == pytest.approx(1.0)
        assert values.shape == probs.shape
    draws = posterior.sample(500, rng=1)
    assert draws.columns == ["x0", "k", "gamma", "lambda"]
    assert draws.height == 500
    assert (draws["gamma"] == 0).all()
    assert 0 < draws["lambda"].mean() < 0.1


def test_grid_free_rates_and_log_families():
    sim = pa.simulate(
        pa.Psychometric(x0=2.0, k=4.0, gamma=0.2, link="weibull"),
        trials_per_level=60,
        seed=5,
    )
    result = bayes.fit_grid(sim.trials, link="weibull", gamma="Beta(2, 8)")
    row = result.params.row(0, named=True)
    assert row["link"] == "weibull"
    assert row["x0"] == pytest.approx(2.0, rel=0.2)
    assert row["gamma_ci_low"] < 0.2 < row["gamma_ci_high"]
    with pytest.raises(ValueError, match="positive"):
        bayes.fit_grid(
            pl.DataFrame({"Intensity": [-1.0, 1.0], "Result": [0, 1]}), link="weibull"
        )


def test_grid_rejects_incompatible_priors(small_trials):
    with pytest.raises(TypeError, match="slope"):
        bayes.fit_grid(small_trials, priors={"k": "Normal(0, 1)"})


def test_forest_and_psychometric_plots_accept_grid_fits(trials):
    result = bayes.fit_grid(trials)
    mle = pa.fit(trials)
    forest = bplot.forest(result.params, reference=mle.params).to_dict()
    assert len(forest["layer"]) == 2
    chart = pa.plot.psychometric(fit=result, interactive=False).to_dict()
    marks = {layer["mark"]["type"] for layer in chart["layer"]}
    assert {"area", "line", "rule", "circle"} <= marks
    single = bplot.forest(result.params, "k").to_dict()
    assert single["layer"][0]["encoding"]["color"]["legend"] is None


def test_table_plots_render():
    comparison = pl.DataFrame(
        {
            "model": ["hierarchical", "independent"],
            "elpd": [-40.0, -45.0],
            "se": [3.0, 4.0],
            "elpd_diff": [0.0, -5.0],
            "weight": [0.9, 0.1],
            "warning": [False, True],
        }
    )
    spec = bplot.compare(comparison).to_dict()
    assert spec["layer"][-1]["mark"]["type"] == "text"
    shrink = pl.DataFrame(
        {
            "Series": ["A · 0", "A · 1"],
            "independent": [1.4, 0.6],
            "pooled": [1.2, 0.8],
            "population": [1.0, 1.0],
        }
    )
    layers = bplot.shrinkage(shrink).to_dict()["layer"]
    assert [layer["mark"]["type"] for layer in layers] == [
        "rule",
        "point",
        "rule",
        "text",
    ]


class _SampledFit:
    """Stands in for a sampled `BayesFit`: draws in long format, as `draws` returns."""

    def __init__(self, chains: int, n_draws: int, blocks: int) -> None:
        rng = np.random.default_rng(0)
        grid = pl.DataFrame({"chain": range(chains)}).join(
            pl.DataFrame({"draw": range(n_draws)}), how="cross"
        )
        frames = [
            grid.with_columns(
                pl.lit(parameter).alias("parameter"),
                pl.lit(f"A · {block}").alias("block"),
                pl.Series("value", rng.normal(size=grid.height)),
            )
            for parameter in ("x0", "k")
            for block in range(blocks)
        ]
        self._draws = pl.concat(frames)

    def draws(self, var_names):
        return self._draws.filter(pl.col("parameter").is_in(var_names))


def test_trace_stays_under_altairs_row_limit():
    # The default sampler: 4 chains of 1000 draws. Two parameters of three blocks
    # thinned to 400 draws per chain would embed 8000 rows; Altair refuses > 5000.
    spec = bplot.trace(_SampledFit(chains=4, n_draws=1000, blocks=3)).to_dict()
    (rows,) = spec["datasets"].values()
    assert len(rows) <= bplot.MAX_TRACE_ROWS
    per_line = pl.DataFrame(rows).group_by("Parameter", "Chain").len()
    assert per_line.get_column("len").n_unique() == 1  # every line thinned alike


def test_trace_keeps_max_draws_when_it_fits():
    spec = bplot.trace(_SampledFit(chains=2, n_draws=100, blocks=1), max_draws=50)
    (rows,) = spec.to_dict()["datasets"].values()
    assert len(rows) == 2 * 2 * 50  # parameters × chains × draws


def test_sampler_falls_back_when_nutpie_cannot_load(monkeypatch):
    from psychoanalyze.bayes.workflow import _sampler

    assert _sampler("pymc") == "pymc"
    assert _sampler("nutpie") == "nutpie"
    # As inside marimo without matplotlib: installed, but its import fails.
    monkeypatch.setitem(sys.modules, "nutpie", None)
    assert _sampler("auto") == "pymc"


def test_elpd_difference_z():
    table = pl.DataFrame({"elpd_diff": [0.0, -4.0], "dse": [0.0, 1.0]})
    z = bayes.elpd_difference_z(table)["z"].to_list()
    assert z == [None, -4.0]
    assert "z" not in bayes.elpd_difference_z(table.drop("dse")).columns


def test_cache_key_tracks_data_and_settings(trials):
    key = bayes.cache_key(trials, {"draws": 100})
    assert key == bayes.cache_key(trials.reverse(), {"draws": 100})
    assert key != bayes.cache_key(trials, {"draws": 200})
    assert key != bayes.cache_key(trials.head(trials.height - 1), {"draws": 100})


@pytest.fixture
def trial_file(tmp_path, trials):
    path = tmp_path / "trials.csv"
    trials.write_csv(path)
    return path


def test_cli_grid_fit(trial_file, tmp_path):
    pytest.importorskip("vl_convert")  # --plot saves an SVG
    out = tmp_path / "params.csv"
    plot = tmp_path / "curves.svg"
    result = runner.invoke(
        app,
        [
            "bayes",
            str(trial_file),
            "--method",
            "grid",
            "--prior",
            "x0=Normal(1, 1)",
            "--lam",
            "0",
            "-o",
            str(out),
            "--plot",
            str(plot),
        ],
    )
    assert result.exit_code == 0, result.output
    params = pl.read_csv(out)
    assert {"x0", "x0_ci_low", "x0_ci_high", "k"} <= set(params.columns)
    assert params.height == 4
    assert plot.read_text().startswith("<svg")


@pytest.mark.parametrize(
    ("args", "code"),
    [
        (["--prior", "x0"], 2),
        (["--prior", "k=Normal(0, 1)"], 1),
        (["--prior", "x0=Normal(0, -1)"], 1),
        (["--report", "report.md"], 2),
    ],
)
def test_cli_grid_errors(trial_file, args, code):
    result = runner.invoke(app, ["bayes", str(trial_file), "--method", "grid", *args])
    assert result.exit_code == code, result.output
