# IWM discharge evaluation protocol

## Research question

Which **routed** DROP configuration best represents the timing and volume of high flows
and mini-floods for future water retention studies? Compare the six available configurations
using archived daily discharge. No training, inference or modifications to routing are part
of this evaluation. The [decision log](DECISIONS.md) distinguishes agreements from proposals.

## 1. Inventory and reproduction

Use the [DROP archive](https://doi.org/10.3929/ethz-c-000808810) and its local
[variable documentation](../drop_ch_data/README.md). Pair daily discharge in m³/s by HRU
identifier and date. Require `has_obs` even when a split code is present. The hard test
region contains 3,098 HRUs, of which 35 have gauges. Retain all 273 gauges in the inventory.

- Check the 1992–2023 calendar, observation gaps, coverage and prediction availability.
  Report the longest gap both including and excluding record boundaries. Keep zero flows.
  For information only, count complete calendar years in 1993–2023. No record-length filter applies.
- Reproduce the six aggregate test medians in [the original KGE figure](../analysis/figures/kge.pdf)
  following [performance.ipynb](../analysis/performance.ipynb). Use 1993–2023, subset 3,
  and the finite gauge scores. The archive lacks the first 365 days of predictions.
- Use [DROP's KGE](../project/utils/metrics.py) on paired daily observations and predictions.
  KGE equals one minus the Euclidean distance from (r, α, β) to (1, 1, 1), with Pearson
  correlation r, standard deviation ratio α and mean ratio β, both simulated over observed.
  Check against the figure at two decimal places.
- For reproduction, use `Q_pred_m3s` for all runs. For instant this series came from
  untrained routing and evaporation networks. The actual instantaneous sum is
  `Q_instant_pred_m3s`. Keep these distinct in subsequent comparisons.

## 2. Model comparison — design to review

Compare routed, instant and lumped within the random and hard splits. No easy outputs
are present. Pair models on identical gauges and dates. Report per-gauge results,
sample sizes, missing or undefined scores, station medians, quartiles and paired differences.
Keep all-station summaries descriptive. Report training, validation and test separately.

| Split | Training | Validation | Test |
|---|---:|---:|---:|
| Random | 163 | 55 | 55 |
| Hard | 179 | 59 | 35 |
| Shared membership in both splits | 103 | 10 | 6 |

The hard test set represents the Rhône. Different test populations prevent direct
ranking by their medians. A proposed direct comparison uses the 10 common validation
gauges with within-split benchmarks for context. Only six gauges are held out for testing
in both configurations. Their representativeness is limited. Original aggregate test
KGE is already known. Reserve new test event results for confirmation after selection.
Avoid using test gauges from either split in a cross-split selection criterion.

Candidate measures include RMSE, MAE, NSE, KGE and components, percentage volume bias,
upper flow quantiles, mini-flood count, peak and timing errors and excess volume.
Report physical units and normalized errors across catchment sizes. Define flow regimes
from observations to compare daily errors on identical dates. Restricting the range can
destabilize NSE and KGE. Report sample size and flag undefined metrics. Review the trade-offs
with Noah before choosing a routed configuration.

## 3. Detailed analysis after selection

Use the same observed station thresholds for both series. Classify the whole event
as a mini-flood only when MQ < peak < HQ2. Exclude the entire event when it reaches
or exceeds HQ2. Derive a daily two-year return level from observed annual maxima
using an agreed method. Later compare with [FOEN flood statistics](https://www.bafu.admin.ch/de/hochwasserstatistik),
checking time resolution, period and station correspondence first.

Proposed first method: detect consecutive days above MQ independently in each series,
flag events truncated by missing data or record boundaries and match events one to one.
Report misses and false alarms alongside matched peak, onset, duration, frequency,
volume and seasonal errors. Positive peak lag means late simulation, in whole days.
For daily means in m³/s, excess volume in m³ is 86,400 times the sum of max(Q − MQ, 0)
over event days. Physical diversion limits and ecological requirements would constrain
how much could be stored.

Later examine spatial patterns including AG and ZH, seasonal performance and low flows.
Consider low-flow duration, deficit volume, low quantiles and annual seven-day minima.
Use findings to guide a separate discussion of possible adaptations.

## Open before new evaluation

- Selection criteria, geographic representativeness and independent confirmation sample.
- Evaluation and threshold reference periods, minimum coverage, treatment of incomplete
  years, annual block definition, daily HQ2 estimator and uncertainty.
- Separate high-flow definition, event separation, matching tolerance, split or merged
  events, ties and gaps. Test with synthetic hydrographs before use.
