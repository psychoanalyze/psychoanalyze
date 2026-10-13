import datetime as dt
from pathlib import Path

import polars as pl
import pytest

from psychoanalyze import schemas
from psychoanalyze.schemas import SchemaError, validate

CONTRACT = Path(__file__).parents[1] / "data-contract.odcs.yaml"


def test_valid_trials_pass_and_extra_columns_survive():
    df = pl.DataFrame({"Intensity": [1, 2], "Result": [0, 1], "Note": ["a", "b"]})
    out = validate(df)
    assert out.get_column("Intensity").dtype == pl.Float64
    assert out.get_column("Result").dtype == pl.Int64
    assert "Note" in out.columns


def test_aliases_are_renamed():
    df = pl.DataFrame(
        {"monkey": ["U"], "intensity": [1.0], "response": [True], "block_id": [3]}
    )
    out = validate(df)
    assert out.columns == ["Subject", "Intensity", "Result", "Block"]
    assert out.get_column("Result").to_list() == [1]


def test_missing_required_columns_are_listed():
    with pytest.raises(SchemaError) as info:
        validate(pl.DataFrame({"Subject": ["A"], "Block": [0], "Result": [1]}))
    assert info.value.missing == ["Intensity"]
    assert "missing required column 'Intensity'" in str(info.value)


def test_multi_code_results_get_a_hint():
    with pytest.raises(SchemaError, match="decode_results"):
        validate(pl.DataFrame({"Intensity": [1.0, 2.0], "Result": [2, 3]}))


def test_every_problem_is_reported_at_once():
    with pytest.raises(SchemaError) as info:
        validate(pl.DataFrame({"Intensity": ["low"], "Result": [7]}))
    assert len(info.value.problems) == 2


def test_numeric_strings_and_dates_are_coerced():
    df = pl.DataFrame(
        {"Intensity": [" 1.5", "2"], "Result": ["0", "1"], "Date": ["2017-05-01"] * 2}
    )
    out = validate(df)
    assert out.get_column("Intensity").to_list() == [1.5, 2.0]
    assert out.get_column("Date").to_list()[0] == dt.date(2017, 5, 1)


def test_ambiguous_aliases_are_left_alone():
    df = pl.DataFrame({"x": [1.0], "stimulus": [2.0], "Result": [1]})
    with pytest.raises(SchemaError, match="Intensity"):
        validate(df)


def test_points_minimum_is_enforced():
    with pytest.raises(SchemaError, match="n trials"):
        validate(
            pl.DataFrame({"Intensity": [1.0], "n trials": [0], "Hits": [0]}), "points"
        )


def test_as_polars_accepts_common_inputs():
    pd = pytest.importorskip("pandas")
    assert schemas.as_polars({"a": [1]}).shape == (1, 1)
    assert schemas.as_polars([{"a": 1}, {"a": 2}]).shape == (2, 1)
    assert schemas.as_polars(pd.DataFrame({"a": [1]})).shape == (1, 1)
    with pytest.raises(TypeError):
        schemas.as_polars(42)


def test_group_keys_follow_the_hierarchy():
    df = pl.DataFrame({"Block": [0], "Subject": ["A"], "Intensity": [1.0]})
    assert schemas.group_keys(df) == ["Subject", "Block"]


ODCS_TYPES = {
    "integer": "integer",
    "number": "number",
    "boolean": "boolean",
    "string": "string",
    "date": "date",
    "key": "string",
}


@pytest.mark.parametrize("name", list(schemas.SCHEMAS))
def test_schemas_match_the_data_contract(name):
    yaml = pytest.importorskip("yaml")
    contract = yaml.safe_load(CONTRACT.read_text())
    tables = {table["name"]: table for table in contract["schema"]}
    table = tables[name]
    declared = {prop["name"]: prop for prop in table["properties"]}
    schema = schemas.SCHEMAS[name]
    assert list(declared) == schema.names
    for field in schema.fields:
        prop = declared[field.name]
        assert prop["logicalType"] == ODCS_TYPES[field.logical_type], field.name
        assert prop["required"] == field.required, field.name
