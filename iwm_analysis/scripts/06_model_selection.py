"""Evaluate all series before assessing one fixed routed model on its test gauges."""

import argparse
import json

import xarray as xr

from iwm_analysis.src.archive import ARCHIVE, SPLITS, gauges, write_manifest
from iwm_analysis.src.comparison import COVERAGE, MIN_YEARS, load_runs
from iwm_analysis.src.diagnostics import station_data
from iwm_analysis.src.selection import OUT, REPORTS, comparisons, evaluate, summaries


def main(stage):
    """Separate exploratory and confirmation outputs and record input provenance."""
    lock = None
    chosen = None
    if stage == "confirmation":
        lock = json.loads((REPORTS / "selection.json").read_text())
        chosen = lock["routed_split"]
        if chosen not in SPLITS:
            raise ValueError("Missing routed selection")
    folder = OUT / stage
    tables = folder / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        sites, obs, routed = station_data(ds)
        if chosen:
            runs = {(chosen, "routed"): routed[chosen]}
        else:
            runs, _ = load_runs(gauges(ds).sel(time=slice("1993", "2023")))
            sites.to_csv(tables / "network__coverage.csv")
    scores, audit = evaluate(sites, obs, runs, chosen)
    for name, frame in [("performance", scores), ("thresholds", audit)]:
        frame.to_csv(tables / f"{name}__per-gauge.csv", index=False)
        summaries(frame).to_csv(tables / f"{name}__summary.csv", index=False)
    if not chosen:
        paired, summary = comparisons(scores)
        paired.to_csv(tables / "paired__per-gauge.csv", index=False)
        summary.to_csv(tables / "paired__summary.csv", index=False)
    write_manifest(
        folder,
        stage=stage,
        selection=lock,
        coverage=COVERAGE,
        min_years=MIN_YEARS,
        scoring="1993-2023",
        reference="1992-2023",
        audit_reference="1993-2023 paired",
        detector="minima_events",
        baselines=["annual", "seasonal"],
        high_quantile=0.98,
    )
    print(scores.groupby(["subset", "split", "regime"]).hru.nunique())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["validation", "confirmation"])
    main(parser.parse_args().stage)
