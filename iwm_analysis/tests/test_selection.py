"""Regression checks for model selection and the reserved event sample."""

import numpy as np
import pandas as pd

from iwm_analysis.src.diagnostics import observed_windows
from iwm_analysis.src.events import minima_events
from iwm_analysis.src.selection import sample, windows


def test_windows():
    """Match the explicit Phase 3 windows across adjacent cycles and a missing value."""
    obs = np.array([3, 1, 4, 3, 7, 2, 5, np.nan, 4, 1, 3, 1, 4])
    sim = np.arange(len(obs), dtype=float)
    events = minima_events(obs, np.ones_like(obs), 10)
    assert events.start.tolist() == [1, 3, 9]
    frame = pd.DataFrame(observed_windows(obs, sim, events, np.arange(len(obs))))
    scores = windows(obs, sim, events)
    np.testing.assert_allclose(
        scores["absolute_error_pct"], 100 * frame.absolute_error_m3.sum() / frame.observed_volume_m3.sum()
    )
    np.testing.assert_allclose(scores["abs_peak_error_pct"], frame.window_peak_error_pct.abs().median())
    np.testing.assert_allclose(scores["abs_volume_error_pct"], frame.volume_error_pct.abs().median())


def test_sample():
    """Keep both test sets out of selection and allow only the selected test set later."""
    sites = pd.DataFrame(
        {
            "has_obs": [True, True, True, True, False],
            "random": ["validation", "test", "training", "test", "test"],
            "hard": ["validation", "training", "test", "test", "test"],
        }
    )
    assert sample(sites, None).tolist() == [True, False, False, False, False]
    assert sample(sites, "random").tolist() == [False, True, False, True, False]
    assert sample(sites, "hard").tolist() == [False, False, True, True, False]
