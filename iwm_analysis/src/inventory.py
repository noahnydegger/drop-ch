"""Coverage and descriptive statistics for gauged HRUs."""

import numpy as np
import pandas as pd
import xarray as xr

from .archive import SUBSETS


def observation_stats(q: pd.Series) -> dict:
    """Count non-finite days including gaps at either boundary of the archive."""
    valid = np.isfinite(q)
    positions = np.flatnonzero(valid)
    gaps = np.diff(np.r_[-1, positions, len(q)]) - 1
    data = q[valid]
    return {
        "first_obs": data.index.min(),
        "last_obs": data.index.max(),
        "obs_days": len(data),
        "missing_days": len(q) - len(data),
        "coverage_pct": 100 * len(data) / len(q),
        "longest_missing_days": gaps.max(),
        "longest_internal_gap_days": gaps[1:-1].max(initial=0),
        "negative_days": (data < 0).sum(),
        "zero_days": (data == 0).sum(),
        "mean_m3s": data.mean(),
        "median_m3s": data.median(),
        "min_m3s": data.min(),
        "max_m3s": data.max(),
    }


def build_inventory(ds: xr.Dataset) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Keep one row per gauge and a separate record per prediction series."""
    fields = ["x", "y", "upstream_area", "is_lake", "is_regulated_lake", "is_storage_dam", "agriculture_freq"]
    inventory = (
        ds[fields]
        .to_dataframe()[fields]
        .rename(columns={"x": "centroid_east_m", "y": "centroid_north_m", "upstream_area": "upstream_area_km2"})
    )
    obs = ds.Q_obs_m3s.transpose("time", "hru").to_pandas().astype(float)
    stats = pd.DataFrame([observation_stats(obs[h]) for h in inventory.index], index=inventory.index)
    inventory = inventory.join(stats)
    valid = np.isfinite(obs.loc["1993":"2023"])
    inventory["complete_calendar_years_1993_2023"] = valid.groupby(valid.index.year).all().sum()
    available = np.isfinite(obs.to_numpy())
    rows = []
    for model in ds.model.values:
        run = ds.sel(model=model)
        label = pd.Series(run.subset.values, index=inventory.index).map(SUBSETS)
        inventory[f"subset_{model}"] = label
        variables = ["Q_pred_m3s"]
        if model.startswith("instant_"):
            variables.append("Q_instant_pred_m3s")
        for variable in variables:
            finite = np.isfinite(run[variable].transpose("time", "hru").values)
            rows.append(
                pd.DataFrame(
                    {
                        "hru": inventory.index,
                        "model": model,
                        "variable": variable,
                        "subset": label.values,
                        "prediction_days": finite.sum(axis=0),
                        "prediction_days_1993_2023": finite[obs.index.year >= 1993].sum(axis=0),
                        "first_prediction": pd.Series(obs.index[finite.argmax(axis=0)]).where(finite.any(axis=0)),
                        "paired_days": (finite & available).sum(axis=0),
                        "obs_without_prediction_days": (~finite & available).sum(axis=0),
                    }
                )
            )
    return inventory, pd.concat(rows, ignore_index=True)
