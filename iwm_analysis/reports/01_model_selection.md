# Selecting a DROP model for water retention studies in hydrological Switzerland

**Integrated Water Management** · Research decision report · 17 December 2026

Daily discharge, 1993–2023 · 273 gauged outlets · 21,969 hydrological response units (HRUs)

## Decision in brief

**Use routed random as the baseline for detailed analysis.** The intended application requires daily flow through a connected river network, including outlets without a local discharge record. The random split most closely represents this use case. It also reproduces the shape and magnitude of observed mini-floods more closely than routed hard at most gauges where both models can be compared fairly.

| Observed event definition | Routed random | Routed hard | Median paired difference [middle 50%] | Lower error with random |
|:--|--:|--:|--:|--:|
| Annual MQ | **24.1%** | 32.0% | −7.09 [−9.65, −2.90] pp | 7 of 8 |
| Seasonal MQ | **26.3%** | 30.8% | −4.76 [−7.60, +0.01] pp | 6 of 8 |

*Whole-cycle absolute error on shared validation gauges. The two model columns are medians. The difference is calculated at each gauge first, in percentage points (pp). Both definitions use local minima.*

![Annual and seasonal paired differences in whole-cycle error at all eight shared gauges](figures/01_shared-validation__paired-hydrograph-error.png)

**Figure 1. Where the choice changes.** Negative values favour random. At HRU 101258, random reduces error by about 21 percentage points under both definitions. Hard performs better at HRU 198084. The smallest shared catchment, HRU 119455, gives almost identical results. A relative win can still mean poor absolute performance. At HRU 188528 annual errors reach 113.6% for random and 127.6% for hard.

**What remains uncertain.** Hard has a small advantage for seasonal peak and volume errors. In a separate check of routed random at 45 test gauges, event counts are about one fifth too low. Only four of these gauges drain 25 km² or less. The evidence supports comparative network studies. Quantitative claims about water available for diversion at individual small outlets require further checks.

---

## 1 · What the archive allows us to compare

DROP uses a long short-term memory network (LSTM) to estimate local runoff. The routed model moves water through connected HRUs over time. This provides the network structure needed to investigate how future upstream interventions affect downstream discharge. The present comparison evaluates archived flows only. It contains no diversion, storage or release experiment.

The [DROP archive](https://doi.org/10.3929/ethz-c-000808810) provides three fitted configurations per split and four discharge series. No easy-split predictions are available. The two instant outputs share the same fitted runoff model.

| Series | How discharge is obtained | Role in selection |
|:--|:--|:--|
| **Routed** | HRU runoff with learned river-network transport | Candidate for retention studies |
| **Instant sum** | Simultaneous accumulation of upstream runoff, `Q_instant_pred_m3s` | Benchmark without travel delay |
| **Instant paper** | Archived `Q_pred_m3s` from the instant fit with untrained routing and evaporation networks | Reproduces the historical scoring convention |
| **Lumped** | LSTM using catchment-aggregated inputs | Independent outlet benchmark |

The routed and instant runs can learn different runoff responses. Their differences cannot be attributed solely to travel time. A benchmark can outperform a routed model on individual metrics while lacking the learned network transport needed for the intended application.

### Spatial design and selection safeguards

Random withholds individual stations within the existing network. Hard reserves whole catchments for testing. Random therefore better reflects estimation between monitored locations. The hard split helps assess sensitivity to a different spatial training design.

| Split | Training | Validation | Test | Daily validation used | P98 validation used | Mini-flood validation used |
|:--|--:|--:|--:|--:|--:|--:|
| Random | 163 | 55 | 55 | 46 | 46 | 44 |
| Hard | 179 | 59 | 35 | 46 | 46 | 43 |

1. **Within each split**, compare all four discharge series on identical gauges and dates. Exclude the 84 gauges in either test set before applying record-length filters. Of 189 remaining gauges, 169 qualify for event analysis, including training gauges retained for descriptive tables only.
2. **Between splits**, compare routed models at the eight event-eligible gauges held out for validation in both splits. Ten gauges share validation membership before filtering. The broader validation groups differ geographically, even where their sizes coincide.
3. **After fixing the choice**, evaluate only routed random on its own test gauges. The [selection record](selection.json) and scoring code were committed at `e9e6e0f` before evaluating reserved local-minimum test events. Earlier work had already examined daily test scores. This check addresses spatial transfer over the same historical period.

Validation data also informed the original model tuning. Nested catchments share upstream flows, so eight paired gauges do not constitute eight independent experiments. Quartile ranges describe variation between stations.

## 2 · Defining and scoring a mini-flood

### Reference discharge at each gauge

Use calendar years with at least 90% valid daily means, equivalent to 329 days in a regular year and 330 in a leap year. Retain zeros and leave gaps unfilled. The observed reference spans 1992–2023. Archived predictions support scoring from 1993 through 2023. Require five eligible scoring years for daily fit, ten for high flows and events, and twenty eligible reference years for HQ₂.

**Annual mean (annual MQ).** Pool all valid days $D$ from eligible reference years. Each gauge has one fixed value for the whole record. Every retained day carries equal weight.

$$
MQ_{\mathrm{annual}}=\frac{1}{|D|}\sum_{t\in D}Q_t. \tag{1}
$$

**Seasonal mean (seasonal MQ).** Calculate the centred 31-day mean for each date in each year, then average those means across years by calendar month and day $d$. For example, the 15 June threshold uses means centred on 15 June in all years with sufficient observations.

$$
M_{y,d}=\operatorname{mean}_{k=-15,\ldots,15}Q_{t(y,d)+k},
\qquad MQ_{\mathrm{seasonal}}(d)=\operatorname{mean}_{y}M_{y,d}. \tag{2}
$$

Each window needs at least 28 valid days and may span New Year. Keep 29 February separate. Both references describe the entire record and apply identically to every model in the main comparison.

**Daily HQ₂.** Take the maximum daily mean discharge of each eligible year. Rank these maxima in descending order and interpolate at annual exceedance probability $p=0.5$, using $p_m=m/(N+1)$ for rank $m$ among $N$ years. This yields the empirical median annual maximum and estimates a two-year return level for daily means. Instantaneous design floods can be higher.

### Event boundaries and peak classification

A fall followed by any rise establishes a local minimum. A cycle starts on that minimum and ends immediately before the next confirmed minimum. The boundary day belongs to the next cycle. Flat troughs use the last day and flat peaks use the first. Discard incomplete cycles at gaps and record edges. No smoothing or prominence filter is applied to discharge.

Classify a complete cycle by its peak on day $p$ using each baseline separately.

$$
MQ(p)<Q_p<HQ_2. \tag{3}
$$

The peak alone determines eligibility. All days in a qualifying cycle contribute to hydrograph error, including days below MQ. Small fluctuations can split a flood into multiple cycles. Counts therefore describe daily flow cycles and may differ from counts of independent storms.

![Full year and detailed July comparison of the two routed hydrographs with classified observed cycles](figures/02_shared-validation__119455__year-and-july-cycles__2013.png)

**Figure 2. How the baseline changes classification.** The shaded period in the full year appears below at daily resolution. Coloured bars mark observed cycles and diamonds mark peak days. At HRU 119455, six July peaks exceed annual MQ. The peaks on 15 and 17 July fall below seasonal MQ, leaving four. Both routed models also miss much of the September peak visible in the upper panel. This example illustrates the rule and its limitations.

### What counts as a good simulation?

**Primary criterion.** For each station $g$, sum absolute daily errors over the union $W_g$ of observed mini-flood windows. Divide by total observed discharge on those days. Here $O$ and $S$ denote observed and simulated discharge in m³/s.

$$
E_g=100\,\frac{\sum_{t\in W_g}|S_t-O_t|}{\sum_{t\in W_g} O_t}. \tag{4}
$$

An error of 25% means that summed absolute daily discrepancies equal one quarter of the observed volume in these windows. Positive and negative errors cannot cancel. Larger events carry greater weight within a station. Every gauge has equal weight in the reported median. Simulations receive no timing correction, and missed events remain in the score.

| Diagnostic | Calculation and interpretation |
|:--|:--|
| Peak and volume | Compare maxima and total volumes on each fixed observed window. Take the median absolute percentage error within each gauge, then across gauges. |
| Event detection | Detect cycles independently. Match overlapping intervals one to one, taking the longest overlap first, then smallest absolute peak lag and earliest pair. No lag limit. F1 = twice the number of matches divided by the sum of both event counts. |
| Timing and duration | Mean absolute differences in peak day and cycle length, in days, for matched pairs only. Misses and false alarms enter F1. |
| Frequency and excess | Count all qualifying events per 365.2425 valid days. For each catalogue sum positive daily excess above MQ over its qualifying cycles and multiply by 86,400 to obtain m³. Bias is 100 × (simulated / observed − 1). |
| Daily fit | RMSE in m³/s, Nash–Sutcliffe efficiency (NSE), Kling–Gupta efficiency (KGE) and discharge bias. Higher efficiencies and smaller absolute bias are better. |

Excess volume describes the flow above a reference. Environmental requirements, diversion capacity, storage availability and downstream obligations still have to be specified before estimating extractable water.

---

## 3 · Validation against instant and lumped benchmarks

### Daily discharge and high flows

High-flow days are those at or above each station’s observed 98th percentile (P98) of eligible evaluation days, including ties. This tests discharge on observed high-flow dates even when the model misses a peak. The statistics below are medians across the 46 eligible validation gauges in each split.

| Split and series | Daily KGE | Daily NSE | RMSE (m³/s) | Bias | P98 KGE | P98 NSE | P98 RMSE (m³/s) | P98 bias |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| **Random · Routed** | **0.756** | 0.786 | 2.50 | −6.3% | **0.503** | −0.246 | 10.36 | −19.4% |
| Random · Instant sum | 0.706 | 0.760 | 2.46 | −6.2% | 0.411 | −0.576 | 9.09 | −23.7% |
| Random · Instant paper | 0.670 | 0.690 | 2.60 | −6.3% | 0.383 | −0.934 | 10.96 | −29.8% |
| Random · Lumped | 0.618 | 0.667 | 2.95 | −15.1% | 0.389 | −1.029 | 12.01 | −34.9% |
| **Hard · Routed** | **0.745** | 0.701 | 5.15 | +3.4% | **0.365** | −0.551 | 15.02 | −14.0% |
| Hard · Instant sum | 0.715 | 0.719 | 5.78 | −2.3% | 0.278 | −1.035 | 16.21 | −12.6% |
| Hard · Instant paper | 0.730 | 0.704 | 5.58 | −2.3% | 0.332 | −1.309 | 16.45 | −16.0% |
| Hard · Lumped | 0.704 | 0.603 | 6.06 | −8.1% | −0.043 | −2.483 | 19.69 | −14.3% |

**High flows remain difficult.** Routed has the highest median KGE in each split. Instant sum has lower median random-split RMSE on both samples. All eight P98 median NSE values are negative. On this restricted sample the reference is the mean of just the high-flow days, and the smaller discharge range can make NSE particularly sensitive to timing and magnitude errors.

At the **eight shared gauges**, P98 KGE favours random at six sites (median 0.291 versus 0.231). Median P98 NSE favours hard (−1.142 versus −1.421). These mixed results limit claims about extreme flows.

### Whole-cycle performance

![Median and interquartile range of errors by model and baseline within each split](figures/03_validation__mini-flood-errors__all-series.png)

**Figure 3. Absolute error across complete observed cycles.** Symbols give station medians and lines span the 25th to 75th percentiles. Random and hard use different stations. The separation between models is small relative to the spread across gauges.

| Routed minus benchmark | Annual median Δ | Routed lower | Seasonal median Δ | Routed lower |
|:--|--:|--:|--:|--:|
| Random · Instant sum | −1.9 pp | 32/44 | −2.4 pp | 32/44 |
| Random · Instant paper | −3.9 pp | 35/44 | −3.7 pp | 36/44 |
| Random · Lumped | −5.0 pp | 31/44 | −5.0 pp | 34/44 |
| Hard · Instant sum | +1.1 pp | 18/43 | +1.0 pp | 19/43 |
| Hard · Instant paper | +1.3 pp | 20/43 | +0.9 pp | 20/43 |
| Hard · Lumped | −0.4 pp | 22/43 | −0.3 pp | 24/43 |

The random-split advantage over instant sum is modest but consistent across the two baselines. Within the hard split, both instant series outperform routed at a majority of gauges. Learned routing alone does not guarantee higher accuracy.

### Peaks, event frequency and timing

Each cell gives **annual MQ / seasonal MQ**. Peak and volume errors use observed windows, while timing and duration errors use matched events. Count bias covers the complete catalogues. All entries are gauge medians.

| Split and series | Peak error (%) | Volume error (%) | Count bias (%) | F1 | Absolute lag (days) | Duration error (days) |
|:--|--:|--:|--:|--:|--:|--:|
| **Random · Routed** | 22.3 / 23.4 | 18.4 / 20.2 | −12.6 / −13.0 | 0.806 / 0.755 | 0.59 / 0.66 | 1.91 / 2.06 |
| Random · Instant sum | 24.8 / 25.3 | 19.5 / 19.7 | −7.5 / −7.3 | 0.780 / 0.710 | 0.66 / 0.77 | 1.93 / 2.19 |
| Random · Instant paper | 27.3 / 27.0 | 19.6 / 20.1 | −22.9 / −23.0 | 0.744 / 0.673 | 0.90 / 0.99 | 2.32 / 2.55 |
| Random · Lumped | 29.7 / 30.1 | 23.5 / 24.0 | −16.3 / −15.9 | 0.773 / 0.722 | 0.67 / 0.73 | 1.96 / 2.21 |
| **Hard · Routed** | 22.9 / 23.2 | 21.0 / 21.7 | −12.6 / −11.7 | 0.736 / 0.657 | 0.96 / 1.33 | 2.48 / 3.27 |
| Hard · Instant sum | 22.1 / 23.9 | 17.5 / 19.4 | −2.6 / +10.0 | 0.765 / 0.685 | 0.93 / 1.13 | 2.25 / 2.74 |
| Hard · Instant paper | 22.9 / 23.9 | 19.2 / 19.8 | −24.3 / −19.1 | 0.732 / 0.660 | 1.10 / 1.32 | 3.27 / 3.78 |
| Hard · Lumped | 28.1 / 28.8 | 20.9 / 21.9 | −11.0 / −6.1 | 0.739 / 0.665 | 0.88 / 1.11 | 2.37 / 2.77 |

**Where hard has an advantage.** On the eight shared gauges, seasonal peak errors are 26.7% for hard and 27.4% for random. Seasonal volume errors are 22.6% and 23.2%, respectively. Annual peak errors favour random (20.1% versus 25.9%), as do annual volume errors (16.1% versus 25.5%). We give the complete hydrograph greater weight because future diversion depends on the discharge trajectory throughout a cycle.

## 4 · Can the model set its own thresholds?

For ungauged HRUs, observed MQ and HQ₂ are unavailable. Recompute both thresholds from each simulation using the same observed-valid dates in 1993–2023. Compare those simulated catalogues with observed events. For a fair comparison, also recompute the observed thresholds on this paired period and require at least 20 eligible years. The changed reference can slightly alter F1 relative to Section 3.

![Gauge median F1 under observed and model-derived thresholds for both definitions and all eight series](figures/04_validation__threshold-source-and-f1__all-series.png)

**Figure 4. Event identification under the intended application.** Each line connects two medians for the same model and stations. Routed random reaches F1 of 0.818 under annual MQ and 0.810 under seasonal MQ using simulated thresholds on 44 validation gauges. The corresponding observed-threshold scores are 0.807 and 0.756.

On the eight shared gauges, model-derived seasonal F1 is nearly equal (random 0.747, hard 0.744). The median absolute error of simulated daily HQ₂ favours hard (18.8% versus 22.9%). A model that underpredicts flow may also estimate a lower threshold. This can improve event agreement while leaving a substantial discharge error.

---

## 5 · Confirmation at withheld gauges

The evaluation used the selected configuration **routed random** with the same protocol. Of its 55 test gauges, 54 qualify for daily scores, 52 for P98 days, 45 for mini-floods and 44 for the paired-period threshold comparison. These quantities describe the selected configuration without re-ranking the models.

| Test sample | KGE | NSE | RMSE (m³/s) | Discharge bias |
|:--|--:|--:|--:|--:|
| All eligible days | 0.752 | 0.756 | 2.48 | −9.7% |
| Observed P98 days | 0.398 | −0.407 | 10.34 | −12.8% |

| Mini-flood diagnostic | Annual MQ | Seasonal MQ |
|:--|--:|--:|
| **Whole-cycle error [middle 50%]** | **25.7% [22.0, 34.3]** | **26.1% [21.3, 34.3]** |
| Peak error / total volume error | 20.9% / 19.0% | 23.4% / 19.0% |
| Observed / simulated events per year | 29.6 / 23.6 | 31.5 / 25.2 |
| Event count bias | −21.4% | −20.3% |
| Precision / recall | 0.897 / 0.709 | 0.888 / 0.697 |
| Detection F1 | 0.766 | 0.735 |
| Mean absolute peak lag / duration error (days) | 0.64 / 2.03 | 0.72 / 2.18 |
| Excess volume bias | −18.7% | −21.4% |

The typical hydrograph error is close to the random validation result. **Missed events and underestimated excess volumes are the main concern for retention studies.** Timing errors below one day are averages of integer daily differences for matched events. They give no evidence of subdaily accuracy. Counts, rates and biases are summarized separately at each station.

With simulated thresholds on the 44 paired records, annual and seasonal F1 rise from 0.765 to 0.799 and from 0.749 to 0.779. Excess volume bias remains negative at −12.7% and −13.6%. Median simulated daily HQ₂ bias is −13.4%, with median absolute error of 18.0%. These biases should be examined before interpreting estimates of retention potential.

## 6 · How far can the result be transferred?

![Locations of the 45 event test gauges and annual whole-cycle error versus upstream drainage area](figures/05_confirmation__gauge-map-and-catchment-area__routed-random.png)

**Figure 5. Scale of the direct evidence.** The map uses HRU centroids in Swiss LV95 coordinates. Grey points show the network. The right panel uses logarithmic axes. Upstream area includes the entire contributing catchment. The two largest errors occur at HRUs 192624 and 161199, showing that large errors also occur well above the smallest catchment sizes.

| Upstream area | Test gauges | Annual MQ error | Seasonal MQ error |
|:--|--:|--:|--:|
| Up to 25 km² | 4 | 37.7% | 38.3% |
| Above 25 km² | 41 | 23.8% | 24.9% |

The four smallest test catchments have larger median errors. Their number is too small to estimate a reliable correction by area. The smallest test catchment eligible for events drains 7.21 km². **13,896 of 21,969 outlets (63.3%)** drain less. Even the smallest gauged outlet in the full archive drains 3.19 km², exceeding the contributing area of 10,485 outlets. These percentages describe nested outlets. They cannot be interpreted as shares of Swiss land area.

Of 21,696 ungauged HRUs, 20,513 (94.5%) have a downstream training gauge under random and 17,453 (80.4%) under hard. A downstream target can constrain aggregate upstream runoff, but errors from different tributaries can cancel. It cannot establish accuracy at each source.

**Decision for the next phase.** Carry routed random forward for comparative analysis across the existing network. Keep both MQ references and flag outlets below the tested area range. Treat local event frequencies and excess volumes as uncertain, especially at small outlets. The next study should investigate the undercount and low volume estimates before translating simulated flows into water available for use.

---

## Technical notes and reproducibility

For paired days, with correlation $r$, standard deviations $\sigma$ and means $\mu$, the efficiency calculations are

$$
\mathrm{RMSE}=\sqrt{\frac{1}{n}\sum_t(S_t-O_t)^2},\quad
\mathrm{NSE}=1-\frac{\sum_t(S_t-O_t)^2}{\sum_t(O_t-\mu_O)^2}. \tag{5}
$$

$$
\mathrm{KGE}=1-\sqrt{(r-1)^2+(\sigma_S/\sigma_O-1)^2+(\mu_S/\mu_O-1)^2}. \tag{6}
$$

Undefined ratios are omitted from summaries. Each CSV summary reports the number of defined scores. The archive contains daily discharge in m³/s. All plots use PNG format.

| Reproduction step | Source or result |
|:--|:--|
| Discharge series and daily metrics | [Series mapping and calculations](../src/comparison.py) |
| MQ, HQ₂, cycles and matching | [Event methods](../src/events.py) |
| Observed windows and threshold sensitivity | [Scoring code](../src/selection.py) and [threshold comparison](../src/diagnostics.py) |
| Validation evidence | [Station scores](../../iwm_results/04_model_selection/validation/tables/performance__per-gauge.csv) · [paired differences](../../iwm_results/04_model_selection/validation/tables/paired__summary.csv) · [thresholds](../../iwm_results/04_model_selection/validation/tables/thresholds__summary.csv) |
| Confirmation evidence | [Station scores](../../iwm_results/04_model_selection/confirmation/tables/performance__per-gauge.csv) · [thresholds](../../iwm_results/04_model_selection/confirmation/tables/thresholds__summary.csv) |
| Spatial support | [Network table](../../iwm_results/04_model_selection/validation/tables/network__coverage.csv) |
| Provenance | [Validation manifest](../../iwm_results/04_model_selection/validation/manifest.json) · [confirmation manifest](../../iwm_results/04_model_selection/confirmation/manifest.json) |

Run from the repository root with the local DROP archive available. The [evaluation](../scripts/06_model_selection.py) and [figures](../scripts/07_selection_figures.py) read existing predictions. No training or model inference is required.

```sh
.venv/bin/python -m iwm_analysis.scripts.06_model_selection validation
.venv/bin/python -m iwm_analysis.scripts.06_model_selection confirmation
.venv/bin/python -m iwm_analysis.scripts.07_selection_figures
```
