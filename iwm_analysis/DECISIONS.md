# Integrated Water Management decisions

## 2026-12-16 · Agreed with Noah

| Topic | Decision | Implication |
|---|---|---|
| Model choice | Choose a routed DROP configuration for future retention experiments. | Instant and lumped provide benchmarks. Noah chooses the routed configuration after comparison. |
| Evaluation | Include all gauged HRUs and report training, validation and test separately. Preserve independent assessment. | Keep test performance out of the selection rule. Reproduction of existing aggregate results is separate. |
| Mini-floods | Count whole events above observed mean discharge (MQ) whose peaks stay below HQ2. | A larger flood contributes no mini-flood on either limb. |
| HQ2 | Start with an estimate from daily observations. Later compare with official values. | Keep temporal support and source explicit. The estimator is open. |
| Geography | Include every gauge in the archive, including outside Switzerland. | No cantonal distinctions yet. Aargau (AG) and Zurich (ZH) follow later. |
| Git | Commit and push the previous work on test-model. Start iwm_research/model-evaluation from main. | Previous work is at c861b73. The evaluation starts from 8cc336f. |
| Organization | IWM means Integrated Water Management. Use iwm_analysis and iwm_results. | Prefer Python scripts. Keep DROP code intact. Local AGENTS.md carries context. The protocol and this log belong in Git. |

## Review points

Review the inventory and reproduction before implementing model comparison. Agree on
the selection and confirmation samples, coverage rules, event definitions and decision
criteria before calculating new scores. Review the comparison before detailed analysis.
Record future decisions with date, rationale and affected outputs.

## 2026-12-17 · Comparison

- Require at least 90% valid days per calendar year. Require 5 qualifying years for
  general metrics, 10 for high flows and events, and 20 to estimate daily HQ2.
- Compare all gauges by subset, run paired within-split comparisons and compare routed
  models on common validation stations. Keep test event results for confirmation.
- Include both instant series. Use a colour-vision-friendly palette with text and symbols.
- Use one long-term observed mean and a seasonal mean. For the seasonal curve, first
  calculate centred 31-day means and then average by calendar date over years at each
  gauge. This supersedes the earlier 30-day and individual-year options.
- Use all qualifying observed annual maxima to estimate the discharge with annual
  exceedance probability 0.5. The daily threshold is distinct from instantaneous HQ2.

The protocol records implementation choices for this first comparison. Review event
matching, gaps, threshold sensitivity and metric priorities before choosing a routed run.

## 2026-12-17 · Phase 3B

- Prioritize reproduction of whole medium and high flood hydrographs. The intended
  application is spatial transfer to ungauged outlets within hydrological Switzerland
  under the existing DROP scope. Assess the evidence at small contributing areas.
- Future retention analyses will use thresholds calculated from simulated daily
  discharge. Evaluate observed hydrographs in physical units and separately examine
  how deriving thresholds from each simulation affects event classification.
- During exploration write PNG only. Reserve PDF for publication-ready work.
- After selecting the model, examine dry-year candidates 2003, 2018 and 2022 and
  wet-year candidates 2005 and others within the record. The selection rule for
  additional wet years is open. The current example plots are illustrative.
- The researcher chooses the model after review. Test event data remain reserved.

## 2026-12-17 · Alternative mini-flood boundaries

- Keep all four combinations for now. Compare local minima and MQ crossings under
  long-term and seasonal MQ. Revisit whether to retire MQ crossings after review.
- For local minima, separate every new rise after a fall, however small. Only label
  cycles whose peak is strictly above MQ on the peak day and strictly below HQ2.
  Include the full cycle in hydrograph scoring and only positive excess in excess volume.
- Keep replies concise. Link to PNG files without embedding them in chat.

## 2026-12-17 · Model selection before test event evaluation

- Prepare an internal English research report in Markdown that can later be developed
  into a manuscript. Describe DROP briefly. Defer literature review, final event and
  extractable volume definitions, and dry and wet year comparisons.
- Use only local minima for this report and extend scoring to all eight archived
  discharge series. Label the two multi-year references **annual mean (annual MQ)**
  and **seasonal mean (seasonal MQ)**. Retain earlier exploratory outputs separately.
- [Freeze routed random for confirmation](reports/selection.json). It fits the
  within-network application and has lower whole-cycle error at 7/8 shared validation
  gauges under annual MQ and 6/8 under seasonal MQ. Hard has slightly smaller
  seasonal peak and volume errors and smaller absolute daily HQ2 errors.
- The model and scoring rules are fixed before inspecting new local-minimum test
  results. Previous daily evaluation included test gauges. Use only the selected
  split's test gauges for confirmation and report limitations. Review with Noah
  before starting the detailed study.

## 2026-12-17 · Confirmation and scope

The [report](reports/01_model_selection.md) records confirmation of routed random
after the selection commit e9e6e0f. The 45 eligible test gauges have median
whole-cycle errors of 25.7% (annual MQ) and 26.1% (seasonal MQ). Event count
biases of −21.4% and −20.3% matter for retention estimates. Only four sites
drain at most 25 km². Keep this limitation visible when applying the model.
The local-minimum test results have now been examined. They cannot provide a
fresh independent assessment of future changes to the event definition.

## 2026-12-18 · Spatial terminology

Use **drainage unit (DU)** and **drainage units (DUs)** in scientific writing,
reports, tables and figures, following Section 2.1 of the DROP preprint.
Retain HRU or `hru` where needed for compatibility with DROP code and data.
For example, label a table column “DU ID” while reading the archive's `hru`
coordinate. Both labels refer to the same spatial units in this project.

## 2026-12-21 · Model selection report

Use the [compact LaTeX template](reports/template/main.tex) for the
[new report](reports/01_model_selection/main.tex). The agreed title is
“Model selection for high-flow and water retention analyses using DROP in
hydrological Switzerland”. Aim for 4–5 pages covering the objective, data
and methodology, model comparison and selection, with an abstract and
references. Write the abstract last. Review each section with Noah before
drafting the next. Reserve detailed evaluation and storage estimates for
later work.

## 2026-12-21 · Report presentation

Keep the LaTeX root named `main.tex` and export `DROP_model_selection.pdf`
beside it. Keep the series name in running headers only. Include a map of both
gauge splits, a comparison table and an example of event matching in Data
and methodology. Use British English and the writing guidance in AGENTS.md.
