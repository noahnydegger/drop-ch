"""Whole mini-floods detected independently against shared observed thresholds."""

from typing import NamedTuple

import numpy as np

from .comparison import daily, ratio

WINDOW = 31
MIN_DAYS = 28


def rank_maxima(years):
    """Rank one observed daily maximum per eligible year and interpolate at AEP = 0.5."""
    peaks = years.loc[years.eligible, "max_m3s"].sort_values(ascending=False, kind="stable")
    ranks = np.arange(1, len(peaks) + 1)
    probability = ranks / (len(peaks) + 1)
    years.loc[peaks.index, "rank_desc"] = ranks
    years.loc[peaks.index, "annual_exceedance_probability"] = probability
    return float(np.interp(0.5, probability, peaks)) if len(peaks) else np.nan


def climatology(q):
    """Average centred means by month and day so leap years never shift March."""
    smooth = q.rolling(WINDOW, center=True, min_periods=MIN_DAYS).mean()
    grouped = smooth.groupby([q.index.month.rename("month"), q.index.day.rename("day")])
    return grouped.agg(["mean", "count"]).rename(columns={"mean": "seasonal_m3s", "count": "windows"})


def thresholds(q, seasonal):
    """Use identical observed climatological thresholds for all models."""
    values = seasonal.seasonal_m3s.reindex(list(zip(q.index.month, q.index.day, strict=True))).to_numpy()
    return {
        "long_term": np.where(q.notna(), q.mean(), np.nan),
        "seasonal_31d": np.where(q.notna(), values, np.nan),
    }


class Events(NamedTuple):
    """Disjoint daily intervals with exclusive ends, peak days and excess volumes."""

    start: np.ndarray
    end: np.ndarray
    peak: np.ndarray
    volume: np.ndarray
    censored: int


def detect(flow, baseline, hq2, *, min_days=1, bridge=0, high=False):
    """Find complete MQ excursions. Optionally join short valid dips before classifying peaks."""
    valid = np.isfinite(flow) & np.isfinite(baseline)
    above = valid & (flow > baseline)
    edges = np.flatnonzero(np.diff(above, prepend=False, append=False))
    start, end = edges[::2], edges[1::2]
    if bridge and len(start):
        gaps = start[1:] - end[:-1]
        missing = np.r_[0, np.cumsum(~valid)]
        join = (gaps <= bridge) & (missing[start[1:]] == missing[end[:-1]])
        start, end = start[np.r_[True, ~join]], end[np.r_[~join, True]]
    padded = np.r_[False, valid, False]
    complete = padded[start] & padded[end + 1]
    start, end = start[complete], end[complete]
    peaks = np.array([a + flow[a:b].argmax() for a, b in zip(start, end, strict=True)], dtype=int)
    keep = (flow[peaks] >= hq2 if high else flow[peaks] < hq2) & (end - start >= min_days)
    start, end, peaks = start[keep], end[keep], peaks[keep]
    cumulative = np.r_[0.0, np.cumsum(np.where(above, flow - baseline, 0.0), dtype=float)]
    volume = (cumulative[end] - cumulative[start]) * 86400
    return Events(start, end, peaks, volume, int((~complete).sum()))


def minima_events(flow, baseline, hq2, *, min_days=1):
    """Keep complete trough-to-trough cycles whose first peak satisfies MQ < Q < HQ2.

    Each minimum belongs to the following interval. Ignore zero changes when
    finding reversals, but retain every day when computing volumes and duration.
    """
    valid = np.isfinite(flow) & np.isfinite(baseline)
    edges = np.flatnonzero(np.diff(valid, prepend=False, append=False))
    cycles = []
    censored = 0
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        # Indices refer to the day immediately BEFORE each nonzero change.
        changes = a + np.flatnonzero(np.diff(flow[a:b]))
        rising = flow[changes + 1] > flow[changes]
        troughs = changes[1:][~rising[:-1] & rising[1:]]
        peaks = changes[:-1][rising[:-1] & ~rising[1:]] + 1
        # Exactly one crest lies between each pair of successive troughs.
        if len(troughs) < 2:
            censored += len(peaks)
            continue
        interior = peaks[(peaks > troughs[0]) & (peaks < troughs[-1])]
        censored += len(peaks) - len(interior)
        cycles.append(np.stack([troughs[:-1], troughs[1:], interior]))
    start, end, peak = np.concatenate(cycles, axis=1) if cycles else np.empty((3, 0), dtype=int)
    keep = (flow[peak] > baseline[peak]) & (flow[peak] < hq2) & (end - start >= min_days)
    start, end, peak = start[keep], end[keep], peak[keep]
    excess = np.where(valid, np.maximum(flow - baseline, 0), 0)
    total = np.r_[0.0, np.cumsum(excess, dtype=float)]
    return Events(start, end, peak, (total[end] - total[start]) * 86400, censored)


def match(obs, sim, *, max_lag=None):
    """Greedily pair by most overlapping days, then smallest peak lag, then earliest."""
    candidates = []
    j = 0
    for i, (a, b) in enumerate(zip(obs.start, obs.end, strict=True)):
        while j < len(sim.end) and sim.end[j] <= a:
            j += 1
        k = j
        while k < len(sim.start) and sim.start[k] < b:
            overlap = min(b, sim.end[k]) - max(a, sim.start[k])
            lag = abs(sim.peak[k] - obs.peak[i])
            if max_lag is None or lag <= max_lag:
                candidates.append((-overlap, lag, i, k))
            k += 1
    left, right = set(), set()
    pairs = []
    for _, _, i, k in sorted(candidates):
        if i not in left and k not in right:
            pairs.append((i, k))
            left.add(i)
            right.add(k)
    return np.array(pairs, dtype=int).reshape(-1, 2).T


def event_scores(obs, sim, baseline, hq2, observed, *, detector=detect):
    """Summarize all detected events, matched errors and daily fit on observed event days."""
    predicted = detector(sim, baseline, hq2)
    i, j = match(observed, predicted)
    n, m, h = len(observed.start), len(predicted.start), len(i)
    obs_days = np.zeros(len(obs), dtype=bool)
    for a, b in zip(observed.start, observed.end, strict=True):
        obs_days[a:b] = True
    result = daily(obs[obs_days], sim[obs_days]) if obs_days.any() else {"days": 0}
    volume_bias = 100 * (ratio(predicted.volume.sum(), observed.volume.sum()) - 1)
    result.update(
        {
            "exposure_days": np.isfinite(baseline).sum(),
            "observed_events": n,
            "simulated_events": m,
            "observed_per_year": ratio(n * 365.2425, np.isfinite(baseline).sum()),
            "simulated_per_year": ratio(m * 365.2425, np.isfinite(baseline).sum()),
            "count_error": m - n,
            "count_bias_pct": 100 * ratio(m - n, n),
            "observed_censored_runs": observed.censored,
            "simulated_censored_runs": predicted.censored,
            "hits": h,
            "misses": n - h,
            "false_alarms": m - h,
            "precision": ratio(h, m),
            "recall": ratio(h, n),
            "f1": ratio(2 * h, n + m),
            "observed_excess_m3": observed.volume.sum(),
            "simulated_excess_m3": predicted.volume.sum(),
            "excess_bias_pct": volume_bias,
            "abs_excess_bias_pct": abs(volume_bias),
        }
    )
    if h:
        lag = predicted.peak[j] - observed.peak[i]
        peak = sim[predicted.peak[j]] - obs[observed.peak[i]]
        duration = (predicted.end - predicted.start)[j] - (observed.end - observed.start)[i]
        result.update(
            {
                "peak_bias_m3s": peak.mean(),
                "peak_mae_m3s": np.abs(peak).mean(),
                "peak_mean_abs_pct": 100 * np.mean(np.abs(peak) / obs[observed.peak[i]]),
                "lag_mean_days": lag.mean(),
                "lag_mae_days": np.abs(lag).mean(),
                "duration_bias_days": duration.mean(),
                "duration_mae_days": np.abs(duration).mean(),
                "onset_mae_days": np.abs(predicted.start[j] - observed.start[i]).mean(),
            }
        )
    return result
