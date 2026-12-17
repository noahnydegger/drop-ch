"""Daily metrics and paired comparisons on archived gauge series."""

import numpy as np
import pandas as pd

from .archive import SPLITS, SUBSETS

MIN_YEARS = {"all_flows": 5, "high_flows": 10, "hq2": 20}
COVERAGE = 0.90
SERIES = {
    "routed": ("routed", "Q_pred_m3s"),
    "instant_sum": ("instant", "Q_instant_pred_m3s"),
    "instant_paper": ("instant", "Q_pred_m3s"),
    "lumped": ("lumped", "Q_pred_m3s"),
}


def load_runs(ds):
    """Read each series once, verifying shared station assignments and complete predictions."""
    runs = {}
    subsets = pd.DataFrame(index=ds.hru.values)
    for split in SPLITS:
        labels = ds.subset.sel(model=f"routed_{split}").values
        subsets[split] = pd.Series(labels, index=subsets.index).map(SUBSETS)
        for name, (model, variable) in SERIES.items():
            run = ds.sel(model=f"{model}_{split}")
            if not np.array_equal(labels, run.subset.values):
                raise ValueError(f"Subset mismatch for {model} in {split}")
            data = run[variable].transpose("time", "hru").to_pandas()
            if not np.isfinite(data.values).all():
                raise ValueError(f"Incomplete predictions for {name} in {split}. Review the shared mask.")
            runs[split, name] = data
    return runs, subsets


def calendar(obs):
    """Keep calendar years meeting the observed coverage requirement, without gap filling."""
    q = obs.where(np.isfinite(obs))
    by_year = q.groupby(q.index.year)
    years = by_year.count().to_frame("valid_days")
    years["days"] = np.where(pd.to_datetime(years.index.astype(str), format="%Y").is_leap_year, 366, 365)
    years["eligible"] = years.valid_days >= COVERAGE * years.days
    years["mean_m3s"] = by_year.mean()
    years["max_m3s"] = by_year.max()
    return years, q.where(q.index.year.isin(years.index[years.eligible]))


def ratio(numerator, denominator):
    """Undefined ratios remain missing in station tables and count summaries."""
    return numerator / denominator if denominator else np.nan


def daily(obs, sim):
    """Compute daily scores on a common finite sample in m³/s."""
    diff = sim - obs
    rmse = np.sqrt(np.mean(diff**2))
    alpha = ratio(sim.std(), obs.std())
    beta = ratio(sim.mean(), obs.mean())
    corr = np.corrcoef(obs, sim)[0, 1] if obs.std() and sim.std() else np.nan
    return {
        "days": len(obs),
        "rmse_m3s": rmse,
        "mae_m3s": np.abs(diff).mean(),
        "nrmse": ratio(rmse, obs.mean()),
        "nse": 1 - ratio(rmse**2, obs.var()),
        "kge": 1 - np.linalg.norm(np.array([corr, alpha, beta]) - 1),
        "r": corr,
        "alpha": alpha,
        "beta": beta,
        "pbias_pct": 100 * (beta - 1),
        "abs_pbias_pct": 100 * abs(beta - 1),
        "volume_error_m3": diff.sum() * 86400,
    }


def paired(frame, metrics):
    """Return gauge-level contrasts, always left minus right on identical dates."""
    keys = ["hru", "split", "subset", "regime"]
    by_model = frame.set_index([*keys, "model"])[metrics]
    routed = by_model.xs("routed", level="model")
    contrasts = []
    for name in SERIES:
        if name != "routed":
            other = by_model.xs(name, level="model")
            contrasts.append((routed - other).reset_index().assign(contrast=f"routed_minus_{name}"))
    common = frame.loc[frame.shared_validation & (frame.model == "routed")]
    wide = common.pivot(index=["hru", "regime"], columns="split", values=metrics)
    cross = (wide.xs("random", axis=1, level="split") - wide.xs("hard", axis=1, level="split")).reset_index()
    return pd.concat(contrasts, ignore_index=True), cross


def summarize(frame, groups, metrics):
    """Describe distributions of station values with equal weight per gauge."""
    values = frame.melt(id_vars=groups, value_vars=metrics, var_name="metric")
    grouped = values.groupby([*groups, "metric"]).value
    summary = grouped.agg(["size", "count", "median"])
    summary[["p25", "p75"]] = grouped.quantile([0.25, 0.75]).unstack()
    return summary.reset_index()


def write_tables(frame, folder):
    """Save descriptive summaries, paired benchmark differences and shared-validation scores."""
    keys = ["hru", "split", "subset", "shared_validation", "regime", "model"]
    metrics = [c for c in frame.columns if c not in keys]
    within, cross = paired(frame, metrics)
    shared = frame.loc[frame.shared_validation & (frame.model == "routed")]
    tables = {
        "station-scores": frame,
        "by-subset": summarize(frame, ["regime", "split", "subset", "model"], metrics),
        "combined-subsets": summarize(frame, ["regime", "split", "model"], metrics),
        "within-split__paired-deltas": within,
        "within-split__paired-summary": summarize(within, ["regime", "split", "subset", "contrast"], metrics),
        "shared-validation__routed-scores": shared,
        "shared-validation__routed-summary": summarize(shared, ["regime", "split"], metrics),
        "shared-validation__random-minus-hard": cross,
        "shared-validation__paired-summary": summarize(cross, ["regime"], metrics),
    }
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(folder / f"{name}__1993-2023.csv", index=False)
