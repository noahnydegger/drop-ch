"""Model selection on archived daily predictions and observed local-minimum cycles."""

import numpy as np
import pandas as pd

from .archive import RESULTS, ROOT, SPLITS
from .comparison import MIN_YEARS, calendar, daily, summarize
from .diagnostics import curves, threshold_audit
from .events import event_scores, minima_events

OUT = RESULTS / "04_model_selection"
REPORTS = ROOT / "iwm_analysis/reports"
LABELS = {"long_term": "annual", "seasonal_31d": "seasonal"}
KEYS = ["hru", "split", "model", "subset", "shared", "regime", "source"]


def windows(obs, sim, events):
    """Score every observed interval, even if the simulation has no corresponding crest."""
    if not len(events.start):
        return {}
    # reduceat takes [start,end) at even positions. Odd positions are intervening gaps.
    bounds = np.column_stack([events.start, events.end]).ravel()

    def totals(values):
        return np.add.reduceat(values, bounds)[::2]

    volume = totals(obs)
    peaks = obs[events.peak]
    return {
        "absolute_error_pct": 100 * totals(np.abs(sim - obs)).sum() / volume.sum(),
        "abs_peak_error_pct": 100 * np.median(np.abs(np.maximum.reduceat(sim, bounds)[::2] / peaks - 1)),
        "abs_volume_error_pct": 100 * np.median(np.abs(totals(sim) / volume - 1)),
        "median_duration_days": np.median(events.end - events.start),
    }


def sample(sites, chosen):
    """Exclude both test sets during selection. Only the locked split defines confirmation."""
    if chosen is None:
        return sites.has_obs & ~sites[list(SPLITS)].eq("test").any(axis=1)
    return sites.has_obs & sites[chosen].eq("test")


def evaluate(sites, observations, runs, chosen=None):
    """Calculate daily and event scores on common valid dates, with a separate threshold audit."""
    rows, audit = [], []
    for hru, site in sites[sample(sites, chosen)].iterrows():
        _, ref = calendar(observations[hru])
        q = ref.loc["1993":]
        obs = q.values
        valid = q.notna().values
        masks = {"daily": valid} if site.years_eval >= MIN_YEARS["all_flows"] else {}
        if site.years_eval >= MIN_YEARS["high_flows"]:
            masks["p98"] = obs >= q.quantile(0.98)
        events = {}
        if site.years_ref >= MIN_YEARS["hq2"] and "p98" in masks:
            bases, hq2 = curves(ref)
            for name, full in bases.items():
                base = full[ref.index.isin(q.index)]
                events[LABELS[name]] = (base, minima_events(obs, base, hq2))
        for (split, model), run in runs.items():
            if chosen and (split, model) != (chosen, "routed"):
                raise ValueError("Confirmation permits only the locked routed series")
            pred = run[hru].astype(float)
            if not pred.index.equals(q.index) or not np.isfinite(pred).all():
                raise ValueError(f"Missing or misaligned predictions at {hru}")
            sim = pred.values
            key = dict(hru=hru, split=split, model=model, subset=site[split], shared=site.shared)
            for regime, mask in masks.items():
                rows.append({**key, "regime": regime, **daily(obs[mask], sim[mask])})
            for regime, (base, observed) in events.items():
                scores = event_scores(obs, sim, base, hq2, observed, detector=minima_events)
                rows.append({**key, "regime": regime, **scores, **windows(obs, sim, observed)})
            if events and site.years_eval >= MIN_YEARS["hq2"]:
                for result in threshold_audit(q, pred, detector=minima_events, classes=("mini",)):
                    regime = LABELS[result.pop("baseline")]
                    source = result.pop("threshold_source")
                    result.pop("flood")
                    audit.append(
                        {
                            **key,
                            "regime": regime,
                            "source": source,
                            **result,
                            "abs_hq2_error_pct": abs(result["hq2_error_pct"]),
                            "abs_mq_error_pct": abs(result["mq_error_pct"]),
                        }
                    )
    return pd.DataFrame(rows), pd.DataFrame(audit)


def summaries(frame):
    """Keep the paired sample separate and report counts of defined metrics."""
    groups = ["subset", "split", "model", "regime"]
    if "source" in frame:
        groups.append("source")
    metrics = [c for c in frame if c not in KEYS]
    samples = pd.concat([frame, frame[frame.shared].assign(subset="shared")], ignore_index=True)
    summary = summarize(samples, groups, metrics)
    return summary[summary["count"] > 0]


def comparisons(frame):
    """Compare gauged validation errors with aligned dates and paired signs."""
    val = frame[frame.subset == "validation"]
    metrics = [
        "absolute_error_pct",
        "abs_peak_error_pct",
        "abs_volume_error_pct",
        "f1",
        "lag_mae_days",
        "duration_mae_days",
        "abs_excess_bias_pct",
        "kge",
        "nse",
        "rmse_m3s",
        "abs_pbias_pct",
    ]
    pairs = []
    for split in SPLITS:
        group = val[val.split == split].set_index(["hru", "regime", "model"])[metrics]
        for model in group.index.unique("model").difference(["routed"]):
            diff = group.xs("routed", level="model") - group.xs(model, level="model")
            pairs.append(diff.assign(contrast=f"{split}_routed_minus_{model}"))
    common = val[val.shared & val.model.eq("routed")].set_index(["hru", "regime", "split"])[metrics]
    pairs.append(
        (common.xs("random", level="split") - common.xs("hard", level="split")).assign(contrast="random_minus_hard")
    )
    deltas = pd.concat(pairs).reset_index()
    summary = summarize(deltas, ["contrast", "regime"], metrics)
    long = deltas.melt(id_vars=["contrast", "regime", "hru"]).dropna()
    long["better"] = np.where(long.variable.isin(["kge", "nse", "f1"]), long.value > 0, long.value < 0)
    wins = long.groupby(["contrast", "regime", "variable"]).better.sum().rename("wins").reset_index()
    return deltas, summary.merge(wins.rename(columns={"variable": "metric"}), on=["contrast", "regime", "metric"])
