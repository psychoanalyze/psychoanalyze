"""The PyMC Bayesian workflow: sampling, diagnostics, checks, comparison, plots."""

import numpy as np
import polars as pl
import pytest
from typer.testing import CliRunner

import psychoanalyze as pa
from psychoanalyze import bayes
from psychoanalyze.cli import app
from psychoanalyze.plot import bayes as bplot

pytestmark = [pytest.mark.slow, pytest.mark.bayes]

pytest.importorskip("pymc")

SAMPLING = {"draws": 300, "tune": 300, "chains": 2}


@pytest.fixture(scope="module")
def simulation() -> pa.Simulation:
    return pa.simulate(
        {"x0": 1.0, "k": 3.0, "lam": 0.02},
        n_blocks=3,
        subjects=2,
        trials_per_level=15,
        subject_spread={"x0": 0.3},
        block_spread={"x0": 0.15},
        seed=3,
    )


@pytest.fixture(scope="module")
def hierarchical(simulation) -> bayes.BayesFit:
    return bayes.fit(simulation.trials, seed=1, **SAMPLING)


@pytest.fixture(scope="module")
def independent(simulation) -> bayes.BayesFit:
    return bayes.fit(
        simulation.trials,
        pooling="none",
        seed=1,
        prior_predictive=False,
        posterior_predictive=False,
        **SAMPLING,
    )


SHARED_COLUMNS = {
    "Subject",
    "Block",
    "x0",
    "k",
    "gamma",
    "lambda",
    "threshold",
    "intercept",
    "slope",
    "n trials",
    "link",
    *(
        f"{p}_ci_{side}"
        for p in ("x0", "k", "gamma", "lambda")
        for side in ("low", "high")
    ),
}


def test_params_are_shaped_like_other_fits(hierarchical, simulation):
    params = hierarchical.params()
    assert set(params.columns) >= SHARED_COLUMNS
    assert set(pa.fit(simulation.trials).params.columns) >= SHARED_COLUMNS
    assert set(bayes.fit_grid(simulation.trials).params.columns) >= SHARED_COLUMNS
    assert params["n trials"].sum() == simulation.trials.height
    assert params.schema["Block"] == simulation.trials.schema["Block"]
    assert params.height == 6
    assert (params["x0_ci_low"] < params["x0"]).all()
    assert (params["x0"] < params["x0_ci_high"]).all()


def test_recovers_subject_thresholds(hierarchical, simulation):
    estimated = hierarchical.params().group_by("Subject").agg(pl.col("x0").mean())
    truth = simulation.truth.group_by("Subject").agg(pl.col("x0").mean().alias("true"))
    joined = estimated.join(truth, on="Subject")
    np.testing.assert_allclose(joined["x0"], joined["true"], atol=0.3)


def test_diagnostics_and_posterior_predictive_checks(hierarchical):
    diagnostics = hierarchical.diagnose()
    assert {"parameter", "r_hat", "ess_bulk"} <= set(diagnostics.table.columns)
    assert diagnostics.divergences >= 0
    assert len(diagnostics.bfmi) == SAMPLING["chains"]
    ppc = hierarchical.ppc()
    assert {"pp_low", "pp_high", "pp_mean", "covered"} <= set(ppc.columns)
    assert ppc["covered"].mean() > 0.7
    pvalues = hierarchical.ppc_pvalues()
    assert pvalues["statistic"].to_list() == ["chi-square", "deviance"]
    assert pvalues["p_value"].is_between(0, 1).all()


def test_curves_keep_key_dtypes(hierarchical, simulation):
    curves = hierarchical.curves(n=10)
    assert curves.schema["Block"] == simulation.trials.schema["Block"]
    assert curves.height == 6 * 10
    assert (
        (curves["lower"] <= curves["psi"]) & (curves["psi"] <= curves["upper"])
    ).all()
    prior = hierarchical.prior_curves(n_draws=5, n=10)
    assert prior.height == 6 * 5 * 10
    assert prior.schema["Block"] == curves.schema["Block"]


def test_partial_pooling_shrinks_toward_the_population(hierarchical):
    table = hierarchical.shrinkage()
    assert {"Series", "independent", "pooled", "population"} <= set(table.columns)
    population = table["population"][0]
    pooled = (table["pooled"] - population).abs().mean()
    independent = (table["independent"] - population).abs().mean()
    assert pooled < independent


def test_model_comparison(hierarchical, independent):
    loo = bayes.compare({"hierarchical": hierarchical, "independent": independent})
    assert loo["model"].to_list()[0] in {"hierarchical", "independent"}
    assert loo["elpd_diff"][0] == pytest.approx(0.0)
    assert (loo["elpd_diff"] <= 0).all()
    assert loo["weight"].sum() == pytest.approx(1.0)
    assert "z" in bayes.elpd_difference_z(loo).columns
    waic = bayes.compare(
        {"hierarchical": hierarchical, "independent": independent}, ic="waic"
    )
    assert waic["elpd_diff"][0] == pytest.approx(0.0)
    assert set(hierarchical.waic()) >= {"elpd_waic", "se", "p_waic"}


def test_power_scaling_sensitivity(hierarchical):
    table = bayes.power_scaling(hierarchical, var_names=["mu_x0", "lam"])
    assert table["parameter"].to_list() == ["mu_x0", "lam"]
    assert "log_prior" in hierarchical.posterior.children


def test_netcdf_report_and_cache(hierarchical, simulation, tmp_path):
    import xarray as xr

    path = hierarchical.to_netcdf(tmp_path / "fit.nc")
    tree = xr.open_datatree(path, engine="h5netcdf")
    assert {"posterior", "log_likelihood", "prior", "posterior_predictive"} <= set(
        tree.children
    )
    report = hierarchical.report()
    for section in (
        "## Priors",
        "## Sampling",
        "## Estimates",
        "## Posterior predictive checks",
    ):
        assert section in report
    cache = bayes.FitCache(tmp_path / "cache")
    first, cached = cache.fit(simulation.trials, draws=100, tune=100, chains=1, seed=4)
    again, hit = cache.fit(simulation.trials, draws=100, tune=100, chains=1, seed=4)
    assert (cached, hit) == (False, True)
    assert again.params().equals(first.params())
    assert cache.clear() == 1


def test_bayes_plots_render(hierarchical, independent):
    charts = [
        bplot.posterior(hierarchical, "x0"),
        bplot.posterior(hierarchical, "lambda", prior=False),
        bplot.posterior(hierarchical, "mu_x0"),
        bplot.trace(hierarchical, max_draws=50),
        bplot.forest(
            hierarchical.params(), reference=pa.fit(hierarchical.design.points).params
        ),
        bplot.shrinkage(hierarchical.shrinkage()),
        bplot.prior_predictive(hierarchical, n_draws=5),
        bplot.posterior_predictive(hierarchical, max_blocks=2),
        bplot.compare(bayes.compare({"a": hierarchical, "b": independent})),
        pa.plot.psychometric(fit=hierarchical, interactive=False),
    ]
    for chart in charts:
        assert chart.to_dict()
    with pytest.raises(KeyError, match="gamma"):
        bplot.posterior(hierarchical, "gamma")
    trace = bplot.trace(hierarchical, var_names=["x0"], blocks=["A · 0"]).to_dict()
    (rows,) = trace["datasets"].values()
    assert {row["Parameter"] for row in rows} == {"x0 · A · 0"}


def test_model_variants_sample(simulation):
    for options in (
        {"pooling": "complete"},
        {"likelihood": "beta-binomial"},
        {"slope": "shared", "rates": "block", "centered": True},
        {"link": "weibull"},
    ):
        data = simulation.trials
        if options.get("link") == "weibull":
            data = data.with_columns(pl.col("Intensity") + 2.0)
        result = bayes.fit(
            data,
            draws=100,
            tune=100,
            chains=1,
            seed=2,
            prior_predictive=False,
            posterior_predictive=False,
            **options,
        )
        assert result.params().height == 6, options
    beta_binomial = bayes.model(simulation.trials, likelihood="beta-binomial")
    assert "kappa" in beta_binomial.model.named_vars


def test_sensitivity_to_the_threshold_prior(simulation):
    result = bayes.sensitivity(
        simulation.trials, scales=(0.5, 2.0), draws=100, tune=100, chains=1, seed=0
    )
    assert set(result.table["scale"].to_list()) == {0.5, 2.0}
    assert set(result.verdict["verdict"].to_list()) <= {"Robust", "Sensitive"}
    assert isinstance(result.robust, bool)
    assert bplot.sensitivity(result).to_dict()


def test_few_trials_warn(small_trials):
    with pytest.warns(UserWarning, match="trials"):
        result = bayes.model(small_trials)
    assert result.notes


def test_cli_mcmc(tmp_path, simulation):
    data = tmp_path / "trials.parquet"
    simulation.trials.write_parquet(data)
    report = tmp_path / "report.md"
    netcdf = tmp_path / "fit.nc"
    result = CliRunner().invoke(
        app,
        [
            "bayes",
            str(data),
            "--method",
            "mcmc",
            "--draws",
            "100",
            "--tune",
            "100",
            "--chains",
            "1",
            "--seed",
            "1",
            "--report",
            str(report),
            "--netcdf",
            str(netcdf),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "x0_ci_high" in result.stdout
    assert report.read_text().startswith("# Bayesian psychometric fit")
    assert netcdf.stat().st_size > 0
