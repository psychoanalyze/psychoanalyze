"""Building blocks of the dashboard, kept out of the notebook to be testable.

The notebook (`app.py`) only wires these to marimo widgets: presets with
free/fixed rates, simulations with constant-stimuli or adaptive sampling,
reading uploads against the data contract, the bundled example sessions,
fitting with the chosen method, exporting tables and charts, trial-by-trial
replays, and online sessions driven by an adaptive procedure.
"""

from __future__ import annotations

import datetime as dt
import importlib
import importlib.util
import io
import json
import sys
import zipfile
from dataclasses import asdict, dataclass, field
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, cast

import numpy as np
import polars as pl

from psychoanalyze import adaptive, fitting, simulation
from psychoanalyze.analysis import conditions as condition_tests
from psychoanalyze.bayes import conditions as pa_conditions
from psychoanalyze.bayes.spec import Priors, required
from psychoanalyze.data import io as pa_io
from psychoanalyze.data import points as pa_points
from psychoanalyze.data import psychopy
from psychoanalyze.data import trials as pa_trials
from psychoanalyze.data.blocks import with_label
from psychoanalyze.links import get_link
from psychoanalyze.psychometric import Psychometric
from psychoanalyze.schemas import (
    BLOCK,
    HIT_RATE,
    HITS,
    INTENSITY,
    N_TRIALS,
    RESULT,
    SCHEMAS,
    SUBJECT,
    TRIAL,
    SchemaError,
    as_polars,
    group_keys,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping, Sequence

    import altair as alt
    import xarray as xr

    from psychoanalyze.bayes.priors import Beta
    from psychoanalyze.plot.export import ChartFormat
    from psychoanalyze.schemas import FrameLike

IN_BROWSER = sys.platform == "emscripten"
"""Whether the dashboard runs in WebAssembly (Pyodide) rather than locally."""

PARAMETERS = ("x0", "k", "gamma", "lam")
RATES = ("gamma", "lam")
LABELS = {
    "x0": "Threshold x₀",
    "k": "Slope k",
    "gamma": "Guess rate γ",
    "lam": "Lapse rate λ",
}
LINKS = {
    get_link(name).label: name
    for name in (
        "logistic",
        "normal",
        "gumbel",
        "reverse_gumbel",
        "hyperbolic_secant",
        "weibull",
        "quick",
    )
}
"""Sigmoid families by label."""

DOCS_URL = "https://psychoanalyze.github.io/psychoanalyze/"
REPO_URL = "https://github.com/psychoanalyze/psychoanalyze"
PAPER_URL = "https://doi.org/10.1088/1741-2552/ac9e76"


def installed(module: str) -> bool:
    """Whether `module` can be imported."""
    return importlib.util.find_spec(module) is not None


async def ensure(module: str, package: str | None = None) -> bool:
    """Make `module` importable, installing `package` with micropip in the browser.

    Returns:
        Whether the module can now be imported.
    """
    if installed(module):
        return True
    if not IN_BROWSER:
        return False
    import micropip  # noqa: PLC0415  # ty: ignore[unresolved-import]

    await micropip.install(package or module)
    importlib.invalidate_caches()
    return installed(module)


def equation(link: str, *, expanded: bool = False) -> str:
    """LaTeX for the psychometric function, optionally with F(x) written out."""
    general = r"\psi(x) = \gamma + (1 - \gamma - \lambda)\,F(x)"
    if not expanded:
        return general
    return general + r",\qquad " + get_link(link).equation


# Presets ---------------------------------------------------------------------


@dataclass(frozen=True)
class Preset:
    """A named observer: parameter values, slider ranges, and which rates are free.

    Attributes:
        description: What the preset models.
        x0: Threshold.
        k: Slope.
        gamma: Guess rate.
        lam: Lapse rate.
        link: Sigmoid family.
        free: Rates (`gamma`, `lam`) estimated by fits rather than held fixed.
        x0_range: Threshold slider range.
        k_range: Slope slider range.
        units: Intensity units, for axis titles.
    """

    description: str
    x0: float
    k: float
    gamma: float = 0.0
    lam: float = 0.0
    link: str = "logistic"
    free: frozenset[str] = frozenset()
    x0_range: tuple[float, float] = (-4.0, 4.0)
    k_range: tuple[float, float] = (0.1, 10.0)
    units: str = ""

    def values(self) -> dict[str, float]:
        """Parameter values keyed by name."""
        return {name: float(getattr(self, name)) for name in PARAMETERS}

    def psychometric(self) -> Psychometric:
        """The preset as a psychometric function."""
        return Psychometric(
            x0=self.x0, k=self.k, gamma=self.gamma, lam=self.lam, link=self.link
        )

    def ranges(self) -> dict[str, tuple[float, float, float]]:
        """Slider `(start, stop, step)` for each parameter."""
        x_lo, x_hi = self.x0_range
        k_lo, k_hi = self.k_range
        return {
            "x0": (x_lo, x_hi, _step(x_hi - x_lo)),
            "k": (k_lo, k_hi, _step(k_hi - k_lo)),
            "gamma": (0.0, 0.5, 0.01),
            "lam": (0.0, 0.2, 0.005),
        }

    def spread_max(self, link: str | None = None) -> float:
        """Largest between-unit threshold spread offered for simulations.

        In threshold units, or in natural-log units when the family (`link`,
        the preset's own by default) works on log intensity, as Weibull and
        Quick do: their thresholds vary multiplicatively.
        """
        if get_link(link or self.link).log_x:
            return 1.0
        return (self.x0_range[1] - self.x0_range[0]) / 4


def _step(span: float) -> float:
    """A round slider step giving at least 200 positions over `span`."""
    return float(10 ** np.floor(np.log10(span / 200)))


PRESETS: dict[str, Preset] = {
    "Standard (yes–no)": Preset(
        "Yes–no detection: “yes” grows more likely as intensity increases.",
        x0=0.0,
        k=2.0,
    ),
    "Yes–no with lapses": Preset(
        "Occasional inattention: even strong stimuli are missed at rate λ.",
        x0=0.0,
        k=2.0,
        lam=0.05,
        free=frozenset({"lam"}),
    ),
    "Non-standard": Preset(
        "Offset threshold with guessing and lapses, all estimated.",
        x0=10.0,
        k=2.0,
        gamma=0.2,
        lam=0.1,
        free=frozenset({"gamma", "lam"}),
        x0_range=(0.0, 20.0),
    ),
    "Two-alternative forced choice": Preset(
        "Guessing between two intervals: 50% correct at low intensities.",
        x0=0.0,
        k=2.0,
        gamma=0.5,
        lam=0.02,
        free=frozenset({"lam"}),
    ),
    "Four-alternative forced choice": Preset(
        "Guessing among four alternatives: 25% correct at low intensities.",
        x0=0.0,
        k=2.0,
        gamma=0.25,
        lam=0.02,
        free=frozenset({"lam"}),
    ),
    "Contrast detection (Weibull)": Preset(
        "Two-interval contrast detection with a Weibull function of contrast.",
        x0=0.05,
        k=3.5,
        gamma=0.5,
        lam=0.01,
        link="weibull",
        free=frozenset({"lam"}),
        x0_range=(0.005, 0.2),
        k_range=(0.5, 8.0),
        units="contrast",
    ),
    "Nerve cuff stimulation (μA)": Preset(
        "Electrical stimulation of a peripheral nerve in macaques, with "
        "catch-trial false alarms (Schlichenmeyer et al., 2022).",
        x0=150.0,
        k=0.05,
        gamma=0.06,
        lam=0.02,
        free=frozenset({"gamma", "lam"}),
        x0_range=(0.0, 600.0),
        k_range=(0.005, 0.5),
        units="μA",
    ),
}
"""Observers to start from, keyed by name."""


def apply_preset(
    current: Mapping[str, float], preset: Preset, locked: Collection[str]
) -> dict[str, float]:
    """Preset values for unlocked parameters; locked ones keep their value."""
    values = preset.values()
    return {
        name: float(current[name]) if name in locked else values[name]
        for name in PARAMETERS
    }


# Simulation ------------------------------------------------------------------

Sampling = Literal["balanced", "random", "psi", "staircase"]

SAMPLING: dict[str, Sampling] = {
    "Constant stimuli (balanced)": "balanced",
    "Constant stimuli (random)": "random",
    "Psi (Bayesian adaptive)": "psi",
    "3-down/1-up staircase": "staircase",
}
"""Ways to choose each trial's intensity, by label."""


def simulate(
    values: Mapping[str, float],
    *,
    link: str = "logistic",
    levels: int = 7,
    trials_per_block: int = 140,
    n_blocks: int = 3,
    subjects: int = 1,
    block_sd: float = 0.0,
    subject_sd: float = 0.0,
    sampling: Sampling = "balanced",
    seed: int | None = None,
) -> simulation.Simulation:
    """Simulate an experiment from control values.

    Constant-stimuli designs present `levels` intensities spanning the
    observer's dynamic range; adaptive designs let a Psi or staircase procedure
    choose every trial's intensity for each block's observer.
    """
    psi = Psychometric(
        x0=values["x0"],
        k=values["k"],
        gamma=values["gamma"],
        lam=values["lam"],
        link=link,
    )
    block_spread = {"x0": block_sd} if block_sd > 0 else None
    subject_spread = {"x0": subject_sd} if subject_sd > 0 else None
    if sampling in ("balanced", "random"):
        return simulation.simulate(
            psi,
            levels=levels,
            trials_per_level=max(1, trials_per_block // levels),
            trials_per_block=trials_per_block if sampling == "random" else None,
            n_blocks=n_blocks,
            subjects=subjects,
            design="constant" if sampling == "balanced" else "random",
            seed=seed,
            block_spread=block_spread,
            subject_spread=subject_spread,
        )
    base = simulation.simulate(
        psi,
        levels=levels,
        trials_per_level=1,
        n_blocks=n_blocks,
        subjects=subjects,
        seed=seed,
        block_spread=block_spread,
        subject_spread=subject_spread,
    )
    rng = np.random.default_rng(seed)
    low, high = psi.range(0.005, 0.995)
    keys = group_keys(base.truth)
    frames = []
    for row in base.truth.iter_rows(named=True):
        observer = Psychometric.from_dict({**row, "link": link})
        procedure = Settings(
            procedure=sampling,
            low=low,
            high=high,
            step=(high - low) / 16,
            link=link,
            gamma=values["gamma"],
        ).make()
        run = adaptive.run(procedure, observer, trials_per_block, seed=rng)
        frames.append(
            run.select(TRIAL, INTENSITY, RESULT).with_columns(
                pl.lit(row[key]).alias(key) for key in keys
            )
        )
    trials = pl.concat(frames).select(*keys, TRIAL, INTENSITY, RESULT)
    return simulation.Simulation(
        trials=trials.with_columns(pl.col(BLOCK).cast(pl.Int64)),
        truth=base.truth,
        levels=np.unique(trials.get_column(INTENSITY).to_numpy()),
        population=psi,
    )


# Datasets --------------------------------------------------------------------


@dataclass(frozen=True)
class Dataset:
    """The data the dashboard analyses, whatever its source.

    Attributes:
        data: Trials or points, or `None` when there is nothing to analyse.
        label: Where the data came from.
        truth: Generating parameters per block (simulations only).
        notes: Remarks to show alongside the data.
        errors: Problems that kept data out.
    """

    data: pl.DataFrame | None
    label: str
    truth: pl.DataFrame | None = None
    notes: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()

    @cached_property
    def points(self) -> pl.DataFrame | None:
        """Aggregated points with hit rates and binomial intervals."""
        return None if self.data is None else summarize(self.data)

    @property
    def n_trials(self) -> int:
        """Total number of trials."""
        points = self.points
        return 0 if points is None else int(points.get_column(N_TRIALS).sum())

    @property
    def n_blocks(self) -> int:
        """Number of blocks."""
        points = self.points
        if points is None or points.is_empty():
            return 0
        keys = group_keys(points)
        return points.select(keys).unique().height if keys else 1


def summarize(data: FrameLike) -> pl.DataFrame:
    """Points with hit rates and binomial intervals for any trials or points."""
    points = pa_points.ensure(data)
    if HIT_RATE not in points.columns:
        points = points.with_columns((pl.col(HITS) / pl.col(N_TRIALS)).alias(HIT_RATE))
    return points


# Uploads ---------------------------------------------------------------------


@dataclass(frozen=True)
class Upload:
    """An uploaded table, validated against the data contract.

    Attributes:
        data: Valid trials or points, or `None` when the upload was rejected.
        kind: `trials` or `points`.
        notes: What was done to the data (e.g. decoding result codes).
        error: Why the upload was rejected.
        missing: Required columns that were missing.
    """

    data: pl.DataFrame | None = None
    kind: Literal["trials", "points"] | None = None
    notes: tuple[str, ...] = ()
    error: str | None = None
    missing: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        """Whether the upload was accepted."""
        return self.data is not None


UPLOAD_TYPES = (
    ".csv",
    ".tsv",
    ".txt",
    ".parquet",
    ".json",
    ".ndjson",
    ".zip",
    ".duckdb",
)


def read_upload(
    name: str, contents: bytes, columns: Mapping[str, str] | None = None
) -> Upload:
    """Read an uploaded file of trials or points and check it.

    Trial results coded 0–3 (miss, hit, false alarm, correct rejection) are
    decoded to yes/no, with catch trials moved to intensity 0, whatever the
    result column is called (`Result`, `response`, ...).

    A PsychoPy trial-by-trial export is converted to trials (see
    [`psychopy`][psychoanalyze.data.psychopy]), and so is any file when
    `columns` names source columns, with a note naming the columns used.
    """
    try:
        frame = pa_io.read(contents, filename=name)
    except ImportError as exc:
        return Upload(
            error=f"Reading {name} needs {exc.name or 'an optional package'}: "
            "pip install 'psychoanalyze[io]'"
        )
    except (ValueError, KeyError, OSError, pl.exceptions.PolarsError) as exc:
        return Upload(error=f"Could not read {name}: {exc}")
    if columns or _is_psychopy(name, contents, frame):
        return _psychopy_upload(name, contents, columns)
    notes: list[str] = []
    try:
        if pa_points.is_points(frame):
            return Upload(data=pa_points.validate(frame), kind="points")
        frame = SCHEMAS["trials"].rename_aliases(frame)
        if RESULT in frame.columns and _coded(frame.get_column(RESULT)):
            frame = pa_trials.decode_results(frame)
            notes.append(
                "Decoded result codes 0–3; catch trials (codes 2 and 3) are "
                "shown at intensity 0."
            )
        return Upload(data=pa_trials.validate(frame), kind="trials", notes=tuple(notes))
    except SchemaError as exc:
        return Upload(error=str(exc), missing=tuple(exc.missing))


def _is_psychopy(name: str, contents: bytes, frame: pl.DataFrame) -> bool:
    """Whether an upload is a PsychoPy export, tab-separated `.txt` files included."""
    if psychopy.is_wide(frame.columns):
        return True
    if Path(name).suffix.lower() != ".txt":
        return False
    try:
        names = psychopy.read_table(contents, filename=name).columns
    except (ValueError, pl.exceptions.PolarsError):
        return False
    return psychopy.is_wide(names)


def _psychopy_upload(
    name: str, contents: bytes, columns: Mapping[str, str] | None
) -> Upload:
    try:
        table = psychopy.read_table(contents, filename=name)
        sources = psychopy.resolve_columns(table.columns, columns)
        trials = pa_trials.validate(psychopy.from_wide(table, columns=columns))
    except SchemaError as exc:
        return Upload(error=str(exc), missing=tuple(exc.missing))
    except (ValueError, KeyError, OSError, pl.exceptions.PolarsError) as exc:
        return Upload(error=f"Could not convert the PsychoPy export {name}: {exc}")
    used = ", ".join(
        f"{field} from `{source}`" for field, source in sources.items() if source
    )
    return Upload(
        data=trials,
        kind="trials",
        notes=(f"Read {name} as a PsychoPy export: {used}.",),
    )


def _coded(result: pl.Series) -> bool:
    try:
        values = set(result.drop_nulls().cast(pl.Int64).unique().to_list())
    except pl.exceptions.PolarsError:
        return False
    return bool(values) and values <= {0, 1, 2, 3} and bool(values & {2, 3})


def combine(uploads: Sequence[tuple[str, Upload]]) -> pl.DataFrame | None:
    """Stack accepted uploads, adding a `Source` column when there are several."""
    accepted = [(name, up.data) for name, up in uploads if up.data is not None]
    if not accepted:
        return None
    if len(accepted) == 1:
        return accepted[0][1]
    frames = []
    offset = 0
    for name, upload in accepted:
        keyed = (
            upload
            if BLOCK in upload.columns
            else upload.with_columns(pl.lit(0, pl.Int64).alias(BLOCK))
        )
        # Keep blocks from different files apart.
        renumbered = keyed.with_columns(
            (pl.col(BLOCK).rank("dense").cast(pl.Int64) - 1 + offset).alias(BLOCK),
            pl.lit(name).alias("Source"),
        )
        offset += renumbered.get_column(BLOCK).n_unique()
        frames.append(renumbered)
    return pl.concat(frames, how="diagonal_relaxed")


# Example data ------------------------------------------------------------------

EXAMPLE_META = (
    SUBJECT,
    BLOCK,
    "Date",
    "Days",
    "Dimension",
    "Fixed",
    "Active Channels",
    "Return Channels",
)
DIMENSIONS = {"Amplitude": "Amp", "Pulse width": "Width"}
FIXED_UNITS = {"Amp": "μs", "Width": "μA"}
"""Units of the fixed parameter: pulse width when amplitude is modulated."""


def example_points(
    subject: str | None = None,
    dimension: str | None = None,
    date: dt.date | str | None = None,
) -> pl.DataFrame:
    """Points of the bundled nerve-cuff detection data, optionally filtered."""
    from psychoanalyze import datasets  # noqa: PLC0415

    points = datasets.nerve_cuff_detection(
        dimension=cast("Any", dimension) if dimension else None
    )
    if subject is not None:
        points = points.filter(pl.col(SUBJECT) == subject)
    if date is not None:
        day = dt.date.fromisoformat(date) if isinstance(date, str) else date
        points = points.filter(pl.col("Date") == day)
    return points


def _sessions(subject: str, dimension: str) -> pl.DataFrame:
    points = example_points(subject, dimension)
    unit = FIXED_UNITS.get(dimension, "")
    sessions = (
        points.group_by("Date")
        .agg(
            pl.col(BLOCK).n_unique().alias("blocks"),
            pl.col("Fixed").unique().sort().alias("fixed"),
        )
        .sort("Date")
    )
    labels = []
    for row in sessions.iter_rows(named=True):
        fixed = ", ".join(f"{value:g}" for value in row["fixed"])
        plural = "s" if row["blocks"] != 1 else ""
        labels.append(
            f"{row['Date']} · {row['blocks']} block{plural} · {fixed} {unit}".strip()
        )
    return sessions.with_columns(pl.Series("label", labels, dtype=pl.String))


def example_sessions(subject: str, dimension: str) -> dict[str, str]:
    """Sessions of one subject and dimension: label → ISO date, oldest first."""
    sessions = _sessions(subject, dimension)
    return {
        row["label"]: row["Date"].isoformat() for row in sessions.iter_rows(named=True)
    }


def busiest_session(subject: str, dimension: str) -> str | None:
    """Label of the session with the most blocks (the first such, by date)."""
    sessions = _sessions(subject, dimension)
    if sessions.is_empty():
        return None
    return sessions.sort("blocks", "Date", descending=[True, False]).item(0, "label")


def with_days(fits: pl.DataFrame) -> pl.DataFrame:
    """Fill unknown days since implant with days since each subject's first session."""
    first = pl.col("Date").min().over(SUBJECT)
    return fits.with_columns(
        pl.when(pl.col("Days").is_null())
        .then((pl.col("Date") - first).dt.total_days())
        .otherwise(pl.col("Days"))
        .alias("Days")
    )


def fit_example(
    points: pl.DataFrame,
    *,
    chunk: int = 40,
    progress: Callable[[int], None] | None = None,
) -> pl.DataFrame:
    """Fit example blocks (free guess and lapse rates) and attach session details.

    Args:
        points: Example points, as from
            [`example_points`][psychoanalyze.dashboard.controls.example_points].
        chunk: Blocks fitted per batch.
        progress: Called with the number of blocks finished after each batch.

    Returns:
        Converged fits with `Date`, `Days`, `Dimension`, `Fixed`, and the
        electrode configuration.
    """
    meta = points.select(EXAMPLE_META).unique()
    blocks = points.get_column(BLOCK).unique().sort().to_list()
    frames = []
    for start in range(0, len(blocks), chunk):
        batch = blocks[start : start + chunk]
        part = points.filter(pl.col(BLOCK).is_in(batch)).select(
            SUBJECT, BLOCK, INTENSITY, N_TRIALS, HITS
        )
        frames.append(fitting.fit(part, gamma="free", lam="free").params)
        if progress is not None:
            progress(len(batch))
    fits = pl.concat(frames, how="diagonal_relaxed")
    return fits.join(meta, on=[SUBJECT, BLOCK]).filter(pl.col("converged"))


def _sd_sessions(subject: str, minimum: int) -> pl.DataFrame:
    points = example_points(subject)
    by = ["Date", "Active Channels", "Return Channels"]
    sessions = (
        points.group_by(by)
        .agg(
            pl.struct("Dimension", "Fixed").n_unique().alias("conditions"),
            pl.col(BLOCK).n_unique().alias("blocks"),
        )
        .filter(pl.col("conditions") >= minimum)
        .sort(by)
    )
    labels = [
        f"{row['Date']} · channels {row['Active Channels']}/{row['Return Channels']} "
        f"· {row['blocks']} blocks"
        for row in sessions.iter_rows(named=True)
    ]
    return sessions.with_columns(pl.Series("label", labels, dtype=pl.String))


def strength_duration_sessions(subject: str, minimum: int = 4) -> dict[str, tuple]:
    """Sessions with at least `minimum` pulse widths or amplitudes tested.

    Returns:
        Label → `(date, active channels, return channels)`, oldest first.
    """
    return {
        row["label"]: (
            row["Date"].isoformat(),
            row["Active Channels"],
            row["Return Channels"],
        )
        for row in _sd_sessions(subject, minimum).iter_rows(named=True)
    }


def busiest_strength_duration_session(subject: str, minimum: int = 4) -> str | None:
    """Label of the strength-duration session with the most blocks."""
    sessions = _sd_sessions(subject, minimum)
    if sessions.is_empty():
        return None
    return sessions.sort("blocks", "Date", descending=[True, False]).item(0, "label")


def interval_text(low: float, high: float, level: float = 0.95) -> str:
    """An interval for captions, such as `95% CI 60.5–188`."""
    return f"{level:.0%} CI {low:.3g}–{high:.3g}"


# Fitting ---------------------------------------------------------------------

FitMethod = Literal["mle", "grid", "pymc"]

METHODS: dict[str, FitMethod] = {
    "Maximum likelihood": "mle",
    "Bayesian · grid": "grid",
    "Bayesian · hierarchical (PyMC)": "pymc",
}
"""Fitting methods by label."""

RATE_PRIORS = {"gamma": "Beta(1, 9)", "lam": "Beta(1, 19)"}
"""Priors for guess and lapse rates that are estimated by Bayesian fits."""


def rate_priors(rates: Mapping[str, float | None]) -> dict[str, Beta | float]:
    """Fixed rates as numbers and estimated ones (`None`) as their Beta priors."""
    from psychoanalyze.bayes.priors import parse  # noqa: PLC0415

    return {
        name: cast("Beta", parse(RATE_PRIORS[name])) if value is None else float(value)
        for name, value in rates.items()
    }


CACHE_DIR = Path("__marimo__") / "cache" / "psychoanalyze"
"""Where the dashboard caches sampled Bayesian fits, under the working directory."""


def fit_cache(directory: str | Path = CACHE_DIR) -> Any:  # noqa: ANN401
    """A [`FitCache`][psychoanalyze.bayes.cache.FitCache] in `directory`."""
    from psychoanalyze.bayes import FitCache  # noqa: PLC0415

    return FitCache(directory)


def netcdf_bytes(fit: Any) -> bytes:  # noqa: ANN401
    """All samples of a Bayesian fit as NetCDF file contents."""
    import tempfile  # noqa: PLC0415

    with tempfile.TemporaryDirectory() as tmp:
        return fit.to_netcdf(Path(tmp) / "samples.nc").read_bytes()


def methods() -> dict[str, FitMethod]:
    """Fitting methods available here (PyMC only when installed)."""
    return {
        label: method
        for label, method in METHODS.items()
        if method != "pymc" or installed("pymc")
    }


@dataclass(frozen=True)
class Fitted:
    """Per-block estimates and curves, whatever the method.

    Attributes:
        method: How the blocks were fitted.
        params: One row per block shaped like maximum-likelihood fits.
        curves: Keys, `Intensity`, `psi`, and for Bayesian fits the credible
            band `lower`/`upper`.
        result: The underlying fit object.
    """

    method: FitMethod
    params: pl.DataFrame
    curves: pl.DataFrame
    result: Any = field(repr=False)

    @property
    def band(self) -> pl.DataFrame | None:
        """Credible band, when the method gives one."""
        return self.curves if "lower" in self.curves.columns else None


def fit(
    data: FrameLike,
    *,
    method: FitMethod = "mle",
    link: str = "logistic",
    gamma: float | None = 0.0,
    lam: float | None = 0.0,
    prob: float = 0.9,
    sample: Callable[..., Any] | None = None,
) -> Fitted:
    """Fit every block with the chosen method.

    Args:
        data: Trials or points.
        method: `mle`, `grid`, or `pymc`.
        link: Sigmoid family.
        gamma: Fixed guess rate, or `None` to estimate it.
        lam: Fixed lapse rate, or `None` to estimate it.
        prob: Credible-band probability for Bayesian fits.
        sample: For `pymc`, a function taking the data and model options and
            returning a sampled fit (for example a cache's `fit`).
    """
    if method == "mle":
        result = fitting.fit(
            data,
            link=link,
            gamma="free" if gamma is None else gamma,
            lam="free" if lam is None else lam,
        )
        return Fitted("mle", _with_source(result.params, data), result.curves(), result)
    gamma_prior = RATE_PRIORS["gamma"] if gamma is None else gamma
    lam_prior = RATE_PRIORS["lam"] if lam is None else lam
    if method == "grid":
        from psychoanalyze.bayes import fit_grid  # noqa: PLC0415

        grid = fit_grid(data, link=link, gamma=gamma_prior, lam=lam_prior)
        params = _with_source(grid.params, data)
        return Fitted("grid", params, grid.curves(prob=prob), grid)
    if sample is None:
        from psychoanalyze.bayes import fit as sample  # noqa: PLC0415
    bayes_fit = sample(data, link=link, gamma=gamma_prior, lam=lam_prior)
    if isinstance(bayes_fit, tuple):  # FitCache.fit returns (fit, from_cache)
        bayes_fit = bayes_fit[0]
    params = _with_source(bayes_fit.params(), data)
    return Fitted("pymc", params, bayes_fit.curves(prob=prob), bayes_fit)


def _with_source(params: pl.DataFrame, data: FrameLike) -> pl.DataFrame:
    """Each block's `Source`, the file it came from, when the data name one."""
    frame = as_polars(data)
    if "Source" not in frame.columns or "Source" in params.columns:
        return params
    keys = [key for key in group_keys(frame) if key in params.columns]
    if not keys:
        return params
    sources = frame.select(*keys, "Source").unique(
        subset=keys, keep="first", maintain_order=True
    )
    return params.join(sources, on=keys, how="left")


def block_table(params: FrameLike, truth: FrameLike | None = None) -> pl.DataFrame:
    """Compact per-block summary for choosing blocks, beside the truth if known.

    Blocks are named by their label (`Subject · Block` when there are several
    subjects), so the table stays narrow; downloads keep every column.
    """
    df = with_label(as_polars(params))
    columns: list[pl.Expr | pl.Series] = [pl.col("Series").alias("Block")]
    if "Source" in df.columns:
        columns.append(pl.col("Source"))
    columns.append(pl.col("x0").alias("x₀"))
    if {"x0_ci_low", "x0_ci_high"} <= set(df.columns):
        intervals = [
            "–" if low is None or high is None else f"{low:.3g} to {high:.3g}"
            for low, high in zip(df["x0_ci_low"], df["x0_ci_high"], strict=True)
        ]
        columns.append(pl.Series("x₀ 95% interval", intervals, dtype=pl.String))
    columns.append(pl.col("k"))
    columns += [
        pl.col(name).alias(label)
        for name, label in (("gamma", "γ"), ("lambda", "λ"))
        if name in df.columns
    ]
    if N_TRIALS in df.columns:
        columns.append(pl.col(N_TRIALS).alias("Trials"))
    if "p_gof" in df.columns:
        columns.append(pl.col("p_gof").alias("Fit p"))
    table = df.select(columns)
    if truth is not None:
        actual = with_label(as_polars(truth))
        table = table.join(
            actual.select(
                pl.col("Series").alias("Block"),
                pl.col("x0").alias("true x₀"),
                pl.col("k").alias("true k"),
            ),
            on="Block",
            how="left",
        )
    return table


def labels(params: FrameLike) -> list[str]:
    """Block labels (`Series`) of a parameter table, in order."""
    return with_label(as_polars(params)).get_column("Series").cast(pl.String).to_list()


def grid_posterior(fitted: Fitted, label: str) -> Any:  # noqa: ANN401
    """The grid posterior of one block (by label), or `None` for other methods."""
    if fitted.method != "grid":
        return None
    grid = fitted.result
    for row in with_label(grid.params).iter_rows(named=True):
        if row["Series"] == label:
            return grid.posteriors.get(tuple(row[k] for k in grid.keys))
    return None


def block_data(data: FrameLike, label: str) -> pl.DataFrame:
    """Rows of one block (by label)."""
    return with_label(as_polars(data)).filter(pl.col("Series") == label)


def selected_blocks(selection: FrameLike | None) -> list[str]:
    """Block labels from a table selection (empty when nothing is selected)."""
    if selection is None:
        return []
    frame = as_polars(selection)
    column = "Series" if "Series" in frame.columns else "Block"
    if frame.is_empty() or column not in frame.columns:
        return []
    return frame.get_column(column).cast(pl.String).to_list()


def only(frame: pl.DataFrame | None, blocks: Sequence[str]) -> pl.DataFrame | None:
    """Rows of the chosen blocks (all rows when none are chosen).

    Works on any table with the hierarchy keys (trials, points, or estimates);
    the block labels it matches on are not added to the result.
    """
    if frame is None or not blocks:
        return frame
    if "Series" in frame.columns:
        return frame.filter(pl.col("Series").is_in(list(blocks)))
    chosen = with_label(frame).filter(pl.col("Series").is_in(list(blocks)))
    return chosen.drop("Series")


def prior_curves(
    data: FrameLike,
    *,
    link: str = "logistic",
    priors: Priors | None = None,
    gamma: Beta | float = 0.0,
    lam: Beta | float = 0.0,
    n_draws: int = 40,
    n: int = 80,
    seed: int = 0,
) -> pl.DataFrame:
    """Psychometric curves drawn from the priors (no PyMC needed).

    Returns:
        `draw`, `Intensity`, and `psi` for a spaghetti plot.
    """
    points = pa_points.ensure(data, ci=None)
    family = get_link(link)
    x = points.get_column(INTENSITY).to_numpy().astype(float)
    if family.log_x:
        x = x[x > 0]
    resolved = (priors or Priors()).resolved(family.transform(x))
    rng = np.random.default_rng(seed)
    t0 = required(resolved.x0, "x0").sample(n_draws, rng)
    k = required(resolved.k, "k").sample(n_draws, rng)
    rates = [
        value.sample(n_draws, rng)
        if not isinstance(value, int | float)
        else np.full(n_draws, float(value))
        for value in (gamma, lam)
    ]
    lo, hi = float(x.min()), float(x.max())
    if family.log_x:
        grid = np.geomspace(lo / 1.5, hi * 1.5, n)
    else:
        pad = 0.25 * (hi - lo if hi > lo else 1.0)
        grid = np.linspace(lo - pad, hi + pad, n)
    z = k[:, None] * (family.transform(grid)[None, :] - t0[:, None]) + family.offset
    psi = rates[0][:, None] + (1 - rates[0] - rates[1])[:, None] * family.cdf(z)
    return pl.DataFrame(
        {
            "draw": np.repeat(np.arange(n_draws), n),
            INTENSITY: np.tile(grid, n_draws),
            "psi": psi.ravel(),
        }
    )


# Trial-by-trial replay -----------------------------------------------------------


@dataclass(frozen=True)
class Replay:
    """One block after its first `k` trials.

    Attributes:
        trial: The `k`-th trial (intensity and result).
        points: Points from the first `k` trials.
        curve: Posterior mean curve with a 90% credible band (grid posterior).
        estimate: Posterior mean and sd of the threshold and slope.
    """

    trial: dict[str, Any]
    points: pl.DataFrame
    curve: pl.DataFrame
    estimate: dict[str, float]


def replay(
    trials: pl.DataFrame,
    k: int,
    *,
    link: str = "logistic",
    gamma: Beta | float = 0.0,
    lam: Beta | float = 0.0,
    x: Sequence[float] | None = None,
) -> Replay:
    """Fit the first `k` trials of one block with a grid posterior."""
    from psychoanalyze.bayes import GridPosterior  # noqa: PLC0415

    ordered = trials.sort(TRIAL) if TRIAL in trials.columns else trials
    k = max(1, min(int(k), ordered.height))
    seen = ordered.head(k)
    points = summarize(seen.select(INTENSITY, RESULT))
    priors = Priors(gamma=gamma, lam=lam)
    posterior = GridPosterior(
        points.get_column(INTENSITY),
        points.get_column(N_TRIALS),
        points.get_column(HITS),
        link=link,
        priors=priors,
        resolution="coarse",
    )
    xs = (
        np.asarray(x, dtype=float)
        if x is not None
        else np.linspace(*_padded(ordered.get_column(INTENSITY).to_numpy()), 100)
    )
    summary = posterior.summary(0.9)
    return Replay(
        trial=ordered.row(k - 1, named=True),
        points=points,
        curve=posterior.curve(xs, prob=0.9),
        estimate={
            "x0": summary["x0"],
            "x0_sd": summary["x0_sd"],
            "k": summary["k"],
            "k_sd": summary["k_sd"],
        },
    )


def _padded(values: np.ndarray) -> tuple[float, float]:
    lo, hi = float(np.min(values)), float(np.max(values))
    pad = 0.1 * (hi - lo if hi > lo else 1.0)
    return lo - pad, hi + pad


# Exports ---------------------------------------------------------------------

DATA_FORMATS = {
    "CSV (zip)": "csv",
    "JSON": "json",
    "Parquet": "parquet",
    "DuckDB": "duckdb",
}
CHART_FORMATS = {"SVG": "svg", "PNG": "png", "PDF": "pdf"}
MIMETYPES = {
    "csv": "text/csv",
    "zip": "application/zip",
    "json": "application/json",
    "parquet": "application/vnd.apache.parquet",
    "duckdb": "application/octet-stream",
    "svg": "image/svg+xml",
    "png": "image/png",
    "pdf": "application/pdf",
}


@dataclass(frozen=True)
class Export:
    """File contents ready to download."""

    data: bytes
    filename: str
    mimetype: str


def stamp(now: dt.datetime | None = None) -> str:
    """Timestamp for download file names."""
    return (now or dt.datetime.now()).strftime("%Y-%m-%d_%H%M")  # noqa: DTZ005


def export_name(
    fmt: str, *, prefix: str = "psychoanalyze", single: bool = False
) -> str:
    """File name of a data export: a DuckDB database, one file, or a zip."""
    if fmt == "duckdb":
        return f"{prefix}.duckdb"
    return f"{prefix}.{fmt}" if single else f"{prefix}.zip"


def export_tables(
    tables: Mapping[str, pl.DataFrame | None],
    fmt: str,
    *,
    prefix: str = "psychoanalyze",
    zip_single: bool = False,
) -> Export:
    """Serialize tables for download.

    DuckDB holds every table in one database; the other formats hold one table
    per file, so several tables (or one, with `zip_single`) are zipped.
    """
    frames = {name: frame for name, frame in tables.items() if frame is not None}
    if fmt == "duckdb":
        return Export(
            pa_io.to_bytes(frames, "duckdb"),
            export_name(fmt, prefix=prefix),
            MIMETYPES[fmt],
        )
    kind = cast("pa_io.Format", fmt)
    if len(frames) == 1 and not zip_single:
        ((name, frame),) = frames.items()
        return Export(
            pa_io.to_bytes(frame, kind), pa_io.filename(name, kind), MIMETYPES[fmt]
        )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, frame in frames.items():
            archive.writestr(pa_io.filename(name, kind), pa_io.to_bytes(frame, kind))
    return Export(buffer.getvalue(), export_name(fmt, prefix=prefix), MIMETYPES["zip"])


def can_export_charts() -> bool:
    """Whether charts can be saved as SVG, PNG, or PDF here (needs vl-convert)."""
    return installed("vl_convert")


def export_chart(
    chart: alt.TopLevelMixin,
    fmt: str,
    name: str = "psychometric",
    *,
    width: int = 640,
) -> Export:
    """Render a chart to SVG, PNG, or PDF.

    A chart sized to fill its container gets `width` pixels instead, since an
    exported image has no container (it would shrink to Vega's default).
    """
    from psychoanalyze.plot.export import to_bytes  # noqa: PLC0415

    if getattr(chart, "width", None) == "container":
        chart = chart.properties(width=width)
    kind = cast("ChartFormat", fmt)
    return Export(to_bytes(chart, kind), f"{name}.{fmt}", MIMETYPES[fmt])


# Conditions ------------------------------------------------------------------

CONDITION = pa_conditions.CONDITION
DEFAULT_CONDITION_SETTINGS = json.dumps(asdict(pa_conditions.ConditionFit()), indent=2)
"""The condition fit's defaults (two-alternative forced choice) as editable JSON."""


def has_conditions(data: pl.DataFrame | None) -> bool:
    """Whether the data have a `Condition` column with two or more labels."""
    return (
        data is not None
        and CONDITION in data.columns
        and data.get_column(CONDITION).drop_nulls().n_unique() >= 2  # noqa: PLR2004
    )


def condition_settings(
    text: str, count: int | None = None
) -> pa_conditions.ConditionFit:
    """Condition-fit settings from JSON text; empty text gives the defaults.

    Args:
        text: A JSON object of settings (see
            [`from_options`][psychoanalyze.bayes.conditions.from_options]).
        count: Number of conditions to validate per-condition values against;
            by default the length of any per-condition list, or 2.

    Raises:
        ValueError: The text is not JSON, or the settings are invalid.
    """
    text = text.strip()
    if not text:
        return pa_conditions.ConditionFit()
    try:
        options = json.loads(text)
    except json.JSONDecodeError as exc:
        msg = f"The settings are not valid JSON: {exc}"
        raise ValueError(msg) from exc
    config = pa_conditions.from_options(options)
    if count is None:
        lengths = {
            len(spec.fixed)
            for spec in (config.threshold, config.slope, config.guess, config.lapse)
            if isinstance(spec.fixed, tuple)
        }
        count = lengths.pop() if len(lengths) == 1 else 2
    config.validate(count)
    return config


def threshold_tests(
    data: pl.DataFrame,
    *,
    guess: float,
    lapse: float,
    simulations: int = 199,
    seed: int | None = 1,
) -> pl.DataFrame:
    """The bootstrap likelihood-ratio threshold test of each subject.

    Subjects observed in fewer than two conditions are left out.

    Returns:
        `Subject`, `statistic`, `p_value`, `at_boundary`, and
        `bootstrap_boundary_count`.
    """
    data = (
        data
        if SUBJECT in data.columns
        else data.with_columns(pl.lit("All").alias(SUBJECT))
    )
    rows = []
    for subject in sorted(data.get_column(SUBJECT).unique().to_list()):
        own = data.filter(pl.col(SUBJECT) == subject)
        if own.get_column(CONDITION).drop_nulls().n_unique() < 2:  # noqa: PLR2004
            continue
        result = condition_tests.threshold_test(
            own, guess=guess, lapse=lapse, simulations=simulations, seed=seed
        )
        rows.append({SUBJECT: subject, **asdict(result)})
    return pl.DataFrame(rows).drop("simulations") if rows else pl.DataFrame()


def condition_problems(diagnostics: Mapping[str, float | int | None]) -> list[str]:
    """Convergence problems in a condition fit's diagnostics, each with a remedy.

    Flags divergences, R-hat above 1.01, and bulk ESS below 400, the
    thresholds of [`BayesFit.diagnose`][psychoanalyze.bayes.workflow.BayesFit.diagnose].
    """
    problems = []
    divergences = diagnostics.get("divergences")
    rhat = diagnostics.get("max_rhat")
    ess = diagnostics.get("min_ess_bulk")
    if divergences:
        problems.append(
            f"{divergences} divergent transitions: raise **target accept** toward 0.99"
        )
    if rhat is not None and rhat > 1.01:  # noqa: PLR2004
        problems.append(f"R-hat up to {rhat:.3f}: run more draws or chains")
    if ess is not None and ess < 400:  # noqa: PLR2004
        problems.append(f"bulk ESS down to {ess:.0f}: run more draws")
    return problems


def _condition_points(data: pl.DataFrame) -> pl.DataFrame:
    """Hits and trials per condition and intensity, with Wilson intervals."""
    if RESULT in data.columns:
        return pa_points.from_trials(data, by=[CONDITION])
    counts = (
        data.group_by(CONDITION, INTENSITY)
        .agg(pl.sum(HITS), pl.sum(N_TRIALS))
        .sort(CONDITION, INTENSITY)
    )
    low, high = pa_points.binomial_ci(
        counts.get_column(HITS).to_numpy(), counts.get_column(N_TRIALS).to_numpy()
    )
    return counts.with_columns(
        (pl.col(HITS) / pl.col(N_TRIALS)).alias(HIT_RATE),
        pl.Series("ci_low", low),
        pl.Series("ci_high", high),
    )


def condition_chart(
    data: pl.DataFrame, tree: xr.DataTree, *, width: int | str = "container"
) -> alt.LayerChart:
    """Each condition's data and fitted curve with its 90% credible band."""
    from psychoanalyze.plot.core import psychometric  # noqa: PLC0415

    curves = pa_conditions.curves(tree)
    return psychometric(
        points=_condition_points(data),
        fit=curves.select(CONDITION, INTENSITY, "psi"),
        band=curves.select(CONDITION, INTENSITY, "lower", "upper"),
        color=CONDITION,
        thresholds=False,
        width=width,
    )


def analysis_record(
    *,
    source: str,
    mode: str,
    link: str,
    method: str,
    rates: Mapping[str, float | None],
    sampler: Mapping[str, Any] | None = None,
    conditions: pa_conditions.ConditionFit | None = None,
) -> pl.DataFrame:
    """The settings behind an analysis, as `setting` and `value` rows."""
    import psychoanalyze  # noqa: PLC0415

    def rate(value: float | None) -> str:
        return "estimated" if value is None else f"fixed at {value:g}"

    rows = {
        "psychoanalyze": psychoanalyze.__version__,
        "source": source,
        "mode": mode,
        "link": link,
        "fit method": method,
        "guess rate": rate(rates.get("gamma")),
        "lapse rate": rate(rates.get("lam")),
    }
    if sampler is not None:
        rows["sampler"] = ", ".join(f"{k}={v}" for k, v in sampler.items())
    if conditions is not None:
        rows["condition settings"] = json.dumps(asdict(conditions))
    return pl.DataFrame({"setting": list(rows), "value": list(rows.values())})


# Online sessions -------------------------------------------------------------

PROCEDURES = {
    "Psi (Bayesian adaptive)": "psi",
    "3-down/1-up staircase": "staircase",
    "Weighted up/down": "weighted",
}


@dataclass(frozen=True)
class Settings:
    """How an adaptive procedure chooses intensities."""

    procedure: str = "psi"
    low: float = -4.0
    high: float = 4.0
    step: float = 0.5
    target: float = 0.75
    link: str = "logistic"
    gamma: float = 0.0
    lam: float = 0.0
    max_trials: int | None = None

    def make(self) -> adaptive.Procedure:
        """A fresh procedure."""
        if self.procedure == "psi":
            levels = (
                np.geomspace(self.low, self.high, 41)
                if get_link(self.link).log_x and self.low > 0
                else np.linspace(self.low, self.high, 41)
            )
            return adaptive.PsiMethod(
                levels=levels,
                gamma=self.gamma,
                lam=self.lam,
                link=self.link,
                max_trials=self.max_trials,
            )
        if self.procedure == "weighted":
            return adaptive.Staircase.weighted(
                start=self.high,
                step=self.step,
                target=self.target,
                min_intensity=self.low,
                max_intensity=self.high,
                max_trials=self.max_trials,
            )
        return adaptive.Staircase.transformed(
            start=self.high,
            step=self.step,
            n_down=3,
            min_intensity=self.low,
            max_intensity=self.high,
            max_trials=self.max_trials,
        )


@dataclass(frozen=True)
class Session:
    """Responses recorded so far in an online session, replayable and undoable.

    The procedure is rebuilt from the recorded responses, so undoing a
    response is exact.
    """

    settings: Settings = field(default_factory=Settings)
    responses: tuple[tuple[float, bool], ...] = ()

    def procedure(self) -> adaptive.Procedure:
        """The procedure after replaying every response."""
        procedure = self.settings.make()
        for intensity, detected in self.responses:
            procedure.update(intensity, detected)
        return procedure

    def next_intensity(self) -> float:
        """Intensity to present next."""
        return float(self.procedure().next_intensity())

    @property
    def finished(self) -> bool:
        """Whether the procedure's stopping rule has been met."""
        return bool(self.procedure().finished)

    def record(self, detected: bool, intensity: float | None = None) -> Session:
        """Add a response (at the suggested intensity unless one is given)."""
        if intensity is None and self.finished:
            return self
        level = self.next_intensity() if intensity is None else float(intensity)
        return Session(self.settings, (*self.responses, (level, bool(detected))))

    def undo(self) -> Session:
        """Drop the last response."""
        return Session(self.settings, self.responses[:-1])

    def restart(self, settings: Settings | None = None) -> Session:
        """An empty session (with new settings, if given)."""
        return Session(settings or self.settings)

    def trials(self, block: int = 0) -> pl.DataFrame:
        """Recorded responses as trials."""
        return pl.DataFrame(
            {
                BLOCK: [block] * len(self.responses),
                TRIAL: list(range(len(self.responses))),
                INTENSITY: [float(level) for level, _ in self.responses],
                RESULT: [int(detected) for _, detected in self.responses],
            },
            schema={
                BLOCK: pl.Int64,
                TRIAL: pl.Int64,
                INTENSITY: pl.Float64,
                RESULT: pl.Int64,
            },
        )

    def history(self) -> pl.DataFrame:
        """Procedure trial history with running estimates (for plots)."""
        return self.procedure().trials()

    def estimate(self) -> dict[str, float]:
        """The procedure's current estimate."""
        return self.procedure().estimate()


_ESTIMATE_LABELS = {
    "x0": "Threshold x₀",
    "k": "Slope k",
    "gamma": "Guess rate γ",
    "lam": "Lapse rate λ",
    "threshold": "Threshold",
    "target": "Target P(yes)",
    "reversals": "Reversals",
}


def estimate_stats(estimate: Mapping[str, float]) -> list[tuple[str, str]]:
    """`(label, value)` pairs for an adaptive procedure's estimate.

    Posterior means are shown with their standard deviations (`name_sd`);
    parameters held fixed (zero spread) are left out.
    """
    stats = []
    for name, value in estimate.items():
        if name.endswith("_sd"):
            continue
        sd = estimate.get(f"{name}_sd")
        if sd is not None and sd == 0 and name in ("gamma", "lam"):
            continue
        label = _ESTIMATE_LABELS.get(name, name)
        if name == "reversals":
            text = f"{int(value)}"
        elif sd is None:
            text = f"{value:.3g}"
        else:
            text = f"{value:.3g} ± {sd:.2g}"
        stats.append((label, text))
    return stats


def describe_estimate(estimate: Mapping[str, float]) -> str:
    """An adaptive procedure's estimate in one line."""
    return ", ".join(f"{label} {value}" for label, value in estimate_stats(estimate))


# Data contract ----------------------------------------------------------------

SCHEMA_TITLES = {
    "trials": "Trials",
    "points": "Points",
    "blocks": "Blocks",
    "sessions": "Sessions",
    "longitudinal": "Thresholds over time",
    "jnd": "Just-noticeable differences",
    "pw_thresholds": "Strength–duration thresholds",
}
"""Readable names of the data contract's tables."""


def schema_titles() -> dict[str, str]:
    """Tables of the data contract by readable name, for a menu."""
    return {SCHEMA_TITLES.get(name, name.title()): name for name in SCHEMAS}


def contract(schema: str) -> pl.DataFrame:
    """Columns of a table in the data contract, for display."""
    spec = SCHEMAS[schema]
    return pl.DataFrame(
        [
            {
                "Column": f.name,
                "Type": f.logical_type,
                "Required": f.required,
                "Description": f.description,
                "Also accepts": ", ".join(f.aliases),
            }
            for f in spec.fields
        ]
    )


__all__ = [
    "CHART_FORMATS",
    "DATA_FORMATS",
    "DIMENSIONS",
    "IN_BROWSER",
    "LABELS",
    "LINKS",
    "METHODS",
    "PARAMETERS",
    "PRESETS",
    "PROCEDURES",
    "RATES",
    "SAMPLING",
    "SCHEMA_TITLES",
    "Dataset",
    "Export",
    "Fitted",
    "Preset",
    "Replay",
    "Session",
    "Settings",
    "Upload",
    "apply_preset",
    "block_data",
    "block_table",
    "busiest_session",
    "busiest_strength_duration_session",
    "can_export_charts",
    "combine",
    "contract",
    "describe_estimate",
    "ensure",
    "equation",
    "estimate_stats",
    "example_points",
    "example_sessions",
    "export_chart",
    "export_name",
    "export_tables",
    "fit",
    "fit_cache",
    "fit_example",
    "grid_posterior",
    "installed",
    "interval_text",
    "labels",
    "methods",
    "netcdf_bytes",
    "only",
    "prior_curves",
    "rate_priors",
    "read_upload",
    "replay",
    "schema_titles",
    "selected_blocks",
    "simulate",
    "stamp",
    "strength_duration_sessions",
    "summarize",
    "with_days",
]
