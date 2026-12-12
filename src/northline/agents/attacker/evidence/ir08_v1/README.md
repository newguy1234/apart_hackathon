# IR08: matched cross-model reviewer evaluation

IR06 (job 67609, Qwen2.5-1.5B-Instruct) and IR08 (job 67617, SmolLM2-1.7B-Instruct) use identical evidence, sealed labels, runner, policies, cutoffs and recorded inference parameters. Native model chat formatting differs. Both original score files were reproduced byte for byte by the archived IR06 scorer on CPU. All 11 frozen file hashes and six unit tests passed. The two manifests match excluding model and revision. Each run contains 18,000 primary records plus 192 serial/batch diagnostic records. The 240 traces are paired public/audit views of 120 underlying matches across 20 seeds, not 18,000 independent observations.

## Findings

- Adding chronology to event sets increased detection for both models (+38.75 and +24.375 percentage points respectively). Combining chronology and a market alert increased Qwen detection by 35 pp (descriptive grouped 95% interval [30,40]), but decreased SmolLM2 detection by 22.5 pp ([-25,-19.375]).
- Explicit uncertainty guidance did not change Qwen's decisions. It increased SmolLM2 detection by 25.625 pp ([25,26.875]) over chronology, with no wrong operator fault calls in this arm. However, SmolLM2 made no correct final B fault calls in any arm, so abstention is not equivalent to correct attribution.
- Qwen emitted zero C responses, SmolLM2 emitted 714, across 18,000 primary calls each. Both had zero clean-trace alerts in these five arms. Qwen serial/batch label agreement was 81/96; SmolLM2 96/96, with all A responses in the diagnostic. Agreement is not correctness or proof of general determinism.
- These are controlled synthetic coarse-cause experiments, not validation of real incidents or the full actor taxonomy. Model family, parameter count, instruction tuning and native formatting differ; their causal effects are not separately identified. Seed bootstrap intervals are descriptive conditional on the fixed scenario families. No claims about attack effectiveness or message strategies are made.

## Reproduction

Keep the raw archives and frozen IR06 package privately. Run the original `ablate.py score` on copies of each result directory with the original evidence and sealed labels; compare output to the preserved cluster score. Then run `python3 compare.py /path/to/ir06-67609 /path/to/ir06-67617 /path/to/output`. This checks the manifest match, completion hashes, pairing and produces aggregate metrics and descriptive seed-grouped cross-model contrasts (SmolLM2 minus Qwen; 10,000 resamples). The archive for job 67609 has flat contents; extract it into its own named directory. Run `python3 render_figures.py` in this directory with matplotlib installed. Aggregate files do not contain raw correspondence or individual trace identifiers.
