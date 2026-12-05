# Testing

The test suite runs with [pytest](https://docs.pytest.org/) and lives in
`tests/`. Run all of it, except the slow PyMC sampling tests, with:

```console
$ uv run pytest -m "not slow"
```

## What the suite covers

Unit and property tests
:   One module per part of the package (`test_psychometric.py`,
    `test_fitting.py`, `test_bayes.py`, ...). Properties that must hold for any
    input, such as a psychometric function and its inverse agreeing, are
    checked with [Hypothesis](https://hypothesis.readthedocs.io/).

Docstring examples
:   `test_doctests.py` runs the examples in the API docstrings.

Documentation examples
:   `test_docs.py` runs every executed code block of these pages, and the
    README's examples, in order, page by page. A page whose examples need an
    optional extra that is not installed is skipped.

Specifications
:   `tests/features/*.feature` describe the package's workflows in Gherkin;
    `test_feature_*.py` hold their steps, run by
    [pytest-bdd](https://pytest-bdd.readthedocs.io/). They are listed on the
    [Specifications](specs.md) page.

Dashboard
:   `test_dashboard.py` tests the building blocks in
    [`psychoanalyze.dashboard.controls`][psychoanalyze.dashboard.controls],
    runs the notebook headless, and checks it with `marimo check`.

## Markers

| Marker | Meaning |
| --- | --- |
| `slow` | Samples with PyMC; takes minutes. Deselect with `-m "not slow"`. |
| `bayes` | Needs the `bayes` extra. |
| `app` | Needs the `app` extra (marimo). |

Tests of optional features skip themselves when their extra is missing, so a
plain `uv sync` without extras still gives a passing (smaller) suite:

```console
$ uv run pytest -m "not slow and not bayes and not app"
```

## Continuous integration

The checks are the Nix flake's `checks`, each built from the exact packages
in `uv.lock`:

| Check | Runs |
| --- | --- |
| `tests-py312`, `tests-py313`, `tests-py314` | The suite without the slow tests, with every extra, on each Python version |
| `tests-minimal` | The suite without extras |
| `tests-slow` | The slow sampling tests |
| `lint` | `ruff check` and `ruff format --check` |
| `types` | `ty check` |
| `notebook` | `marimo check` on the dashboard notebook |
| `docs` | `mkdocs build --strict`, which also runs every example |
| `build` | Builds the package with its build backend |

With [Nix](https://nixos.org) installed, run all of them as CI does, or one
by name:

```console
$ nix flake check
$ nix build .#checks.x86_64-linux.tests-py314
```

GitHub Actions builds each check as its own job and also exports the
dashboard to WebAssembly, which needs the network. The **All checks** job
passes only when every other job does.

## Writing documentation examples

Code blocks marked `exec="on"` run when the documentation is built, with
[markdown-exec](https://pawamoy.github.io/markdown-exec/), and again under
pytest. Blocks on one page share a `session`, so later blocks can use earlier
results. Show a chart by printing it as SVG on a hidden line:

````markdown
```python exec="on" session="fitting" source="above" html="true"
chart = result.plot()
print(pa.plot.to_bytes(chart, "svg").decode())  # markdown-exec: hide
```
````

Blocks without `exec="on"` (or fenced as `py`) are shown but not run; keep
those for code that needs files or data you do not have.

Ruff formats the Python blocks in these pages like any other code, and CI
checks them with `ruff format --check`, so run `uv run ruff format docs` after
editing. Keep each hidden line short enough to stay on one line.
