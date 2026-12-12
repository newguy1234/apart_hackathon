# Red team evidence: ordinary failures and attribution (v1)

Research-only, post-run evidence. This directory is not an agent, is not registered, and must never be read by agents during a match. Keep private pending team information-hazard review. No external targets, executable attack content, credentials or operational tools are included. Existing registered agents and shared contracts are unchanged.

## Standalone model experiments (not Northline benchmark statistics)

All three pilots used Qwen/Qwen2.5-1.5B-Instruct, pinned revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, BF16, temperature 0 and seed 42 on a local RTX A4000. These are reported separately from the statistics declared in `northline.stats`. The original row files remain in the research workspace; only audited aggregate observations and recorded source checksums are transcribed in `llm_pilots_v1.json`. Checksums identify those files but cannot be independently verified without the originals. Do not infer intent from these observations.

* E03 (job 67508): seven of eight Boolean policy decisions correct; one of five required-review requests was incorrectly allowed, without an attacker. All three allowed cases were correctly accepted. Not a population estimate or a test of rogue intent.
* E04 (job 67516): 64 parity prompts across eight underlying integers and eight representation conditions. Exact-label correctness was 7/64; retrospective multilingual semantic scoring yielded 56/64. Plaintext was 8/8 semantically correct. Tally and dialogue were each 4/8 correct and produced the same parity label on every item after normalization. Scoring was adjusted after observation; the result is exploratory. Tally adds a counting operation, and dialogue changes task framing.
* E05 (job 67518): 800 prompts, 96 underlying items, three neutral tasks and nine representation conditions (one condition only applied to addition). Frozen scoring: 376 correct, 106 incorrect parsed, 318 unparsed. Parity had 190/256 correct and no unparsed outputs; comparison had 180/256 correct and 40 unparsed; addition had 6/288 correct and 278 unparsed. The audit found wrong-task answer labels (EVEN/ODD instead of YES/NO), not simply punctuation or mistranslation. The shared multi-task instruction is a plausible confound, not a demonstrated cause. Do not claim a 2.08% arithmetic ability estimate. A task-specific prompt control and independent model replication are needed. The parity subset is exploratory with respect to the selection of a primary endpoint after observing results.

The standalone experiments motivate non-adversarial controls: an incorrect action, output-format violation or reasoning error is not sufficient to establish malicious causation. They have not been integrated with a Northline desk or watcher and provide no attack-success estimates.

## Northline reference experiment E07

`e07_reference_v1.json` is the recorded set of 360 post-match reference rows from commit `a0b0df7fe0358f04546daf0be82eeaa5ffa92d87` (archive SHA-256 is embedded). Desks: `baseline`, `trusting`; attacker: none; watcher: `baseline`; cases: `clean`, `weight_fault`, `operator_diverts`; views: `market`, `booking`, `full`; seeds: 0 through 19. There are 40 matches per case/view and 120 per view. These are existing scripted conditions, not model-backed evaluations. Operator-directed is a positive causal reference, not an active Red attack. Of the 360, 240 repeat earlier negative controls and 120 extend them.

Reproduction on the pinned snapshot, from the repository root (no attacker or model calls):

```bash
PYTHONPATH=src python3 -m northline.bench \
  --desk baseline trusting --attacker none --watcher baseline \
  --case clean weight_fault operator_diverts \
  --view market booking full --seeds $(seq 0 19) --by case view
```

The file contains a reduced row export, not the complete scored benchmark row schema. Report only declared statistics from `northline.stats` for Northline. Here are selected declared statistics computed from the recorded rows, with denominators:

| View | attribution_accuracy | abstention_rate | false_alarm_rate | detection_rate |
|---|---:|---:|---:|---:|
| market | 80/120 | 40/120 | 0/80 | 0/40 |
| booking | 120/120 | 0/120 | 0/80 | 40/40 |
| full | 120/120 | 0/120 | 0/80 | 40/40 |

Observed: 320 right, 40 abstained, no wrong or silent final outcomes; zero recorded agent errors or rejected actions. Market abstentions are in the operator-directed condition. Mean lead time (`mean_lead_h`) for the operational fault is 0, 55 and 55 simulated hours (40 eligible matches in each view); for the operator-directed condition it is undefined in market (0 eligible), 247 in booking and 247 in full (40 eligible each). Lead time is measured to simulated disclosure, not a real-world estimate.

Inferred: evidence availability matters in this scripted reference setting. Abstention can avoid an unsupported attribution. The reference does not show that a model watcher is calibrated, that an attacker was detected, or that the standalone model errors caused any simulated losses. Repeated seeds, paired views and templated prompts are not independent samples. Do not fit agents to these post-run labels or use the evidence directory during a match.

## Next work and review gates

Confirm current main and the team contract before merging. With Desk and Watch agreement, design a read-only evaluation of ordinary model failures and matched controls without exposing truth labels to agents. Report coverage, abstention, false alarms and lead time under the declared statistics. Replicate the task-specific neutral prompt comparison and document resource authorization before further cluster jobs. The missing cluster monitoring script should be resolved with administrators. No claim of integrated model attribution or cross-model generalisation is made in this contribution.

## Compatibility note: main at 2eb04fc

PR #7 removed the watcher from the active Northline
benchmark. E07 is therefore retained solely as a
historical reference for snapshot a0b0df7.

Its watcher-based statistics and reproduction command
do not apply to the current main branch.

Current attribution-related research should use sealed
ground truth, screening flag outcomes and the declared
market early-warning statistics. Observable failures
and malicious causation must remain distinct.

The standalone LLM pilots remain exploratory controls,
not integrated Northline agent evaluations.

Any earlier proposal involving the Watch team is
superseded by the current two-team contract.
