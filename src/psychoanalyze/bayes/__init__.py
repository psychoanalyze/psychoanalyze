"""Bayesian psychometric modeling.

Two engines share one interface:

- [`fit_grid`][psychoanalyze.bayes.grid.fit_grid]: exact grid posteriors per
  block in NumPy alone, fast and available everywhere, including the browser.
- [`fit`][psychoanalyze.bayes.workflow.fit] and
  [`model`][psychoanalyze.bayes.workflow.model]: PyMC models with partial
  pooling across blocks and subjects, sampled with NUTS (needs the `bayes`
  extra).

Both return per-block summaries shaped like maximum-likelihood fits, so the same
plots and tables work for every method.
[`conditions`][psychoanalyze.bayes.conditions] fits curves across experimental
conditions with shared, separate, or fixed parameters and compares their
thresholds.

The PyMC side follows the Bayesian workflow:

```python
from psychoanalyze import bayes

result = bayes.model(trials, priors={"x0": "Normal(100, 50)"})
result.sample_prior_predictive()   # check the priors
result.sample()                    # NUTS
result.diagnose().warnings         # convergence
result.sample_posterior_predictive()
result.ppc_pvalues()               # model checking
bayes.compare({"hierarchical": result, "independent": other})
bayes.sensitivity(trials)          # robustness to the threshold prior
```
"""

from psychoanalyze.bayes import conditions
from psychoanalyze.bayes.cache import FitCache, cache_key
from psychoanalyze.bayes.compare import (
    Sensitivity,
    compare,
    elpd_difference_z,
    power_scaling,
    sensitivity,
)
from psychoanalyze.bayes.grid import GridFit, GridPosterior, fit_grid
from psychoanalyze.bayes.model import default_priors
from psychoanalyze.bayes.priors import (
    Beta,
    Exponential,
    Gamma,
    HalfNormal,
    LogNormal,
    Normal,
    Prior,
    Uniform,
    parse,
)
from psychoanalyze.bayes.spec import ModelSpec, Priors
from psychoanalyze.bayes.workflow import BayesFit, Diagnostics, fit, model

__all__ = [
    "BayesFit",
    "Beta",
    "Diagnostics",
    "Exponential",
    "FitCache",
    "Gamma",
    "GridFit",
    "GridPosterior",
    "HalfNormal",
    "LogNormal",
    "ModelSpec",
    "Normal",
    "Prior",
    "Priors",
    "Sensitivity",
    "Uniform",
    "cache_key",
    "compare",
    "conditions",
    "default_priors",
    "elpd_difference_z",
    "fit",
    "fit_grid",
    "model",
    "parse",
    "power_scaling",
    "sensitivity",
]
