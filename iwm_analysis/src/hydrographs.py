"""PNG diagnostics for individual hydrographs, event detection and network scale."""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .archive import SPLITS
from .comparison import calendar
from .diagnostics import CLASSES, curves
from .events import detect, match

COLORS = {"observed": "#172932", "random": "#0072B2", "hard": "#D55E00"}
NAMES = {"long_term": "Long-term MQ", "seasonal_31d": "Seasonal MQ"}


def save(fig, path):
    """Save only the requested exploratory format."""
    path.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def hydrograph(folder, site, flows, baselines, hq2, baseline, start, end, target=None):
    """Overlay both discharge curves and align a separate band of event intervals below."""
    index = flows.index
    a, b = index.get_loc(start), index.get_loc(end) + 1
    view = flows.iloc[a:b]
    dates = view.index
    year = target is None
    title = (
        str(start.year)
        if year
        else f"{'Mini-flood' if target.flood == 'mini' else 'High flood'}   /   "
        f"{target.start:%d %b %Y} – {target.end:%d %b %Y}"
    )
    fig, (ax, band) = plt.subplots(2, 1, figsize=(12, 5.9), sharex=True, gridspec_kw={"height_ratios": [4, 1]})
    fig.subplots_adjust(top=0.77, left=0.085, bottom=0.16, right=0.98, hspace=0.05)
    fig.text(0.085, 0.945, f"HRU {site.name}    /    {title}", fontsize=16, weight="bold", color="#172932")
    fig.text(
        0.085,
        0.894,
        f"Upstream area {site.upstream_area:,.1f} km²    ·    Random {site.random}    ·    "
        f"Hard {site.hard}    ·    Daily HQ₂ {hq2:.2f} m³/s",
        fontsize=10,
    )
    for name, ls in zip(COLORS, ["-", "-", "--"], strict=True):
        ax.plot(
            dates,
            view[name],
            ls,
            color=COLORS[name],
            lw=1.6 if year else 2,
            zorder=5 if name == "observed" else 4,
            label=name.title(),
        )
    for key, ls, color in [("long_term", ":", "#6856a1"), ("seasonal_31d", "-.", "#00866a")]:
        ax.plot(dates, baselines[key][a:b], ls, lw=1.6, label=NAMES[key], color=color)
    mq = baselines[baseline]
    ax.fill_between(
        dates,
        mq[a:b],
        view.observed.values,
        where=view.observed.values > mq[a:b],
        color="#c8dfe9",
        alpha=0.7,
        interpolate=True,
    )
    if hq2 < 1.4 * view.max().max():
        ax.axhline(hq2, color="#6f747f", lw=1, ls=(0, (6, 4)), label="Daily HQ₂")
    if not year:
        ax.axvspan(
            target.start - pd.Timedelta(hours=12), target.end + pd.Timedelta(hours=12), color="#edc450", alpha=0.14
        )
        for name, marker in zip(COLORS, ["o", "^", "s"], strict=True):
            values = flows[name].loc[target.start : target.end]
            ax.scatter(
                values.idxmax(), values.max(), marker=marker, color=COLORS[name], s=55, edgecolor="white", zorder=6
            )
    ax.set_ylabel("Daily discharge (m³/s)")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.2)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.01, 1.005), ncol=6, frameon=False, fontsize=10)
    ax.tick_params(axis="x", length=0)
    # Each model has its own row of observed misses and simulated peaks.
    for flood, shade in zip(CLASSES, ["#99c7d9", "#ac93c2"], strict=True):
        obs = detect(flows.observed.values, mq, hq2, high=flood == "high")
        for row, name in enumerate(COLORS):
            event = obs if row == 0 else detect(flows[name].values, mq, hq2, high=flood == "high")
            visible = np.flatnonzero((event.start < b) & (event.end > a))
            for i in visible:
                band.barh(
                    2 - row,
                    event.end[i] - event.start[i],
                    left=mdates.date2num(index[event.start[i]]) - 0.5,
                    height=0.58,
                    color=shade,
                )
            if row == 0:
                continue
            left, right = match(obs, event)
            for pos, symbol in [
                (event.peak[right], "o"),
                (np.delete(obs.peak, left), "x"),
                (np.delete(event.peak, right), "+"),
            ]:
                peaks = pos[(pos >= a) & (pos < b)]
                band.scatter(
                    index[peaks],
                    np.full(len(peaks), 2 - row),
                    s=15 if symbol == "o" else 38,
                    marker=symbol,
                    color="#172932",
                    zorder=4,
                )
    band.set_ylim(-0.5, 2.5)
    band.set_yticks([2, 1, 0], ["Observed", "Random", "Hard"])
    band.tick_params(axis="y", length=0)
    band.set_xlim(start - pd.Timedelta(hours=12), end + pd.Timedelta(hours=12))
    locator = mdates.MonthLocator() if year else mdates.AutoDateLocator(minticks=5, maxticks=10)
    band.xaxis.set_major_locator(locator)
    band.xaxis.set_major_formatter(mdates.DateFormatter("%b") if year else mdates.ConciseDateFormatter(locator))
    for pane in (ax, band):
        pane.spines[["top", "right", "left"]].set_visible(False)
    fig.text(
        0.085,
        0.048,
        f"{NAMES[baseline]} events    ·    Blue bars = mini-floods    ·    "
        "Violet bars = high floods    ·    ● hit     × miss     + false alarm",
        fontsize=10,
    )
    fig.text(
        0.085,
        0.012,
        "Blue fill shows observed excess above MQ. "
        + (
            "Gaps have no event classification."
            if year
            else "Gold marks the observed window. Symbols on the curves mark its maxima."
        ),
        fontsize=9,
        color="#455461",
    )
    prefix = f"hru-{site.name}__{baseline}"
    path = (
        folder
        / ("years" if year else "events")
        / (f"{prefix}__{start.year}.png" if year else f"{prefix}__{target.flood}__{target.start:%Y-%m-%d}.png")
    )
    save(fig, path)
    return path


def examples(folder, sites, obs, runs, windows, flags):
    """Choose hydrographs using only observed data, plus two pre-specified problem gauges."""
    chosen = set(sites.index[sites.shared]) | flags
    for split in SPLITS:
        chosen.add(sites.loc[sites[f"{split}_validation"], "upstream_area"].idxmin())
    chosen.add(sites.loc[sites.random_validation & sites.headwater, "upstream_area"].idxmin())
    rows = []
    for hru in sorted(chosen):
        site = sites.loc[hru]
        _, q = calendar(obs[hru])
        bases, hq2 = curves(q)
        evaluated = q.loc["1993":]
        bases = {key: value[-len(evaluated) :] for key, value in bases.items()}
        flows = pd.DataFrame({"observed": evaluated, **{key: run[hru] for key, run in runs.items()}})
        full = flows.observed.groupby(flows.index.year).count()
        for requested in [2005, 2018] if site.shared else [2005]:
            year = min(full.index[full > 0], key=lambda y: abs(y - requested))
            if requested == 2018 and year == 2005:
                continue
            path = hydrograph(
                folder, site, flows, bases, hq2, "seasonal_31d", pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31)
            )
            rows.append({"hru": hru, "kind": "year", "path": str(path.relative_to(folder))})
        if hru == 122064:
            path = hydrograph(
                folder, site, flows, bases, hq2, "long_term", pd.Timestamp("2001-01-01"), pd.Timestamp("2001-12-31")
            )
            rows.append({"hru": hru, "kind": "lag example", "path": str(path.relative_to(folder))})
        sample = windows[(windows.hru == hru) & (windows.split == "random")]
        for flood, baseline in [("mini", "seasonal_31d"), ("high", "long_term")]:
            subset = sample[(sample.flood == flood) & (sample.baseline == baseline)]
            # Prefer multi-day events near 2005. Pick highest observed peak as a tie-break.
            subset = subset.assign(single=subset.days == 1, distance=(subset.observed_peak_date.dt.year - 2005).abs())
            if subset.empty:
                continue
            target = subset.sort_values(
                ["single", "distance", "observed_peak_m3s"], ascending=[True, True, False]
            ).iloc[0]
            pad = pd.Timedelta(days=7)
            path = hydrograph(
                folder,
                site,
                flows,
                bases,
                hq2,
                baseline,
                max(target.start - pad, flows.index[0]),
                min(target.end + pad, flows.index[-1]),
                target,
            )
            rows.append({"hru": hru, "kind": flood, "path": str(path.relative_to(folder))})
    pd.DataFrame(rows).to_csv(folder / "index.csv", index=False)


def support_plot(folder, sites, scores):
    """Juxtapose network coverage with the validation errors at instrumented outlets."""
    fig, (ax, err) = plt.subplots(1, 2, figsize=(11.5, 5), layout="constrained")
    groups = sites.groupby("area_bin_km2", observed=False)
    y = np.arange(len(groups))
    for offset, col, label, color in [(-0.16, None, "All HRUs", "#30485b"), (0.16, "has_obs", "Gauges", "#009E73")]:
        counts = groups[col].sum() if col else groups.size()
        ax.barh(y + offset, counts, height=0.3, color=color, label=label)
        for k, n in enumerate(counts):
            ax.text(n * 1.1, k + offset, f"{n:,}", va="center", fontsize=9)
    ax.set_xscale("log")
    ax.set_xlim(0.5, 60000)
    ax.set_yticks(y, groups.size().index)
    ax.set_ylabel("Upstream drainage area (km²)")
    ax.set_xlabel("Number of outlets (log scale)")
    ax.set_title("Network coverage", loc="left", weight="bold")
    sample = scores[(scores.subset == "validation") & (scores.baseline == "seasonal_31d") & (scores.flood == "mini")]
    for split, marker, offset in [("random", "o", -0.14), ("hard", "x", 0.14)]:
        part = sample[sample.split == split]
        err.scatter(
            part.absolute_error_pct,
            part.area_bin_km2.cat.codes + offset,
            marker=marker,
            color=COLORS[split],
            label=f"{split.title()} validation",
            s=28,
        )
    err.set_xscale("log")
    ticks = [10, 20, 50, 100, 200, 500]
    err.set_xticks(ticks, [str(t) for t in ticks])
    err.minorticks_off()
    err.set_yticks(y, [])
    err.set_title("Seasonal mini-floods   /   1993–2023", loc="left", weight="bold")
    err.set_xlabel("Whole-event absolute error (%, log scale)")
    for pane in (ax, err):
        pane.set_ylim(len(y) - 0.5, -0.5)
        pane.spines[["top", "right", "left"]].set_visible(False)
        pane.grid(axis="y", alpha=0.15)
        pane.legend(loc="upper left", bbox_to_anchor=(0, -0.14), frameon=False, ncol=2)
    fig.suptitle("How well do validation gauges represent the network?", fontsize=15, ha="left", x=0.02)
    save(fig, folder / "network__area-and-validation__seasonal-mini__1993-2023.png")


def comparison_plot(folder, scores, grid):
    """Compare paired absolute errors and the effect of the peak-lag rule."""
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.8), layout="constrained", width_ratios=[1, 1, 1.1])
    shared = scores[scores.shared].sort_values("upstream_area")
    for row, (baseline, title) in enumerate(NAMES.items()):
        for col, flood in enumerate(CLASSES):
            ax = axes[row, col]
            sample = shared[(shared.baseline == baseline) & (shared.flood == flood)]
            paired = sample.pivot(index="hru", columns="split", values="absolute_error_pct").loc[sample.hru.unique()]
            y = np.arange(len(paired))
            ax.hlines(y, paired.random, paired.hard, color="#9da8ad", lw=2)
            for split, marker in zip(SPLITS, ["o", "x"], strict=True):
                ax.scatter(
                    paired[split], y, color=COLORS[split], s=42, marker=marker, label=f"Routed {split}", zorder=4
                )
            ax.set_yticks(y, paired.index)
            ax.invert_yaxis()
            ax.set_xlim(0, shared.absolute_error_pct.max() * 1.06)
            ax.set_xlabel("Absolute error (%)")
            ax.set_title("Mini-floods" if col == 0 else "Floods reaching HQ₂", loc="left")
            if col == 0:
                ax.set_ylabel(title, weight="bold")
        ax = axes[row, 2]
        part = grid.loc[(grid.baseline == baseline) & (grid.min_days == 1) & (grid.bridge_days == 0)]
        for split, marker in zip(SPLITS, ["o", "x"], strict=True):
            y = part[part.split == split].groupby("max_lag_days").f1.median().reindex([1, 3, 5, "unlimited"])
            ax.plot(np.arange(4), y.values, marker=marker, color=COLORS[split], lw=1.8, markersize=7)
        ax.set_xticks(range(4), ["1", "3", "5", "No limit"])
        ax.set_xlabel("Maximum peak lag (days)")
        ax.set_ylim(0.34, 0.6)
        ax.set_title("Mini-flood detection · median F1", loc="left")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.2)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False)
    fig.suptitle("Routed DROP   /   Eight shared validation gauges   ·   1993–2023", fontsize=15, ha="left", x=0.01)
    save(fig, folder / "shared__hydrograph-errors-and-lag-sensitivity__1993-2023.png")


def disagreement_map(folder, sites, unseen):
    """Locate absolute disagreement relative to mean discharge at ungauged outlets."""
    frame = unseen.join(sites[["east_m", "north_m"]]).sort_values("disagreement_pct")
    fig, ax = plt.subplots(figsize=(10, 6.6), layout="constrained")
    points = ax.scatter(
        frame.east_m / 1000,
        frame.north_m / 1000,
        c=frame.disagreement_pct,
        s=10,
        linewidths=0,
        cmap="cividis",
        vmin=0,
        vmax=30,
    )
    shared = sites[sites.shared]
    ax.scatter(
        shared.east_m / 1000,
        shared.north_m / 1000,
        facecolors="none",
        s=64,
        marker="s",
        linewidths=1.5,
        edgecolor="#b83d16",
        label="Shared validation",
    )
    ax.legend(loc="lower left", frameon=False)
    ax.set_aspect("equal")
    ax.set_xlabel("LV95 easting (km)")
    ax.set_ylabel("LV95 northing (km)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.colorbar(points, ax=ax, shrink=0.7, extend="max", label="Relative disagreement (%)")
    ax.set_title(f"Routed random vs hard   /   {len(unseen):,} ungauged HRU centroids", loc="left", weight="bold")
    fig.supxlabel(
        "1993–2023    ·    Mean absolute daily difference divided by the two models’ average discharge", fontsize=10
    )
    save(fig, folder / "network__ungauged-disagreement__1993-2023.png")
