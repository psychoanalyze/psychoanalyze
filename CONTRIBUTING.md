# Contributing

PsychoAnalyze welcomes contributions, feature requests, and bug reports from
everyone. If you want to use it in your own research, we would love to help
you get started.

## Ways to help

- **Request a feature** with the
  [feature request](https://github.com/psychoanalyze/psychoanalyze/issues/new?template=feature-request.md)
  template. Describing the behavior as a Gherkin scenario, like those in the
  [specifications](https://psychoanalyze.github.io/psychoanalyze/specs/), makes
  a request precise and becomes its test.
- **Report a bug** with the
  [bug report](https://github.com/psychoanalyze/psychoanalyze/issues/new?template=bug.md)
  template. A simulation (`pa.simulate(..., seed=...)`) or a small data file
  that reproduces it helps most.
- **Ask or propose** in
  [GitHub Discussions](https://github.com/orgs/psychoanalyze/discussions), or
  [send an e-mail](mailto:t.schlic@wustl.edu).
- **Write code or documentation.** Issues labeled
  [good first issue](https://github.com/psychoanalyze/psychoanalyze/labels/good%20first%20issue)
  are a gentle start; see the
  [roadmap](https://github.com/orgs/psychoanalyze/projects/2) for what is
  planned.

## Development setup

You need [uv](https://docs.astral.sh/uv/), which also installs Python. Then:

```console
$ git clone https://github.com/psychoanalyze/psychoanalyze
$ cd psychoanalyze
$ uv sync --all-extras --group docs
$ uvx prek install
```

The last step installs the pre-commit hooks (ruff, ty, `marimo check`, and a
Conventional Commits check of commit messages). A dev container is also
available for VS Code and GitHub Codespaces; see the
[environment guide](https://psychoanalyze.github.io/psychoanalyze/environment/).

## Everyday commands

| Task | Command |
| --- | --- |
| Run the tests | `uv run pytest -m "not slow"` |
| Run the PyMC sampling tests | `uv run pytest -m slow` |
| Lint and format | `uv run ruff check --fix` and `uv run ruff format` |
| Type-check | `uv run ty check` |
| Run every pre-commit hook | `uvx prek run --all-files` |
| Preview the documentation | `uv run mkdocs serve` |
| Edit the dashboard notebook | `uv run psychoanalyze app --edit` |
| Export the dashboard to WebAssembly | `uv run python scripts/export_dashboard.py _site/app` |

The [testing guide](https://psychoanalyze.github.io/psychoanalyze/tests/)
explains the test markers and how documentation examples are tested.

## Project layout

| Path | Contents |
| --- | --- |
| `src/psychoanalyze/` | The package: `psychometric.py`, `links.py`, `data/`, `schemas.py`, `simulation.py`, `fitting.py`, `bayes/`, `adaptive.py`, `analysis/`, `datasets/`, `plot/`, `dashboard/`, and `cli.py` |
| `tests/` | The pytest suite; `tests/features/` holds the Gherkin specifications |
| `docs/` | This documentation (MkDocs Material) |
| `scripts/` | Building the bundled datasets and exporting the dashboard |
| `data/` | The raw trial log behind the bundled datasets |

## Pull requests

- Keep pull requests small and focused; nobody ever made one too easy to
  review.
- Write the test first, and add or update the documentation with the code.
- Title commits in the [Conventional Commits](https://www.conventionalcommits.org/)
  style (`feat:`, `fix:`, `docs:`, ...).
- Continuous integration must pass: linting, type checks, tests on Python 3.12
  to 3.14, and a strict documentation build.

Everyone taking part is expected to follow the
[code of conduct](https://github.com/psychoanalyze/psychoanalyze/blob/main/CODE_OF_CONDUCT.md).
