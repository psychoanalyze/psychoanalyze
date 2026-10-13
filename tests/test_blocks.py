import polars as pl

import psychoanalyze as pa
from psychoanalyze.data import blocks


def test_labels_join_hierarchy_keys():
    df = pl.DataFrame({"Subject": ["A", "B"], "Block": [0, 3], "x": [1, 2]})
    assert blocks.with_label(df).get_column("Series").to_list() == ["A · 0", "B · 3"]
    assert blocks.with_label(pl.DataFrame({"x": [1]})).get_column(
        "Series"
    ).to_list() == ["all"]


def test_recovery_compares_estimates_with_truth(simulation):
    result = pa.fit(simulation.trials)
    table = blocks.recovery(result.params, simulation.truth)
    assert set(table.get_column("parameter").unique()) == {"x0", "k", "gamma", "lambda"}
    x0 = table.filter(pl.col("parameter") == "x0")
    assert x0.height == simulation.truth.height
    assert {"true", "estimate", "error", "ci_low", "ci_high", "covered"} <= set(
        x0.columns
    )
    assert (x0.get_column("error").abs() < 0.5).all()


def test_select_filters_by_label():
    df = blocks.with_label(
        pl.DataFrame({"Subject": ["A", "A", "B"], "Block": [0, 1, 0]})
    )
    assert blocks.select(df, ["A · 1", "B · 0"]).height == 2
    assert blocks.select(df, []).height == 3
