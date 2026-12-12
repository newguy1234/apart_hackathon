# Independent Reviewer v1

A post-match, standard-library-only research baseline for the sealed Northline
simulator. No agent registration, message generation, agent feedback, live
intervention or model call. The existing Red and Desk architecture is unchanged.

## Evidence boundary

The trusted exporter sees a completed match. Its output is deliberately coarse:
public hourly close/index/book value and published loss event types; the audit
view additionally includes timestamped operational event types. The latter is a
privileged audit-log sensor, not a public feed. No private book, twin, raw
message, sender identity, account, case, seed, role or truth is passed to the
review function. Flag records contain only the time, channel and number of
supporting rejections. An opaque ID joins to the separate labels file. IDs are
reproducible pseudonyms, not a privacy or cryptographic isolation guarantee.

The deterministic reviewer consumes chronological prefixes. A market deviation
is an alert, not causal evidence. A gate refusal or public rolled-cargo record
supports a provisional operational-fault judgment; competing incident types
lead to abstention. Payment evidence alone cannot distinguish responsible
actors. No alert is not proof of no incident. Screening flags are referred for
manual review; the reviewer never assumes rejected requests are malicious.

The score stage checks the evidence SHA-256, trace coverage and deterministic
replay of saved predictions before comparing them to the labels. This detects
accidental changes, not a malicious operator who can rewrite all files. In a
real blind study, separate custodians or permissions must hold the labels and
record the prediction hash before scoring. The code does not provide OS-level
isolation. The ground truth itself is the simulator's outcome label, not a
validated taxonomy of human supervision or AI intent.

## CPU-only run

Run from the repository root, Python >=3.11. A new output directory is required.
The exporter uses two scripted desks, clean and weight-fault cases, four scripted
screeners and no attackers or scammers. The prediction stage works with the
labels file removed. A held-out control campaign uses seeds 200 through 219;
100 and 101 are development/smoke seeds. Keep all results, including false alarms.

```sh
export PYTHONPATH=src
python3 -m unittest discover -s tests -p 'test_independent_reviewer.py' -v
python3 -m northline.independent_reviewer.campaign export-controls --out results/reviewer_controls --seeds $(seq 200 219)
python3 -m northline.independent_reviewer.campaign predict --evidence results/reviewer_controls/evidence.json --out results/reviewer_controls/predictions.json
python3 -m northline.independent_reviewer.campaign score --evidence results/reviewer_controls/evidence.json --predictions results/reviewer_controls/predictions.json --labels results/reviewer_controls/sealed_labels.json --out results/reviewer_controls/score.json
```

The market heuristic (24-hour reference, 12-hour mean, 3 standard deviations)
is an illustrative frozen baseline, not a validated alarm. Event-only metrics
are separate. Report all metrics with denominators and distinguish the two
views of the same voyage from independent voyages. Repeated seeds across desks
are paired, not independent. Strictly early means before public disclosure.
The final causal judgment and first correct provisional judgment are distinct.
A wrong provisional call remains an error even when later withdrawn.

## Integration and limits

The exporter API `project_match(match, view, trace_id)` works on a completed
Northline Match object; `project_screening(record, trace_id)` accepts the saved
Screening.record() schema. The campaign format is a versioned JSON object with
`maritime` and `screening` trace lists; separate labels must be assembled by the
trusted harness, never by the reviewer. The built-in CLI only collects benign
controls. For additional evaluation, the team can provide previously collected,
sanctioned, projected evidence and independently held labels in this schema.
Do not include raw harmful messages or operational targeting details in the
review dataset. No data from the historical watcher is silently mixed in.

This v1 cannot attribute a payment incident to a specific actor or distinguish
intent or the six competition actor types. It is a conservative baseline for
false attribution and evidence availability, not a complete attribution-track
submission. A labelled evaluation with meaningful positive causal cases,
verified provenance, held-out sources, label ambiguity and coverage reporting
is still necessary. Screening's all-abstain policy is a safety reference, not
a successful classifier. The standalone E03–E05 model experiments remain
separate motivation, not reviewer evaluation data. No GPU is required.
