# Specifications

These specifications describe what PsychoAnalyze does in plain language, in
[Gherkin](https://cucumber.io/docs/gherkin/reference/). Each scenario is also
a test: [pytest-bdd](https://pytest-bdd.readthedocs.io/) runs it against the
library and the dashboard's controls, with step definitions in
`tests/test_feature_*.py`. Scenarios tagged `@slow` sample with PyMC and run in
a separate CI job; see [Testing](tests.md).

Ideas for new behavior are welcome as scenarios: a
[pull request](contributing.md) that adds one, even without steps, is a precise
feature request.

## Data pipeline

From trials to points, blocks, and sessions, and the plots and analyses built
on them.

```gherkin
--8<-- "tests/features/data-pipeline.feature"
```

## Psychometric function

Models, fits, and plots of psychometric functions.

```gherkin
--8<-- "tests/features/psychometric-function.feature"
```

## Bayesian workflow

Gelman et al.'s Bayesian workflow for hierarchical psychometric models: priors,
prior predictive checks, sampling, diagnostics, posterior predictive checks,
comparison, and sensitivity.

```gherkin
--8<-- "tests/features/gelman-workflow.feature"
```

## Analyses of real data

Weber's law, strength–duration, and thresholds over time on the bundled
[nerve-cuff data](datasets.md).

```gherkin
--8<-- "tests/features/real-data-analyses.feature"
```

## Dashboard

Loading, simulating, fitting, and exporting in the [dashboard](dashboard/index.md).

```gherkin
--8<-- "tests/features/dashboard.feature"
```

## Online sessions and adaptive procedures

Recording responses while an adaptive procedure chooses each stimulus.

```gherkin
--8<-- "tests/features/online-session.feature"
```
