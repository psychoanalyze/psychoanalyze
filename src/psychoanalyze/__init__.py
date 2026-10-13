"""PsychoAnalyze: interactive data simulation and analysis for psychophysics.

```python
import psychoanalyze as pa

sim = pa.simulate({"x0": 2.0, "k": 1.5, "lam": 0.02}, n_blocks=4, seed=0)
result = pa.fit(sim.trials, lam="free")
result.params
result.plot()
```

Top-level API:

- [`Psychometric`][psychoanalyze.psychometric.Psychometric]: the psychometric
  function $\\psi(x) = \\gamma + (1 - \\gamma - \\lambda) F(x)$.
- [`simulate`][psychoanalyze.simulation.simulate]: hierarchical experiment
  simulation with ground truth.
- [`aggregate`][psychoanalyze.data.points.from_trials]: trials → points with
  binomial confidence intervals.
- [`fit`][psychoanalyze.fitting.fit] and
  [`compare_links`][psychoanalyze.fitting.compare_links]: maximum-likelihood
  fitting and model comparison.
- [`read`][psychoanalyze.data.io.read], [`write`][psychoanalyze.data.io.write]:
  CSV, Parquet, JSON, ZIP, and DuckDB.
- [`validate`][psychoanalyze.schemas.validate]: the data contract.

Subpackages: `adaptive`, `data`, `links`, `plot`, and, loaded on first use,
`bayes` (needs the `bayes` extra), `analysis`, and `datasets`.
"""

from importlib import import_module
from importlib.metadata import PackageNotFoundError, version
from typing import TYPE_CHECKING, Any

from psychoanalyze import adaptive, data, links, plot
from psychoanalyze.data.io import read, read_tables, write
from psychoanalyze.data.points import from_trials as aggregate
from psychoanalyze.fitting import FitResult, compare_links, fit
from psychoanalyze.links import Link, get_link
from psychoanalyze.psychometric import Psychometric
from psychoanalyze.schemas import SchemaError, validate
from psychoanalyze.simulation import Simulation, Spread, simulate

if TYPE_CHECKING:
    from psychoanalyze import analysis, bayes, datasets

try:
    __version__ = version("psychoanalyze")
except PackageNotFoundError:  # pragma: no cover - running from a source tree
    __version__ = "0.0.0"

_LAZY = {"analysis", "bayes", "datasets"}


def __getattr__(name: str) -> Any:  # noqa: ANN401
    """Import heavy subpackages on first access."""
    if name in _LAZY:
        module = import_module(f"psychoanalyze.{name}")
        globals()[name] = module
        return module
    msg = f"module 'psychoanalyze' has no attribute {name!r}"
    raise AttributeError(msg)


__all__ = [
    "FitResult",
    "Link",
    "Psychometric",
    "SchemaError",
    "Simulation",
    "Spread",
    "__version__",
    "adaptive",
    "aggregate",
    "analysis",
    "bayes",
    "compare_links",
    "data",
    "datasets",
    "fit",
    "get_link",
    "links",
    "plot",
    "read",
    "read_tables",
    "simulate",
    "validate",
    "write",
]
