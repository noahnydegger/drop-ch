"""Compare routed hydrographs on observed windows and audit threshold sensitivity."""

import numpy as np
import pandas as pd

from .archive import SPLITS, SUBSETS, gauges
from .comparison import COVERAGE, MIN_YEARS, calendar, ratio
from .events import climatology, detect, match, rank_maxima, thresholds
from .scale import network

LAGS = (1, 3, 5, None)
DURATIONS = (1, 2, 3)
DIPS = (0, 1, 2)
CLASSES = ("mini", "high")


def station_data(ds):
    """Read only routed discharge and delineate samples without using Phase 3 CSVs."""
    sites = network(ds)
    gauged = gauges(ds)
    obs = gauged.Q_obs_m3s.transpose("time", "hru").to_pandas().astype(float)
    eligible = obs.notna().groupby(obs.index.year).mean() >= COVERAGE
    sites["years_ref"] = eligible.sum()
    sites["years_eval"] = eligible.loc[1993:].sum()
    available = (sites.years_ref >= MIN_YEARS["hq2"]) & (sites.years_eval >= MIN_YEARS["high_flows"])
    runs = {}
    for split in SPLITS:
        run = gauged.sel(model=f"routed_{split}")
        sites[split] = run.subset.to_pandas().map(SUBSETS)
        runs[split] = run.Q_pred_m3s.sel(time=slice("1993", "2023")).transpose("time", "hru").to_pandas().astype(float)
    sites["event_screen"] = available & ~sites[list(SPLITS)].eq("test").any(axis=1)
    for split in SPLITS:
        sites[f"{split}_validation"] = sites.event_screen & sites[split].eq("validation")
    sites["shared"] = sites.random_validation & sites.hard_validation
    return sites, obs, runs


def curves(q):
    """Return daily baselines and an empirical two-year daily return level."""
    years, reference = calendar(q)
    if years.eligible.sum() < MIN_YEARS["hq2"]:
        raise ValueError("Insufficient qualifying years for HQ2")
    return thresholds(reference, climatology(reference)), rank_maxima(years)


def observed_windows(obs, sim, events, dates):
    """Score entire observed runs, including misses, with no timing correction."""
    for a, b, p in zip(events.start, events.end, events.peak, strict=True):
        o, s = obs[a:b], sim[a:b]
        diff = s - o
        yield {
            "start": dates[a],
            "end": dates[b - 1],
            "days": b - a,
            "observed_peak_date": dates[p],
            "observed_peak_m3s": obs[p],
            "simulated_window_peak_m3s": s.max(),
            "window_peak_lag_days": int(s.argmax() + a - p),
            "window_peak_error_pct": 100 * ratio(s.max() - obs[p], obs[p]),
            "volume_error_pct": 100 * ratio(diff.sum(), o.sum()),
            "absolute_error_m3": np.abs(diff).sum() * 86400,
            "observed_volume_m3": o.sum() * 86400,
            "squared_error": diff @ diff,
        }


def summarize_windows(frame):
    """Compute separate gauge scores for the two classes and baselines."""
    keys = ["hru", "split", "baseline", "flood"]
    rows = []
    for index, sample in frame.groupby(keys):
        # Per-gauge ratio of sums weights the larger observed events more.
        q = sample.observed_volume_m3.sum()
        rows.append(
            {
                **dict(zip(keys, index, strict=True)),
                "events": len(sample),
                "absolute_error_pct": 100 * sample.absolute_error_m3.sum() / q,
                "rmse_m3s": np.sqrt(sample.squared_error.sum() / sample.days.sum()),
                "abs_peak_error_pct": sample.window_peak_error_pct.abs().median(),
                "peak_bias_pct": sample.window_peak_error_pct.median(),
                "abs_volume_error_pct": sample.volume_error_pct.abs().median(),
                "window_lag_mae_days": sample.window_peak_lag_days.abs().mean(),
            }
        )
    return pd.DataFrame(rows)


def detection_summary(observed, simulated, lag=None):
    """Keep the detection penalty when lag filtering removes poor matches."""
    i, j = match(observed, simulated, max_lag=lag)
    n, m, h = len(observed.peak), len(simulated.peak), len(i)
    return {
        "observed": n,
        "simulated": m,
        "hits": h,
        "misses": n - h,
        "false_alarms": m - h,
        "f1": ratio(2 * h, n + m),
        "lag_mae_days": np.abs(simulated.peak[j] - observed.peak[i]).mean() if h else np.nan,
        "excess_bias_pct": 100 * (ratio(simulated.volume.sum(), observed.volume.sum()) - 1),
    }


def sensitivity(obs, sim, base, hq2, *, detector=detect):
    """Cross duration, interruption and lag choices for medium floods."""
    for bridge in DIPS if detector is detect else (0,):
        options = {"bridge": bridge} if bridge else {}
        for days in DURATIONS:
            observed = detector(obs, base, hq2, min_days=days, **options)
            simulated = detector(sim, base, hq2, min_days=days, **options)
            for lag in LAGS:
                yield {
                    "min_days": days,
                    "bridge_days": bridge,
                    "max_lag_days": lag or "unlimited",
                    **detection_summary(observed, simulated, lag),
                }


def threshold_audit(q, prediction, *, detector=detect, classes=CLASSES):
    """Compare observed and model-derived thresholds on identical dates and years."""
    obs_bases, obs_hq = curves(q)
    sim_bases, sim_hq = curves(prediction.where(q.notna()))
    obs = q.to_numpy()
    sim = prediction.to_numpy()
    for name, base in obs_bases.items():
        own = sim_bases[name]
        for flood in classes:
            options = {"high": True} if flood == "high" else {}
            ref = detector(obs, base, obs_hq, **options)
            for source, mq, hq in [("observed", base, obs_hq), ("simulated", own, sim_hq)]:
                pred = detector(sim, mq, hq, **options)
                yield {
                    "baseline": name,
                    "flood": flood,
                    "threshold_source": source,
                    "obs_hq2_m3s": obs_hq,
                    "sim_hq2_m3s": sim_hq,
                    "hq2_error_pct": 100 * (sim_hq / obs_hq - 1),
                    "mq_error_pct": 100 * (np.nanmean(own) / np.nanmean(base) - 1),
                    **detection_summary(ref, pred),
                }
