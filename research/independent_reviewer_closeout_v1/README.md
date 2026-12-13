# Northline independent reviewer closeout v1

Additive research-only contribution. No existing source, agent, simulator, model configuration, or manuscript file is changed. The latest manuscript source was not available; manual surgical insertions are in `manuscript/EDIT_GUIDE.md`. Keep this directory private until team approval and information-hazard review. No raw predictions, prompts, correspondence or model weights are included.

## Evidence status

- IR05: 1,920 primary records; 720 method/trace records reproduced by independent audit.
- IR06 and IR08: 18,000 primary records and 192 serial/batch diagnostic records each; temporal audit rechecked completion hashes, input/runner bindings, checkpoint coverage and recorded trace dispositions. GPU confidence contrasts are copied from the archived scores; the temporal audit does not independently regenerate the original GPU bootstrap.
- Six-family CPU study: 3,360 records; 2,800 valid, 560 strict-invalid (Phi); all 24 metric blocks, 24 intervals and 12 paired contrasts reproduced.
- Total 41,664 archived prediction records (41,280 primary, 384 diagnostics). The broader 42,536 programme total includes 872 earlier exploratory records not re-audited here. Neither total is an independent incident sample size.
- All seven internal dataset-draft checksums matched; this is not an independent label review or competition-ready dataset certification.
- Original screening desk results are separate team evidence, not re-scored by this package. Six-family maritime GPU replication remains incomplete. Phi leading-letter analysis and temporal joint metric are post-hoc.

## Files

`evidence/cpu_metrics.csv`, `evidence/gpu_metrics.csv`: compact count and metric tables. JSONs preserve aggregate audit output, archived GPU scores, provenance, source archive digests and ledger. The IR05 JSON omits prompt-level groups; no prompts or individual responses are included. `audit/` contains the three previously reviewed read-only audit scripts. They require the private original archives, not included here. Hash checks establish internal consistency, not external authentication.

## Reproduce offline audits

From this directory, with `A` pointing to the folder holding the original archives:

```sh
python3 audit/ir05.py "$A/northline_ir_overnight_v1.zip" "$A/ir-results-67578.tar.gz" /tmp/northline_ir05_audit.json
python3 audit/temporal.py "$A/northline_ir06_v1.zip" "$A/ir06-results-67609.tar.gz" "$A/ir08-results-67617.tar.gz" > /tmp/northline_temporal_audit.json
python3 audit/cpu.py "$A/six-family-cpu-final.tar.gz" "$A/northline_six_family_sprint.zip" "$A/northline_cpu_six_fallback.zip" > /tmp/northline_cpu_audit.json
```

Compare CPU and temporal JSONs to `evidence/cpu.json` and `evidence/temporal.json`; for IR05 compare after dropping `prompt_groups`. No agent execution or new inference required. `evidence/source_sha256.json` records all input SHA-256 digests. `SHA256SUMS` covers this contribution. Use `sha256sum -c SHA256SUMS` on Linux or `shasum -a 256 -c SHA256SUMS` on macOS.
