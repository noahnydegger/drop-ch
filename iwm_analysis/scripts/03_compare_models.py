"""Compare archived simulations on the same observed days at each gauge."""

import numpy as np
import pandas as pd
import xarray as xr

from iwm_analysis.src.archive import ARCHIVE, RESULTS, gauges, write_manifest
from iwm_analysis.src.comparison import COVERAGE, MIN_YEARS, SERIES, calendar, daily, load_runs, write_tables
from iwm_analysis.src.events import MIN_DAYS, WINDOW, climatology, detect, event_scores, rank_maxima, thresholds
from iwm_analysis.src.figures import benchmarks, seasonal_example, shared_scores

OUT = RESULTS / "03_model_comparison"
PERIOD = ["1993-01-01", "2023-12-31"]


def evaluate(ds):
    """Keep all gauges in coverage outputs and apply eligibility by metric family."""
    runs, labels = load_runs(ds.sel(time=slice(*PERIOD)))
    observed = ds.Q_obs_m3s.transpose("time", "hru").to_pandas().astype(float)
    annual, inventory, scores = [], [], []
    seasonal_tables, events = [], []
    for hru, membership in labels.iterrows():
        years, reference = calendar(observed[hru])
        hq2 = rank_maxima(years)
        annual.append(years.rename_axis("year").reset_index().assign(hru=hru))
        q = reference.loc[PERIOD[0] : PERIOD[1]]
        n = int(years.loc[1993:, "eligible"].sum())
        n_ref = int(years.eligible.sum())
        eligible = n_ref >= MIN_YEARS["hq2"]
        screen = eligible and n >= MIN_YEARS["high_flows"] and "test" not in membership.values
        shared = bool((membership == "validation").all())
        record = {
            "hru": hru,
            **membership.to_dict(),
            "shared_validation": shared,
            "valid_years": n,
            "eligible_all_flows": n >= MIN_YEARS["all_flows"],
            "eligible_high_flows": n >= MIN_YEARS["high_flows"],
            "reference_years": n_ref,
            "eligible_hq2": eligible,
            "event_screen": screen,
            "long_term_mq_m3s": reference.mean(),
            "daily_hq2_m3s": hq2 if eligible else np.nan,
        }
        inventory.append(record)
        seasonal = climatology(reference)
        seasonal_tables.append(seasonal.reset_index().assign(hru=hru))
        if n < MIN_YEARS["all_flows"]:
            continue
        valid = q.notna().to_numpy()
        obs = q.to_numpy()
        event_inputs = {}
        if screen:
            for name, full in thresholds(reference, seasonal).items():
                baseline = full[reference.index.isin(q.index)]
                event_inputs[name] = (baseline, detect(obs, baseline, hq2))
        masks = {"all_flows": valid}
        if n >= MIN_YEARS["high_flows"]:
            threshold = np.nanquantile(obs, 0.98)
            record["obs_p98_m3s"] = threshold
            masks["high_flows"] = obs >= threshold
        for (split, model), data in runs.items():
            sim = data[hru].to_numpy(dtype=float)
            keys = {
                "hru": hru,
                "split": split,
                "subset": membership[split],
                "model": model,
                "shared_validation": shared,
            }
            for regime, mask in masks.items():
                scores.append({**keys, "regime": regime, **daily(obs[mask], sim[mask])})
            for name, (baseline, observed_events) in event_inputs.items():
                metrics = event_scores(obs, sim, baseline, hq2, observed_events)
                events.append({**keys, "regime": name, **metrics})
    return (
        pd.concat(annual),
        pd.DataFrame(inventory),
        pd.DataFrame(scores),
        pd.concat(seasonal_tables),
        pd.DataFrame(events),
    )


def main():
    """Write Phase 3 scores, paired contrasts and input metadata."""
    with xr.open_zarr(ARCHIVE, chunks=None) as ds:
        annual, stations, daily_scores, seasonal, events = evaluate(gauges(ds))
    coverage = OUT / "coverage"
    coverage.mkdir(parents=True, exist_ok=True)
    annual.loc[annual.year >= 1993].to_csv(coverage / "observed__calendar-years__1993-2023.csv", index=False)
    annual.to_csv(coverage / "observed__annual-maxima-ranks__1992-2023.csv", index=False)
    seasonal.to_csv(coverage / "all-gauges__seasonal-mq-31d__1992-2023.csv", index=False)
    seasonal.loc[seasonal.hru.isin(stations.loc[stations.event_screen, "hru"])].to_csv(
        coverage / "screening-gauges__seasonal-mq-31d__1992-2023.csv", index=False
    )
    stations.to_csv(coverage / "all-gauges__eligibility__1993-2023.csv", index=False)
    for name, frame in [("daily", daily_scores), ("mini_floods", events)]:
        write_tables(frame, OUT / name / "tables")
        figures = OUT / name / "figures"
        for regime in frame.regime.unique():
            benchmarks(frame, figures, regime)
        shared_scores(frame, figures, name == "mini_floods")
    seasonal_example(seasonal, stations, coverage)
    write_manifest(
        OUT,
        period=PERIOD,
        coverage=COVERAGE,
        minimum_years=MIN_YEARS,
        series=SERIES,
        threshold_period=["1992-01-01", "2023-12-31"],
        hq2="Observed daily annual maxima, descending Weibull ranks, linear interpolation at AEP 0.5",
        baselines=["long-term observed mean", "centred rolling means averaged by month and day"],
        window_days=WINDOW,
        minimum_window_days=MIN_DAYS,
        mini_floods="Strict exceedances below HQ2, exclude censored runs. Greedy overlap then absolute peak lag.",
        event_sample="Exclude test gauges from either split",
        high_flows="Q_obs >= eligible daily observed 98th percentile, inclusive of ties",
    )
    print(stations.filter(like="eligible_").sum())
    print(daily_scores.groupby(["regime", "split", "model"]).kge.median())


if __name__ == "__main__":
    main()
