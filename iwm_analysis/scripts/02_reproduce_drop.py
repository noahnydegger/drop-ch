"""Check the six test-set KGE medians in analysis/figures/kge.pdf."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from iwm_analysis.src.archive import ARCHIVE, MODELS, RESULTS, SPLITS, gauges, write_manifest
from iwm_analysis.src.palette import MODELS as COLORS
from project.utils.metrics import compute_metrics

# Values printed to two decimal places in the repository figure.
REFERENCE = {
    "lumped_random": 0.62,
    "instant_random": 0.72,
    "routed_random": 0.75,
    "lumped_hard": 0.42,
    "instant_hard": 0.57,
    "routed_hard": 0.60,
}


def reproduce(ds):
    """Use the notebook's Q_pred_m3s for every model, including instant."""
    records = []
    for model, reference in REFERENCE.items():
        run = ds.sel(model=model, time=slice("1993", "2023"))
        subset = run.isel(hru=run.subset.values == 3)
        obs, pred = subset.Q_obs_m3s.load(), subset.Q_pred_m3s.load()
        if not np.isfinite(pred.values).all():
            raise ValueError(f"Incomplete predictions in reproduction period for {model}")
        scores = compute_metrics(obs, pred, metrics="kge", dim="time", drop_empty=False).kge
        finite = scores.values[np.isfinite(scores.values)]
        median = float(np.median(finite))
        records.append(
            {
                "model": model,
                "test_gauges": subset.sizes["hru"],
                "finite_kge": len(finite),
                "median_kge": median,
                "figure_kge": reference,
                "matches_2dp": round(median, 2) == reference,
            }
        )
    return pd.DataFrame(records)


def main():
    """Save aggregate reproduction checks without exporting station test scores."""
    out = RESULTS / "02_reproduction"
    tables, figures = out / "tables", out / "figures"
    for path in [tables, figures]:
        path.mkdir(parents=True, exist_ok=True)
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        checks = reproduce(gauges(ds))
    filename = "all-models__test__median-kge__1993-2023"
    checks.to_csv(tables / f"{filename}.csv", index=False)
    print(checks.to_string(index=False))
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6), sharey=True, layout="constrained")
    for ax, split in zip(axes, SPLITS, strict=True):
        rows = checks.set_index("model").loc[[f"{m}_{split}" for m in MODELS]]
        ax.bar(MODELS, rows.median_kge, color=[COLORS["lumped"], COLORS["instant_paper"], COLORS["routed"]], width=0.6)
        ax.scatter(MODELS, rows.figure_kge, marker="_", s=450, linewidth=2, color="#15202e", label="Original figure")
        for x, value in enumerate(rows.median_kge):
            ax.text(x, value + 0.03, f"{value:.3f}", ha="center")
        ax.set_title(f"{split.title()} split  ·  {rows.test_gauges.iloc[0]} test gauges")
        ax.set_ylim(0, 1)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Median KGE")
    axes[1].legend(frameon=False, loc="upper left")
    fig.suptitle("DROP reproduction  |  Daily discharge, 1993–2023")
    fig.supxlabel("Instant uses the archived paper series (Q_pred_m3s).", fontsize=9)
    fig.savefig(figures / f"{filename}.png", dpi=170)
    plt.close(fig)
    write_manifest(
        out,
        period=["1993-01-01", "2023-12-31"],
        subset="test",
        variable="Q_pred_m3s",
        reference="analysis/figures/kge.pdf",
        metric="KGE",
        match_decimals=2,
    )
    if not checks.matches_2dp.all():
        raise ValueError("KGE differs from the reference figure. Inspect the check table.")


if __name__ == "__main__":
    main()
