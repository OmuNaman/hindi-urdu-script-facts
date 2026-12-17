# Ending-only robustness check

Deterministic input preparation: 2026-09-29 22:24:40 UTC (also recorded in the input manifest). No new model inference had occurred when this plan was prepared.

Prepared before new inference. This is an explicitly post-hoc sensitivity check of the frozen causal study, not a new pre-registered confirmation. The original frozen results and manuscript sources are read-only. The reviewed plan, code, tests, deterministic corrected inputs, and their hashes must be committed before launch. A launch requires that exact reviewed commit as an explicit argument.

## Fixed cohort and edits

Use all 250 existing fresh Hindi-source facts from `data/revision-v4/subject_facts.jsonl`. Preserve identities, relation, source words, native Devanagari, English options and order, original/corrupt answer indices, subject swaps, and exact unrelated-donor IDs from each saved model baseline. No cohort selection is repeated. No corrections to subjects or other transliterated words are attempted.

For Roman, replace only final U+0964 danda with ASCII U+002E full stop, in clean and subject-swapped questions. Preserve every other character, including interior punctuation and any native-script digits. For Urdu script, replace only the malformed final token and restore the sentence full stop:

| Relations | Saved ending | Corrected ending | Fresh facts |
|---|---|---|---:|
| P36, P17, P27, P30, P37, P103, P140, P159 | ہیث | ہے۔ | 221 |
| P19 | تھابھ | تھا۔ | 4 |
| P20 | گئیشا | گئی۔ | 25 |

These auxiliaries correspond to the original Hindi `है।`, `था।`, and `गई।`. This is a deterministic terminal-token repair, not a rewrite into idiomatic Urdu or a claim that the remaining template is correct. The P20 template remains the source's existing wording, including its other grammatical imperfections. No new human validation is claimed. The edit ledger records the full before/after question for all 1,000 modified clean/corrupt strings; native prompts remain byte-identical.

Additionally render the same 250 native questions with pinned `uroman==1.3.1.1`, using the original whole-question method, NFC and whitespace normalization, and Hindi language code. This is a new same-cohort baseline; the older 461-fact uroman results cannot substitute for it. Store clean and corrupt renderings and exact subject spans. This rendering can change all spelling and punctuation by design; it is kept distinct from the ending-only correction. Do not patch uroman prompts in this check.

## Models and intervention

Use all five original revisions in `configs/models.json`: Qwen3 8B, Qwen3 8B Base, Llama 3.1 8B, Gemma 2 9B, and Sarvam 1. Run at most five concurrent H100 workers, one per model. Preserve the original inference library versions, BF16 state storage, model-specific attention implementation, tokenizer padding, and batch sizes. Use the cached pinned weights, offline. Validate cached revision metadata before inference.

Reuse the original `encode` and `forward` functions without editing them. Patch only the post-block residual at the last subject-overlapping token. Restrict this follow-up to the originally fixed window: block index divided by number of blocks minus one in [0.10, 0.35]. No peak selection, layer search, whole-span experiment, or new model is added. For every corrected Roman and Urdu-script recipient, run same-script correct-subject, Devanagari correct-subject, and same-script unrelated donors, separately, on both subject-swapped and clean recipients. Re-evaluate the original last-token Devanagari same-minus-unrelated positive control within the window. Devanagari prompts themselves are unchanged.

Ending repairs occur after the subject. A causal transformer cannot read this later suffix into an earlier subject token; the corrected recipient's later computation can nevertheless change how the patched state affects the answer. This is a robustness test of terminal rendering noise, not a test that the suffix generated the captured subject encoding.

## Required checks before corrected patching

1. All source, input, and local historical-result hashes must match the prepared manifest. The launch records the reviewed commit, execution commit, exact code hashes, input hash, and UTC chronology.
2. Re-evaluate original clean/corrupt baselines for all three scripts and all 250 facts. Require maximum absolute option-logit deviation from the saved run at most 1e-6 and unchanged predictions. Match saved original patches in the first original batch at both window endpoints for all three donors and both target scripts, also at most 1e-6. Stop this model if parity fails; preserve every diagnostic.
3. Check clean/corrupt subject spans and option continuation tokens. Require the ending edit to leave the complete token prefix through the subject, subject token IDs, token offsets, and patch positions unchanged. No truncation is allowed. Any span failure stops the model instead of silently changing the cohort. Before patching, compare original and corrected donor states at the last subject token in every window layer and script. Save exact equality, changed-element counts, and maximum absolute difference; no rounding or tolerance conceals a nonzero state difference. Identical prefixes support the causal-mask argument; any nonzero numerical difference is explicitly reported, not represented as a semantic change caused by a future suffix.
4. Corrected clean same-script patching must be an identity operation within 1e-6 option-logit error. Preserve this diagnostic at every window layer.

## Estimands and expected interpretation

Use the same per-fact window average and 2,000 fact-bootstrap resamples with seed 20261003 as the frozen analysis. Display two-sided 95% percentile intervals. Retain the original one-sided null-centered bootstrap and within-model Holm correction across Roman and Urdu for descriptive comparison to the prior rule; do not relabel this follow-up confirmatory.

Previously frozen table cells remain the canonical original numbers in the manuscript. Recomputed original summaries in this separate analysis are verification-only: compare primary/control and clean net/rescue/harm summaries to the canonical frozen CSVs within 1e-12, preserve the comparison, and stop analysis if it fails. Do not replace an original bootstrap interval or display value with a new computation.

- **Primary contrast:** Devanagari donor margin minus same-script donor margin in the same subject-swapped recipient, all 250 facts. The margin is original-answer-option logit minus swapped-subject-answer-option logit. Display original, corrected, and the paired corrected-minus-original contrast. The positive control remains the Devanagari same-minus-unrelated last-token contrast.
- **Clean accuracy:** For each of the three donors, compute per-layer correctness, average within fact, and compare to the fact's clean baseline. Include all facts and harms. Display baseline/after accuracy, net gain, all-fact rescue and harm contributions, conditional rescue among initially wrong target answers, conditional harm among initially correct target answers, and the narrower Devanagari-right/target-wrong rescue. Keep these denominators explicit. Compare corrected-minus-original net gains paired by fact.
- **Rendering baseline:** On these same 250 facts, report native, original word-composed, ending-corrected word-composed, and new whole-question uroman accuracy. Report original-word-composed minus uroman and corrected-word-composed minus uroman paired accuracy differences. Do not substitute old-cohort percentages or compute an unstable ratio.

If terminal rendering noise materially drives the earlier results, repair may improve target baseline accuracy or reduce the Devanagari-donor advantage. If gains remain similar, that is robustness to this narrow edit, not proof that rendering noise is absent. Report every model, both directions of changes, intervals crossing zero, parity failure, or missing outcome. No equivalence threshold or favorable subset will be selected after seeing results. Llama Urdu's previous non-confirmation remains in the original results irrespective of this outcome.

## Isolation and artifacts

New inputs and edit ledger: `ending_check/inputs/`. Runtime module: `ending_check/runner.py`. Launcher: `modal_ending_check.py`. Tests: `ending_check/test_ending_check.py`. New result files: `ending_check/results/<reviewed-commit>/<model>/`; new summaries and per-fact rows: `ending_check/analysis/<reviewed-commit>/`. Remote output uses `/results/ending-check/<reviewed-commit>/<model>/` and refuses existing directories. All logit records, span audits, parity diagnostics, successes, failures, and source hashes are retained. Automatic retries are disabled. A failed model is reported and cannot be silently replaced with a favorable retry.

No credential values are printed, captured, or committed. No submission sources, figure builders, or frozen results are edited. Only after the parent reviews and commits this package may the authorized GPU run be launched.
