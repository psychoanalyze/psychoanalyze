# Environment

PsychoAnalyze is developed with [uv](https://docs.astral.sh/uv/), which
manages Python itself, the virtual environment, and the lock file `uv.lock`.
Any supported Python (3.12 to 3.14) works.

## Local setup

```console
$ uv sync --all-extras --group docs
```

creates `.venv/` with the package installed in editable mode, every optional
extra, and the development and documentation tools. Run commands inside it with
`uv run`, for example `uv run pytest` or `uv run psychoanalyze --help`.

Without extras (`uv sync`), the core package and its tests still work; tests
of optional features skip themselves.

!!! tip "Windows"

    uv runs natively on Windows. The commands in this guide are the same in
    PowerShell, apart from the path separator.

## Pre-commit hooks

The hooks in `.pre-commit-config.yaml` run ruff, ty, `marimo check`, and file
hygiene checks on each commit, and check that commit messages follow
[Conventional Commits](https://www.conventionalcommits.org/). Install them
with [prek](https://github.com/j178/prek) (or `pre-commit`, which reads the
same file):

```console
$ uvx prek install
$ uvx prek run --all-files
```

## Dev container

`.devcontainer/devcontainer.json` defines a ready-to-use environment: Python,
uv, prek, the GitHub CLI, every extra, and the VS Code extensions for Python,
ruff, ty, and marimo. Use it in one of two ways:

GitHub Codespaces
:   Choose **Code → Codespaces → Create codespace** on the repository page.

Locally
:   With Docker and the VS Code
    [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
    extension, open the repository and choose **Reopen in Container**.

Ports 2718 (the dashboard) and 8000 (the documentation) are forwarded.

## Documentation and dashboard

```console
$ uv run mkdocs serve
$ uv run psychoanalyze app --edit
```

The first serves this site at <http://127.0.0.1:8000> and rebuilds it on
changes, running the executed examples. The second opens the dashboard
notebook in the marimo editor.
