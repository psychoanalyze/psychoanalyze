"""Export the dashboard to WebAssembly for GitHub Pages.

Builds the PsychoAnalyze wheel, stages a copy of the notebook whose inline
(PEP 723) dependencies point at that wheel, and runs `marimo export html-wasm`.
marimo copies the wheel into the export's `public/wheels/`, so the browser
installs this version of PsychoAnalyze rather than the last release on PyPI.

Usage:

    uv run --extra app scripts/export_dashboard.py _site/app
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "src" / "psychoanalyze" / "dashboard" / "app.py"
REQUIREMENT = re.compile(r'"psychoanalyze(\[[^\]]*\])?[^"]*"')


def build_wheel(out_dir: Path) -> Path:
    subprocess.run(  # noqa: S603
        ["uv", "build", "--wheel", "--out-dir", str(out_dir)],  # noqa: S607
        check=True,
        cwd=ROOT,
    )
    wheels = sorted(out_dir.glob("psychoanalyze-*.whl"))
    if len(wheels) != 1:
        msg = f"expected one wheel in {out_dir}, found {wheels}"
        raise RuntimeError(msg)
    return wheels[0]


def with_local_wheel(code: str, wheel: str) -> str:
    """Point the notebook's `psychoanalyze` requirement at a local wheel."""
    rewritten, count = REQUIREMENT.subn(f'"psychoanalyze @ ./{wheel}"', code, count=1)
    if count != 1:
        msg = "the notebook's script metadata does not list psychoanalyze"
        raise RuntimeError(msg)
    return rewritten


def export(out: Path, *, mode: str = "run") -> Path:
    with tempfile.TemporaryDirectory(prefix="psychoanalyze-wasm-") as tmp:
        staging = Path(tmp)
        wheel = build_wheel(staging / "dist")
        shutil.copy(wheel, staging / wheel.name)
        notebook = staging / APP.name
        notebook.write_text(
            with_local_wheel(APP.read_text(encoding="utf-8"), wheel.name),
            encoding="utf-8",
        )
        for asset in APP.parent.glob("*.css"):
            shutil.copy(asset, staging / asset.name)
        public = APP.parent / "public"
        if public.is_dir():
            shutil.copytree(public, staging / "public")
        subprocess.run(  # noqa: S603
            [
                sys.executable,
                "-m",
                "marimo",
                "export",
                "html-wasm",
                notebook.name,
                "--output",
                str(out),
                "--mode",
                mode,
                "--no-show-code",
                "--force",
            ],
            check=True,
            cwd=staging,  # marimo resolves the notebook's css_file from here
        )
    # marimo's static assets include a prompt for its editor's AI assistant,
    # which the published app does not need.
    (out / "CLAUDE.md").unlink(missing_ok=True)
    (out / ".nojekyll").touch()
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path, help="Output directory.")
    parser.add_argument(
        "--mode",
        choices=["run", "edit"],
        default="run",
        help="Export as a read-only app (run) or an editable notebook (edit).",
    )
    args = parser.parse_args()
    path = export(args.out.resolve(), mode=args.mode)
    print(f"Exported the dashboard to {path}")


if __name__ == "__main__":
    main()
