"""Steps for features/gelman-workflow.feature (PyMC; marked slow)."""

import polars as pl
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

import psychoanalyze as pa
from psychoanalyze import bayes
from psychoanalyze.plot import bayes as bplot

pytest.importorskip("pymc")

scenarios("gelman-workflow.feature")

SAMPLING = {"draws": 300, "tune": 300, "chains": 2, "seed": 1}


@pytest.fixture(scope="module")
def two_subjects() -> pl.DataFrame:
    return pa.simulate(
        {"x0": 1.0, "k": 3.0, "lam": 0.02},
        n_blocks=3,
        subjects=2,
        trials_per_level=15,
        subject_spread={"x0": 0.4},
        block_spread={"x0": 0.15},
        seed=41,
    ).trials


@pytest.fixture(scope="module")
def sampled(two_subjects) -> bayes.BayesFit:
    return bayes.fit(two_subjects, **SAMPLING)


@pytest.fixture(scope="module")
def unpooled(two_subjects) -> bayes.BayesFit:
    return bayes.fit(
        two_subjects,
        pooling="none",
        prior_predictive=False,
        posterior_predictive=False,
        **SAMPLING,
    )


@given(
    parsers.parse(
        'trial data with "Intensity", "Result", "Block", "Subject" '
        "from {count:d} subjects"
    )
)
def trial_data(ctx, two_subjects, count):
    assert two_subjects["Subject"].n_unique() == count
    ctx["trials"] = two_subjects
    ctx["priors"] = {}


@when(parsers.parse('I set the "{name}" prior to "{notation}"'))
def set_prior(ctx, name, notation):
    ctx["priors"][name] = notation


@then("the prior specification should list all four priors")
def four_priors(ctx):
    model = bayes.model(ctx["trials"], priors=ctx["priors"])
    described = model.spec.priors.describe()
    assert described["x0"] == "Normal(μ=100, σ=50)"
    assert described["k"] == "HalfNormal(σ=2)"
    assert described["lambda"] == described["gamma"] == "Beta(α=1, β=9)"
    ctx["model"] = model


@then("priors I did not set should get defaults scaled to the data")
def defaults(ctx):
    described = ctx["model"].spec.priors.describe()
    defaults = bayes.default_priors(ctx["trials"])
    assert described["x0_sd"] == defaults["x0_sd"]
    assert described["subject_sd"] == defaults["subject_sd"]


@when("I build a model with partial pooling")
def partial(ctx):
    ctx["model"] = bayes.model(ctx["trials"], pooling="partial")


@then("it should have population-level threshold parameters")
def population(ctx):
    assert {"mu_x0", "sigma_x0"} <= set(ctx["model"].model.named_vars)


@then("it should have subject-level threshold parameters")
def subject_level(ctx):
    assert {"x0_subject", "sigma_x0_subject"} <= set(ctx["model"].model.named_vars)


@then("the model description should name the pooling")
def label(ctx):
    assert "partial pooling" in ctx["model"].spec.label()


@when(parsers.parse("I draw {draws:d} prior predictive samples"))
def prior_predictive(ctx, draws):
    ctx["model"] = bayes.model(ctx["trials"]).sample_prior_predictive(
        draws=draws, seed=2
    )
    ctx["draws"] = draws


@then("the samples should include simulated hit counts for every point")
def hit_counts(ctx):
    hits = ctx["model"].prior["prior_predictive"]["hits"]
    assert hits.sizes["draw"] == ctx["draws"]
    assert hits.sizes["point"] == ctx["model"].design.points.height


@then("prior psychometric curves should span the tested intensities")
def span(ctx):
    curves = ctx["model"].prior_curves(n_draws=20)
    tested = ctx["model"].design.points["Intensity"]
    assert curves["Intensity"].min() <= tested.min()
    assert curves["Intensity"].max() >= tested.max()
    assert curves["psi"].is_between(0, 1).all()


@when(parsers.parse("I sample the posterior with {chains:d} chains of {draws:d} draws"))
def sample(ctx, chains, draws):
    ctx["fit"] = bayes.model(ctx["trials"]).sample(
        draws=draws, tune=draws, chains=chains, seed=3
    )
    ctx["chains"], ctx["n_draws"] = chains, draws


@then("posterior samples should be stored")
def stored(ctx):
    posterior = ctx["fit"].posterior["posterior"]
    assert posterior.sizes["chain"] == ctx["chains"]
    assert posterior.sizes["draw"] == ctx["n_draws"]


@then("the sampler settings should be recorded")
def settings(ctx):
    recorded = ctx["fit"].sampler_settings
    assert recorded["chains"] == ctx["chains"]
    assert recorded["draws"] == ctx["n_draws"]


@given("a fit with too few draws to converge")
def short_fit(ctx):
    ctx["fit"] = bayes.fit(
        ctx["trials"],
        draws=15,
        tune=15,
        chains=2,
        seed=4,
        prior_predictive=False,
        posterior_predictive=False,
    )


@given("a sampled hierarchical model")
def sampled_model(ctx, sampled):
    ctx["fit"] = sampled


@when("I diagnose the fit")
def diagnose(ctx):
    ctx["diagnostics"] = ctx["fit"].diagnose()


@then("problems should be reported with remedies")
def remedies(ctx):
    warnings = ctx["diagnostics"].warnings
    assert warnings
    assert any("draws" in warning or "target_accept" in warning for warning in warnings)


@then("I should see R-hat and effective sample sizes for every parameter")
def rhat(ctx):
    table = ctx["diagnostics"].table
    assert {"r_hat", "ess_bulk", "ess_tail"} <= set(table.columns)
    assert table["r_hat"].null_count() == 0


@then("I should see the number of divergent transitions")
def divergences(ctx):
    assert isinstance(ctx["diagnostics"].divergences, int)


@then("trace plots should overlay every chain")
def traces(ctx):
    spec = bplot.trace(ctx["fit"], var_names=["x0"]).to_dict()
    (rows,) = spec["datasets"].values()
    assert {row["Chain"] for row in rows} == {"1", "2"}


@when(parsers.parse('I plot the posterior of "{parameter}"'))
def posterior_plot(ctx, parameter):
    ctx["spec"] = bplot.posterior(ctx["fit"], parameter).to_dict()


@then("each block's posterior density should be drawn")
def densities(ctx):
    rows = [
        row
        for data in ctx["spec"]["datasets"].values()
        for row in data
        if row.get("Curve") == "posterior" and "Block" in row
    ]
    assert {row["Block"] for row in rows} == set(ctx["fit"].design.block_labels)


@then("the prior should be overlaid as a dashed line")
def prior_overlay(ctx):
    rows = [
        row
        for data in ctx["spec"]["datasets"].values()
        for row in data
        if row.get("Curve") == "prior"
    ]
    assert rows
    dash = next(
        layer["encoding"]["strokeDash"]
        for layer in ctx["spec"]["layer"]
        if "strokeDash" in layer.get("encoding", {})
    )
    assert dash["scale"]["domain"] == ["posterior", "prior"]


@when("I compute posterior predictive intervals")
def ppc(ctx):
    ctx["ppc"] = ctx["fit"].ppc(prob=0.9)


@then("most observed hit rates should fall inside their 90% intervals")
def covered(ctx):
    assert ctx["ppc"]["covered"].mean() > 0.75


@when("I compute posterior predictive p-values")
def pvalues(ctx):
    ctx["pvalues"] = ctx["fit"].ppc_pvalues()


@then("I should see p-values for the chi-square and deviance statistics")
def statistics(ctx):
    assert ctx["pvalues"]["statistic"].to_list() == ["chi-square", "deviance"]


@then(
    parsers.parse(
        'each check should be marked "PASS" exactly when its p-value is '
        "between 0.05 and 0.95"
    )
)
def verdicts(ctx):
    for row in ctx["pvalues"].iter_rows(named=True):
        expected = "PASS" if 0.05 < row["p_value"] < 0.95 else "FAIL"
        assert row["verdict"] == expected


@given("the same data fitted without pooling")
def without_pooling(ctx, unpooled):
    ctx["models"] = {"hierarchical": ctx["fit"], "independent": unpooled}


@when(parsers.parse('I compare the models with "{criterion}"'))
def compare(ctx, criterion):
    ctx["table"] = bayes.compare(ctx["models"], ic=criterion)


@then("models should be ranked by expected log predictive density")
def ranked(ctx):
    elpd = ctx["table"]["elpd"].to_list()
    assert elpd == sorted(elpd, reverse=True)
    assert ctx["table"]["elpd_diff"][0] == pytest.approx(0.0)


@then("each model should report its share of high Pareto k values")
def pareto(ctx):
    shares = ctx["table"]["bad_k_fraction"]
    assert shares.is_between(0, 1).all()


@when("I refit with the threshold prior's spread scaled by 0.5, 1, and 2")
def sensitivity(ctx):
    ctx["sensitivity"] = bayes.sensitivity(
        ctx["trials"], scales=(0.5, 1.0, 2.0), draws=100, tune=100, chains=1, seed=5
    )


@then("posterior means should be reported for every scale")
def every_scale(ctx):
    assert set(ctx["sensitivity"].table["scale"]) == {0.5, 1.0, 2.0}


@then('every estimate should be judged "Robust" or "Sensitive"')
def judged(ctx):
    assert set(ctx["sensitivity"].verdict["verdict"]) <= {"Robust", "Sensitive"}


@when("I generate the report")
def report(ctx):
    ctx["report"] = ctx["fit"].report()


@then(
    "the report should cover priors, sampling, estimates, "
    "and posterior predictive checks"
)
def report_sections(ctx):
    for heading in (
        "## Priors",
        "## Sampling",
        "## Estimates",
        "## Posterior predictive checks",
    ):
        assert heading in ctx["report"]


@when("I export the samples to NetCDF")
def export(ctx, tmp_path):
    ctx["path"] = ctx["fit"].to_netcdf(tmp_path / "samples.nc")


@then(
    "the file should hold the posterior, log likelihood, "
    "and posterior predictive groups"
)
def groups(ctx):
    import xarray as xr

    tree = xr.open_datatree(ctx["path"], engine="h5netcdf")
    assert {"posterior", "log_likelihood", "posterior_predictive"} <= set(tree.children)


@then("I should see a threshold estimate for each subject")
def subjects(ctx):
    x0_subject = ctx["fit"].posterior["posterior"]["x0_subject"]
    assert x0_subject.sizes["subject"] == 2


@then("partial pooling should pull block thresholds toward the population mean")
def shrinkage(ctx):
    table = ctx["fit"].shrinkage()
    population = table["population"][0]
    pooled = (table["pooled"] - population).abs().mean()
    independent = (table["independent"] - population).abs().mean()
    assert pooled < independent


@given("fewer than 50 trials")
def few(ctx, small_trials):
    ctx["trials"] = small_trials


@when("I build the model")
def build(ctx):
    with pytest.warns(UserWarning, match="trials") as caught:
        ctx["model"] = bayes.model(ctx["trials"])
    ctx["warnings"] = [str(w.message) for w in caught]


@then("I should see a warning about insufficient data")
def insufficient(ctx):
    assert any("trials" in message for message in ctx["warnings"])
    assert ctx["model"].notes


@then("I should still be able to sample")
def still_samples(ctx):
    fit = ctx["model"].sample(draws=50, tune=50, chains=1, seed=6)
    assert fit.params()["x0"].is_finite().all()


@when("I build a model with the centered parameterization")
def centered(ctx):
    ctx["model"] = bayes.model(ctx["trials"], centered=True)


@then("the model should sample block thresholds directly")
def direct(ctx):
    names = set(ctx["model"].model.named_vars)
    assert "t0_std" in names
    assert "z_t0_block" not in names
