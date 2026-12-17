"""Phase 3B. Evaluate complete discharge curves and assess support for ungauged outlets."""

import pandas as pd
import xarray as xr

from iwm_analysis.src.archive import ARCHIVE, RESULTS, SPLITS, SUBSETS, gauges, write_manifest
from iwm_analysis.src.comparison import COVERAGE, MIN_YEARS, calendar
from iwm_analysis.src.diagnostics import (
    CLASSES,
    DIPS,
    DURATIONS,
    LAGS,
    curves,
    observed_windows,
    sensitivity,
    summarize_windows,
    threshold_audit,
)
from iwm_analysis.src.events import detect
from iwm_analysis.src.hydrographs import comparison_plot, disagreement_map, examples, support_plot
from iwm_analysis.src.scale import network, ungauged_check

OUT = RESULTS / "03b_event_diagnostics"
FLAGS = {100125, 145055}


def station_data(ds):
    """Read only routed discharge and delineate samples without using Phase 3 CSVs."""
    sites = network(ds)
    gauged = gauges(ds)
    obs = gauged.Q_obs_m3s.transpose("time", "hru").to_pandas().astype(float)
    eligible = obs.notna().groupby(obs.index.year).mean() >= COVERAGE
    sites["years_ref"] = eligible.sum()
    sites["years_eval"] = eligible.loc[1993:].sum()
    available = (sites.years_ref >= MIN_YEARS["hq2"]) & (sites.years_eval >= MIN_YEARS["high_flows"])
    runs = {}
    for split in SPLITS:
        run = gauged.sel(model=f"routed_{split}")
        sites[split] = run.subset.to_pandas().map(SUBSETS)
        runs[split] = run.Q_pred_m3s.sel(time=slice("1993", "2023")).transpose("time", "hru").to_pandas().astype(float)
    sites["event_screen"] = available & ~sites[list(SPLITS)].eq("test").any(axis=1)
    for split in SPLITS:
        sites[f"{split}_validation"] = sites.event_screen & sites[split].eq("validation")
    sites["shared"] = sites.random_validation & sites.hard_validation
    return sites, obs, runs


def analyze(sites, obs, runs):
    """Use common observed windows on every eligible non-test gauge."""
    windows, grid, audit = [], [], []
    for hru, site in sites[sites.event_screen].iterrows():
        _, ref = calendar(obs[hru])
        q = ref.loc["1993":]
        bases, hq2 = curves(ref)
        for split, run in runs.items():
            pred = run[hru]
            if not pred.index.equals(q.index) or pred.isna().any():
                raise ValueError(f"Missing or misaligned predictions at {hru}")
            key = {"hru": hru, "split": split}
            if site.years_eval >= MIN_YEARS["hq2"]:
                audit.extend({**key, **row} for row in threshold_audit(q, pred))
            for name, full in bases.items():
                base = full[ref.index.isin(q.index)]
                meta = {**key, "baseline": name}
                for flood in CLASSES:
                    events = detect(q.values, base, hq2, high=flood == "high")
                    windows.extend(
                        {**meta, "flood": flood, **row}
                        for row in observed_windows(q.values, pred.values, events, q.index)
                    )
                if site.shared:
                    grid.extend({**meta, **row} for row in sensitivity(q.values, pred.values, base, hq2))
    return pd.DataFrame(windows), pd.DataFrame(grid), pd.DataFrame(audit)


def annotate(frame, sites):
    """Attach the correct split's membership and downstream connectivity."""
    frame = frame.join(sites[["upstream_area", "area_bin_km2", "shared", "headwater"]], on="hru")
    for split in SPLITS:
        use = frame.split == split
        frame.loc[use, "subset"] = frame.loc[use, "hru"].map(sites[split])
        frame.loc[use, "downstream_training"] = frame.loc[use, "hru"].map(sites[f"steps_to_{split}_training"].notna())
    return frame


def summary(data, cols, keys):
    """Summarize each split separately, and both splits at the same validation sites."""
    results = []
    for label, mask in [("validation", data.subset == "validation"), ("shared", data.shared)]:
        grouped = data.loc[mask].groupby(["baseline", "flood", "split", *keys], observed=True)
        results.append(grouped[cols].median().assign(gauges=grouped.size(), sample=label).reset_index())
    return pd.concat(results, ignore_index=True)


def write_results(sites, windows, grid, audit):
    """Save station-level evidence and paired differences separately from raw event rows."""
    tables = OUT / "tables"
    tables.mkdir(exist_ok=True, parents=True)
    sites.to_csv(tables / "network__all-hrus.csv")
    counts = sites.groupby("area_bin_km2", observed=False)
    counts[["headwater", "has_obs", "random_validation", "hard_validation", "shared"]].sum().assign(
        outlets=counts.size()
    ).to_csv(tables / "network__area-coverage.csv")
    scores = annotate(summarize_windows(windows), sites)
    audit = annotate(audit, sites)
    metrics = [
        "absolute_error_pct",
        "rmse_m3s",
        "abs_peak_error_pct",
        "peak_bias_pct",
        "abs_volume_error_pct",
        "window_lag_mae_days",
    ]
    for key in ["area_bin_km2", "downstream_training", "headwater", None]:
        table = summary(scores, metrics, [key] if key else [])
        table.to_csv(tables / f"hydrographs__{key or 'summary'}.csv", index=False)
    common = scores[scores.shared].pivot(index=["hru", "baseline", "flood"], columns="split", values=metrics)
    (common.xs("random", axis=1, level=1) - common.xs("hard", axis=1, level=1)).to_csv(
        tables / "shared__random-minus-hard.csv"
    )
    scores.to_csv(tables / "hydrographs__per-gauge.csv", index=False)
    windows.to_csv(tables / "observed-windows__individual-events.csv.gz", index=False, float_format="%.9g")
    grid.to_csv(tables / "shared__sensitivity.csv", index=False)
    grid.groupby(["baseline", "split", "min_days", "bridge_days", "max_lag_days"])[
        ["f1", "misses", "false_alarms", "lag_mae_days", "excess_bias_pct"]
    ].median().to_csv(tables / "shared__sensitivity-medians.csv")
    audit.to_csv(tables / "thresholds__per-gauge.csv", index=False)
    summary(
        audit, ["f1", "lag_mae_days", "excess_bias_pct", "hq2_error_pct", "mq_error_pct"], ["threshold_source"]
    ).to_csv(tables / "thresholds__summary.csv", index=False)
    return scores


def main():
    """Recreate diagnostics using only the local daily archive."""
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        sites, obs, runs = station_data(ds)
        unseen = ungauged_check(ds, sites)
    windows, grid, audit = analyze(sites, obs, runs)
    scores = write_results(sites, windows, grid, audit)
    unseen.to_csv(OUT / "tables/network__ungauged-agreement.csv")
    disagreement_map(OUT / "figures", sites, unseen)
    support_plot(OUT / "figures", sites, scores)
    comparison_plot(OUT / "figures", scores, grid)
    examples(OUT / "figures", sites, obs, runs, windows, FLAGS)
    print(f"{len(scores)} scores, {len(windows)} window comparisons and {len(grid)} sensitivity rows")
    write_manifest(
        OUT,
        period=["1993-01-01", "2023-12-31"],
        reference="1992-2023",
        threshold_audit="paired days 1993-2023",
        coverage=COVERAGE,
        minimum_years=MIN_YEARS,
        durations=DURATIONS,
        bridge_days=DIPS,
        max_lag=LAGS,
        selection="Neither test set. Shared validation only for paired comparisons.",
        windows="Observed MQ exceedances, mini below HQ2, high at or above HQ2. No shift.",
    )


if __name__ == "__main__":
    main()
