"""Hydrograph and network edge cases for Phase 3B."""

import numpy as np
import pandas as pd
import pytest

from iwm_analysis.src.diagnostics import observed_windows, sensitivity, summarize_windows
from iwm_analysis.src.events import detect, match
from iwm_analysis.src.scale import downstream_steps


def test_join_before_classification():
    """A dip cannot turn the shoulders of an HQ2 event into separate mini-floods when joined."""
    q = np.array([0, 2, 0, 4, 0, 0, 0, 2, 0])
    base = np.ones(len(q))
    merged = detect(q, base, 4, bridge=1, min_days=2, high=True)
    assert merged.start.tolist() == [1]
    assert merged.end.tolist() == [4]
    assert merged.volume.tolist() == [4 * 86400]
    assert len(detect(q, base, 4, bridge=1, min_days=2).start) == 0
    base[2] = np.nan
    assert not len(detect(q, base, 4, bridge=2, high=True).start)


def test_lag_filter():
    """A timing constraint can turn a hit into a miss and false alarm."""
    q = np.array([0, 4, 3, 2, 0])
    base = np.ones(len(q))
    obs = detect(q, base, 5)
    sim = detect(q[::-1], base, 5)
    assert match(obs, sim, max_lag=1).shape == (2, 0)
    assert match(obs, sim, max_lag=2).shape == (2, 1)
    variants = list(sensitivity(q, q[::-1], base, 5))
    assert len(variants) == 36
    assert variants[0]["misses"] == variants[0]["false_alarms"] == 1


def test_unmatched_and_shifted_hydrographs():
    """Equal totals can conceal timing errors. A full miss still has an error."""
    q = np.array([0, 4, 2, 0])
    obs = detect(q, np.ones(len(q)), 5)
    for sim, expected in [(q, 0), (q[::-1], 100 * 4 / 6), (q * 0, 100)]:
        frame = pd.DataFrame(observed_windows(q, sim, obs, pd.date_range("2000-01-01", periods=4)))
        stats = summarize_windows(frame.assign(hru=1, split="random", baseline="long_term", flood="mini"))
        assert stats.absolute_error_pct.iloc[0] == pytest.approx(expected)


def test_network():
    """Follow the directed path and exclude the starting gauge itself."""
    links = {1: 2, 2: 3, 3: -1, 4: 2}
    result = downstream_steps(links, {1, 3})
    assert result.loc[1] == result.loc[4] == 2
    assert np.isnan(result.loc[3])
    with pytest.raises(ValueError, match="Loop"):
        downstream_steps({1: 2, 2: 1}, set())


def test_simulated_threshold_cancellation():
    """A constant scale error doubles all thresholds and can preserve perfect event timing."""
    from iwm_analysis.src.diagnostics import threshold_audit

    index = pd.date_range("1993-01-01", "2012-12-31")
    q = pd.Series(1.0, index=index)
    q.loc[(index.month == 1) & (index.day == 5)] = 4.0
    q.loc[(index.month == 6) & (index.day == 5)] = 10.0
    rows = pd.DataFrame(threshold_audit(q, 2 * q))
    result = rows[
        (rows.threshold_source == "simulated") & (rows.baseline == "long_term") & (rows.flood == "mini")
    ].iloc[0]
    assert result.hq2_error_pct == pytest.approx(100.0)
    assert result.f1 == pytest.approx(1.0)
    assert result.excess_bias_pct == pytest.approx(100.0)
