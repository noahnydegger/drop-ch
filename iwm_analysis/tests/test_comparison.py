"""Numerical checks for the archived model comparison."""

import numpy as np
import pandas as pd
import pytest

from iwm_analysis.src.comparison import calendar, daily
from iwm_analysis.src.events import climatology, detect, event_scores, match, rank_maxima, thresholds


def test_calendar():
    """A leap year requires 330 valid days and a regular year requires 329."""
    q = pd.Series(1.0, index=pd.date_range("1999-01-01", "2000-12-31"))
    q.iloc[:36] = np.nan
    q.iloc[-37:] = np.nan
    years, clean = calendar(q)
    assert years.eligible.tolist() == [True, False]
    assert clean.loc["2000"].isna().all()
    q.iloc[-1] = 1
    assert calendar(q)[0].eligible.all()


def test_hq2():
    """Interpolate between the middle peaks, skipping ineligible years."""
    years = pd.DataFrame({"max_m3s": [8, 4, 100, 10, 2], "eligible": [True, True, False, True, True]})
    assert rank_maxima(years) == 6
    assert years.loc[3, "annual_exceedance_probability"] == pytest.approx(0.2)
    assert np.isnan(years.loc[2, "rank_desc"])


def test_seasonal():
    """One seasonal value per calendar date with correct leap day and year boundaries."""
    q = pd.Series(0.0, index=pd.date_range("1999-01-01", "2001-12-31"))
    q.loc["2000-03-16"] = 31
    q.loc["1999-12-31"] = 31
    table = climatology(q)
    assert table.loc[(2, 29), "seasonal_m3s"] == 0
    assert table.loc[(1, 1), "seasonal_m3s"] == pytest.approx(0.5)
    assert table.loc[(3, 1), "seasonal_m3s"] == pytest.approx(1 / 3)
    baselines = thresholds(q, table)
    march = (q.index.month == 3) & (q.index.day == 1)
    np.testing.assert_allclose(baselines["seasonal_31d"][march], 1 / 3)
    np.testing.assert_allclose(baselines["long_term"], q.mean())


def test_daily():
    """Verify absolute units, sign convention and undefined efficiency."""
    q = np.arange(1.0, 5.0)
    assert daily(q, q)["kge"] == pytest.approx(1)
    assert daily(q, q)["nse"] == pytest.approx(1)
    assert daily(q, 2 * q)["pbias_pct"] == pytest.approx(100)
    assert daily(q, q + 1)["volume_error_m3"] == pytest.approx(4 * 86400)
    assert np.isnan(daily(q * 0, q)["nse"])


def test_whole_events_and_gaps():
    """Ignore both limbs of larger floods and exclude runs truncated by unknown days."""
    obs = np.array([3, 1, 2, 4, 2, 1, 2, 3, 1, 2, np.nan, 3, 1, 3])
    event = detect(obs, np.ones(len(obs)), 4)
    assert event.start.tolist() == [6]
    assert event.end.tolist() == [8]
    assert event.volume.tolist() == [3 * 86400]
    assert event.censored == 4


def test_matching():
    """A split event gives one hit, one false alarm and a positive late peak."""
    obs = np.array([0, 0, 3, 2, 2, 2, 0, 0])
    sim = np.array([0, 0, 2, 3, 0, 2, 0, 0])
    baseline = np.ones(len(obs))
    observed = detect(obs, baseline, 4)
    scores = event_scores(obs, sim, baseline, 4, observed)
    assert scores["lag_mean_days"] == 1
    assert scores["false_alarms"] == 1
    assert scores["hits"] == 1
    assert scores["f1"] == pytest.approx(2 / 3)
    assert scores["duration_bias_days"] == -2
    assert match(observed, detect(obs * 0, baseline, 4)).shape == (2, 0)
    assert event_scores(obs, obs, baseline, 4, observed)["excess_bias_pct"] == 0


def test_missing_events():
    """No detections count as misses, while lag and precision are undefined."""
    baseline = np.ones(5)
    obs = np.array([0, 3, 1, 3, 0])
    scores = event_scores(obs, obs * 0, baseline, 5, detect(obs, baseline, 5))
    assert scores["misses"] == 2
    assert scores["f1"] == 0
    assert np.isnan(scores["precision"])
    assert "lag_mean_days" not in scores


def test_paired_comparisons():
    """Join by gauge, keep the correct difference direction and isolate shared validation."""
    from iwm_analysis.src.comparison import SERIES, paired

    rows = []
    for i in [1, 2]:
        for split in ["random", "hard"]:
            for model in SERIES:
                rows.append(
                    {
                        "hru": i,
                        "split": split,
                        "regime": "all_flows",
                        "model": model,
                        "subset": "validation" if i == 1 else "training",
                        "shared_validation": i == 1,
                        "score": i + (split == "random") * 2 + (model == "routed"),
                    }
                )
    within, cross = paired(pd.DataFrame(rows).sample(frac=1, random_state=1), ["score"])
    assert len(within) == 12
    assert (within.score == 1).all()
    assert cross.hru.tolist() == [1]
    assert cross.score.tolist() == [2]
