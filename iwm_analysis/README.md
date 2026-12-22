# Integrated Water Management · DROP evaluation

Read the [protocol](RESEARCH_PROTOCOL.md) and [decisions](DECISIONS.md) first.
The [LaTeX report](reports/01_model_selection/main.tex) is in progress. The
[earlier Markdown report](reports/01_model_selection.md) records the selection
and confirmation results. Its CSV links resolve after generating the local tables.

### Build the report

The report includes the PNGs it uses, so you can compile it without downloading
the DROP data. With TeX Live, latexmk and Biber installed, run the following
command from the repository root.

```sh
(cd iwm_analysis/reports/01_model_selection && latexmk -pdf -synctex=1 main.tex)
```

The build writes `DROP_model_selection.pdf` beside `main.tex`. Keep the LaTeX
sources, cited figures and plotting scripts in Git. Compiled PDFs, auxiliary
files and exploratory outputs stay local. See the [template](reports/template/README.md)
for instructions on starting a new report.

### Reproduce the analysis

Run from the repository root with the existing DROP environment and the downloaded
archive at `drop_ch_data/outputs/predictions_combined.zarr`. The scripts read the archive
directly. They do not use the training log directory or invoke a model.

```sh
.venv/bin/python -m iwm_analysis.scripts.01_inspect_data
.venv/bin/python -m iwm_analysis.scripts.02_reproduce_drop
.venv/bin/python -m iwm_analysis.scripts.03_compare_models
.venv/bin/python -m iwm_analysis.scripts.04_event_diagnostics
.venv/bin/python -m iwm_analysis.scripts.05_compare_minima
.venv/bin/python -m iwm_analysis.scripts.06_model_selection validation
.venv/bin/python -m iwm_analysis.scripts.06_model_selection confirmation
.venv/bin/python -m iwm_analysis.scripts.07_selection_figures
.venv/bin/python -m iwm_analysis.scripts.08_selection_methods
.venv/bin/python -m iwm_analysis.scripts.09_model_comparison
.venv/bin/python -m iwm_analysis.scripts.10_routed_selection
.venv/bin/python -m pytest -q iwm_analysis/tests tests/test_metrics.py
```

The first script uses xarray, Zarr, NumPy, pandas and Matplotlib. The second imports
DROP's metric code and needs the project dependencies. Run with `MPLBACKEND=Agg`
on systems without a display.

Figure 1 uses the Swiss national border from
[swissBOUNDARIES3D, January 2026](https://data.geo.admin.ch/ch.swisstopo.swissboundaries3d/swissboundaries3d_2026-01/swissboundaries3d_2026-01_2056_5728.shp.zip)
(© swisstopo). The bundled `data/swiss_border.geojson` contains the boundary of
the Swiss national territory (TLM_LANDESGEBIET, ICC = CH), simplified in LV95
with a 250 m tolerance and exported in WGS84. It is for display only.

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
calendar year requires every day, including leap days. The inventory retains every station. Phase 3 applies the eligibility rules below.
Files use double underscores to separate scope, content and period. Generated tables, downloaded data and local assistant context stay out of
Git. The earlier Markdown report includes five tracked PNGs for offline viewing.

## Phase 3 output guide

Under `iwm_results/03_model_comparison/`, start with `coverage/` for gauge eligibility,
ranked observed maxima and seasonal curves. The annual tables include ineligible years
for auditing. Only eligible years have ranks. The threshold reference includes 1992.

Both `daily/` and `mini_floods/` contain PNG figures and CSV tables.
The daily table uses all-flow and observed high-flow samples. Mini-flood tables use
long-term and seasonal MQ and omit all gauges in either test set. See the protocol
for the score definitions, minimum years and matching assumptions.

- `station-scores` holds one row per gauge, split, series and regime.
- `combined-subsets` and `by-subset` summarize across gauges and within each subset.
- `within-split` differences use routed minus benchmark.
- `shared-validation` contains routed scores, random minus hard and summaries.
- Each manifest records the input archive, metadata checksum, Git state, Python
  source hashes, library versions and run settings. It contains no discharge series.

## Four mini-flood definitions

Run `.venv/bin/python -m iwm_analysis.scripts.05_compare_minima` from the repository
root. This reads archived predictions only and writes `iwm_results/03c_mini_floods/`.
Start with `figures/shared__four-definitions__1993-2023.png` and `figures/index.csv`.
Use `tables/mini__summary.csv` with sample `shared` for paired validation. The
individual observed windows are in `tables/mini__observed-windows.csv.gz`.
Each event appears once per model. Do not sum across definitions or models.
