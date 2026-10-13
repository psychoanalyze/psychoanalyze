"""On-disk cache of sampled Bayesian fits.

Sampling takes seconds to minutes, so the dashboard and scripts reuse earlier
results: the cache key hashes the aggregated data, the model specification,
the sampler settings, and the PsychoAnalyze version, and the samples are stored
as NetCDF.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from psychoanalyze.data import points as pa_points

if TYPE_CHECKING:
    from psychoanalyze.bayes.workflow import BayesFit
    from psychoanalyze.schemas import FrameLike

DEFAULT_DIRECTORY = Path(".psychoanalyze-cache")


def cache_key(data: FrameLike, settings: dict[str, Any]) -> str:
    """Stable hash of the aggregated data and every setting that affects a fit."""
    import psychoanalyze  # noqa: PLC0415

    points = pa_points.ensure(data, ci=None)
    buffer = io.BytesIO()
    points.sort(points.columns).write_parquet(buffer)
    digest = hashlib.sha256(buffer.getvalue())
    payload = {"settings": settings, "version": psychoanalyze.__version__}
    digest.update(json.dumps(payload, sort_keys=True, default=str).encode())
    return digest.hexdigest()[:32]


class FitCache:
    """A directory of cached Bayesian fits.

    Args:
        directory: Where to keep NetCDF files.
    """

    def __init__(self, directory: str | Path = DEFAULT_DIRECTORY) -> None:
        """Create the cache directory if needed."""
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        """File holding the samples for `key`."""
        return self.directory / f"fit-{key}.nc"

    def __contains__(self, key: str) -> bool:
        """Whether samples for `key` are cached."""
        return self.path(key).exists()

    def fit(self, data: FrameLike, **kwargs: Any) -> tuple[BayesFit, bool]:
        """Fit like [`bayes.fit`][psychoanalyze.bayes.workflow.fit], reusing samples.

        Returns:
            The fit and whether it came from the cache.
        """
        import xarray as xr  # noqa: PLC0415

        from psychoanalyze.bayes import workflow  # noqa: PLC0415

        key = cache_key(data, kwargs)
        target = self.path(key)
        model_options = {
            k: v
            for k, v in kwargs.items()
            if k
            in {
                "link",
                "pooling",
                "slope",
                "rates",
                "likelihood",
                "centered",
                "priors",
                "gamma",
                "lam",
            }
        }
        if target.exists():
            result = workflow.model(data, **model_options)
            tree = xr.open_datatree(target, engine="h5netcdf").load()
            result.posterior = tree
            result.prior = tree if "prior" in tree.children else None
            result.predictive = (
                tree if "posterior_predictive" in tree.children else None
            )
            return result, True
        result = workflow.fit(data, **kwargs)
        result.to_netcdf(target)
        return result, False

    def clear(self) -> int:
        """Delete every cached fit; returns how many were removed."""
        removed = 0
        for path in self.directory.glob("fit-*.nc"):
            path.unlink()
            removed += 1
        return removed
