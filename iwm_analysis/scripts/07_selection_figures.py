"""Generate the supervisor report's PNG figures from Phase 4 scores and archived flows."""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from iwm_analysis.src.archive import ARCHIVE
from iwm_analysis.src.comparison import calendar
from iwm_analysis.src.diagnostics import curves, station_data
from iwm_analysis.src.events import minima_events
from iwm_analysis.src.palette import MODELS
from iwm_analysis.src.selection import OUT, REPORTS

BLUE, ORANGE, INK, MUTED = MODELS["routed"], MODELS["lumped"], "#142e3b", "#47616e"
GRID = "#dce6ea"
BASES = ("annual", "seasonal")
NAMES = ["Routed", "Instant sum", "Instant paper", "Lumped"]
MARKS = ["o", "D", "s", "^"]


def layout(title, subtitle, height=5, **kwargs):
    """Use consistent heading and source hierarchy."""
    fig, axes = plt.subplots(figsize=(11, height), **kwargs)
    fig.text(0.025, 1 - 0.12 / height, title, size=17, weight="bold", va="top")
    fig.text(0.025, 1 - 0.49 / height, subtitle, size=11, color=MUTED, va="top")
    for ax in np.ravel(axes):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6)
        ax.set_axisbelow(True)
    return fig, axes


def save(fig, name):
    """Keep only the curated PNGs alongside the report."""
    fig.savefig(REPORTS / "figures" / f"{name}.png", dpi=190, facecolor="white")
    plt.close(fig)


def paired(table, sites):
    """Show each validation gauge and the direction of the difference."""
    common = table[table.shared & (table.model == "routed")]
    order = sites[sites.shared].sort_values("upstream_area").index
    fig, axes = layout(
        "Routed random fits more of the shared gauges",
        "Whole-cycle error difference in percentage points   •   Random minus hard   •   Ordered by upstream area",
        5.55,
        ncols=2,
    )
    fig.subplots_adjust(top=0.77, bottom=0.14, left=0.205, right=0.976, wspace=0.1)
    for i, (ax, base) in enumerate(zip(axes, BASES, strict=True)):
        wide = common[common.regime == base].pivot(index="hru", columns="split", values="absolute_error_pct").loc[order]
        diff = wide.random - wide.hard
        ax.axvline(0, color=MUTED, lw=1)
        for j, value in enumerate(diff):
            color = BLUE if value < 0 else ORANGE
            ax.barh(j, value, height=0.5, color=color)
            ax.text(
                value + np.sign(value) * 0.45,
                j,
                f"{value:+.1f}",
                va="center",
                ha="right" if value < 0 else "left",
                color=INK,
                fontsize=10,
            )
        ax.set(xlim=(-26, 10), xticks=[-20, -15, -10, -5, 0, 5], ylim=(7.6, -0.6))
        ax.set_yticks(
            range(len(order)), [f"{h}    {sites.at[h, 'upstream_area']:7,.1f}" for h in order] if not i else []
        )
        ax.tick_params(axis="y", labelfontfamily="monospace")
        ax.set_title(f"{base.title()} MQ    ·    {(diff < 0).sum()} of 8 favour random", loc="left", pad=11)
        ax.grid(axis="x", color=GRID)
        ax.text(0.02, -0.16, "← Lower error for random", transform=ax.transAxes, color=BLUE, weight="bold", size=10)
        ax.text(0.99, -0.16, "Hard →", transform=ax.transAxes, ha="right", color=ORANGE, weight="bold", size=10)
    fig.text(0.041, 0.798, "  HRU     km²", size=10, weight="bold", family="monospace")
    save(fig, "01_shared-validation__paired-hydrograph-error")


def example():
    """Illustrate the two observed peak classifications and the archived routed series."""
    hru = 119455
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        _, obs, runs = station_data(ds)
    _, ref = calendar(obs[hru])
    bases, hq = curves(ref)
    q = ref.loc["1993":]
    fig, (ax, z, track) = layout(
        "The same hydrograph yields different mini-flood counts",
        "HRU 119455   •   21.1 km² upstream   •   Shared validation   •   Daily mean discharge in 2013",
        7.25,
        nrows=3,
        gridspec_kw={"height_ratios": [1, 1.15, 0.32]},
    )
    fig.subplots_adjust(left=0.115, right=0.97, top=0.794, bottom=0.085, hspace=0.28)
    lo, hi = pd.to_datetime(["2013-06-30", "2013-08-02"])
    ax.axvspan(lo, hi, color="#e1ebf1")
    for axis in (ax, z):
        axis.set_xlim((pd.Timestamp("2013-01-01"), pd.Timestamp("2013-12-31")) if axis == ax else (lo, hi))
        axis.set_ylabel("Q  (m³/s)")
        axis.grid(axis="y", color=GRID)
        axis.plot(
            q.loc["2013"], color=INK, lw=1.8, label="Observed", zorder=4, marker="o" if axis == z else None, ms=3.7
        )
        for split, color, style in [("random", BLUE, "-"), ("hard", ORANGE, "--")]:
            axis.plot(runs[split][hru].loc["2013"], color=color, ls=style, lw=1.6, label=f"Routed {split}")
        axis.set_ylim(bottom=0)
    ax.set_ylim(top=8.8)
    z.set_ylim(top=6.3)
    ax.axhline(hq, color=MUTED, lw=1, ls=":")
    ax.text(
        0.01, hq - 0.2, f"Daily HQ₂   {hq:.2f} m³/s", transform=ax.get_yaxis_transform(), va="top", size=9, color=MUTED
    )
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    z.set_xticks([])
    track.set_xlim(lo, hi)
    track.xaxis.set_major_locator(mdates.DayLocator(interval=4))
    track.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    track.set_yticks([1, 0], ["Annual MQ", "Seasonal MQ"])
    track.set_ylim(-0.5, 1.5)
    for y, values, color, style in zip([1, 0], bases.values(), ["#007f64", "#9b4a88"], ["--", ":"], strict=True):
        base = pd.Series(values, index=ref.index).reindex(q.index)
        ev = minima_events(q.values, base.values, hq)
        z.plot(base.loc["2013"], color=color, lw=2, ls=style, label="Annual MQ" if y else "Seasonal MQ")
        for start, end, peak in zip(ev.start, ev.end, ev.peak, strict=True):
            if lo <= q.index[peak] <= hi:
                track.barh(y, end - start, left=q.index[start], height=0.76, color=color, edgecolor="white", lw=1.5)
                track.scatter(q.index[peak], y, s=24, color="white", marker="D", zorder=3)
    fig.legend(
        *z.get_legend_handles_labels(),
        loc="upper center",
        bbox_to_anchor=(0.515, 0.894),
        ncol=5,
        frameon=False,
        columnspacing=1.3,
    )
    save(fig, "02_shared-validation__119455__year-and-july-cycles__2013")


def benchmarks(table):
    """Separate split-specific validation samples and show between-site spread."""
    fig, axes = layout(
        "Routed leads the random split on whole-cycle error",
        "Median and middle 50% of gauge errors   •   Lower is better   •   Compare models within each split",
        5.6,
        ncols=2,
        nrows=2,
    )
    fig.subplots_adjust(left=0.155, right=0.964, top=0.775, bottom=0.115, hspace=0.43, wspace=0.105)
    for row, split in enumerate(["random", "hard"]):
        for col, base in enumerate(BASES):
            ax = axes[row, col]
            sel = table[(table.split == split) & (table.regime == base)]
            for j, ((key, color), mark) in enumerate(zip(MODELS.items(), MARKS, strict=True)):
                a, b, c = sel[sel.model == key].absolute_error_pct.quantile([0.25, 0.5, 0.75])
                ax.plot([a, c], [j, j], color=color, lw=3, solid_capstyle="round")
                ax.scatter(b, j, color=color, marker=mark, s=85, edgecolor="white", zorder=3)
                ax.text(52, j, f"{b:.1f}%", va="center", ha="right", weight="bold" if not j else "normal")
            ax.set(xlim=(13, 53), ylim=(3.5, -0.5), xticks=[15, 20, 25, 30, 35, 40, 45])
            ax.set_yticks(range(4), NAMES if not col else [])
            ax.grid(axis="x", color=GRID)
            ax.set_title(
                f"{split.title()}   /   {base.title()} MQ     ·     {sel.hru.nunique()} gauges", loc="left", pad=7
            )
    fig.text(0.55, 0.02, "Whole-cycle absolute error (%)", ha="center", color=MUTED)
    save(fig, "03_validation__mini-flood-errors__all-series")


def audit_plot(audit):
    """Connect the median F1 values obtained using the two threshold sources."""
    fig, axes = layout(
        "Simulated thresholds change apparent detection skill",
        "Validation   •   Median F1 on paired 1993–2023 records   •   Higher is better",
        5.85,
        ncols=2,
    )
    fig.subplots_adjust(left=0.20, right=0.96, top=0.77, bottom=0.165, wspace=0.14)
    for col, (ax, base) in enumerate(zip(axes, BASES, strict=True)):
        for i, split in enumerate(["random", "hard"]):
            part = audit[(audit.regime == base) & (audit.split == split)]
            for j, model in enumerate(MODELS):
                y = i * 4.65 + j
                pair = part[part.model == model].groupby("source").f1.median()
                ax.plot([pair.observed, pair.simulated], [y, y], color="#8da8b6", lw=2.6)
                ax.scatter(
                    pair.observed,
                    y,
                    s=68,
                    marker="o",
                    edgecolor=INK,
                    color="white",
                    lw=1.6,
                    zorder=3,
                    label="Observed MQ and HQ₂" if y == 0 else None,
                )
                ax.scatter(
                    pair.simulated,
                    y,
                    s=54,
                    marker="D",
                    color=BLUE,
                    zorder=4,
                    label="Model-derived MQ and HQ₂" if y == 0 else None,
                )
        ax.axhline(3.85, color=GRID)
        ax.set_yticks(
            [i * 4.65 + j for i in range(2) for j in range(4)],
            [f"{s}   ·   {model}" for s in ("Random", "Hard") for model in NAMES] if not col else [],
        )
        ax.set(xlim=(0.63, 0.85), ylim=(8.2, -0.55), xticks=[0.65, 0.70, 0.75, 0.80, 0.85])
        ax.grid(axis="x", color=GRID)
        ax.set_title(f"{base.title()} MQ", loc="left", pad=9)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncols=2, frameon=False)
    save(fig, "04_validation__threshold-source-and-f1__all-series")


def transfer(test, sites):
    """Locate confirmation gauges and show the network's drainage-area support."""
    fig, (ax, b) = layout(
        "Small drainage areas have little direct evidence",
        "Routed random   •   45 test gauges eligible for mini-flood evaluation",
        4.95,
        ncols=2,
        gridspec_kw={"width_ratios": [1, 1.08]},
    )
    fig.subplots_adjust(left=0.027, right=0.97, top=0.73, bottom=0.195, wspace=0.26)
    data = test[test.regime == "annual"].set_index("hru")
    g = sites.loc[data.index]
    ax.scatter(sites.east_m, sites.north_m, s=3, c="#dce4e5", linewidths=0)
    for mask, mark, color, label in [
        (g.upstream_area > 25, "o", BLUE, "Above 25 km²"),
        (g.upstream_area <= 25, "D", ORANGE, "Up to 25 km²"),
    ]:
        args = dict(s=38, marker=mark, c=color, linewidths=0.6, edgecolors="white")
        ax.scatter(g.east_m[mask], g.north_m[mask], label=f"{label}  ({mask.sum()})", **args)
        b.scatter(g.upstream_area[mask], data.absolute_error_pct[mask], **args)
    ax.axis("off")
    ax.set_aspect("equal")
    ax.set_title("Test gauges in the HRU network", loc="left", pad=10)
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.025),
        frameon=False,
        ncols=2,
        fontsize=9,
        handletextpad=0.2,
        columnspacing=1,
    )
    b.set_xscale("log")
    b.set_yscale("log")
    b.set(xlim=(1, 60000), ylim=(7, 225), ylabel="Whole-cycle error (%)", xlabel="Upstream area (km²)")
    b.set_xticks([1, 10, 100, 1000, 10000], ["1", "10", "100", "1,000", "10,000"])
    b.set_yticks([10, 20, 40, 80, 160], ["10", "20", "40", "80", "160"])
    b.minorticks_off()
    b.grid(axis="y", color=GRID)
    b.axvspan(1, g.upstream_area.min(), color="#eef2f3", zorder=0)
    b.text(2.7, 40, "Below test range", rotation=90, ha="center", va="center", color=MUTED, size=10)
    b.set_title("Annual MQ   /   Test error by area", loc="left", pad=10)
    save(fig, "05_confirmation__gauge-map-and-catchment-area__routed-random")


def main():
    """Draw all report panels from archived series and the two evaluation stages."""
    plt.rcParams.update(
        {
            "font.size": 11,
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "axes.titleweight": "bold",
            "axes.titlesize": 12,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.labelpad": 6,
        }
    )
    (REPORTS / "figures").mkdir(exist_ok=True)
    folder = OUT / "validation/tables"
    sites = pd.read_csv(folder / "network__coverage.csv", index_col="hru")
    val = pd.read_csv(folder / "performance__per-gauge.csv").query("subset=='validation'")
    audit = pd.read_csv(folder / "thresholds__per-gauge.csv").query("subset=='validation'")
    test = pd.read_csv(OUT / "confirmation/tables/performance__per-gauge.csv")
    paired(val, sites)
    example()
    benchmarks(val)
    audit_plot(audit)
    transfer(test, sites)


if __name__ == "__main__":
    main()
