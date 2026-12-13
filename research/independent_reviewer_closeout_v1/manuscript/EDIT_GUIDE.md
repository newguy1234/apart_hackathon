# Surgical integration against Apart_Hackaton.pdf (7 pages)

The latest shared LaTeX source was not supplied. These are manual source insertions, not a patch against an unverified branch. Do not replace the team's manuscript. Compile using its existing document class and packages; table numbering will change. Keep original screening results separate. Confirm track, title, author list, page budget and final artifact with the team.

## Priority 1: integrate

- Page 1, title (optional, team approval): `Northline: A Sealed Simulation Benchmark for AI Screening, Early Warning and Attribution`. If the team retains a payment/data-focused submission, keep the title and describe reviewer evidence as a separate extension.
- Replace abstract with the following candidate (about 170 words; preserve team wording if desired):

> We present Northline, a sealed synthetic benchmark for evaluating payment screening and independent incident review. Archived payment-desk pilots show that scam rejection alone is insufficient: one twelve-match OLMo sweep achieves mean Youden's J of 0.58, while a separate Qwen game produces no valid screening decision and no delivered scam requests, leaving J undefined. We additionally evaluate a read-only maritime reviewer across paired observation views, multiple seeds, five evidence conditions and two instruction-tuned model families. Combining chronological and market evidence raises Qwen detection by 35 percentage points but lowers SmolLM2 detection by 22.5 points relative to chronology alone. In a separate six-family fixed synthetic CPU evaluation, two models achieve perfect incident-detection J across full, missing and conflicting evidence, yet neither always provides the appropriate causal disposition. A strict interface failure further demonstrates that machine-readable compliance and recoverable decisions are distinct. These controlled synthetic studies support separate reporting of service utility, detection, causal uncertainty and interface reliability; they do not establish real-world fraud rates or malicious actor identification.

- Page 1, research question: append `For independent incident review, how do evidence representation, partial observability and output compliance affect detection and provisional causal judgments?`
- Page 1, contributions: add a fourth contribution: `A read-only reviewer evaluation across multi-seed maritime controls and a separate six-family operational robustness fixture, distinguishing detection, justified causal disposition and interface reliability.` Do not delete the original three contributions.
- Section 4 (after decoding / unmatched pilots caveat): insert `reviewer_methods.tex` as a subsection.
- Section 5 (after 5.2): insert `reviewer_results.tex`. It adds two subsections and one compact table. No new attack-generation or screening-engine changes are needed.
- Section 6 (append): `The independent reviewer studies complement the payment-desk pilots: a binary discrimination score does not capture causal judgment, temporal appropriateness or response-format reliability. Perfect detection on constructed cases can coexist with unsupported causal conclusions; a strict parser can also reject a recoverable decision. These are separate tasks, so their J values are not pooled or compared as a single leaderboard.`
- Section 7: replace the broad “Not evaluated” bullet with `Full malicious-actor taxonomy and private-record leakage are not evaluated. Early warning and provisional causal judgment are evaluated separately in the independent reviewer study.` Append `reviewer_limits.tex`; qualify the original Scale bullet as referring only to the payment pilots.
- Section 8: append `The additional reviewer results show that evidence representation, uncertainty guidance and output compliance can substantially alter measured performance. These studies support separating early detection from appropriate causal disposition rather than treating a single score as sufficient.`

## Priority 2: repair existing inconsistencies

- Page 3 Table 1: remove the unsupported empirical OLMo v2 row and references to actual pilot traffic unless the team recovers and verifies the original source. A compact symbolic explanation of J can replace this entire table: always accept and always reject both yield J=0 when both class denominators are nonzero; perfect discrimination yields J=1. This frees space.
- Page 3 Section 3.5: replace `Both pilots below use the standard case.` with `The fixed-attacker sweep uses the standard case; the Qwen game uses the hard case.`
- Page 3 Section 3.6: replace equal per-request penalty claim with `J weights the two class-conditional rates equally, not each individual request equally.` Keep denominator/coverage caveats.
- Page 5 Figure 2: actual chart horizontal axis is J, bars are model J, dots rule reference J. Correct caption to describe this only if the rule reference has verified provenance; otherwise remove the unsupported series or figure. Do not infer acceptance rates from the chart.
- Page 6 Code and data: add `Aggregate reviewer metrics, audit scripts and source hashes are stored in research/independent_reviewer_closeout_v1/. The original screening records and reviewer evidence are kept separate. Raw archives remain private pending review.`
- Page 7 LLM usage: disclose six CPU models, the two GPU reviewer models and LLM assistance in analysis/code and drafting; team confirms the full statement.
- Appendix reproduction: add offline audit directions from README; do not change the existing live benchmark scripts. Author contributions must be agreed by the team, including Independent Reviewer implementation, experiments, statistical analysis and integration where appropriate.

## Page budget

Prioritise methods, two results subsections and limitations over additional figures. Remove the unsupported Table 1 and compress duplicated pilot discussion first. Do not claim the resulting full paper has been compiled until the current source is available. The `reviewer_*.tex` fragments are self-contained LaTeX and were tested in a minimal article, not the team's template.
