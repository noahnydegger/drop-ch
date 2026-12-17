"""Compare local minima and MQ crossings for mini-floods in both routed runs."""

import gzip

import numpy as np
import pandas as pd
import xarray as xr

from iwm_analysis.src.archive import ARCHIVE, RESULTS, write_manifest
from iwm_analysis.src.comparison import COVERAGE, MIN_YEARS, calendar
from iwm_analysis.src.diagnostics import curves, observed_windows, sensitivity, station_data, threshold_audit
from iwm_analysis.src.events import detect, event_scores, minima_events
from iwm_analysis.src.minima_plots import examples
from iwm_analysis.src.minima_plots import overview as plot_summary

OUT = RESULTS / "03c_mini_floods"
METHODS = {"mq_crossing": detect, "local_minima": minima_events}
GROUP = ["method", "baseline", "split"]


def evaluate(sites, observations, runs, output):
    """Write event records one gauge at a time and collect equally weighted gauge scores."""
    scores, grid, audit = [], [], []
    header = True
    for hru, site in sites[sites.event_screen].iterrows():
        _, ref = calendar(observations[hru])
        q = ref.loc["1993":]
        bases, hq2 = curves(ref)
        for split, run in runs.items():
            pred = run[hru]
            if not pred.index.equals(q.index) or not np.isfinite(pred).all():
                raise ValueError(f"Missing or misaligned daily predictions at {hru}")
            for method, detector in METHODS.items():
                key = {
                    "hru": hru,
                    "split": split,
                    "method": method,
                    "subset": site[split],
                    "shared": site.shared,
                    "area_bin_km2": site.area_bin_km2,
                    "headwater": site.headwater,
                    "downstream_training": pd.notna(site[f"steps_to_{split}_training"]),
                }
                if site.years_eval >= MIN_YEARS["hq2"]:
                    audit.extend(
                        {**key, **row} for row in threshold_audit(q, pred, detector=detector, classes=("mini",))
                    )
                for name, full in bases.items():
                    base = full[ref.index.isin(q.index)]
                    obs = detector(q.values, base, hq2)
                    meta = {**key, "baseline": name}
                    if site.shared:
                        grid.extend(
                            {**meta, **row} for row in sensitivity(q.values, pred.values, base, hq2, detector=detector)
                        )
                    metrics = event_scores(q.values, pred.values, base, hq2, obs, detector=detector)
                    windows = pd.DataFrame(observed_windows(q.values, pred.values, obs, q.index))
                    if len(windows):
                        metrics.update(
                            {
                                "absolute_error_pct": 100
                                * windows.absolute_error_m3.sum()
                                / windows.observed_volume_m3.sum(),
                                "abs_peak_error_pct": windows.window_peak_error_pct.abs().median(),
                                "abs_volume_error_pct": windows.volume_error_pct.abs().median(),
                                "median_duration_days": windows.days.median(),
                            }
                        )
                        windows["peak_mq_m3s"] = base[obs.peak]
                        windows["hq2_m3s"] = hq2
                        windows["excess_m3"] = obs.volume
                        windows.assign(hru=hru, split=split, method=method, baseline=name).to_csv(
                            output, index=False, header=header, float_format="%.10g"
                        )
                        header = False
                    scores.append({**meta, **metrics})
    return pd.DataFrame(scores), pd.DataFrame(grid), pd.DataFrame(audit)


def medians(frame, cols, extra=()):
    """Show validation, shared validation and descriptive results without mixing gauges."""
    tables = []
    for label, part in [
        ("shared", frame[frame.shared]),
        ("validation", frame[frame.subset == "validation"]),
        ("all_non_test", frame),
    ]:
        group = part.groupby([*GROUP, *extra])
        table = group[cols].median()
        table["gauges"] = group.size()
        table["with_hits"] = group.hits.agg(lambda s: (s > 0).sum())
        tables.append(table.reset_index().assign(sample=label))
    return pd.concat(tables, ignore_index=True)


def write_results(folder, scores, grid, audit):
    """Keep paired deltas and sensitivity results separate from original Phase 3B."""
    metrics = [
        "absolute_error_pct",
        "abs_peak_error_pct",
        "abs_volume_error_pct",
        "median_duration_days",
        "observed_per_year",
        "simulated_per_year",
        "count_bias_pct",
        "precision",
        "recall",
        "f1",
        "lag_mae_days",
        "duration_mae_days",
        "excess_bias_pct",
        "abs_excess_bias_pct",
        "rmse_m3s",
        "kge",
        "nse",
    ]
    scores.to_csv(folder / "mini__per-gauge.csv", index=False)
    overview = medians(scores, metrics)
    overview.to_csv(folder / "mini__summary.csv", index=False)
    for group in ["area_bin_km2", "headwater", "downstream_training"]:
        medians(scores, metrics, [group]).to_csv(folder / f"mini__{group}.csv", index=False)
    pivot = scores[scores.shared].pivot(index=["hru", "method", "baseline"], columns="split", values=metrics)
    (pivot.xs("random", axis=1, level=1) - pivot.xs("hard", axis=1, level=1)).to_csv(
        folder / "shared__random-minus-hard.csv"
    )
    grid.to_csv(folder / "shared__sensitivity.csv", index=False)
    grid.groupby([*GROUP, "min_days", "bridge_days", "max_lag_days"])[
        ["f1", "misses", "false_alarms", "lag_mae_days", "excess_bias_pct"]
    ].median().to_csv(folder / "shared__sensitivity-medians.csv")
    audit.to_csv(folder / "thresholds__per-gauge.csv", index=False)
    medians(
        audit, ["f1", "lag_mae_days", "excess_bias_pct", "hq2_error_pct", "mq_error_pct"], ["threshold_source"]
    ).to_csv(folder / "thresholds__summary.csv", index=False)
    return overview


def main():
    """Compare the two boundaries with both MQ series using archived outputs only."""
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        sites, obs, runs = station_data(ds)
    tables = OUT / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    with gzip.open(tables / "mini__observed-windows.csv.gz", "wt", compresslevel=3) as output:
        scores, grid, audit = evaluate(sites, obs, runs, output)
    overview = write_results(tables, scores, grid, audit)
    print(
        overview[overview["sample"] == "shared"][[*GROUP, "absolute_error_pct", "observed_per_year", "f1"]].to_string(
            index=False
        )
    )
    plot_summary(OUT / "figures", overview)
    examples(OUT / "figures", sites, obs, runs)
    write_manifest(
        OUT,
        period=["1993-01-01", "2023-12-31"],
        reference="1992-2023",
        threshold_audit="paired days 1993-2023",
        coverage=COVERAGE,
        minimum_years=MIN_YEARS,
        methods=list(METHODS),
        baselines=["long_term", "seasonal_31d"],
        selection="Exclude both test subsets. Paired comparisons on shared validation gauges.",
        local_minima="Confirmed trough inclusive to next trough exclusive. Strict MQ on first peak day < peak < HQ2.",
        sensitivity="Minimum 1, 2, 3 days. Peak lag 1, 3, 5 or unlimited. Dip bridging only for MQ crossings.",
    )


if __name__ == "__main__":
    main()
