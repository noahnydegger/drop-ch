"""Draw gauge assignments and a worked event match for the model selection report."""

import geopandas as gpd
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr
from matplotlib.colors import ListedColormap
from rasterio.features import rasterize
from rasterio.transform import from_bounds

from iwm_analysis.src.archive import ARCHIVE, ROOT, SPLITS
from iwm_analysis.src.comparison import calendar
from iwm_analysis.src.diagnostics import curves, station_data
from iwm_analysis.src.du_names import water_bodies
from iwm_analysis.src.events import match, minima_events
from iwm_analysis.src.palette import SUBSETS
from iwm_analysis.src.selection import REPORTS

FIGURES = REPORTS / "01_model_selection/Figures"
INK, BLUE, ORANGE, GREEN = "#173343", "#0072B2", "#BB4800", "#007354"


def gauge_map(sites):
    """Show original assignments before any record-length or cross-split exclusions."""
    gauges = sites[sites.has_obs]
    units = gpd.read_file(ROOT / "drop_ch_data/hrus.gpkg", columns=["EZGNR"])
    border = gpd.read_file(ROOT / "iwm_analysis/data/swiss_border.geojson").to_crs(2056)
    lines = [np.asarray(line.coords) / 1000 for line in border.geometry.explode()]
    if units.crs.to_epsg() != 2056 or set(units.EZGNR) != set(sites.index):
        raise ValueError("The polygon and prediction archives must describe the same LV95 units")
    # Only the background is rasterised. Symbols use the archived DU centroids.
    bounds = units.total_bounds
    left, bottom, right, top = bounds / 1000
    width = 1450
    height = round(width * (top - bottom) / (right - left))
    mask = rasterize(
        units.geometry, out_shape=(height, width), transform=from_bounds(*bounds, width, height), dtype="uint8"
    )
    fig, axes = plt.subplots(ncols=2, figsize=(7.4, 3.25))
    fig.subplots_adjust(left=0.01, right=0.99, bottom=0.125, top=0.91, wspace=0.04)
    for ax, split, title in zip(axes, SPLITS, ["(a) Random split", "(b) Hard split"], strict=True):
        ax.imshow(
            mask, extent=(left, right, bottom, top), interpolation="nearest", cmap=ListedColormap(["white", "#e5edef"])
        )
        for i, line in enumerate(lines):
            ax.plot(*line.T, color="#425568", lw=0.85, zorder=0.5, label="Swiss border" if i == 0 else None)
        for key, (colour, symbol) in SUBSETS.items():
            part = gauges[gauges[split] == key]
            ax.scatter(
                part.east_m / 1000,
                part.north_m / 1000,
                s=13 if key == "training" else 24,
                marker=symbol,
                facecolor=colour,
                edgecolor="white",
                linewidth=0.45,
                label=key.title(),
            )
        ax.set_xlim(left - 6, right + 6)
        ax.set_ylim(bottom - 5, top + 6)
        ax.axis("off")
        ax.set_title(title, loc="left", fontsize=10, pad=3)
        ax.plot([2731, 2831], [1064, 1064], color=INK, marker="|", ms=5, lw=1)
        ax.text(2781, 1070, "100 km", ha="center", fontsize=8)
        ax.annotate("", (2828, 1305), (2828, 1283), arrowprops={"arrowstyle": "-|>", "color": INK})
        ax.text(2828, 1307, "N", ha="center", fontsize=8)
    axes[0].plot([], [], ls="none", marker="s", mfc="#e5edef", mec="none", ms=9, label="Model domain")
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        ncols=5,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.5,
        handlelength=1.6,
    )
    fig.savefig(FIGURES / "01_gauge_splits.png", dpi=360, bbox_inches="tight", pad_inches=0.025)
    plt.close(fig)


def hydrograph(obs, run):
    """Use full-record matching so the illustrated interval cannot change event boundaries."""
    _, ref = calendar(obs)
    q = ref.loc["1993":]
    if not q.index.equals(run.index):
        raise ValueError("Daily series are misaligned")
    bases, hq = curves(ref)
    base = bases["long_term"][ref.index.isin(q.index)]
    observed, simulated = [minima_events(series.values, base, hq) for series in [q, run]]
    i, j = match(observed, simulated)
    first, last = q.index.get_indexer(["1997-10-05", "1997-11-02"])
    if first < 0 or last <= first:
        raise ValueError("Missing example dates")
    window = slice(first, last + 1)
    dates = q.index[window]
    fig, (ax, bands) = plt.subplots(
        2, 1, sharex=True, figsize=(7.4, 3.18), gridspec_kw={"height_ratios": [3.75, 1], "hspace": 0.065}
    )
    fig.subplots_adjust(left=0.124, right=0.985, bottom=0.16, top=0.843)
    ax.plot(dates, q.iloc[window], color=INK, marker="o", ms=3, lw=1.6, label="Observed")
    ax.plot(dates, run.iloc[window], color=BLUE, marker="^", ms=3.3, ls="--", lw=1.4, label="Routed random")
    ax.axhline(base[first], color=GREEN, ls="-.", label="Annual MQ", lw=1.25)
    ax.axhline(hq, color="#864578", ls=":", label="Daily HQ₂", lw=1.6)
    ax.set(ylabel="Daily mean discharge\n(m³ s⁻¹)", ylim=(0, hq * 1.09), yticks=[0, 2, 4, 6, 8])
    ax.grid(axis="y", color="#dce6ea", lw=0.55)
    ax.tick_params(axis="x", bottom=False)
    ax.spines[["right", "top"]].set_visible(False)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncols=4, frameon=False, columnspacing=1.6)
    # Each band spans the included days, with edges midway between daily samples.
    half = pd.Timedelta(hours=12)
    statuses = []
    for y, events, hits, other in [(1, observed, i, "Miss"), (0, simulated, j, "False alarm")]:
        visible = np.flatnonzero((events.start <= last) & (events.end > first))
        for k in visible:
            label = "Hit" if k in hits else other
            statuses.append(label)
            start, end = events.start[k], events.end[k]
            colour = GREEN if label == "Hit" else ORANGE if label == "Miss" else "#804674"
            bands.barh(y, end - start, left=q.index[start] - half, height=0.91, color=colour, edgecolor="white", lw=0.8)
            bands.text(
                q.index[start] - half + pd.Timedelta(days=(end - start) / 2),
                y,
                label,
                ha="center",
                va="center",
                fontsize=8.4,
                color="white",
                weight="bold",
            )
    if statuses != ["Miss", "Hit", "Hit", "False alarm"]:
        raise ValueError("Check the event matches and report caption")
    bands.set_xlim(dates[0] - half, dates[-1] + half)
    bands.set_yticks([1, 0], ["Observed", "Simulated"])
    bands.set_xticks(dates[::4])
    bands.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    bands.spines[:].set_visible(False)
    bands.tick_params(length=0)
    name = water_bodies([obs.name])[obs.name]
    bands.set_xlabel(f"1997   ·   DU {obs.name}   ·   {name}", labelpad=4)
    fig.savefig(FIGURES / "02_event_matching_DU_119455.png", dpi=360, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def main():
    """Regenerate the two figures without running DROP."""
    plt.rcParams.update(
        {"font.size": 9.5, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK}
    )
    FIGURES.mkdir(exist_ok=True, parents=True)
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        sites, obs, runs = station_data(ds)
    gauge_map(sites)
    if not sites.at[119455, "shared"]:
        raise ValueError("Illustrations must use shared validation records")
    hydrograph(obs[119455], runs["random"][119455])


if __name__ == "__main__":
    main()
