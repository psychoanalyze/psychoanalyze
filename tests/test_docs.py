"""The documentation's examples run, in order, page by page.

The docs build executes code blocks marked `exec="on"` with markdown-exec; this
runs the same blocks (and the README's Python blocks) under pytest, so a broken
example fails fast on every supported Python version.
"""

import importlib.util
import re
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs"
OPENING = re.compile(r"^[ \t]*(?P<fence>`{3,}|~{3,})[ \t]*(?P<info>.*)$")
EXECUTED = re.compile(r"""\bexec=["']?(on|true|1)\b""")
# Pages that sample with PyMC.
SLOW = {"guide/bayes.md"}
# Optional dependencies and the extras that provide them.
OPTIONAL = {
    "pymc": "bayes",
    "nutpie": "bayes",
    "h5netcdf": "bayes",
    "duckdb": "io",
    "pyarrow": "io",
    "vl_convert": "export",
    "marimo": "app",
}


def _blocks(path: Path) -> list[tuple[int, str]]:
    """Executed Python blocks of a page as (line number, code) pairs.

    Fences nested in longer fences (examples of examples) are not blocks.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    everything = path.name == "README.md"
    blocks = []
    start = 0
    while start < len(lines):
        opening = OPENING.match(lines[start])
        if opening is None:
            start += 1
            continue
        fence = opening["fence"]
        closing = re.compile(rf"^[ \t]*{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$")
        end = start + 1
        while end < len(lines) and not closing.match(lines[end]):
            end += 1
        language, _, options = opening["info"].partition(" ")
        if language == "python" and (everything or EXECUTED.search(options)):
            code = textwrap.dedent("\n".join(lines[start + 1 : end]))
            blocks.append((start + 2, code))
        start = end + 1
    return blocks


def _pages():
    for path in [ROOT / "README.md", *sorted(DOCS.rglob("*.md"))]:
        if not _blocks(path):
            continue
        name = path.relative_to(DOCS if path.is_relative_to(DOCS) else ROOT)
        marks = [pytest.mark.slow] if name.as_posix() in SLOW else []
        yield pytest.param(path, id=name.as_posix(), marks=marks)


def _missing_extra(error: ImportError) -> str | None:
    """The extra to install when `error` comes from a missing optional dependency."""
    text = f"{error.name or ''} {error}"
    for module, extra in OPTIONAL.items():
        mentioned = module in text or f"[{extra}]" in text
        if mentioned and importlib.util.find_spec(module) is None:
            return extra
    return None


@pytest.mark.parametrize("path", list(_pages()))
def test_examples_run(path, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    namespace = {"__name__": "__docs__"}
    for line, code in _blocks(path):
        compiled = compile("\n" * (line - 1) + code, str(path), "exec")
        try:
            exec(compiled, namespace)  # noqa: S102
        except ImportError as error:
            extra = _missing_extra(error)
            if extra is None:
                raise
            pytest.skip(f"needs the `{extra}` extra")
