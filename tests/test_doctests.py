import doctest
import importlib

import pytest

MODULES = [
    "psychoanalyze.analysis.strength_duration",
    "psychoanalyze.analysis.weber",
    "psychoanalyze.data.io",
    "psychoanalyze.datasets",
    "psychoanalyze.data.points",
    "psychoanalyze.data.views",
    "psychoanalyze.fitting",
    "psychoanalyze.links",
    "psychoanalyze.psychometric",
    "psychoanalyze.simulation",
]


@pytest.mark.parametrize("name", MODULES)
def test_docstring_examples(name):
    module = importlib.import_module(name)
    result = doctest.testmod(
        module, optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
    )
    assert result.failed == 0
