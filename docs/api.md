# API reference

The most common functions are available from the top-level package:

```py
import psychoanalyze as pa

pa.simulate(...)  # simulate an experiment
pa.aggregate(...)  # trials → points
pa.fit(...)  # maximum-likelihood fits
pa.read(...)  # read trials or points from a file
pa.plot.psychometric(...)
```

| Module | Contents |
| --- | --- |
| [Psychometric functions](api/psychometric.md) | [`Psychometric`][psychoanalyze.psychometric.Psychometric] and parameter conversions |
| [Sigmoid families](api/links.md) | Logistic, normal, Gumbel, Weibull, Quick, and other families |
| [Data](api/data.md) | Trials, points, blocks, sessions, views, and file I/O |
| [Data contract](api/schemas.md) | Column names, schemas, and validation |
| [Simulation](api/simulation.md) | [`simulate`][psychoanalyze.simulation.simulate] and between-unit spread |
| [Fitting](api/fitting.md) | Maximum likelihood and link comparison |
| [Bayesian models](api/bayes.md) | Grid posteriors, PyMC models, priors, diagnostics, comparison |
| [Adaptive procedures](api/adaptive.md) | Staircases and the Psi method |
| [Threshold analyses](api/analysis.md) | Weber's law, strength–duration, thresholds over time, condition differences |
| [Datasets](api/datasets.md) | Bundled nerve-cuff data |
| [Plots](api/plot.md) | Altair charts and export |
| [Dashboard controls](api/dashboard.md) | The logic behind the dashboard |

::: psychoanalyze
    options:
      show_root_heading: false
      members: false
