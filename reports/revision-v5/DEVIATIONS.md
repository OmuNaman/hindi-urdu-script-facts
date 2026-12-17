# Revision-v5 implementation and deviation log



## 2026-09-29 — before model inference



- The first local data-audit attempt lacked the `datasets` package needed to

  read upstream pickle files. Dependencies were installed only in the new

  isolated environment. A subsequent audit corrected handling of Hugging Face

  Dataset objects; no model was run and no sentence was selected by outcome.

- The Gemma Scope canonical release name is a SAE Lens alias, not a Hugging Face

  repository. The backing repository is `google/gemma-scope-2b-pt-mlp`; its

  revision is recorded. The original attempted alias lookup returned 404.

- The first Modal environment build was interrupted with the conversation.

  A second client attached to the same building image; stopping the orphaned

  first app also cancelled that shared image build. Both attempt logs are

  retained. A third clean build and CPU preparation succeeded. No GPU model

  inference occurred in these attempts.

- The pristine detached repository in a fresh environment still failed with a

  circular import. The pre-registered explicit-path import repair is required.

  Original counting and selection source bodies remain unchanged. The pristine

  failure log and exact diff are preserved in `setup/`.

- Inspection of the existing natural corpus confirmed 1,000 sentences per

  source language, split 200 calibration/800 evaluation. The pre-registration

  was corrected to this count before its first commit and before inference.

- The user's model clarification selected Gemma-2-2B and Llama-3.2-1B. Llama's

  access initially failed; after the user used their browser, a credential-based

  config download succeeded. No user-entered form details are retained here.

- The pre-commit digitizer range check caught a calibration error in Figure 2:

  its adjacent tick is 0.2, whereas Figure 8 uses 0.5. Calibration now reads

  each figure's printed tick value, and both source crops were visually checked.

  The corrected Llama Hindi target is 0.102941. This was fixed before the first

  pre-registration commit and before any model inference; Gemma's 0.101512

  target did not change.



No statistical definition had changed and no inference had occurred when the

above setup entries were written.



## 2026-09-29 — implementation review during the reference batch



The first batch was launched from pre-registration commit 31ba168. Static review

found that a reused Modal worker could encounter an existing fixed `/tmp`

directory on its next task. Future executions now allocate a unique temporary

working directory per call, and a condition filter permits retrying only a

failed condition. Neither the upstream patch, data, counting/selection code nor

any statistical definition changes. Original outputs and failed attempts are

retained. Run manifests distinguish the original pre-registration commit from

the execution commit. This fix was written before inspecting any reference

overlap estimates.



## 2026-09-29 — recovery from worker reuse failure, before overlap inspection



The primary batch's sixth task encountered the fixed temporary-directory error.

The driver then cancelled four running tasks. Llama ASCII completed all three

stages and exact count parity for all 11 languages. Other tasks retained complete

per-language count files but no valid full-panel result. No overlap estimates

were inspected. A new recovery1 attempt retains the old outputs and reuses only

loadable count files with 997 examples and the expected tensor dimensions, saving

the source path and SHA-256 for each. The unchanged upstream counter processes

only missing languages. Independent sentence counts must still reproduce every

aggregate exactly. Five tasks cover the incomplete conditions; the valid Llama

ASCII task is not rerun. Per-task exceptions no longer cancel sibling tasks.

Analysis input paths are explicitly mapped across attempts; neither the LAPE

selector nor bootstrap definition changes. The original frozen source hashes

remain in place and the new execution commit identifies these runtime repairs.


## 2026-09-29 — conditional implementation prepared before the gate

The conditional runner, matched-data analysis and report builder were prepared
while reference inference was running; none was executed before the gate.
Independent Dakshina sentence resampling uses 20260930 for Hindi and 20260931
for Urdu, pairing each source's native and Roman items. FLORES backgrounds retain
20260929 jointly across languages. The matched panel replaces both Hindi and
Urdu at once; the other nine languages remain fixed. BF16 is compared with
float32 at batch size one and the same default attention implementation.
Additional matched-selector contrasts separate numerical precision from the
NumPy selector's precision/tie handling; these are exploratory implementation
diagnostics, not new confirmatory hypotheses.

Four stop-rule tests pass. Interval overlap and an alternate romanizer cannot
replace the primary point criterion; successful Llama cannot override failed
Gemma; tolerance endpoints are inclusive; incomplete intervals do not produce
a scientific verdict; recorded gates cannot be overwritten. The first local
test invocation selected an environment without pytest; the existing global
project test environment ran the tests successfully. A Windows-default encoding
in this implementation log was normalized to UTF-8; no results were edited.

## 2026-09-29 — reference inference completed

All six reference conditions finished with successful released count, released
selector and independent auxiliary stages. Gemma recovery1 durations were
1,373 s (native), 1,810 s (ASCII), and 1,358 s (diacritics). Llama recovery1
durations were 579 s (native) and 1,422 s (diacritics); the original successful
Llama ASCII took 1,073 s. All 66 language/condition count arrays and token totals
matched exactly. These durations are execution records, not full billed GPU time.

The first CPU-analysis readiness watcher failed because the SDK uses Python's
FileNotFoundError for a not-yet-created manifest. The retry handles that expected
state and did not rerun inference. Both watcher logs are preserved. Llama's
three selected-unit point sets matched the released selector exactly before
confidence intervals were generated. Gemma's bootstrap was still running when
this entry was written; no reproduction gate had been evaluated.

## 2026-09-29 — frozen verdict and planned-variant result

The gate was evaluated once at 13:57:19 UTC. ASCII Hindi overlap was 0.160858
for Gemma and 0.168459 for Llama, outside the frozen tolerances. Both original
gate records remain failed and unchanged. No conditional GPU experiments,
factorial, matched-Dakshina analyses or SAE extension were run.

Inspection of the already scheduled diacritics condition then showed that all
40 published raw-neuron bars match within 0.000001 (20 per model). This is
reported as a successful reproduction in that pre-planned condition, alongside
the failed ASCII-primary gate. The paper is not described as unreproduced
without that qualification. English and Spanish count/probability SHA-256
identities were checked against existing saved audits; their selected-unit
overlaps change solely with the background panel. No new model call or factorial
fit was used for that descriptive observation. A separate continuation proposal
was prepared and authorization requested; it is not treated as permission to
change the old protocol, and no continuation has run in this snapshot.

The first private-backup deployment failed before reading results because its
helper module was not mounted. A self-contained backup runner fixes only that
packaging issue. The failed app was stopped; its logs remain. The first PDF
render attempt used an environment without reportlab, and the bundled renderer
worked. The bundled environment lacked pymupdf, so the existing global renderer
performed the PDF page checks. No experimental results changed.
