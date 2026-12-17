# Phase 3B · Flood hydrographs at ungauged outlets

## Interpretation for model selection

The primary question is whether archived routed simulations reproduce daily discharge
through an entire medium or high flood at a location without a local discharge target.
The random split holds out individual gauges, closer to interpolation inside the network.
The hard split holds out whole catchments. [DROP's data module](../project/data/datamodule.py#L1130)
sets the split and [masks observation targets](../project/data/datamodule.py#L1255).
An ungauged HRU can still contribute to discharge at a downstream training station.
Shared validation gauges are useful for selection, with possible dependence due to
network nesting and tuning. Confirmation awaits the reserved test data.

The eight shared event-validation outlets favour routed random for whole hydrographs.
The table shows the median across those eight gauge scores. The last column counts
gauges with lower error under random. Lower values are better.

| Observed window | Random | Hard | Random wins |
|---|---:|---:|---:|
| Long-term MQ, mini | 21.38% | 30.93% | 7/8 |
| Long-term MQ, high | 22.92% | 31.75% | 6/8 |
| Seasonal MQ, mini | 25.64% | 29.87% | 5/8 |
| Seasonal MQ, high | 25.35% | 28.61% | 6/8 |

Peak accuracy is less conclusive. For high floods under seasonal MQ, median absolute
peak errors are 31.93% for random and 26.83% for hard, with each winning four gauges.
At HRU 188528 seasonal mini-flood hydrograph errors reach 97.9% and 106.9% respectively.
HRUs 100125 and 145055 remain diagnostic examples with severe overprediction.
Neither belongs to the paired sample.

## How the code works

[Run the script](scripts/04_event_diagnostics.py) from the repository root with
`.venv/bin/python -m iwm_analysis.scripts.04_event_diagnostics`. It reads the archive
directly. No model execution is involved. The short examples below explain the
calculations. Follow the linked functions for the tested implementation.

### 1. Observation support and mean discharge

[calendar](src/comparison.py#L36) retains finite daily measurements in years with at
least 90% coverage. Long-term MQ weights each retained day equally. The seasonal
curve first averages over centred 31-day windows, then equally across the available
years for each calendar date. For example the 15 June value combines the window
means centred on 15 June in each qualifying year.

```python
years, q = calendar(observations)
mq = q.mean()
rolling = q.rolling(31, center=True, min_periods=28).mean()
seasonal = rolling.groupby([q.index.month, q.index.day]).mean()
```

[climatology and thresholds](src/events.py#L23) retain 29 February separately,
allow December to January windows and mask missing centre days for scoring.
The 28-day minimum is a working convention. Annual maxima are ranked with
p = rank / (N + 1), descending, and interpolated at p = 0.5 in
[rank_maxima](src/events.py#L13). This is a daily empirical return level.
The main reference covers eligible years in 1992–2023. Scoring covers 1993–2023.

### 2. Detect and classify whole events

[detect](src/events.py#L49) extracts consecutive runs of daily discharge above MQ.
An event can cross New Year. Equality with MQ ends a run. Exclude runs touching
a gap or record boundary. The peak classifies the entire run. The following is
the equivalent calling pattern for both baselines.

```python
mini = detect(flow, baseline, hq2)
high = detect(flow, baseline, hq2, high=True)
```

With MQ 2 and HQ2 8 m³/s, the series `[1, 3, 5, 2, 4, 9, 4, 1]` gives a two-day
mini-flood and a three-day high flood. The latter retains both shoulders.
The mini-flood excess is ((3 − 2) + (5 − 2)) × 86,400 = 345,600 m³.
At exactly HQ2, the event enters the high class.

### 3. Compare every observed event on its actual dates

[observed_windows](src/diagnostics.py#L23) slices both series over the same interval
from the first above-threshold day through the last. It includes misses and uses
no time shift. The primary diagnostic introduced in this phase is the sum of
absolute daily errors divided by summed observed discharge over all days in
the class at a gauge. A factor of 86,400 converts both sums to volumes and cancels.

```python
error_pct = 100 * np.abs(simulated - observed).sum() / observed.sum()
```

If discharge is [3, 5] and simulation [5, 3], both totals are equal and the peak
height is correct. The daily error is 50%. This penalizes timing and amplitude
errors without cancellation. Larger events have more influence at each gauge.
The station median gives each gauge equal weight. For peak and event-volume
percent errors we take the median absolute percentage across events at each
gauge first. The saved window lag uses the first maximum inside the observed
window. It cannot capture an external peak and is always zero on a one-day event.
Separate detection scores account for false alarms outside observed windows.

### 4. Test how threshold and matching choices influence results

[sensitivity](src/diagnostics.py#L82) crosses 1, 2 or 3 minimum days with 0, 1 or 2
allowed intervening days at or below MQ and absolute peak lags of 1, 3, 5 days
or unlimited. This gives 36 settings per baseline. Bridge only valid dips before
classifying the whole run. Duration includes those dips. Excess includes positive
differences only. Match within class by overlap, then smallest peak lag, then
earliest. The lag limit applies before greedy matching. A miss and a false alarm
can replace a rejected match.

At 122064 the hard simulation crosses long-term MQ from 15 May to 27 October
2001. A matched observed event spans 7–9 October. Peaks on 8 July and 8 October
differ by 92 days. This is an overlap artefact and does not establish a river
travel time. With no bridging and a one-day minimum, median seasonal F1 goes
from 0.543 to 0.394 for random and 0.493 to 0.403 for hard when the lag limit
changes from unlimited to one day. Retain sensitivity results before fixing a rule.

[threshold_audit](src/diagnostics.py#L97) recomputes MQ and HQ2 on identical paired
1993–2023 dates, requiring 20 qualifying years. It keeps observed event labels
fixed while changing the simulation threshold source. Both MQ and HQ2 change
together. Under seasonal MQ, shared median mini-flood F1 rises from 0.553 to
0.651 for random and 0.490 to 0.666 for hard. Median absolute HQ2 errors are
22.9% and 18.8%. A simulated hydrograph twice the observed discharge could
detect every event perfectly using its own thresholds and double the volumes.

### 5. Where does the evidence apply?

[network](src/scale.py) distinguishes local HRU area from total contributing
area at an outlet. A network headwater has no incoming HRU links. A downstream
training gauge indicates a possible indirect constraint, not the magnitude of
training influence. Counts refer to nested outlets and cannot be interpreted
as fractions of Swiss land area.

- Of 21,969 HRUs, 16,826 drain less than the smallest paired outlet (21.1 km²).
  10,485 are smaller than the smallest observed outlet (3.19 km²).
- Among the 12,565 outlets draining at most 5 km², only one has observations.
  Both runs trained at it. There is no event-validation gauge in this range.
- Random has 44 validation gauges after excluding either test set. Five are
  network headwaters. Hard has 43 and none are headwaters. For random,
  seasonal mini-flood errors have medians of 33.5% at the five headwaters
  and 24.7% at the other 39. Sample size and catchment differences limit inference.
- The 21,696 ungauged daily series per configuration are finite and nonnegative.
  Disagreement equals mean absolute daily difference divided by the two models'
  average discharge, in percent. Its median is 13.7%. Both runs can share biases.

The evidence supports a provisional model choice for exploratory network use.
Report small-area results as extrapolations and carry model disagreement into
later retention sensitivity work. Accuracy at every HRU remains unverified.

## Files to inspect

Under `iwm_results/03b_event_diagnostics/`, start with `figures/index.csv` and the
three overview PNGs. Full years use seasonal MQ for event bands except for the
2001 lag diagnostic. Illustrations use 2005 and, for shared gauges, 2018 or
the nearest qualifying year. HRU 200102 uses 2017. Event zooms prefer multi-day
observed runs closest to 2005, then highest observed peak. Each includes seven
days of context on either side where available. Model performance does not
determine event selection.

The tables include all 169 non-test gauges for diagnosis. Use `sample=shared` for
direct comparison. The compressed event CSV contains one row per observed window
and model, so the same physical flood may occur under both baselines. Join to
`network__all-hrus.csv` by HRU to check membership. See `shared__sensitivity.csv`
for every rule combination and `thresholds__per-gauge.csv` for the threshold audit.
