# Revision 6 amendments and execution record

## 2026-09-29 — user-authorized continuation, before new analyses or inference

The reference-provenance audit passed. The 40 raw-neuron reference values come
from vector coordinates in the published arXiv PDF, extracted and committed in
31ba168 before both revision-v5 inference launches. Frozen and latest Git blobs
are byte-identical; an independent extraction reproduces all 80 frozen bars
(40 raw-neuron and 40 unused SAE bars). Windows working-copy CRLF differs from
Git LF, with no content change. Exact hashes and timestamps are in provenance/.

The ASCII assumption was wrong for the published figures: the pre-planned
diacritics-preserving variant matches 40/40 raw-neuron bars. At the user's
explicit instruction, the downstream stop rule is lifted because its purpose,
establishing a reproduced reference setup, is met. This is a prospective,
exploratory continuation; the original protocol and ASCII-primary failure
remain unchanged. No result from the newly authorized downstream analyses or
new donor intervention has been seen at this amendment. Existing revision-v4
results and the already reported revision-v5 identity observations are known.

The new scope is continuation_protocol.md and posthoc_donor_expectation.md.
Every execution records its current code commit. This amendment and its audit
are committed before new analyses or inference. The commit hash is recorded in
configs/revision-v6/amendment_commit.json immediately afterward.

Explicitly omitted at the user's request: SAE replication, BOS/dtype/activity
ablations, new retrieval/paraphrase/prediction activation runs, new models,
logit-lens changes, register experiments and new human validation.

## 2026-09-29 — dispatch repair, before factorial execution

The first factorial dispatcher encountered SAE checkpoint entries in the old
setup manifest and raised a missing-mapping error before submitting any analysis.
The dispatcher now explicitly selects only Gemma-2-2B and Llama-3.2-1B. No SAE
execution or model inference occurred. The failed launch log is retained.

The next dispatch correctly refused to run while the concurrently completed
input-preparation manifest was uncommitted. The manifest was committed, then
the third dispatch started all eight factorial jobs. These two dispatch failures
performed no selector fits.

## 2026-09-29 — CPU preemption recovery

Modal preempted the Gemma diacritics/11-language factorial worker. Automatic
restart encountered its existing incomplete output directory and returned a
failure. The original files/logs are preserved. Only that failed saved-count
analysis is rerun in factorial_recovery1, with identical statistics and seeds.
Future CPU restarts preserve incomplete directories and use a unique attempt
path; a completed result can be redelivered without recomputation. No inference
or scientific definition is changed by this recovery.

## 2026-09-29 — matched inference completed

All ten matched native/Roman runs returned [0,0,0] for released counting,
released selection and auxiliary count collection. The client emitted an
asynchronous-generator cleanup warning after returning all ten artifacts; no
run was missing or rerun. Future dispatchers exhaust the result iterator before
pairing it with job metadata, avoiding that cleanup warning. Logs are retained.

## 2026-09-29 — analysis completion and immutable freeze

All eight factorial settings completed, including the identically seeded CPU recovery. All matched counts and point selectors equal the released pipeline exactly. Every post-hoc donor run has zero discrepancy on saved-baseline and prior-patch parity checks. All 200 prediction-summary rows use saved model outputs. Full verification passed; 45 tests passed. Two executions of the single regeneration entry point produced byte-identical hashes for all 150 tables and figures. No inferential definition changed. All project Modal apps are stopped. The analytical tag is created before drafting revision 6; later edits are presentation and release metadata only. The frozen hash manifest locks the numeric evidence.
