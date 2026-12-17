"""Inventory all gauged HRUs and map observation coverage and split membership."""

import matplotlib.pyplot as plt
import xarray as xr

from iwm_analysis.src.archive import ARCHIVE, RESULTS, SPLITS, gauges, write_manifest
from iwm_analysis.src.inventory import build_inventory
from iwm_analysis.src.palette import SUBSETS


def plot_coverage(ds, stations, folder):
    """Map gauge HRU centroids over the full HRU domain in Swiss LV95."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), layout="constrained")
    for ax in axes:
        ax.scatter(ds.x.values, ds.y.values, s=2, color="#e4e9ed", linewidths=0)
        ax.set_aspect("equal")
        ax.set_axis_off()
    coverage = axes[0].scatter(
        stations.centroid_east_m,
        stations.centroid_north_m,
        c=stations.coverage_pct,
        cmap="cividis",
        s=15,
        vmin=0,
        vmax=100,
    )
    axes[0].set_title("Observed days, 1992–2023")
    fig.colorbar(coverage, ax=axes[0], orientation="horizontal", shrink=0.7, label="Coverage (%)")
    for ax, split in zip(axes[1:], SPLITS, strict=True):
        ax.set_title(f"Routed · {split} split")
        subset = stations[f"subset_routed_{split}"]
        for key, (color, marker) in SUBSETS.items():
            points = stations.loc[subset == key]
            ax.scatter(
                points.centroid_east_m,
                points.centroid_north_m,
                s=15,
                color=color,
                marker=marker,
                label=f"{key.title()} ({len(points)})",
            )
        ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.05),
            ncol=3,
            frameon=False,
            fontsize=9,
            handletextpad=0.1,
            columnspacing=0.6,
        )
    fig.suptitle(f"DROP  |  {len(stations)} gauged HRU centroids", fontsize=15)
    fig.savefig(folder / "all-gauges__coverage-and-routed-splits__1992-2023.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def main():
    """Write the inventory without excluding incomplete series."""
    out = RESULTS / "01_data_quality"
    tables, maps = out / "tables", out / "maps"
    for path in [tables, maps]:
        path.mkdir(parents=True, exist_ok=True)
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        stations, availability = build_inventory(gauges(ds))
        stations.to_csv(tables / "all-gauges__station-inventory__1992-2023.csv")
        availability.to_csv(tables / "all-models__prediction-coverage__1992-2023.csv", index=False)
        plot_coverage(ds, stations, maps)
    write_manifest(out, period=["1992-01-01", "2023-12-31"], selection="has_obs", gauges=len(stations))
    print(stations.coverage_pct.describe())
    print(availability.groupby(["model", "variable"]).obs_without_prediction_days.sum())


if __name__ == "__main__":
    main()
