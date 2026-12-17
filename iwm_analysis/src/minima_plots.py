"""Compare four mini-flood definitions on the same hydrographs."""

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .comparison import calendar
from .diagnostics import curves
from .events import detect, match, minima_events
from .hydrographs import COLORS, NAMES, save

TITLES = {"mq_crossing": "MQ crossing", "local_minima": "Local minima"}


def overview(folder, summary):
    """Report the same eight shared gauges for every definition."""
    shared = summary[summary["sample"] == "shared"]
    combos = [(m, b) for b in NAMES for m in TITLES]
    labels = [f"{NAMES[b]}   /   {TITLES[m]}" for m, b in combos]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.3), layout="constrained")
    cols = [
        ("absolute_error_pct", "Hydrograph error (%)"),
        ("f1", "Detection F1"),
        ("lag_mae_days", "Peak timing MAE (days)"),
    ]
    for k, (ax, (metric, title)) in enumerate(zip(axes, cols, strict=True)):
        ax.set_title(title, fontsize=11, loc="left", weight="bold")
        ax.axhspan(1.5, 3.5, color="#eff4f6")
        for split, offset, marker in [("random", -0.105, "o"), ("hard", 0.105, "s")]:
            part = shared[shared.split == split].set_index(["method", "baseline"])
            for i, key in enumerate(combos):
                value = part.loc[key, metric]
                ax.scatter(
                    value, i + offset, s=40, marker=marker, color=COLORS[split], label=split.title() if not i else None
                )
                ax.annotate(
                    f"{value:.2f}",
                    (value, i + offset),
                    xytext=(7, 0),
                    textcoords="offset points",
                    va="center",
                    fontsize=9,
                )
        ax.set_yticks(range(4), labels if not k else [])
        ax.set_xlim(0, shared[metric].max() * 1.3)
        ax.set_ylim(3.5, -0.5)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", alpha=0.2)
    fig.suptitle(
        "Mini-floods   /   Median scores at eight shared validation gauges, 1993–2023", x=0.015, ha="left", fontsize=14
    )
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="outside lower center",
        frameon=False,
        ncol=2,
        title="Timing includes matched peaks only. Hydrograph errors use all observed event days.",
    )
    save(fig, folder / "shared__four-definitions__1993-2023.png")


def panel(path, site, flows, bases, hq2, events, a, b, title, highlight=None):
    """Use one common timeline for model curves and all four event definitions."""
    fig, (ax, band) = plt.subplots(2, 1, figsize=(12, 7.2), sharex=True, gridspec_kw={"height_ratios": [1.65, 1]})
    fig.subplots_adjust(left=0.19, right=0.985, bottom=0.14, top=0.81, hspace=0.05)
    fig.text(0.025, 0.94, f"HRU {site.name}    /    {title}", weight="bold", fontsize=15, color=COLORS["observed"])
    fig.text(
        0.025,
        0.9,
        f"Upstream area {site.upstream_area:,.1f} km²    ·    Random {site.random}    ·    "
        f"Hard {site.hard}    ·    Daily HQ₂ {hq2:.2f} m³/s",
        fontsize=10,
    )
    dates = flows.index[a:b]
    for name, style in zip(COLORS, ["-", "-", "--"], strict=True):
        ax.plot(
            dates,
            flows[name].values[a:b],
            style,
            lw=1.7,
            color=COLORS[name],
            label=name.title(),
            zorder=5 if name == "observed" else 4,
        )
    for key, ls, color in [("long_term", ":", "#6856a1"), ("seasonal_31d", "-.", "#00866a")]:
        ax.plot(dates, bases[key][a:b], ls, lw=1.7, label=NAMES[key], color=color)
    if hq2 < 1.35 * flows.iloc[a:b].max().max():
        ax.axhline(hq2, color="#6f747f", ls=(0, (6, 4)), label="Daily HQ₂")
    x = mdates.date2num(flows.index)
    if highlight:
        start, stop, peak = highlight
        ax.axvspan(x[start] - 0.5, x[stop] - 0.5, color="#edc450", alpha=0.22)
        ax.scatter(x[peak], flows.observed.iloc[peak], s=55, color=COLORS["observed"], edgecolor="white", zorder=7)
    ax.set_ylabel("Daily discharge (m³/s)")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.2)
    ax.legend(frameon=False, ncol=6, loc="lower left", fontsize=9, bbox_to_anchor=(-0.01, 1.01))
    ax.tick_params(axis="x", length=0)
    labels = []
    for i, ((baseline, method), series) in enumerate(events.items()):
        if i % 2 == 1:
            band.axhspan(3 * i - 0.5, 3 * i + 2.5, color="#eef3f5")
        band.text(
            -0.14,
            3 * i + 1,
            f"{NAMES[baseline]}\n{TITLES[method]}",
            transform=band.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=9,
        )
        for j, (name, ev) in enumerate(series.items()):
            row = i * 3 + j
            labels.append(name.title())
            idx = (ev.start < b) & (ev.end > a)
            band.broken_barh(
                list(zip(x[ev.start[idx]] - 0.5, (ev.end - ev.start)[idx], strict=True)),
                (row - 0.35, 0.70),
                facecolors=COLORS[name],
                alpha=0.43,
                edgecolors="white",
                linewidths=0.45,
            )
            if name == "observed":
                marks = [(ev.peak, "v")]
            else:
                obs = series["observed"]
                left, right = match(obs, ev)
                marks = [(ev.peak[right], "o"), (np.delete(obs.peak, left), "x"), (np.delete(ev.peak, right), "+")]
            for days, marker in marks:
                points = days[(days >= a) & (days < b)]
                band.scatter(
                    x[points],
                    np.full(len(points), row),
                    s=14 if marker in ("v", "o") else 27,
                    marker=marker,
                    color=COLORS[name],
                    zorder=3,
                )
    band.set_yticks(range(len(labels)), labels, fontsize=8)
    band.tick_params(axis="y", length=0)
    band.set_ylim(len(labels) - 0.5, -0.5)
    band.set_xlim(x[a] - 0.5, x[b - 1] + 0.5)
    if highlight:
        band.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        band.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=5, maxticks=10))
    else:
        band.xaxis.set_major_locator(mdates.MonthLocator())
        band.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    for pane in (ax, band):
        pane.spines[["top", "right", "left"]].set_visible(False)
    fig.text(
        0.025, 0.044, "Mini-floods only    ·    ▼ observed peak     ● hit     × miss     + false alarm", fontsize=10
    )
    if highlight:
        fig.text(0.025, 0.015, "Gold marks the observed cycle selected with local minima and seasonal MQ.", fontsize=9)
    save(fig, path)


def examples(folder, sites, obs, runs):
    """Use the Phase 3B selection and prefer multi-day cycles with large observed peaks near 2005."""
    chosen = set(sites.index[sites.shared]) | {100125, 145055}
    for split in runs:
        chosen.add(sites.loc[sites[f"{split}_validation"], "upstream_area"].idxmin())
    chosen.add(sites.loc[sites.random_validation & sites.headwater, "upstream_area"].idxmin())
    rows = []
    for hru in sorted(chosen):
        site = sites.loc[hru]
        _, ref = calendar(obs[hru])
        full, hq2 = curves(ref)
        q = ref.loc["1993":]
        bases = {name: base[-len(q) :] for name, base in full.items()}
        flows = pd.DataFrame({"observed": q, **{s: r[hru] for s, r in runs.items()}})
        events = {}
        for name, base in bases.items():
            for method, detector in [("mq_crossing", detect), ("local_minima", minima_events)]:
                events[name, method] = {key: detector(flows[key].values, base, hq2) for key in COLORS}
        years = q.groupby(q.index.year).count()
        requested = [2005, 2018] if site.shared else [2005]
        if hru == 122064:
            requested.append(2001)
        for year in sorted({min(years.index[years > 0], key=lambda y: abs(y - target)) for target in requested}):
            idx = np.flatnonzero(q.index.year == year)
            path = folder / "years" / f"hru-{hru}__four-definitions__{year}.png"
            panel(path, site, flows, bases, hq2, events, idx[0], idx[-1] + 1, str(year))
            rows.append({"hru": hru, "kind": "year", "path": str(path.relative_to(folder))})
        ev = events["seasonal_31d", "local_minima"]["observed"]
        if len(ev.peak):
            i = min(
                range(len(ev.peak)),
                key=lambda j: (ev.end[j] - ev.start[j] < 3, abs(q.index[ev.peak[j]].year - 2005), -q.iloc[ev.peak[j]]),
            )
            a, b, p = ev.start[i], ev.end[i], ev.peak[i]
            path = folder / "events" / f"hru-{hru}__four-definitions__peak-{q.index[p]:%Y-%m-%d}.png"
            panel(
                path,
                site,
                flows,
                bases,
                hq2,
                events,
                max(0, a - 9),
                min(len(q), b + 9),
                f"Mini-flood peak   ·   {q.index[p]:%d %b %Y}",
                (a, b, p),
            )
            rows.append({"hru": hru, "kind": "event", "path": str(path.relative_to(folder))})
    pd.DataFrame(rows).to_csv(folder / "index.csv", index=False)
