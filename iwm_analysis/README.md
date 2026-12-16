# Integrated Water Management · DROP evaluation

Read the [protocol](RESEARCH_PROTOCOL.md) and [decisions](DECISIONS.md) first.
Only the inventory and KGE reproduction are implemented.

Run from the repository root with the existing DROP environment and the downloaded
archive at `drop_ch_data/outputs/predictions_combined.zarr`. The scripts read the archive
directly. They do not use the training log directory or invoke a model.

```sh
.venv/bin/python -m iwm_analysis.scripts.01_inspect_data
.venv/bin/python -m iwm_analysis.scripts.02_reproduce_drop
.venv/bin/python -m pytest -q iwm_analysis/tests tests/test_metrics.py
```

The first script uses xarray, Zarr, NumPy, pandas and Matplotlib. The second imports
DROP's metric code and needs the project dependencies. Run with `MPLBACKEND=Agg`
on systems without a display.

## Local outputs

Rerunning a script replaces its named results under `iwm_results/`. Each phase writes
a manifest with input metadata hash, code revision, working tree status, source hashes,
library versions and settings. The metadata hash does not verify individual Zarr chunks.

| Directory | Contents |
|---|---|
| 01_data_quality/tables | Station inventory and coverage by HRU, configuration and discharge variable |
| 01_data_quality/maps | Observation coverage and routed split assignments |
| 02_reproduction/tables | Original and reproduced median test KGE, sample sizes and agreement |
| 02_reproduction/figures | KGE by split with reference marks |

Coordinates locate the gauged HRU centroid in LV95 metres. Lake, dam and agricultural
attributes describe that HRU only. Upstream area covers the contributing catchment.
Observation statistics use all finite values in the archive. For 1993–2023 a complete
calendar year requires every day, including leap days. No station has been excluded.
Files use double underscores to separate scope, content and period. Generated results,
downloaded data and local assistant context stay out of Git.
