# Generated frozen-result table snippets

Run `submission/scripts/build_tables.py` to format the saved cells. No statistics are fitted or recomputed. Percent conversion and display rounding are recorded in `submission/trace/tables_evidence.csv`.

Snippets contain tabular environments only. The manuscript supplies floats, captions, labels, and font size. They require booktabs; use nine-point type for full-width appendix tables. Source cell lineage includes physical CSV line numbers (header is line one). Captions below are drafts for placement, not manuscript sections.

Excluded ASCII entries are omitted before formatting; affected pivot cells are dashes. No absolute rendering-accuracy intervals are included. Sarvam Urdu rendering and ceiling ratios are omitted.

## prediction_main.tex
Cosine adds predictive information beyond the surface-plus-native-confidence model. The three increments are paired AUC changes relative to that model, with entity-bootstrap intervals conditional on fitted out-of-fold predictions. Both-side confidence is a comparison, not a guaranteed upper bound. Original uroman cohort; mean-pooled cosines from all layers form each cosine feature block.

## causal_controls.tex
All same-intervention positive controls pass on Devanagari recipients. Control is same-script minus unrelated donor, averaged within each fact over the registered layer window.

## causal_primary_roman.tex
Registered Roman-target margin gain from a Devanagari rather than same-script donor. Confirmation also requires the positive control. Ceiling ratios are descriptive; Sarvam Urdu is omitted because the whole-span effect denominator is small. Intervals are two-sided; decisions use the registered one-sided procedure.

## causal_primary_urdu.tex
Registered Urdu script-target margin gain from a Devanagari rather than same-script donor. Confirmation also requires the positive control. Ceiling ratios are descriptive; Sarvam Urdu is omitted because the whole-span effect denominator is small. Intervals are two-sided; decisions use the registered one-sided procedure.

## causal_multiplicity.tex
Saved one-sided primary-test p-values under Holm correction within each model's two targets and, as a pre-specified sensitivity, across all ten model-target tests. The positive-control gate is unchanged. These are adjusted p-values rather than effect intervals.

## donor_controls_roman.tex
Exploratory subject and context contrasts for Roman targets use the same subject-swapped recipients and fixed layer window. Context compares unrelated Devanagari versus unrelated same-script donors. Subject compares correct-subject versus unrelated Devanagari donors.

## donor_controls_urdu.tex
Exploratory subject and context contrasts for Urdu script targets use the same subject-swapped recipients and fixed layer window. Context compares unrelated Devanagari versus unrelated same-script donors. Subject compares correct-subject versus unrelated Devanagari donors.

## clean_accuracy_roman.tex
Clean-recipient Roman accuracy averages over the fixed layer window on all facts, including harm to already-correct answers. Paired fact-bootstrap intervals accompany the net percentage-point change.

## clean_harm_roman.tex
Clean-recipient benefit and harm have different conditioning sets. Rescue here includes every initially wrong fact; it is distinct from the Devanagari-right conditional-rescue table. Layer-window averages and fact-bootstrap intervals are retained.

## clean_accuracy_urdu.tex
Clean-recipient Urdu script accuracy averages over the fixed layer window on all facts, including harm to already-correct answers. Paired fact-bootstrap intervals accompany the net percentage-point change.

## clean_harm_urdu.tex
Clean-recipient benefit and harm have different conditioning sets. Rescue here includes every initially wrong fact; it is distinct from the Devanagari-right conditional-rescue table. Layer-window averages and fact-bootstrap intervals are retained.

## conditional_rescue_roman.tex
Conditional clean-recipient rescue for Roman targets includes only facts initially wrong in the target and right in Devanagari. Donors are compared on the same eligible facts. Rates are averaged over the fixed layer window.

## conditional_rescue_urdu.tex
Conditional clean-recipient rescue for Urdu script targets includes only facts initially wrong in the target and right in Devanagari. Donors are compared on the same eligible facts. Rates are averaged over the fixed layer window.

## causal_secondary_raw_margin.tex
Registered secondary analysis, outside the confirmation rule. Threshold applies to the target-specific clean-minus-corrupt margin. All effects retain within-fact fixed-window averaging.

## causal_secondary_net_recovery.tex
Registered secondary analysis, outside the confirmation rule. Threshold applies to the target-specific clean-minus-corrupt margin. All effects retain within-fact fixed-window averaging.

## causal_secondary_same_minus_unrelated_net.tex
Registered secondary analysis, outside the confirmation rule. Threshold applies to the target-specific clean-minus-corrupt margin. All effects retain within-fact fixed-window averaging.

## causal_secondary_deva_minus_same_net.tex
Registered secondary analysis, outside the confirmation rule. Threshold applies to the target-specific clean-minus-corrupt margin. All effects retain within-fact fixed-window averaging.

## whole_span_deva.tex
Whole-subject-span same-script patching is a descriptive ceiling, not the last-token positive control. Raw-margin effects are relative to the unrelated donor; net recovery rows use the recorded denominator filter.

## whole_span_roman.tex
Whole-subject-span same-script patching is a descriptive ceiling, not the last-token positive control. Raw-margin effects are relative to the unrelated donor; net recovery rows use the recorded denominator filter.

## whole_span_urdu.tex
Whole-subject-span same-script patching is a descriptive ceiling, not the last-token positive control. Raw-margin effects are relative to the unrelated donor; net recovery rows use the recorded denominator filter.

## behavior_seven_conditions.tex
All seven original factual-recognition conditions are shown as frozen point estimates. Absolute-accuracy confidence intervals are withheld because preserved analysis passes report different intervals for identical estimates; none was selected silently. The paired rendering improvements and gap-closure intervals are reported separately. English is the shared English condition, not a third source-language register.

## rendering_gaps_hi.tex
Hindi-source recognition gaps use saved paired entity-bootstrap estimates. Residual gap is native minus word-composed accuracy; share closed is (word-composed minus uroman)/(native minus uroman). Absolute-accuracy intervals duplicated across different analysis passes are not shown. Sarvam Urdu ratios are omitted and intervals are not clipped.

## rendering_gaps_ur.tex
Urdu-source recognition gaps use saved paired entity-bootstrap estimates. Residual gap is native minus word-composed accuracy; share closed is (word-composed minus uroman)/(native minus uroman). Absolute-accuracy intervals duplicated across different analysis passes are not shown. Sarvam Urdu ratios are omitted and intervals are not clipped.

## rendering_paired_improvement.tex
Word-composed Roman versus uroman questions improve recognition on the same facts. These unique paired improvements do not reuse disputed absolute-accuracy intervals. Attested means every question word is covered; questions are machine-composed.

## quality_slopes.tex
Exploratory relation-adjusted donor-gain slopes use Roman word-attestation share and Urdu inter-tool character error rate. Only the designated primary proxies are shown here. Intervals resample facts; proxy quality is not human validation.

## causal_quality_strata_roman.tex
Descriptive Roman strata use full-question word attestation (Roman) or automatic transliteration agreement (Urdu script). The yes-minus-no contrast is a different estimand from either subgroup mean.

## causal_quality_strata_urdu.tex
Descriptive Urdu script strata use full-question word attestation (Roman) or automatic transliteration agreement (Urdu script). The yes-minus-no contrast is a different estimand from either subgroup mean.

## donor_strength.tex
Pre-specified descriptive donor-strength regressions on the fresh cohort, outside the confirmatory decision. The response is the Devanagari-minus-same-script raw-margin gain; the predictor is clean Devanagari minus clean target margin. Both unadjusted and relation-adjusted slopes use the saved fact-bootstrap intervals. This is not the later post-hoc rendering-quality regression.

## causal_denominator_diagnostics.tex
Clean-minus-corrupt margin D before patching is shown for each model and target. Eligibility counts apply separately to each target in the secondary net-recovery analyses; every primary raw-margin test retains all selected facts. Minimum, median, maximum and nonpositive counts are copied from the saved diagnostic rows, not recomputed. These are denominator differences, not separate clean and corrupt margin estimates.

## reproduction_bars_1.tex
Published raw-neuron bars and reproduced values for Gemma 2 2B. References were extracted from PDF vector coordinates before reference inference. Diacritics, full language panel, released selector. The failed original ASCII-primary gate is separately disclosed.

## reproduction_bars_2.tex
Published raw-neuron bars and reproduced values for Llama 3.2 1B. References were extracted from PDF vector coordinates before reference inference. Diacritics, full language panel, released selector. The failed original ASCII-primary gate is separately disclosed.

## unit_selection_compact_diacritics.tex
Full-panel selected-unit overlap across selection fractions; ICU diacritics. Both reference models and the Hindi, Urdu and actual-English controls are shown. Excluded ASCII target-only descendants are dashes. Spanish and copied-English repetitions remain in the complete machine-readable tables; the primary paired tables retain copied-English controls. All contrasts and intervals are saved estimates.

## unit_selection_compact_ascii.tex
Full-panel selected-unit overlap across selection fractions; ICU ascii. Both reference models and the Hindi, Urdu and actual-English controls are shown. Excluded ASCII target-only descendants are dashes. Spanish and copied-English repetitions remain in the complete machine-readable tables; the primary paired tables retain copied-English controls. All contrasts and intervals are saved estimates.

## unit_panel_compact_diacritics.tex
Nine-minus-eleven-panel selected-unit overlap across selection fractions; ICU diacritics. Both reference models and the Hindi, Urdu and actual-English controls are shown. Excluded ASCII target-only descendants are dashes. Spanish and copied-English repetitions remain in the complete machine-readable tables; the primary paired tables retain copied-English controls. All contrasts and intervals are saved estimates.

## unit_panel_compact_ascii.tex
Nine-minus-eleven-panel selected-unit overlap across selection fractions; ICU ascii. Both reference models and the Hindi, Urdu and actual-English controls are shown. Excluded ASCII target-only descendants are dashes. Spanish and copied-English repetitions remain in the complete machine-readable tables; the primary paired tables retain copied-English controls. All contrasts and intervals are saved estimates.

## four_row_comparison.tex
Rows are published reference; released code on FLORES+; released code on Dakshina human Roman; adapted selector on the same Dakshina counts. The two matched selectors agree. Published vector-digitized points have no bootstrap interval.

## romanizers_1.tex
Matched native Dakshina sentences under alternative Roman renderings for Gemma 2 2B. Saved sentence-bootstrap intervals refit the selector. Human Roman is upstream sentence-level attestation, not newly written questions.

## romanizers_2.tex
Matched native Dakshina sentences under alternative Roman renderings for Llama 3.2 1B. Saved sentence-bootstrap intervals refit the selector. Human Roman is upstream sentence-level attestation, not newly written questions.

## unit_bridge_1.tex
Saved paired both-changed pipeline contrasts for Gemma 2 2B. Human-versus-ICU intervals apply to both-changed, not target-only. Ordered bridge steps are not independent causal effects.

## unit_bridge_2.tex
Saved paired both-changed pipeline contrasts for Llama 3.2 1B. Human-versus-ICU intervals apply to both-changed, not target-only. Ordered bridge steps are not independent causal effects.

## unit_factorial_sensitivity_01.tex
Selected-unit overlap; model=Gemma 2 2B; romanizer=ascii; panel=11; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_02.tex
Selected-unit overlap; model=Gemma 2 2B; romanizer=ascii; panel=9; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_03.tex
Selected-unit overlap; model=Gemma 2 2B; romanizer=diacritics; panel=11; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_04.tex
Selected-unit overlap; model=Gemma 2 2B; romanizer=diacritics; panel=9; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_05.tex
Selected-unit overlap; model=Llama 3.2 1B; romanizer=ascii; panel=11; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_06.tex
Selected-unit overlap; model=Llama 3.2 1B; romanizer=ascii; panel=9; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_07.tex
Selected-unit overlap; model=Llama 3.2 1B; romanizer=diacritics; panel=11; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_factorial_sensitivity_08.tex
Selected-unit overlap; model=Llama 3.2 1B; romanizer=diacritics; panel=9; control=actual and strict copied English. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_01.tex
Paired differences from English; model=Gemma 2 2B; romanizer=ascii; panel=11; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_02.tex
Paired differences from English; model=Gemma 2 2B; romanizer=ascii; panel=11; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_03.tex
Paired differences from English; model=Gemma 2 2B; romanizer=ascii; panel=9; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_04.tex
Paired differences from English; model=Gemma 2 2B; romanizer=ascii; panel=9; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_05.tex
Paired differences from English; model=Gemma 2 2B; romanizer=diacritics; panel=11; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_06.tex
Paired differences from English; model=Gemma 2 2B; romanizer=diacritics; panel=11; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_07.tex
Paired differences from English; model=Gemma 2 2B; romanizer=diacritics; panel=9; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_08.tex
Paired differences from English; model=Gemma 2 2B; romanizer=diacritics; panel=9; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_09.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=ascii; panel=11; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_10.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=ascii; panel=11; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_11.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=ascii; panel=9; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_12.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=ascii; panel=9; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_13.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=diacritics; panel=11; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_14.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=diacritics; panel=11; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_15.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=diacritics; panel=9; control=actual_icu. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## unit_paired_sensitivity_16.tex
Paired differences from English; model=Llama 3.2 1B; romanizer=diacritics; panel=9; control=strict_copied_english. Excluded ASCII cells are shown as dashes; strict copied-English controls are preserved. Intervals use saved sentence-bootstrap selector refits.

## factorial_primary.tex
The full-panel diacritics factorial separates target and background changes. Main rows use actual ICU English, whose text is unchanged in this condition. Strict copied-English and all permitted selection/panel sensitivities are separate.

## factorial_primary_paired_1.tex
Paired language-minus-English differences for Gemma 2 2B, full-panel ICU diacritics and the primary selection fraction. Intervals preserve joint sentence resampling.

## factorial_primary_paired_2.tex
Paired language-minus-English differences for Llama 3.2 1B, full-panel ICU diacritics and the primary selection fraction. Intervals preserve joint sentence resampling.

## unit_panel_difference_1.tex
Saved nine-minus-eleven-panel differences; model=Gemma 2 2B; romanizer=ascii. Excluded actual-English ASCII descendants are dashes. Strict copied controls remain separate.

## unit_panel_difference_2.tex
Saved nine-minus-eleven-panel differences; model=Gemma 2 2B; romanizer=diacritics. Excluded actual-English ASCII descendants are dashes. Strict copied controls remain separate.

## unit_panel_difference_3.tex
Saved nine-minus-eleven-panel differences; model=Llama 3.2 1B; romanizer=ascii. Excluded actual-English ASCII descendants are dashes. Strict copied controls remain separate.

## unit_panel_difference_4.tex
Saved nine-minus-eleven-panel differences; model=Llama 3.2 1B; romanizer=diacritics. Excluded actual-English ASCII descendants are dashes. Strict copied controls remain separate.

## retrieval_grid_1.tex
Full three-pair symmetric retrieval grid for Qwen3. Raw and corrected retrieval each use their own calibration-selected layer; they are not compared at a common fixed layer in this grid. This differs from the shared-intact-layer surface-control comparison. Saved article-cluster intervals are retained.

## retrieval_grid_2.tex
Full three-pair symmetric retrieval grid for Qwen3 Base. Raw and corrected retrieval each use their own calibration-selected layer; they are not compared at a common fixed layer in this grid. This differs from the shared-intact-layer surface-control comparison. Saved article-cluster intervals are retained.

## retrieval_grid_3.tex
Full three-pair symmetric retrieval grid for Llama 3.1. Raw and corrected retrieval each use their own calibration-selected layer; they are not compared at a common fixed layer in this grid. This differs from the shared-intact-layer surface-control comparison. Saved article-cluster intervals are retained.

## retrieval_grid_4.tex
Full three-pair symmetric retrieval grid for Gemma 2. Raw and corrected retrieval each use their own calibration-selected layer; they are not compared at a common fixed layer in this grid. This differs from the shared-intact-layer surface-control comparison. Saved article-cluster intervals are retained.

## retrieval_grid_5.tex
Full three-pair symmetric retrieval grid for Sarvam 1. Raw and corrected retrieval each use their own calibration-selected layer; they are not compared at a common fixed layer in this grid. This differs from the shared-intact-layer surface-control comparison. Saved article-cluster intervals are retained.

## retrieval_controls_1.tex
Surface controls for Qwen3 use symmetric recall and a shared intact-corrected-calibration layer, except input embeddings. Corrected refits calibration means and masks within each perturbation; intact-fitted transfers the original correction. Saved article-cluster intervals are retained.

## retrieval_controls_2.tex
Surface controls for Qwen3 Base use symmetric recall and a shared intact-corrected-calibration layer, except input embeddings. Corrected refits calibration means and masks within each perturbation; intact-fitted transfers the original correction. Saved article-cluster intervals are retained.

## retrieval_controls_3.tex
Surface controls for Llama 3.1 use symmetric recall and a shared intact-corrected-calibration layer, except input embeddings. Corrected refits calibration means and masks within each perturbation; intact-fitted transfers the original correction. Saved article-cluster intervals are retained.

## retrieval_controls_4.tex
Surface controls for Gemma 2 use symmetric recall and a shared intact-corrected-calibration layer, except input embeddings. Corrected refits calibration means and masks within each perturbation; intact-fitted transfers the original correction. Saved article-cluster intervals are retained.

## retrieval_controls_5.tex
Surface controls for Sarvam 1 use symmetric recall and a shared intact-corrected-calibration layer, except input embeddings. Corrected refits calibration means and masks within each perturbation; intact-fitted transfers the original correction. Saved article-cluster intervals are retained.

## retrieval_transfer_compact_1.tex
Hindi symmetric recall at rank one, in percent, compares correction fitted to each perturbation's calibration inputs with the intact calibration correction transferred unchanged. Both use the same layer selected once on intact corrected calibration retrieval. Brackets contain the saved article-bootstrap intervals; these are separate intervals for each estimate, not a paired difference test.

## retrieval_transfer_compact_2.tex
Urdu symmetric recall at rank one, in percent, compares correction fitted to each perturbation's calibration inputs with the intact calibration correction transferred unchanged. Both use the same layer selected once on intact corrected calibration retrieval. Brackets contain the saved article-bootstrap intervals; these are separate intervals for each estimate, not a paired difference test.

## paraphrase_retrieval_hi.tex
Hindi generated and automatically filtered paraphrases. Both changes means a native-script paraphrase query retrieving its Roman original from the candidate pool; script-only and rewording-only controls are retained. Raw and corrected retrieval both use the layer selected by symmetric recall on intact corrected calibration data, shown explicitly. These raw scores therefore differ from the transform-specific layer comparison in the lower-overlap table. No human validation was performed.

## paraphrase_retrieval_ur.tex
Urdu generated and automatically filtered paraphrases. Both changes means a native-script paraphrase query retrieving its Roman original from the candidate pool; script-only and rewording-only controls are retained. Raw and corrected retrieval both use the layer selected by symmetric recall on intact corrected calibration data, shown explicitly. These raw scores therefore differ from the transform-specific layer comparison in the lower-overlap table. No human validation was performed.

## paraphrase_lower_overlap_hi.tex
Hindi native-script paraphrase queries retrieve their Roman originals, comparing the lower-overlap half with all accepted generated paraphrases. Each transform uses its own layer selected by symmetric recall on intact calibration data; that layer is held fixed across the two subsets. This differs from the common corrected-calibration layer used for raw and corrected scores in the preceding paraphrase table. Saved candidate pools are preserved. Lower overlap is relative to this generated set, not a claim of little lexical overlap.

## paraphrase_lower_overlap_ur.tex
Urdu native-script paraphrase queries retrieve their Roman originals, comparing the lower-overlap half with all accepted generated paraphrases. Each transform uses its own layer selected by symmetric recall on intact calibration data; that layer is held fixed across the two subsets. This differs from the common corrected-calibration layer used for raw and corrected scores in the preceding paraphrase table. Saved candidate pools are preserved. Lower overlap is relative to this generated set, not a claim of little lexical overlap.

## paraphrase_word_overlap.tex
Generated paraphrases retain substantial word overlap. These are saved multiset-Dice distribution summaries; the lower half is selected within source with fixed tie breaking.

## prediction_original_all_agreement.tex
Dataset=original_all, outcome=agreement. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_original_all_joint_correct.tex
Dataset=original_all, outcome=joint_correct. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_original_attested_agreement.tex
Dataset=original_attested, outcome=agreement. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_original_attested_joint_correct.tex
Dataset=original_attested, outcome=joint_correct. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_word_composed_all_agreement.tex
Dataset=word_composed_all, outcome=agreement. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_word_composed_all_joint_correct.tex
Dataset=word_composed_all, outcome=joint_correct. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_word_composed_attested_agreement.tex
Dataset=word_composed_attested, outcome=agreement. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## prediction_word_composed_attested_joint_correct.tex
Dataset=word_composed_attested, outcome=joint_correct. B is surface baseline; N adds native confidence; N+raw and N+corr. add all-layer mean-pooled cosine features; Both uses surface plus both-side confidence. N-minus-B is the native-confidence increment; all cosine/Both increments are relative to N. Negative nats indicates improvement. Saved entity-bootstrap intervals are conditional on fitted out-of-fold predictions.

## compact_primary.tex
All controls and Roman hypotheses pass; Urdu Llama is not confirmed.

## compact_accuracy.tex
Clean-recipient accuracy and conditional Devanagari-right rescue, all fixed-window averages.

## compact_donors.tex
Subject/context contrasts and descriptive share of same-script whole-span effect.

## compact_romanizers.tex
Target-only selected-unit overlaps on matched Dakshina sentences.

## compact_fourrows.tex
Published / released reference / released matched / adaptation.

## compact_paraphrases.tex
Cross-script paraphrase recall@1 with article-bootstrap intervals; percent.
