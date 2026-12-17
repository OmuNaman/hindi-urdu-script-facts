# Prospective revision tests and decisions

Recorded 2026-09-29 before v3 inference or outcome analysis. Earlier v1/v2
results informed this plan; they remain exploratory. This commit is a public-in-
time record within the private repository, not an independent external registry.

## Evidence and claim discipline

The primary geometry evidence uses human-attested Dakshina native/Roman sentence
pairs. The third script, uroman, lexicon-composed questions, perturbations and
Gemini paraphrases are machine-rendered. There will be no new human annotation.
The release is a research artifact, not a validated benchmark. Remove human-review
placeholders from the new manuscript while preserving historical releases.
Confidence dominance, semantic invariance, and a subject-encoding explanation
are hypotheses: retain only conclusions supported by the specified outcomes.
Automatic consistency is not error-free text. Random noise experiments estimate
sensitivity, not a distribution-free upper bound on transliteration damage.

## B: geometry shortcuts (prospectively specified reanalysis)

Five pinned models; both source languages and three unordered script pairs, with
both retrieval directions. Use the existing 200 calibration and 800 evaluation
items per source. Never fit a transformation on evaluation items. Mean-content
pooling is primary. Add the input to block 0 as depth -1. Parameters are separate
condition means and a shared dimension mask from the two calibration conditions.
Remove a dimension if any calibration value is beyond t pooled scalar SD from
the pooled scalar mean, t in {4,6,8}; 6 is primary. Also report raw and centring-only.

Independently shuffle letter-bearing grapheme clusters within each word, keeping
digits, punctuation and whitespace positions; this destroys order, not the bag
of letters, and short/unchanged words must be counted. Strip digits, Latin-script
tokens and punctuation from each input as a separate diagnostic. Stripping Latin
necessarily empties most Roman sentences: report retention and unavailable cells,
never silently substitute a different stripping definition. The natural clean
subset excludes any native-side Unicode number or Latin letter, retaining its
original human Roman counterpart. Report paired full/clean results and denominators.

Fit each perturbation's primary transform on its own perturbed calibration items;
also test transferring the intact-calibration transform. Length-matched distractors
use target token counts within 10% of the query count. Always retain the gold;
report gold eligibility and a strict eligible-gold sensitivity. Report candidate
counts and query-specific chance. Length-only retrieval uses character and token
counts standardized by calibration variation; no textual features.

CSLS uses k=10 and both directions. On the complete previously encoded broader
pool (4762 Hindi, 4546 Urdu), evaluate the frozen 200 queries per source against
all candidates, report R@1, MRR and gold-minus-best-distractor margin. Bootstrap
articles; map missing IDs to singleton clusters and report missing counts.

Decision: transformed input-embedding R@1 >70%, clean-subset drop >20 percentage
points, or transformed character-shuffled R@1 >50% in a primary native/Roman cell
precludes using high transformed retrieval as evidence of shared meaning. Report
every model/cell, including Sarvam Urdu as a low-performing behavioral comparison;
do not assume it must be at chance. Holm-adjust the five-model/two-source families
for signed surface-control effects; heuristic cutoffs are descriptive gates.

## C1 and prediction

Coverage counts Unicode letter/mark words, excluding punctuation, blanks and
numbers. This fixes a discovered Hindi danda-boundary bug without modifying v2.
Choose 100% attestation if >=100 prompts/source; otherwise >=90%, and report if
still insufficient. Current input-only audit finds 152 Hindi and 253 Urdu at 100%.
Word composition uses the most frequent attested form, lexical tie-break; it is
machine composition, not human sentence writing. Preserve old rendering outputs
and evaluate the corrected renderer separately. Bootstrap by entity; Holm within
five-model rendering families for each source.

For agreement and joint correctness, use the original grouped 5-outer/3-inner
cross-validation, C={.01,.1,1,10}, inner log loss. Keep preprocessing inside folds.
Add chosen-option probability, top-two probability margin and four-option entropy
on both sides. After confidence, compare raw mean-cosine, transformed mean-cosine,
both, selected-unit overlap, raw activation overlap, available Gemma SAE overlaps,
and all available families. Transform parameters come only from natural calibration
items. Include sitelink popularity and Roman-subject/English-option character
similarity where obtainable, explicitly preserving missingness. Report AUC first,
log loss second, entity-bootstrap conditional intervals and Holm-adjusted tests
within each outcome/feature-block five-model family. Refit for the attested cohort
and corrected word-composed Roman sensitivity. This reuses previously observed
facts and is not an independent confirmatory behavioral test.

## C2-C6: exploratory automatic quality and sensitivity

Join lexicons on casefolded identical attested Roman forms, each supported >=2,
unique Hindi and Urdu word among all attested mappings, >=3 Unicode characters.
Report hutrans exact match and character edit rate both directions with pair-cluster
intervals; these are automatically mined pairs and can include homographs.
Compare hutrans, indic-trans, Aksharamukha on available third-script inputs, record
tool failures and supported routes. Consensus requires at least one pair exactly
equal or symmetric CER<.05. Report consensus membership for hutrans separately.
Round-trip consistency and target-lexicon coverage are proxies, not human WER.
Reanalyse third-script retrieval/behavior and source-by-script interaction on
consensus/proxy-clean subsets, with paired entity uncertainty and logistic mixed
model fact/relation intercepts if estimable. Source language is not randomized
vocabulary register. Noise at 2/5/10% independently substitutes or deletes valid
same-script grapheme clusters on human native inputs; use fixed seeds and report
achieved rates, accuracy/retrieval changes, not an asserted worst-case bound.

Paraphrases: all 400, original automatic-critic+number subset, and an additional
automatic English-backtranslation/LaBSE>=.85/number-and-entity-preservation subset.
Report raw and transformed distance differences, selecting layers solely by the
matching calibration geometry. Automatic entity matching has residual errors.

## D: exploratory intervention reanalysis and conditional fresh confirmation

Preserve the original failed middle-third gate table byte-for-byte. Reanalyse
all six directed cross-script donors, same-script, unrelated and self separately.
Net recovery subtracts the target-script unrelated-donor recovery within fact.
Report raw delta margins, patched-minus-target-clean margin, normalization by
Devanagari clean margin (only positive >.5), and the original clean-minus-corrupt
denominator at >.05 and >.5. Plot denominator distributions. Average the fixed
early window .10<=block_depth<=.35, depth=(block_index+1)/number_of_blocks;
do not select a peak from fresh data.

Only if surface diagnostics do not trigger the shortcut gate and exploratory
raw-margin/net-recovery effects support the encoding thesis, run a fresh 250-fact
cohort, 25/relation when feasible, from the larger Hindi/English join. Exclude all
exploratory fact triples and subject entities; record any relation shortfall before
inference. Primary Roman rendering uses fully attested word composition. If <100
fully attested fresh facts exist, the primary test is insufficient; report the
larger cohort as secondary. Fix and hash the cohort before paid inference.

Main four models: Qwen3-8B, Llama-3.1-8B, Gemma-2-9B, Sarvam-1; Qwen base secondary.
Primary metric is window-average net recovery with denominator>.5. Control: mean
net same-script recovery >=.25 in Devanagari in >=3/4 models. Hypothesis: Devanagari
donor exceeds same-script donor into Roman AND Urdu in >=3/4 models, after Holm
over the 8 directional model tests, with fact-clustered intervals excluding zero.
Include random other-subject same-script donor and whole-subject-span same-script
ceiling; do not call a ratio to a failed ceiling causal transfer. If either the
control or hypothesis fails, remove the causal thesis. If the surface gate fails,
skip this conditional run and retain only the exploratory interventions.

## Replication, vocabulary lens and writing

Audit the pinned Verma code and reproduce an original-data headline quantity with
unchanged scripts where dependencies/data allow, then use the same pipeline on
our data. Distinguish an algorithmic rerun from a full model/data reproduction.
Change background panel, thresholds, fraction, and unit type one at a time.
Missing assets and unsuccessful reruns remain explicit, never reported as success.
For RomanLens, use a known-next-word repetition/translation task with released code
if feasible; top-10 English-target/Roman-target/other-fragment/native/other classes,
with English and shuffled baselines. Otherwise demote the existing top-1 Latin
measurement to the appendix and remove it from the abstract.

Draft order: setup, surface geometry, prediction, rendering/interaction, causal
results, vocabulary diagnostic. Appendices retain LAPE/SAE, lexical study, grids,
sweeps. Label prospective reused-data analyses as such, fresh confirmation only
when actually run, and everything else exploratory. Retain BF16 variability,
machine-rendered text, template provenance, English-option recognition, article
cluster leakage and absence of new human validation. Scientific prose omits
internal execution/budget language; execution records remain separate.
