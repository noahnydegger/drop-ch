"""Visual summaries with direct labels and redundant symbols."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .archive import SPLITS
from .palette import MODELS

LABELS = {"routed": "Routed", "instant_sum": "Instant sum", "instant_paper": "Instant paper", "lumped": "Lumped"}
MARKERS = {"routed": "o", "instant_sum": "^", "instant_paper": "D", "lumped": "s"}
NAMES = {
    "all_flows": "All flows",
    "high_flows": "High flows",
    "long_term": "Long-term mean",
    "seasonal_31d": "Seasonal mean (31 days)",
}


def save(fig, folder, name):
    """Write a screen image and vector version."""
    folder.mkdir(parents=True, exist_ok=True)
    for ext in ["png", "pdf"]:
        period = "1992-2023" if "observed-mq" in name else "1993-2023"
        fig.savefig(folder / f"{name}__{period}.{ext}", dpi=145, bbox_inches="tight")
    plt.close(fig)


def benchmarks(data, folder, regime):
    """Show gauge medians and interquartile ranges for each model, by split."""
    frame = data.loc[data.regime == regime]
    events = regime in ("long_term", "seasonal_31d")
    groups = ["training", "validation"] if events else ["training", "validation", "test"]
    cols = (
        {"f1": "Detection F1", "abs_excess_bias_pct": "Absolute excess volume bias (%)"}
        if events
        else {"kge": "KGE", "nrmse": "RMSE / observed mean"}
    )
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained")
    for row, split in enumerate(SPLITS):
        runs = frame[frame.split == split]
        for ax, (metric, label) in zip(axes[row], cols.items(), strict=True):
            for i, (model, color) in enumerate(MODELS.items()):
                grouped = runs.loc[runs.model == model].groupby("subset")[metric]
                quant = grouped.quantile([0.25, 0.5, 0.75]).unstack().loc[groups]
                yy = np.arange(len(groups)) + (i - 1.5) * 0.18
                ax.hlines(yy, quant[0.25], quant[0.75], color=color, linewidth=1.8)
                ax.scatter(quant[0.5], yy, color=color, marker=MARKERS[model], s=38, label=LABELS[model])
            ticks = [f"{g.title()}  ({runs[runs.subset == g].hru.nunique()})" for g in groups]
            ax.set_yticks(np.arange(len(groups)), ticks)
            ax.set_ylim(len(groups) - 0.5, -0.5)
            ax.set_title(f"{split.title()} split   /   {label}", loc="left", fontsize=11, fontweight="bold")
            ax.grid(axis="x", alpha=0.18)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.tick_params(axis="y", length=0)
    for j in range(2):
        limits = [a.get_xlim() for a in axes[:, j]]
        for ax in axes[:, j]:
            ax.set_xlim(min(x[0] for x in limits), max(x[1] for x in limits))
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(),
        frameon=False,
        ncol=4,
        loc="outside lower center",
        title="Symbols show medians. Lines span the middle 50% of gauges. Counts refer to gauges.",
    )
    label = "Mini-floods  /  " if events else ""
    fig.suptitle(f"{label}{NAMES[regime]}    ·    1993–2023", fontsize=15, ha="left", x=0.012)
    save(fig, folder, f"within-split__{regime}__gauge-distributions")


def shared_scores(data, folder, events):
    """Connect routed scores at the same gauges to reveal outliers and paired differences."""
    common = data.loc[data.shared_validation & (data.model == "routed")]
    metrics = (
        {
            "f1": "Detection F1",
            "abs_excess_bias_pct": "Absolute excess bias (%)",
            "lag_mae_days": "Peak timing MAE (days)",
        }
        if events
        else {"kge": "KGE", "nrmse": "RMSE / observed mean", "pbias_pct": "Volume bias (%)"}
    )
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.8), layout="constrained", sharex="col")
    for row, regime in enumerate(common.regime.unique()):
        section = common[common.regime == regime]
        for j, (metric, label) in enumerate(metrics.items()):
            ax = axes[row, j]
            paired = section.pivot(index="hru", columns="split", values=metric)
            y = np.arange(len(paired))
            ax.hlines(y, paired.hard, paired.random, color="#9da8ad", linewidth=2)
            ax.scatter(paired.random, y, color="#0072B2", s=35, label="Routed random", zorder=3)
            ax.scatter(paired.hard, y, color="#D55E00", s=36, marker="x", label="Routed hard", zorder=4)
            ax.set_yticks(y, paired.index if j == 0 else [])
            ax.set_ylim(len(y) - 0.5, -0.5)
            ax.set_title(label, loc="left", fontsize=11)
            if j == 0:
                ax.set_ylabel(NAMES[regime], fontweight="bold", labelpad=10)
            if metric == "pbias_pct":
                ax.axvline(0, color="gray", lw=0.8, ls="--")
            ax.grid(axis="x", alpha=0.18)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.tick_params(axis="y", length=0)
    axes[0, 0].legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(-0.04, 1.11))
    fig.suptitle(
        f"Shared validation gauges    /    {'Mini-floods' if events else 'Daily flows'}    ·    1993–2023",
        fontsize=15,
        ha="left",
        x=0.012,
    )
    fig.supxlabel("Each row connects two estimates for the same gauged HRU.", fontsize=10)
    save(fig, folder, "shared-validation__routed__paired-gauges")


def seasonal_example(seasonal, stations, folder):
    """Show how the same baseline is applied in every year at a shared gauge."""
    selected = stations[stations.shared_validation & stations.event_screen].sort_values("hru").iloc[0]
    series = seasonal[seasonal.hru == selected.hru]
    time = pd.to_datetime(dict(year=2000, month=series.month, day=series.day))
    fig, ax = plt.subplots(figsize=(9, 3.2), layout="constrained")
    ax.plot(time, series.seasonal_m3s, color="#0072B2", lw=2, label="Seasonal mean (31 days)")
    ax.axhline(selected.long_term_mq_m3s, color="#D55E00", ls="--", lw=2, label="Long-term mean")
    ax.set_xticks(
        pd.date_range("2000-01-01", "2000-12-01", freq="MS"),
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    )
    ax.set_ylabel("Threshold (m³/s)")
    ax.set_title(f"Observed mini-flood thresholds    /    HRU {selected.hru}    ·    1992–2023 reference", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.2)
    ax.set_xlim(time.min(), time.max())
    save(fig, folder, f"hru-{selected.hru}__observed-mq-thresholds")
