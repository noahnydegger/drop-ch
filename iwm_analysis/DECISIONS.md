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
