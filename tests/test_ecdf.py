import polars as pl

import psychoanalyze as pa


def test_ecdf_reaches_one_per_group():
    blocks = pl.DataFrame({"x0": [3.0, 1.0, 2.0, 5.0], "Subject": ["A", "A", "A", "B"]})
    chart = pa.plot.ecdf(blocks, "x0", color="Subject")
    spec = chart.to_dict()
    assert spec["encoding"]["x"]["field"] == "x0"
    values = next(iter(spec["datasets"].values()))
    final = {}
    for row in values:
        final[row["Subject"]] = max(final.get(row["Subject"], 0), row["ECDF"])
    assert final == {"A": 1.0, "B": 1.0}


def test_ecdf_ignores_missing_values():
    chart = pa.plot.ecdf(pl.DataFrame({"x0": [1.0, None, float("nan")]}), "x0")
    values = next(iter(chart.to_dict()["datasets"].values()))
    assert len(values) == 1
