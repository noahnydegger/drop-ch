"""Render the validation table and figure in Section 3 from the frozen evaluation."""

import matplotlib.pyplot as plt
import pandas as pd

from iwm_analysis.src.selection import OUT, REPORTS

REPORT = REPORTS / "01_model_selection"
SERIES = {"routed": "Routed", "instant_sum": "Instant sum", "instant_paper": "Instant original", "lumped": "Lumped"}
PANELS = [
    ("absolute_error_pct", "NMAE\n(%)"),
    ("abs_peak_error_pct", "Peak error\n(%)"),
    ("abs_volume_error_pct", "Volume error\n(%)"),
    ("f1", "Detection F1\n(0–1)"),
    ("lag_mae_days", "Peak lag MAE\n(days)"),
]


def daily_rows(scores):
    """Write rows in the same order as the figure, preserving negative signs."""
    rows = []
    for split in ["random", "hard"]:
        if rows:
            rows.append(r"\addlinespace")
        for model, label in SERIES.items():
            values = [split.title() if model == "routed" else "", label]
            for regime in ["daily", "p98"]:
                for key, digits in [("kge", 3), ("nse", 3), ("rmse_m3s", 2), ("pbias_pct", 1)]:
                    value = scores.loc[(split, model, regime, key), "median"]
                    values.append(f"${value:.{digits}f}$")
            rows.append(" & ".join(values) + r" \\")
    (REPORT / "Chapters/03_daily_rows.tex").write_text("\n".join(rows) + "\n")


def event_plot(scores):
    """Show medians and interquartile ranges on the two validation samples."""
    fig, axes = plt.subplots(1, len(PANELS), figsize=(8.5, 3.5), sharey=True)
    fig.subplots_adjust(left=0.21, right=0.987, top=0.81, bottom=0.21, wspace=0.21)
    for col, (ax, (metric, title)) in enumerate(zip(axes, PANELS, strict=True)):
        ax.set_title(title, fontsize=10, pad=9)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelsize=9)
        ax.grid(axis="x", color="#d9e2e7", lw=0.65)
        ax.axhline(3.95, color="#9badb7", lw=0.75)
        ax.set_axisbelow(True)
        for group, split in enumerate(["random", "hard"]):
            for row, model in enumerate(SERIES):
                y = 4.9 * group + row
                for offset, base, colour, marker in [
                    (-0.17, "annual", "#0072B2", "o"),
                    (0.17, "seasonal", "#C45300", "D"),
                ]:
                    s = scores.loc[(split, model, base, metric)]
                    ax.plot([s.p25, s.p75], [y + offset] * 2, color=colour, lw=1.6)
                    ax.scatter(
                        s["median"],
                        y + offset,
                        c=colour,
                        marker=marker,
                        s=27,
                        edgecolors="white",
                        linewidths=0.45,
                        zorder=3,
                        label=base.title() + " MQ" if col == row == group == 0 else None,
                    )
        ax.set_ylim(8.5, -0.6)
        ax.locator_params(axis="x", nbins=4)
    axes[0].set_yticks([r + 4.9 * g for g in range(2) for r in range(4)], list(SERIES.values()) * 2)
    for y, split in [(0.678, "random"), (0.35, "hard")]:
        n = int(scores.loc[(split, "routed", "annual", "f1"), "size"])
        fig.text(0.027, y, f"{split.title()} ({n})", rotation=90, va="center", ha="center", weight="bold", fontsize=9.5)
    fig.legend(loc="lower center", ncols=2, frameon=False, fontsize=10)
    fig.savefig(REPORT / "Figures/03_validation_mini_floods.png", dpi=360, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    frame = pd.read_csv(OUT / "validation/tables/performance__summary.csv")
    validation = frame[frame.subset == "validation"].set_index(["split", "model", "regime", "metric"])
    if not validation.index.is_unique:
        raise ValueError("Duplicate validation summary rows")
    daily_rows(validation)
    event_plot(validation)
