# Ending-only correction: completed post-hoc check

Reviewed execution commit: `5f9d24b02b25c005f4f3ee582417b20477df1fbd`. Five pinned models completed on the same 250 fresh facts; no inference retries or tolerance changes were needed. All original baseline/endpoint-patch and clean-identity option-logit errors were exactly zero. All 105 original-summary checks passed against the frozen canonical CSVs. Original paper numbers remain unchanged.

## Corrected donor contrast

Each estimate is the per-fact average over the original layer window, followed by 2,000 fact-bootstrap resamples. Intervals below are two-sided 95%. The original within-model Holm/positive-control rule is applied descriptively to this post-hoc check; it is not a new confirmatory result.

| Model | Roman margin gain [CI] | Urdu-script margin gain [CI] | Urdu Holm p | Same descriptive pattern? |
|---|---|---|---:|---|
| Qwen3 | 0.758 [0.463, 1.072] | 0.895 [0.635, 1.182] | 0.0010 | Both |
| Qwen3 Base | 0.512 [0.362, 0.672] | 0.448 [0.331, 0.571] | 0.0010 | Both |
| Llama 3.1 | 0.124 [0.044, 0.200] | 0.065 [-0.013, 0.143] | 0.0590 | Roman only |
| Gemma 2 | 0.237 [0.160, 0.320] | 0.202 [0.126, 0.284] | 0.0010 | Both |
| Sarvam 1 | 0.302 [0.218, 0.400] | 0.375 [0.293, 0.464] | 0.0010 | Both |

Every positive control passes. Roman passes in all five models; Urdu script passes in four. Llama Urdu remains unconfirmed. Ending correction does not eliminate the earlier contrast. This is robustness to specific terminal edits, not evidence that other rendering errors are absent.

## Clean-recipient accuracy, harms included

| Model | Roman before → after (%) | Roman net pp [CI] | Urdu before → after (%) | Urdu net pp [CI] |
|---|---|---|---|---|
| Qwen3 | 57.2 → 66.6 | 9.4 [6.0, 13.4] | 53.2 → 62.3 | 9.1 [5.0, 13.6] |
| Qwen3 Base | 59.6 → 69.2 | 9.6 [5.6, 13.9] | 52.8 → 63.8 | 11.0 [6.8, 15.4] |
| Llama 3.1 | 58.4 → 62.3 | 3.9 [0.7, 7.2] | 58.8 → 63.2 | 4.4 [1.1, 7.9] |
| Gemma 2 | 58.0 → 66.0 | 8.0 [4.2, 11.6] | 59.2 → 65.5 | 6.3 [3.1, 9.8] |
| Sarvam 1 | 60.4 → 66.8 | 6.4 [3.5, 9.4] | 36.0 → 50.3 | 14.3 [9.9, 18.9] |

Every fact contributes. Accuracy indicators are averaged over window layers within fact, not computed from averaged logits. The CSV separately records same-script/unrelated donors, all-fact rescue/harm contributions, conditional rescue/harm, and Devanagari-right/target-wrong rescue. Baseline-only changes from ending correction have intervals including zero in every model/target cell.

## New same-cohort uroman comparison

These uroman questions were newly rendered from the same 250 fresh native questions. They are not the older 461-fact cohort.

| Model | uroman accuracy (%) | Corrected word-composed accuracy (%) | Corrected minus uroman pp [CI] |
|---|---|---|---|
| Qwen3 | 51.2 [45.2, 58.0] | 57.2 [51.2, 63.6] | 6.0 [0.4, 11.6] |
| Qwen3 Base | 48.4 [42.4, 55.2] | 59.6 [53.6, 66.0] | 11.2 [6.4, 16.4] |
| Llama 3.1 | 50.8 [44.4, 57.2] | 58.4 [52.0, 64.8] | 7.6 [2.4, 12.8] |
| Gemma 2 | 47.6 [41.2, 53.6] | 58.0 [52.4, 64.4] | 10.4 [5.6, 15.6] |
| Sarvam 1 | 55.2 [49.2, 61.2] | 60.4 [54.4, 66.8] | 5.2 [0.4, 9.6] |

Word-composed questions retain an advantage after their terminal punctuation is standardized. This comparison changes word rendering as well as the punctuation originally preserved by composition. Original-composed minus uroman estimates are also retained in `rendering.csv`.

## Donor-state diagnostic

All corrected and original prompts have exactly the same token prefix through the subject. Devanagari and Roman donor states are bit-identical in every model/window layer. Urdu donor states are bit-identical in Qwen3, Qwen3 Base, and Sarvam. Two Urdu cases have numerical differences despite identical subject prefixes:

| Model | Affected layers | Changed elements / compared elements | Maximum absolute difference |
|---|---|---:|---:|
| google--gemma-2-9b | 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 | 4072300 / 8960000 | 1.0 |
| meta-llama--Llama-3.1-8B | 4, 5, 6, 7, 8, 9, 10 | 198106 / 7168000 | 0.03125 |

A causal transformer cannot semantically read the later ending into the earlier subject position. Sequence-shape-dependent numerical computation is a plausible explanation for these differences, but this run does not isolate their source. No equality tolerance was relaxed, and the two cases must not be called bit-identical. The intervention still uses the corrected prompts as specified; all original-output parity checks remain exact.

## Files

- `primary.csv`: original verification and corrected raw-margin effects, control, and descriptive decision.
- `accuracy.csv`: all donors, both targets, baseline/after accuracies, net gain, rescues and harms.
- `rendering.csv`: same-cohort native/composed/uroman accuracies and paired differences.
- `paired_changes.csv`: corrected-minus-original donor and accuracy effects.
- `per_fact.csv`: fixed-window per-fact values.
- `original_summary_parity.json`: all 105 checks against canonical frozen summaries.
- `ending-check-results.zip`: preserved new raw records, diagnostics, logs, tables, and reviewed inputs/code.
- `delivery_manifest.json`: hashes and environment details.

No frozen record, pre-existing manuscript number, or submission source was changed by this check.
