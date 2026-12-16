"""Synthetic coverage checks, independent of the local DROP archive."""

import numpy as np
import pandas as pd
import xarray as xr

from iwm_analysis.src.inventory import build_inventory, observation_stats


def test_record_boundaries_and_internal_gap():
    """Distinguish record boundaries, zero flows and absent measurements."""
    q = pd.Series([np.nan, np.nan, np.nan, 0, np.inf, np.nan, 4, np.nan], index=pd.date_range("2000-01-01", periods=8))
    stats = observation_stats(q)
    assert stats["obs_days"] == 2
    assert stats["missing_days"] == 6
    assert stats["coverage_pct"] == 25
    assert stats["longest_missing_days"] == 3
    assert stats["longest_internal_gap_days"] == 2
    assert stats["zero_days"] == 1
    assert stats["mean_m3s"] == 2
    assert stats["first_obs"] == q.index[3]
    assert stats["last_obs"] == q.index[6]


def test_empty_record():
    """Retain a gauge with no measurements."""
    stats = observation_stats(pd.Series([np.nan] * 3, index=pd.date_range("2000-01-01", periods=3)))
    assert stats["longest_missing_days"] == 3
    assert stats["longest_internal_gap_days"] == 0
    assert pd.isna(stats["first_obs"])


def test_pairing():
    """Check split membership, leap day coverage and both instant variables."""
    ds = xr.Dataset(
        coords={"hru": [21, 12], "model": ["instant_hard"], "time": pd.date_range("2000-01-01", periods=366)}
    )
    for field in ["x", "y", "upstream_area", "is_lake", "is_regulated_lake", "is_storage_dam", "agriculture_freq"]:
        ds[field] = ("hru", [0, 1])
    ds["subset"] = (("model", "hru"), [[3, 2]])
    obs = np.ones((366, 2))
    obs[59, 0] = np.nan
    ds["Q_obs_m3s"] = (("time", "hru"), obs)
    pred = np.ones((1, 366, 2))
    pred[0, :2, 0] = np.nan
    ds["Q_pred_m3s"] = (("model", "time", "hru"), pred)
    ds["Q_instant_pred_m3s"] = xr.ones_like(ds.Q_pred_m3s)
    stations, availability = build_inventory(ds.set_coords(["x", "y"]))
    assert stations.centroid_east_m.tolist() == [0, 1]
    assert stations.subset_instant_hard.tolist() == ["test", "validation"]
    assert stations.complete_calendar_years_1993_2023.tolist() == [0, 1]
    gauge = availability.loc[availability.hru == 21]
    assert gauge.paired_days.tolist() == [363, 365]
    assert gauge.obs_without_prediction_days.tolist() == [2, 0]
    assert gauge.first_prediction.iloc[0] == pd.Timestamp("2000-01-03")
