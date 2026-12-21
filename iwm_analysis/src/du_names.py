"""Water-body labels for the gauged DUs illustrated in the selection report."""

import sqlite3

from .archive import ROOT

# Where Gewaessern is missing, use the name of a verified adjacent reach.
# The Inn DU at the edge of the model domain has no downstream neighbour.
ADJACENT = {191309: 119800, 188528: 121316, 198084: 176749, 200102: 185049}


def water_bodies(ids):
    """Read DROP names, checking the direction of each fallback link."""
    path = ROOT / "drop_ch_data/hrus.gpkg"
    with sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True) as db:
        rows = db.execute("SELECT EZGNR, Gewaessern, downstream FROM hrus").fetchall()
    reaches = {key: (name, downstream) for key, name, downstream in rows}
    labels = {}
    for du in ids:
        name, downstream = reaches[du]
        if du in ADJACENT:
            neighbour = ADJACENT[du]
            adjacent_name, outlet = reaches[neighbour]
            if name not in (None, "-", "") or not (downstream == str(neighbour) or outlet == str(du)):
                raise ValueError(f"Check the water-body reference for DU {du}")
            name = adjacent_name
        if name in (None, "-", ""):
            raise ValueError(f"Missing water-body name for DU {du}")
        labels[du] = name
    return labels
