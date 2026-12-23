"""Report paired NMAE at shared gauges and confirmation on the selected model only."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from iwm_analysis.src.du_names import ADJACENT, water_bodies
from iwm_analysis.src.selection import OUT, REPORTS

REPORT = REPORTS / "01_model_selection"
BASES = ["annual", "seasonal"]
BLUE, ORANGE, INK = "#006EA6", "#B64600", "#162E3C"


def shared_scores():
    """Use identical gauges and observed event windows under each MQ definition."""
    folder = OUT / "validation/tables"
    sites = pd.read_csv(folder / "network__coverage.csv").set_index("hru")
    frame = pd.read_csv(folder / "performance__per-gauge.csv")
    paired = frame[frame.shared & frame.model.eq("routed") & frame.regime.isin(BASES)]
    order = sites[sites.shared].sort_values("upstream_area").index
    if set(order) != set(paired.hru) or not paired.subset.eq("validation").all():
        raise ValueError("Unexpected shared validation sample")
    wide = paired.pivot(
        index=["hru", "regime"], columns="split", values=["absolute_error_pct", "days", "observed_events"]
    )
    for key in ["days", "observed_events"]:
        if not wide[key].random.equals(wide[key].hard):
            raise ValueError(f"Unpaired {key}")
    scores = wide.absolute_error_pct
    if not np.isfinite(scores).all().all() or len(scores) != len(order) * len(BASES):
        raise ValueError("Incomplete scores")
    return sites.loc[order, "upstream_area"], scores


def plot_pairs(area, scores, lock):
    """Print model scores alongside signed differences so small differences remain legible."""
    names = water_bodies(area.index)
    fig = plt.figure(figsize=(9.05, 4.75))
    left = 0.219
    width = 0.371
    n = len(area)
    top, bottom = 0.802, 0.132

    def label(x, y, value, **opts):
        fig.text(x, y, value, ha="center", va="center", **opts)

    fig.text(0.012, 0.853, "DU / Water body", va="center", weight="bold", size=9.3)
    label(0.178, 0.853, "km²", weight="bold")
    for j, (du, size) in enumerate(area.items()):
        y = top - (j + 0.5) * (top - bottom) / n
        suffix = "*" if du in ADJACENT else ""
        fig.text(0.012, y + 0.018, f"{names[du]}{suffix}", va="center", size=9.2, weight="bold")
        fig.text(0.012, y - 0.017, f"DU {du}", va="center", size=8.6)
        label(0.178, y, f"{size:,.1f}")
    for col, base in enumerate(BASES):
        data = scores.xs(base, level="regime").loc[area.index]
        diff = data.random - data.hard
        r, h = (diff < 0).sum(), (diff > 0).sum()
        if r != lock["validation_random_wins"][base] or not np.isclose(
            diff.median(), lock["validation_paired_random_minus_hard_pp"][base], atol=0.0005
        ):
            raise ValueError("Figure disagrees with the recorded selection")
        x = left + col * 0.393
        label(x + width / 2, 0.971, base.title() + " MQ", weight="bold", size=11)
        label(x + width / 2, 0.916, f"Lower NMAE     Random {r}/{n}    ·    Hard {h}/{n}", size=9.5)
        label(x + 0.04, 0.853, "Random", size=9, weight="bold")
        label(x + 0.109, 0.853, "Hard", size=9, weight="bold")
        label(x + 0.256, 0.853, "Random − hard (pp)", size=9, weight="bold")
        ax = fig.add_axes([x + 0.153, bottom, width - 0.153, top - bottom])
        ax.set(xlim=(-28, 13), ylim=(n - 0.5, -0.5), xticks=[-20, -10, 0, 10], yticks=[])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelsize=8.5, pad=3)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#DBE2E6", lw=0.6)
        ax.axvline(0, color=INK, lw=0.9)
        for j, delta in enumerate(diff):
            y = top - (j + 0.5) * (top - bottom) / n
            colour = BLUE if delta < 0 else ORANGE if delta > 0 else INK
            for offset, model in zip([0.04, 0.109], ["random", "hard"], strict=True):
                win = data[model].iloc[j] < data.iloc[j].max()
                label(
                    x + offset,
                    y,
                    f"{data[model].iloc[j]:.1f}",
                    weight="bold" if win else "normal",
                    color=colour if win else INK,
                )
            ax.barh(j, delta, height=0.38, color=colour)
            ax.text(
                delta + (-0.55 if delta < 0 else 0.55),
                j,
                f"{delta:+.1f}".replace("-", "−"),
                ha="right" if delta < 0 else "left",
                va="center",
                fontsize=8.8,
            )
        label(x + 0.078, 0.032, "NMAE (%)", size=9)
        label(x + 0.256, 0.032, f"Median Δ = {diff.median():+.1f} pp".replace("-", "−"), size=9.6, weight="bold")
    for y in np.linspace(bottom, top, n + 1)[:-1]:
        fig.add_artist(plt.Line2D([0.012, 0.987], [y, y], color="#DBE2E6", lw=0.55))
    fig.add_artist(plt.Line2D([0.601, 0.601], [0.02, 0.985], color="#C1CFD6", lw=0.8))
    fig.add_artist(plt.Line2D([0.012, 0.987], [0.808, 0.808], color=INK, lw=0.65))
    fig.savefig(REPORT / "Figures/04_paired_routed_validation.png", dpi=360, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def confirmation(lock):
    """Keep the test sample and the paired threshold audit separate."""
    folder = OUT / "confirmation/tables"
    tests = pd.read_csv(folder / "performance__per-gauge.csv")
    audit = pd.read_csv(folder / "thresholds__per-gauge.csv")
    for frame in (tests, audit):
        if not (frame.split.eq(lock["routed_split"]) & frame.model.eq("routed") & frame.subset.eq("test")).all():
            raise ValueError("Unexpected confirmation series")
    rows = []
    samples = None
    for base in BASES:
        group = tests[tests.regime == base]
        check = audit[audit.regime == base].pivot(index="hru", columns="source", values=["f1", "excess_bias_pct"])
        if not set(check.index) <= set(group.hru) or check.isna().any().any():
            raise ValueError("Threshold comparison requires paired gauges")
        gauges = (set(group.hru), set(check.index))
        if group.hru.duplicated().any() or (samples is not None and gauges != samples):
            raise ValueError("The shared table headings require identical gauge samples for both MQ definitions")
        samples = gauges
        f1 = check.f1.median()
        volume = check.excess_bias_pct.abs().median()
        rows.append(
            f"{base.title()} & {group.absolute_error_pct.median():.1f} & "
            f"{group.count_bias_pct.median():.1f} & {group.excess_bias_pct.median():.1f} & "
            f"{f1.observed:.3f} & {f1.simulated:.3f} & "
            f"{volume.observed:.1f} & {volume.simulated:.1f} " + r"\\"
        )
    test_gauges, paired_gauges = samples
    (REPORT / "Chapters/04_test_rows.tex").write_text(
        rf"\newcommand{{\testGaugeCount}}{{{len(test_gauges)}}}" + "\n"
        rf"\newcommand{{\pairedGaugeCount}}{{{len(paired_gauges)}}}" + "\n"
        r"\newcommand{\testRows}{" + "\n" + "\n".join(rows) + "\n}\n"
    )


if __name__ == "__main__":
    record = json.loads((REPORTS / "selection.json").read_text())
    plt.rcParams.update({"font.size": 9.5, "text.color": INK, "xtick.color": INK})
    plot_pairs(*shared_scores(), record)
    confirmation(record)
