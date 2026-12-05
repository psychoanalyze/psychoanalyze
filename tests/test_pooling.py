import sys

import numpy as np
import polars as pl
import pytest
from scipy.special import expit

from psychoanalyze.analysis import pooling
from psychoanalyze.data import detection


@pytest.fixture(scope="module")
def detection_cells():
    return detection.load_detection_cells()


def test_bundled_detection_cells_have_catch_and_stimulus(detection_cells):
    cells, blocks = detection_cells
    assert len(blocks) > 0
    assert blocks["Group"].n_unique() > 0

    catch = cells.filter(pl.col("Catch"))
    stim = cells.filter(~pl.col("Catch"))
    # Catch trials make up roughly half of the detection trials.
    catch_share = catch["n"].sum() / cells["n"].sum()
    assert 0.35 < catch_share < 0.65
    # Catch-trial "yes" (false alarm) is rarer than stimulus-trial "yes" (hit).
    fa = catch["y"].sum() / catch["n"].sum()
    hit = stim["y"].sum() / stim["n"].sum()
    assert fa < hit
    # Every block has exactly one catch cell at intensity 0.
    assert catch.group_by("block_idx").len()["len"].max() == 1
    assert catch["block_idx"].n_unique() == len(blocks)
    assert (catch["Amplitude"] == 0.0).all()


def test_catch_trials_are_never_scored_as_misses():
    raw = pl.DataFrame(
        {
            "Amp1": [300.0, 300.0, 300.0, 300.0],
            "Result": [0, 1, 2, 3],  # miss, hit, false alarm, correct rejection
        },
    )
    scored = detection.score_trials(raw)
    assert scored["Intensity"].to_list() == [300.0, 300.0, 0.0, 0.0]
    assert scored["Result"].to_list() == [0, 1, 1, 0]


def test_aggregate_cells_conserves_trials_and_has_one_catch_cell_per_block():
    rows = []
    trial_id = 0
    for day in ("2020-01-01", "2020-01-02", "2020-01-03"):
        block_key = f"S|{day}|200|A1·R2"
        for amp in (100.0, 200.0, 300.0):
            for i in range(8):
                rows.append(
                    {
                        "Subject": "S",
                        "Date": day,
                        "Duration": 200.0,
                        "Electrode": "A1·R2",
                        "Amplitude": amp,
                        "Catch": False,
                        "Yes": int(amp >= 200.0 or i == 0),
                        "BlockKey": block_key,
                        "Trial ID": trial_id,
                    }
                )
                trial_id += 1
        for i in range(6):
            rows.append(
                {
                    "Subject": "S",
                    "Date": day,
                    "Duration": 200.0,
                    "Electrode": "A1·R2",
                    "Amplitude": 150.0,
                    "Catch": True,
                    "Yes": int(i == 0),
                    "BlockKey": block_key,
                    "Trial ID": trial_id,
                }
            )
            trial_id += 1

    trials = pl.DataFrame(rows)
    cells, blocks = detection.aggregate_cells(trials)
    assert len(blocks) == 3
    assert cells["n"].sum() == len(trials)
    assert cells["y"].sum() == trials["Yes"].sum()
    assert cells.filter(pl.col("Catch")).group_by("block_idx").len()["len"].max() == 1
    assert cells.filter(pl.col("Catch"))["block_idx"].n_unique() == len(blocks)


def test_load_raw_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="load_detection_cells"):
        detection.load_raw(tmp_path / "does_not_exist.csv")


def test_thinning_partitions_every_cell(detection_cells):
    cells, _ = detection_cells
    train, test = detection.thin_cells(cells, 0.25, np.random.default_rng(0))
    assert (train["n"] + test["n"]).to_list() == cells["n"].to_list()
    assert (train["y"] + test["y"]).to_list() == cells["y"].to_list()
    assert (train["y"] <= train["n"]).all()
    assert 0.2 < train["n"].sum() / cells["n"].sum() < 0.3


def test_nuts_sampler_falls_back_when_nutpie_cannot_load(monkeypatch):
    monkeypatch.setitem(sys.modules, "nutpie", None)
    assert pooling._nuts_sampler() == "pymc"


@pytest.mark.bayes
@pytest.mark.parametrize("regime", pooling.POOLINGS)
def test_models_have_finite_initial_logp(detection_cells, regime):
    cells, blocks = detection_cells
    model = pooling.build_model(cells, blocks, regime)
    assert all(np.isfinite(v) for v in model.point_logps().values())


@pytest.mark.bayes
def test_cell_probabilities_match_response_model(detection_cells):
    import xarray as xr

    cells, blocks = detection_cells
    theta = np.tile(pooling.PRIOR_CENTER, (len(blocks), 1))
    idata = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), theta[None, None])}
            )
        },
    )
    p = pooling.cell_probabilities(idata, cells)[0]
    guess = expit(pooling.PRIOR_CENTER[2])
    lapse = expit(pooling.PRIOR_CENTER[3])
    assert np.allclose(p[cells["Catch"].to_numpy()], guess)
    assert ((p > 0) & (p < 1)).all()
    # Far above threshold, P(yes) approaches the upper asymptote.
    band = pooling.curve_band(idata, 0, np.array([1e5]))
    assert band["Mean"][0] == pytest.approx(guess + (1 - guess) * (1 - lapse))


@pytest.mark.bayes
def test_simulated_replicate_and_heldout_lpd(detection_cells):
    import xarray as xr

    cells, blocks = detection_cells
    rng = np.random.default_rng(1)
    theta = pooling.PRIOR_CENTER[None, None, None, :] + rng.normal(
        0, 0.1, (1, 3, len(blocks), 4)
    )
    idata = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), theta)}
            )
        },
    )
    sim, truth = pooling.simulate_from_posterior(idata, cells, rng)
    assert truth.shape == (len(blocks), 4)
    assert sim["n"].to_list() == cells["n"].to_list()
    assert (sim["y"] <= sim["n"]).all()

    train, test = detection.thin_cells(cells, 0.5, rng)
    lpd = pooling.heldout_lpd(idata, train, test)
    assert lpd.shape == (len(cells),)
    assert np.all(np.isfinite(lpd))


@pytest.mark.bayes
def test_trial_loo_matches_expanded_bernoulli_loo():
    import arviz_stats as azs
    import xarray as xr

    cells = pl.DataFrame(
        {
            "block_idx": [0, 0, 0, 1, 1, 1],
            "Amplitude": [0.0, 100.0, 300.0, 0.0, 100.0, 300.0],
            "Catch": [True, False, False, True, False, False],
            "n": [5, 4, 6, 4, 5, 5],
            "y": [0, 1, 5, 1, 2, 5],
        }
    )
    rng = np.random.default_rng(7)
    theta = pooling.PRIOR_CENTER[None, None, None, :] + rng.normal(
        0.0, 0.15, (2, 40, 2, 4)
    )
    idata = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), theta)}
            )
        }
    )

    got = pooling.trial_loo(idata, cells)

    # Expand every cell into explicit Bernoulli trials and run azs.loo directly.
    p = np.clip(pooling._cell_probabilities_draws(idata, cells), 1e-15, 1.0 - 1e-15)
    trial_lls = []
    for i, row in enumerate(cells.iter_rows(named=True)):
        trial_lls.extend([np.log(p[:, :, i])] * row["y"])
        trial_lls.extend([np.log1p(-p[:, :, i])] * (row["n"] - row["y"]))
    expanded = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), theta)}
            ),
            "log_likelihood": xr.Dataset(
                {"trial": (("chain", "draw", "obs"), np.stack(trial_lls, axis=2))}
            ),
        }
    )
    ref = azs.loo(expanded, var_name="trial", pointwise=True)

    assert got.n_trials == int(cells["n"].sum())
    assert got.elpd == pytest.approx(float(ref.elpd), rel=1e-6)
    assert got.p_loo == pytest.approx(float(ref.p), rel=1e-6)
    assert got.max_pareto_k == pytest.approx(float(ref.pareto_k.max()), rel=1e-6)
    assert got.trials_pareto_k_over_0_7 == int((ref.pareto_k > 0.7).sum())


@pytest.mark.bayes
def test_compare_trial_loo_ranks_and_stacks():
    import xarray as xr

    cells = pl.DataFrame(
        {
            "block_idx": [0, 0, 0, 1, 1, 1],
            "Amplitude": [0.0, 100.0, 400.0, 0.0, 100.0, 400.0],
            "Catch": [True, False, False, True, False, False],
            "n": [10, 10, 10, 10, 10, 10],
            "y": [1, 1, 9, 1, 2, 10],
        }
    )
    rng = np.random.default_rng(11)
    good_theta = pooling.PRIOR_CENTER[None, None, None, :] + rng.normal(
        0, 0.05, (2, 30, 2, 4)
    )
    bad_center = np.array([np.log(2000.0), np.log(0.1), 0.0, 0.0])
    bad_theta = bad_center[None, None, None, :] + rng.normal(0, 0.05, (2, 30, 2, 4))
    good_dt = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), good_theta)}
            )
        }
    )
    bad_dt = xr.DataTree.from_dict(
        {
            "posterior": xr.Dataset(
                {"theta": (("chain", "draw", "block", "param"), bad_theta)}
            )
        }
    )

    table = pooling.compare_trial_loo(
        {
            "good": pooling.trial_loo(good_dt, cells),
            "bad": pooling.trial_loo(bad_dt, cells),
        }
    )
    assert table["Model"].to_list() == ["good", "bad"]
    assert table["rank"].to_list() == [0, 1]
    assert table["elpd_diff"][0] == 0.0
    assert table["dse"][0] == 0.0
    assert table["elpd_diff"][1] < 0.0
    assert table["dse"][1] >= 0.0
    assert table["weight"].sum() == pytest.approx(1.0)
    assert table["weight"][0] > table["weight"][1]
