"""Shared inputs and provenance for the archived DROP evaluation."""

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "drop_ch_data/outputs/predictions_combined.zarr"
RESULTS = ROOT / "iwm_results"
MODELS = ("lumped", "instant", "routed")
SPLITS = ("random", "hard")
SUBSETS = {0: "unused", 1: "training", 2: "validation", 3: "test"}


def gauges(ds: xr.Dataset) -> xr.Dataset:
    """Select all gauged HRUs after checking the coordinate assumptions."""
    if set(ds.model.values) != {f"{model}_{split}" for model in MODELS for split in SPLITS}:
        raise ValueError("Unexpected model configurations")
    expected = pd.date_range("1992-01-01", "2023-12-31")
    if not ds.indexes["time"].equals(expected) or not ds.indexes["hru"].is_unique:
        raise ValueError("Expected a complete daily calendar and unique HRU identifiers")
    for name in ("Q_obs_m3s", "Q_pred_m3s", "Q_instant_pred_m3s"):
        if ds[name].attrs["units"] != "m3 s-1":
            raise ValueError(f"Unexpected units for {name}")
    selected = ds.isel(hru=ds.has_obs.values)
    if not np.isin(selected.subset.values, list(SUBSETS)).all():
        raise ValueError("Unknown subset code")
    return selected


def write_manifest(folder: Path, **settings) -> None:
    """Record the inputs, analysis settings and code state beside each result."""

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    files = [*sorted((ROOT / "iwm_analysis").rglob("*.py")), ROOT / "project/utils/metrics.py"]
    metadata = {
        "archive": str(ARCHIVE.relative_to(ROOT)),
        "archive_metadata_sha256": hashlib.sha256((ARCHIVE / "zarr.json").read_bytes()).hexdigest(),
        "commit": git("rev-parse", "HEAD"),
        "working_tree": git("status", "--porcelain", "--untracked-files=all", "--", "iwm_analysis", "project"),
        "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "versions": {"numpy": np.__version__, "pandas": pd.__version__, "xarray": xr.__version__},
        **settings,
    }
    (folder / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")
