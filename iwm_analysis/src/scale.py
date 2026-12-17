"""Assess how much of the river network is represented by validation gauges."""

import numpy as np
import pandas as pd

from .archive import SPLITS

BINS = [0, 5, 10, 25, 50, 100, 500, 1000, np.inf]
LABELS = ["≤5", "5–10", "10–25", "25–50", "50–100", "100–500", "500–1000", ">1000"]


def downstream_steps(links, training):
    """Count directed links to the first strictly downstream training gauge, if any."""
    result = {}
    for hru in links:
        node = links[hru]
        seen = {hru}
        while node != -1 and node not in training:
            if node in seen:
                raise ValueError(f"Loop in downstream path from {hru}")
            seen.add(node)
            node = links[node]
        result[hru] = len(seen) if node != -1 else np.nan
    return pd.Series(result)


def network(ds):
    """Describe local versus contributing area and connectivity for all outlets."""
    frame = ds[["area", "upstream_area", "has_obs", "downstream"]].to_dataframe()
    frame = frame[["area", "upstream_area", "has_obs", "downstream"]].copy()
    frame["east_m"] = ds.x.to_pandas()
    frame["north_m"] = ds.y.to_pandas()
    frame["headwater"] = ~frame.index.isin(frame.downstream)
    frame["area_bin_km2"] = pd.cut(frame.upstream_area, BINS, labels=LABELS)
    for split in SPLITS:
        code = ds.subset.sel(model=f"routed_{split}").to_pandas()
        training = set(frame.index[frame.has_obs & (code == 1)])
        frame[f"steps_to_{split}_training"] = downstream_steps(frame.downstream.to_dict(), training)
    return frame


def ungauged_check(ds, sites):
    """Compare archived hydrographs in HRU blocks, with no gauge targets or retention operations."""
    days = ds.time.sel(time=slice("1993", "2023"))
    year_start = np.flatnonzero((days.dt.dayofyear == 1).values)
    blocks = []
    for start in range(0, len(sites), 1000):
        piece = sites.iloc[start : start + 1000]
        ungauged = piece[~piece.has_obs]
        block = ungauged[["upstream_area", "headwater", "area_bin_km2"]].copy()
        flows = {}
        for split in SPLITS:
            q = (
                ds.Q_pred_m3s.sel(model=f"routed_{split}", time=slice("1993", "2023"))
                .isel(hru=slice(start, start + len(piece)))
                .transpose("time", "hru")
                .values[:, ~piece.has_obs.values]
            )
            flows[split] = q
            block[f"{split}_missing"] = (~np.isfinite(q)).sum(axis=0)
            block[f"{split}_negative"] = (q < 0).sum(axis=0)
            block[f"{split}_mq"] = q.mean(axis=0, dtype=float)
            block[f"{split}_hq2"] = np.median(np.maximum.reduceat(q, year_start, axis=0), axis=0)
        total = block.random_mq + block.hard_mq
        block["disagreement_pct"] = (
            200 * np.abs(flows["random"] - flows["hard"]).mean(axis=0, dtype=float) / total.where(total > 0)
        )
        blocks.append(block)
    return pd.concat(blocks)
