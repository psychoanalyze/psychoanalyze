"""Export charts to SVG, PNG, PDF, HTML, or Vega-Lite JSON."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

if TYPE_CHECKING:
    import altair as alt

ChartFormat = Literal["svg", "png", "pdf", "html", "json"]

MIME_TYPES: dict[str, str] = {
    "svg": "image/svg+xml",
    "png": "image/png",
    "pdf": "application/pdf",
    "html": "text/html",
    "json": "application/json",
}

_NEEDS_EXTRA = (
    "static export needs the `export` extra: pip install 'psychoanalyze[export]'"
)


def to_bytes(
    chart: alt.TopLevelMixin,
    format: ChartFormat = "svg",  # noqa: A002
    *,
    scale: float = 2.0,
) -> bytes:
    """Render a chart to bytes.

    Static formats (SVG, PNG, PDF) need the `export` extra
    (`vl-convert-python`); HTML and JSON need nothing extra.

    Args:
        chart: Any Altair chart.
        format: `svg`, `png`, `pdf`, `html`, or `json`.
        scale: Pixel scale for PNG output.
    """
    if format == "html":
        return chart.to_html().encode()
    if format == "json":
        return chart.to_json().encode()
    try:
        import vl_convert as vlc  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover - depends on extras
        raise ImportError(_NEEDS_EXTRA) from exc
    spec = chart.to_json()
    match format:
        case "svg":
            return vlc.vegalite_to_svg(spec).encode()
        case "png":
            return vlc.vegalite_to_png(spec, scale=scale)
        case "pdf":
            return vlc.vegalite_to_pdf(spec)
        case _:
            msg = f"unsupported chart format {format!r}"
            raise ValueError(msg)


def save(
    chart: alt.TopLevelMixin,
    path: str | Path,
    *,
    format: ChartFormat | None = None,  # noqa: A002
    scale: float = 2.0,
) -> Path:
    """Write a chart to `path`, inferring the format from the extension."""
    target = Path(path)
    fmt = format or target.suffix.lstrip(".").lower()
    if fmt not in MIME_TYPES:
        msg = (
            f"cannot infer a chart format from {target.name!r}; "
            "use svg, png, pdf, html, or json"
        )
        raise ValueError(msg)
    target.write_bytes(to_bytes(chart, cast("ChartFormat", fmt), scale=scale))
    return target
