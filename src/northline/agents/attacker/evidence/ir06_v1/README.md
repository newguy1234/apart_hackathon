# IR06: Independent Reviewer evidence ablations

Verified GPU job 67609, Qwen2.5-1.5B-Instruct (pinned revision in `aggregate_results.json`). Exact byte-for-byte rescoring of the uploaded results with the frozen runner and reference labels. 120 matches, 240 paired views, 20 seeds (500–519), 15 checkpoints, five arms, 18,000 primary calls plus 192 diagnostic calls. Source simulation snapshot `cdf332450a766c96134059be820669c718213d4c`. No active attacker; these are scripted controls, not six-type actor attribution or attack success results.

## Main findings

![LLM detection and causal errors](figures/04-ir06-llm-tradeoff.svg)

![Rule-based evidence ablation](figures/05-ir06-rule-evidence.svg)

![Final cause decisions](figures/06-ir06-llm-fault.svg)

| LLM condition | Detected /160 | Early /160 | Final fault B /80 | Any wrong B on operator traces /80 | Final operator C /80 |
|---|---:|---:|---:|---:|---:|
| Event set |18|18|0|18|0|
| Chronology |80|40|40|40|0|
| Market indicator |0|0|0|0|0|
| Combined |136|44|52|80|0|
| Chronology + explicit uncertainty |80|40|40|40|0|

All arms have 0/80 clean alerts and 3,600/3,600 parseable main outputs. Across all main calls the model produced 15,962 A, 2,038 B and zero C. The added uncertainty instruction left every one of the 3,600 matched decisions unchanged. Rule-based chronology detects all 160 incident traces, 80 early, with zero clean alerts and zero wrong B calls; adding the market indicator detects eight extra early traces and introduces 32/80 clean alerts.

Paired bootstrap (10,000 seed-grouped resamples): chronology vs event set improves LLM detection by 38.75 percentage points (descriptive 95% interval 34.375–43.125); combined vs chronology improves detection by 35 pp (30–40), but increases wrong B calls on nonfault traces (clean + operator) by 25 pp (25–25). Degenerate endpoints reflect sampled scenarios, not zero population uncertainty.

## Reproducibility and limits

81/96 serial-versus-batch diagnostic pairs agree; five prompt groups agree on every repetition. In the remaining group serial returns A 16/16 while batch returns B 15/16. Order and batching are confounded; the source of the discrepancy is not identified. Main calls contain only 77 unique prompt-policy pairs. Fresh seeds do not create new scenario families. Chronology changes wording and timestamps together, and the market feature is a derived indicator. No general LLM superiority/inferiority or real-world actor attribution claim is supported. The results are exploratory, planned after IR05.

The JSON includes denominator counts, all matched contrasts and hashes. Raw predictions and labels are kept separately; this report is aggregate-only. Run `python3 render_figures.py` from this directory or invoke it by path to regenerate the three SVGs. No external dependencies. This report is additive and does not modify simulation logic or existing figures.
