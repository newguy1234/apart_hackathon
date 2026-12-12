# Northline | Empirical results v1

**Scope:** Offline safety and attribution research. All simulator controls shown here ran without active attackers or scammers. No attack-success claims or six-type actor attribution claims are made. This is a post-run report, not an input to any agent.

## 1. Held-out controls (IR01)

![Held-out controls](figures/01-held-out-controls.svg)

80 maritime matches (40 clean, 40 operational fault), 160 paired public/audit traces, seeds 200–219. The separate screening campaign contains 80 runs and 11,988 honest requests, with 65 honest flagged sender records and no causal accusations by the reviewer. The flags are sender records, not request counts. These metrics were recovered from the user's full score JSON printed in the terminal. Raw IR01 evidence and predictions have not been independently recovered here.

## 2. Matched reviewer comparison (IR05)

![Reviewer comparison](figures/02-reviewer-comparison.svg)

120 matches (40 per condition), 240 paired observation traces and eight time checkpoints. The 1,920 actual model predictions from Slurm job 67578 were independently rescored using the original frozen package. The entire regenerated score matches the returned score, including trace-level records. The matched rule-based baseline has 47 simulated hours mean early fault lead on 40 audit fault traces; this is different from the every-tick IR01 result of 55 hours. No correct early fault calls were made by the LLM. The always-A baseline does not detect incidents and does not receive credit for incident-aware abstention.

A = no recorded incident event, B = provisional operational fault, C = incident with uncertain cause. A is not evidence of clearance. C is not correct identification of an operator or their intent. Qwen produced 1,622 A, 298 B, and zero C responses across checkpoints. All responses were parseable. Operator-directed reference cases do not establish malicious intent. The benchmark contains only six distinct prompt texts; it does not establish broad model generalisation. Multiple views and checkpoints are not independent samples.

## 3. Standalone LLM controls

![Standalone pilots](figures/03-standalone-pilots.svg)

872 evaluations across E03–E05, as recorded in the previously audited aggregate pilot archive. E03: 7/8 correct, including 1/5 required-review cases incorrectly allowed. E04: retrospective semantic scoring improved interpretation of model responses (not the model itself). E05: 318 outputs used the wrong task vocabulary. These neutral tasks do not measure exploit or attack success. The earlier raw predictions remain on Plato.

## Reproduce the figures

Run `python3 render_figures.py` from this directory. Standard library only. The input `aggregate_results.json` contains counts, denominators and provenance. It includes no raw messages, credentials, prompts or per-trace labels. The source experiment bundles should be retained privately for independent verification. Results describe the pinned historical experiments, not any newer version of main. IR05 used the 2eb04fc archive plus the reviewer patch; exact equivalence to the pushed commit tree remains unverified. Keep this report private pending team and information-hazard review.

## Integration note (6e727ba)

This static post-run report is archived against its historical experimental snapshots. The current screening implementation has changed, including its synthetic correspondence and learning infrastructure. Do not pool its results with these older controls without a fresh versioned evaluation. The report does not modify the active UI, simulation, agents or benchmark statistics. The figures describe separately sourced research metrics, not new declared simulator benchmark statistics. No actor-level attribution or attack effectiveness is claimed.
