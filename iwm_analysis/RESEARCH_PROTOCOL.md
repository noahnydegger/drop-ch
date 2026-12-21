# IWM discharge evaluation protocol

## Research question

Which **routed** DROP configuration best represents the timing and volume of high flows
and mini-floods for future water retention studies? Compare the six available configurations
using archived daily discharge. No training, inference or modifications to routing are part
of this evaluation. The [decision log](DECISIONS.md) distinguishes agreements from proposals.

## Spatial terminology

Use **drainage unit (DU)** in prose, tables and figures. Preserve existing DROP
identifiers such as `hru` in code and when documenting the exact data schema.

## 1. Inventory and reproduction

Use the [DROP archive](https://doi.org/10.3929/ethz-c-000808810) and its local
[variable documentation](../drop_ch_data/README.md). Pair daily discharge in m³/s by DU
identifier and date. Require `has_obs` even when a split code is present. The hard test
region contains 3,098 DUs, of which 35 have gauges. Retain all 273 gauges in the inventory.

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

## 2. Preliminary model comparison

### Archive and splits

The [2025 preprint](https://doi.org/10.22541/au.176410929.91946608/v1) includes a third
split, CS-E, testing on Limmat and Birs. Figure 4 reports median KGE of 0.48 for lumped
and 0.71 for routed. The [current README](../README.md#experiments) and
[2026 archive](https://doi.org/10.3929/ethz-c-000808810) cover random and hard.
Commit [4059e9b](https://github.com/bask0/drop-ch/commit/4059e9b) removed easy from
the launch scripts. The reason for changing the paper's design is undocumented in
these sources. Retain the preprint values as historical context only.

| Split | Training | Validation | Test |
|---|---:|---:|---:|
| Random | 163 | 55 | 55 |
| Hard | 179 | 59 | 35 |
| Shared membership in both | 103 | 10 | 6 |

Compare four series per split. Routed and lumped use Q_pred_m3s. Both instant series
come from the same runoff model in each split. Instant sum uses Q_instant_pred_m3s
and accumulates runoff with no travel delay. Instant paper uses Q_pred_m3s as in
the reproduction above. Differences between trained routed and instant models
can also reflect differences in learned runoff.

1. Summarize station scores for all eligible gauges and separately by subset.
2. Subtract each benchmark from routed within split at each gauge.
3. Subtract routed hard from routed random at the same shared validation gauges.
   Use this small paired sample to inform selection. A difference of medians can
   differ from the median paired difference. Never rank splits by unrelated test sets.

### Samples and thresholds

Require 329 valid observed days in a regular calendar year and 330 in a leap year
(≥90%). Pair on valid days only. Predictions are complete across the scoring period.
No interpolation of discharge. Eligibility counts need not be consecutive.

| Purpose | Years considered | Minimum qualifying years |
|---|---|---:|
| General daily fit | 1993–2023 | 5 |
| High-flow days and events | 1993–2023 | 10 |
| Daily HQ2 needed for mini-floods | 1992–2023 | 20 |

For high flows use observed discharge at or above the 98th percentile of valid evaluation
days per gauge. Include all ties. This follows DROP's upper 2% concept with a percentile
threshold in place of a fixed rank count. For reference thresholds use all qualifying
observations including 1992. Rank the annual maxima of daily mean discharge from largest
to smallest. Use [Weibull plotting positions](https://pubs.usgs.gov/of/1998/0626/report.pdf#page=20),
p = rank / (N + 1), with one rank per year and linear interpolation in probability at
p = 0.5. This empirical daily HQ2 equals the median annual maximum. A qualifying
incomplete year can miss its true maximum. Compare with official peak-based values later.

Use the same observed thresholds for simulations. Long-term MQ weights each eligible
observed day equally. For seasonal MQ, calculate centred means using 15 days either
side of each date, including the centre. Require 28 valid observations out of 31
(applying the 90% convention locally). Windows span calendar years. Average the
available window means for each month and day, weighting years equally. Keep 29 February
separate and report contributing window counts. This is a retrospective diagnostic.

### Screening events before selection

Withhold gauges belonging to **either** test set from preliminary event scoring. Detect
runs separately in observations and simulations on the same valid days. A run consists
of consecutive days strictly above MQ. A day at or below MQ separates events. Keep a
run only if its entire peak is below daily HQ2. Exclude runs touching gaps or analysis
boundaries. Allow year crossings. The first day wins a tied peak.

Match overlapping intervals one to one, greedily taking largest overlaps first,
breaking ties by smallest absolute peak lag and then chronological order. No lag
cutoff. This can match widely separated peaks in long events. Misses and false
alarms enter detection and volume statistics. Peak, timing and duration errors
use matched events only. Matching can select different events for different models.
The exact matching and window completeness rules are working choices for review.

### Reading the tables

Daily fit includes RMSE, MAE (m³/s), RMSE divided by the observed sample mean, NSE,
KGE and its components. Differences and signed errors use simulated minus observed.
PBIAS equals 100 times the difference in total discharge divided by the observed total.
For mini-floods, daily scores use all observed event days. Narrow flow ranges can make
NSE or KGE unstable. Undefined scores stay empty.

Detection F1 = 2 hits / (observed count + simulated count). Rates use valid exposure
days divided by 365.2425. Positive lag means late. Each event's excess volume in m³
is 86,400 times the sum of daily discharge above the baseline in m³/s. Excess bias
compares the two complete catalogues, including unmatched events. It measures an
opportunity for storage subject to ecological, diversion and capacity constraints.
All summaries give gauges equal weight. Size counts rows and count counts defined
values. Absolute bias takes the magnitude at each gauge before summarizing.

## 3B. Whole-event diagnostics

Use [the Phase 3B methods and findings](PHASE_3B.md) for the paired routed comparison,
sensitivity to event rules and evidence available for ungauged DUs. Include complete
observed hydrographs between threshold crossings even when the simulation misses an
event. Evaluate large and medium events separately. Run the simulated-threshold
comparison alongside the physical discharge diagnostics.

## 4. After model selection

Preserve test event results for independent confirmation after fixing the model and
evaluation rules. Report area and headwater representation before interpreting results
at small outlets. Compare 2003, 2018 and 2022 with 2005 and other wet years selected
using a reproducible criterion still to be agreed. Check local conditions before grouping
sites by year. Further work includes AG and ZH, low-flow duration, deficit volume, low
quantiles and annual seven-day minima. Retention experiments require a separate decision.

## Alternative mini-flood definition · Phase 3C

[Local minima](src/events.py#L49) separate daily discharge cycles independently of
MQ. A fall followed by any rise confirms a local minimum. Ignore zero changes when
finding reversals. Use the last day of a flat minimum and the first day of a flat
maximum. Use a half-open daily interval from the starting minimum up to but excluding
the next minimum. The latter belongs to the following cycle, so no day is counted
twice. Only cycles between two confirmed minima within a continuous record qualify.

For example, 4, 3, 5, 4, 6, 3, 4 m³/s gives two complete cycles with peaks 5 and 6.
For MQ 3.5 and HQ2 6, only the first qualifies. Its scored days are 3 and 5 m³/s.
The 4 m³/s minimum begins the second cycle. Excess for the first cycle is
(5 − 3.5) × 86,400 = 129,600 m³.

Require MQ on the peak date < peak discharge < daily HQ2. Never label ordinary
or larger events in this comparison. Compute excess using each day's MQ and clamp
negative differences to zero. The original MQ-crossing method remains unchanged.
It can combine multiple peaks, or exclude an entire long excursion reaching HQ2.
Splitting such a run into local cycles can retain smaller peaks within it.

[The comparison](scripts/05_compare_minima.py) repeats Phase 3B on the same routed
series and gauges. Use all observed cycle days for the absolute hydrograph error
and matched events only for peak timing. Different methods change the evaluated
days and opportunities for overlap. Compare models within one definition.
For local minima, test the same peak lags and minimum durations without bridging
any dips. Durations of one and two days as lower bounds yield identical results
because a confirmed cycle spans at least two days. The separate threshold audit
recomputes both models' thresholds on paired 1993–2023 dates.

Plots use the Phase 3B gauges and years. For each zoom select the highest observed
seasonal mini-flood peak in the year closest to 2005, preferring cycles of at least
three days. Plot all four definitions on the same timeline. Dates in the event
table refer to the first and last included days, and unlabelled intervals may
include incomplete or out-of-range events.

## Model selection and confirmation · 17 December 2026

[Script 06](scripts/06_model_selection.py) supersedes the earlier exploratory comparisons
for selection. Use annual MQ (one mean over all eligible reference days) and seasonal MQ
(the calendar-date mean of centred 31-day means). Only score local-minimum cycles.
Retain the Phase 3C coverage, detection, matching and observed-window definitions.

Exclude the union of test gauges during selection. Compare routed to each benchmark
on the same validation gauges within each split. Compare routed splits on the common
eligible validation gauges only. Primary error is 100 times summed absolute daily
discharge error divided by summed observed discharge across all observed mini-flood
days per gauge. Count strict wins and report median paired differences separately by
baseline. Use daily fit, observed P98 days, peaks, volumes, timing, detection and a
paired-period simulated-threshold audit for context. Keep training descriptive.

The [selection record](reports/selection.json) fixes the candidate and confirmation
scope. Evaluate its own test gauges only, with unchanged filters and metrics. This
is a spatial check of the selected run. Daily test metrics were previously available.
Do not tune on the confirmation results. Carry uncertainties forward to detailed work.
