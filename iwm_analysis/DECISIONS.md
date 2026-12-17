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
