"""Synthetic checks for individual daily rise and recession cycles."""

import numpy as np
import pytest

from iwm_analysis.src.events import minima_events


def test_separate_peaks_never_reach_mq():
    """Split consecutive small rises even if intervening minima exceed MQ."""
    flow = np.array([4.0, 3.0, 5.0, 4.0, 4.01, 3.0, 4.0])
    events = minima_events(flow, np.full_like(flow, 2.0), 6)
    assert events.start.tolist() == [1, 3]
    assert events.peak.tolist() == [2, 4]
    assert events.end.tolist() == [3, 5]
    assert events.volume.sum() == pytest.approx((flow[1:5] - 2).sum() * 86400)


def test_plateaus_and_positive_excess():
    """Use the last minimum and first peak day even with a changing seasonal MQ."""
    flow = np.array([4, 1, 1, 5, 5, 3, 1, 1, 4])
    base = np.array([2, 2, 2, 4, 6, 2, 2, 2, 2])
    events = minima_events(flow, base, 7)
    assert events.start.tolist() == [2]
    assert events.peak.tolist() == [3]
    assert events.end.tolist() == [7]
    assert events.volume.tolist() == [2 * 86400]
    base[3] = 5
    assert not len(minima_events(flow, base, 7).peak)


def test_bounds_and_missing_data():
    """Reject threshold ties and incomplete cycles without connecting across gaps."""
    flow = np.array([4, 1, 2, 1, 8, 1, 6, 1, 5, 1, 4], dtype=float)
    base = np.full_like(flow, 2.0)
    assert minima_events(flow, base, 8).peak.tolist() == [6, 8]
    base[7] = np.nan
    assert not len(minima_events(flow, base, 8).peak)
    base[7] = 2
    flow[7] = np.nan
    assert not len(minima_events(flow, base, 8).peak)


@pytest.mark.parametrize("data", [[1], [1, 1, 1], [1, 2, 3], [1, 3, 1], [np.nan, np.nan]])
def test_no_complete_cycles(data):
    """Require confirmed local minima on both sides of the peak."""
    assert not len(minima_events(np.array(data), np.ones(len(data)), 6).peak)
