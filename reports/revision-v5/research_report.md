# Research report — revision 5

**The pre-planned diacritics-preserving condition reproduces all 40 digitized raw-neuron bars across both models** (maximum absolute difference below 0.000001). The frozen ASCII-primary Hindi check fails in both models, so its recorded verdict remains **not reproduced in our environment, under the frozen ASCII-primary definition**. The numerical evidence strongly identifies diacritics-preserving ICU as the variant underlying Figures 2 and 8. We do not switch the frozen primary after seeing results. Its stop rule prevents Rows 3–4, matched human-versus-ICU tests, downstream ablations, factorial and SAE extension in this revision. Their absence is not a negative experimental finding.

| Model | Source | Digitized | ASCII result [95% CI] | Difference | ±0.03 |
| --- | --- | --- | --- | --- | --- |
| Gemma 2 2B | Figure 8 | 0.101512 | 0.160858 [0.155, 0.168] | +0.059346 | Fail |
| Llama 3.2 1B | Figure 2 | 0.102941 | 0.168459 [0.161, 0.174] | +0.065518 | Fail |

The full manuscript and retained evidence follow. All new reference values, source digitizations and conditional experiment statuses are also exported as CSV. Earlier versions remain unchanged.

# Same Words, Three Scripts: Measurement Dependence and Causal Transfer

Extended research manuscript, revision 5. This is a working draft with complete tables and an audit appendix, not a claim of acceptance or a camera-ready paper.

## Abstract

Do multilingual language models share meaning across writing systems, or do their representations chiefly track script? Existing studies differ in language, model and measurement. We examine Hindi- and Urdu-source sentences across Devanagari, Perso-Arabic and Roman renderings, separating human-attested sentence pairs from machine-rendered questions. We decompose language-associated unit overlap into target-text and background-panel changes, add stronger surface controls to representation retrieval, and preregister an independent subject-token intervention on 250 fresh facts. All five models pass the same-intervention positive control. Devanagari donors improve raw logit margin over same-script donors in all five models for Roman targets and four for Urdu-script targets, satisfying the frozen four-of-five rule for both. Llama's Urdu effect does not pass. The effect is smaller on fully attested Roman questions in several models, and only 16 Urdu renderings meet the automatic tool-agreement rule. A separately frozen eleven-language reference experiment reproduces all 40 digitized raw-neuron bars when ICU preserves diacritics. Its ASCII-primary gate fails and the declared downstream stop rule is retained. Unchanged English activation counts nevertheless receive different selected-unit identities when the background panel changes. These results support a task-specific causal transfer effect while showing why selected-unit overlap and high retrieval cannot alone establish script-independent semantics.

## 1. Motivation and measurement distinctions

[RomanLens](https://aclanthology.org/2025.findings-acl.1354/) uses intermediate decoding to investigate latent romanization. [Verma et al.](https://arxiv.org/abs/2604.05090) study language-associated neurons and SAE features and report large changes under romanization. [Karne](https://arxiv.org/abs/2603.08869) studies feature overlap across Serbian scripts, including a paraphrase comparison. These are different operational questions: what the final vocabulary reads out, which units a contrastive selector assigns to a language, how paired vectors align, and whether a transferred state changes an answer.

Our design puts several measurements on shared model and data conditions, but it does not reproduce every original setting. The earlier diagnostic panel has nine languages; this revision adds a separately frozen full eleven-language released-pipeline reproduction; the SAE architecture and language setting differ from the Serbian study. We therefore distinguish controlled within-study findings from exact replications. We do not infer that an entire published conclusion is an artifact from one diagnostic.

The causal claim is also separate from the geometry claim. A donor-state intervention can improve an answer without demonstrating a single shared semantic space. Conversely, high vector retrieval can depend on transliteration correspondences, length or surface structure. Predicting answer agreement must be evaluated beyond readily available model confidence.

## 2. Data, models and inferential scope

The core sentence data are 1,000 Hindi-source and 1,000 Urdu-source Dakshina items. Each source has 200 calibration and 800 evaluation items. Native text and Roman versions are upstream human-attested; the third script is machine-transliterated. Source-language origin is not a randomized vocabulary-register label. The retained 145-concept lexical comparison is a separate, narrow register probe.

The original behavioral task has 461 common facts and 448 subject entities, rendered in seven source/script conditions with identical four-way English answer candidates. This is controlled recognition rather than unrestricted factual generation. Hindi- and Urdu-source questions can differ lexically; script contrasts are within a source. The word-composed Roman condition assembles attested Dakshina word forms and uses uroman for missing words. It is machine-composed, not a human-written question condition. No new human review was performed or claimed.

The five principal checkpoints are Qwen3 8B, Qwen3 8B Base, Llama 3.1 8B, Gemma 2 9B and Sarvam 1, at pinned revisions. Sarvam is approximately 2B; the five checkpoints are neither size-matched nor five independent families. Both Qwen checkpoints count under the user-frozen primary rule, with their shared pretraining explicitly acknowledged. Gemma 2 2B and Llama 3.2 1B are additional released-pipeline comparison models. All experiments are inference only.

Sentence estimates use 2,000 article-cluster bootstrap draws; the split is item-disjoint but not article-disjoint, and the retained unseen-article sensitivity is reported separately. Original behavioral estimates use entity-cluster resampling. Fresh causal estimates resample whole facts. Item-level neuron counts support 50 paired sentence bootstraps with a newly fitted selector in each draw; those interval endpoints have coarse Monte Carlo resolution.

## 3. Independent preregistered causal confirmation

The final protocol and code were committed before cohort selection, with the subsequent cohort manifest fixing raw-source hashes, seed 20261002, selected identities and rendered text. Earlier prospective versions were superseded before selection. The final code state is recorded in the manifest; the statement “The geometry fallback rule gated a different claim; this causal test is pre-registered separately” is retained. This is a prospectively locked follow-up motivated by exploratory results, not a claim that the entire project was preregistered from inception.

We draw 250 fresh Hindi/English joined facts, excluding exploratory target subjects and previously evaluated triples. The planned availability rule yields relation counts P36=29, P19=4, P20=25, P17=29, P27=29, P30=29, P37=29, P103=29, P140=28 and P159=19. Place of birth and headquarters cannot supply 25 fresh eligible facts; the committed round-robin rule allocates their shortfalls. Five subjects appeared under other relations in the older 461-fact task. All 250 fresh facts have locatable spans in all five models, so no token-span exclusions occur.

We replace the post-block residual at the last subject token in a subject-swapped recipient. Donors are same-script clean, each other script separately, unrelated same-script, and self. The margin is the original-answer-option logit minus the swapped-subject-answer-option logit. The primary contrast subtracts same-script-donor margin from Devanagari-donor margin in the same recipient. Each fact averages this contrast over layers with zero-based index/(L-1) in [0.10, 0.35]. No peak is selected. We use 2,000 fact-bootstrap draws, one-sided tests, and Holm correction across Roman and Urdu targets within each model.

The positive control uses the same last-token intervention into Devanagari: same-script minus unrelated margin must have positive mean and one-sided 95% lower bound above zero. A model/target is confirmed only when this control and its corrected primary test both pass. Each target needs at least four of all five models; failed controls remain in the denominator. Roman-only success is partial; Urdu-only success is not confirmed. Whole-span patching is descriptive and does not satisfy this gate.

### 3.1 Primary result


| Model | Control mean; lower bound | Roman gain [95% CI] | Holm p | Urdu gain [95% CI] | Holm p |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B | 2.208; lower 1.744 | 0.774 [0.462, 1.106] | 0.0010 | 0.832 [0.594, 1.092] | 0.0010 |
| Qwen3 8B Base | 1.136; lower 0.936 | 0.506 [0.358, 0.667] | 0.0010 | 0.402 [0.299, 0.510] | 0.0010 |
| Llama 3.1 8B | 0.377; lower 0.290 | 0.115 [0.037, 0.190] | 0.0040 | 0.047 [-0.022, 0.116] | 0.0955 |
| Gemma 2 9B | 0.428; lower 0.311 | 0.239 [0.162, 0.323] | 0.0010 | 0.179 [0.113, 0.250] | 0.0010 |
| Sarvam 1 | 0.609; lower 0.475 | 0.313 [0.228, 0.407] | 0.0010 | 0.359 [0.281, 0.444] | 0.0010 |


All five positive controls pass. Roman is confirmed in 5/5 models and Urdu script in 4/5. The overall frozen decision is **confirmed**. Llama's Urdu interval includes zero and its adjusted p-value is 0.0955. The same model-level conclusions hold with Holm correction across all ten primary tests; the three-of-four sensitivity excluding Sarvam also passes. Confidence intervals in the table are two-sided for presentation; the decision uses the specified one-sided tests.

The intervention is evidence that a Devanagari subject state can improve these corrupted recognition prompts relative to the corresponding same-script state. It does not establish that every language uses a common semantic code, that the effect is wholly semantic, or that deployment should replace a user's script. Donor residuals include preceding context as well as subject information, and off-manifold patching remains a limitation.


![01_causal_primary](figures/01_causal_primary.png)

Paired raw-margin gains in the frozen window. Every model uses all 250 fresh facts. Llama Urdu is retained as a non-confirmed result.


### 3.2 Rescue of clean-prompt errors

For each target, the descriptive rescue cohort contains facts answered incorrectly in that clean target script but correctly in clean Devanagari. We patch into the clean target, average the flip indicator across window layers per fact, and compare Devanagari, same-script and unrelated donors. Same-script clean-to-clean patching is an identity check and produces zero rescue here. Unrelated donors can change answers, so their nonzero rescue is an essential comparator. These conditional rescue rates are not overall accuracy gains.


![04_clean_rescue](figures/04_clean_rescue.png)

Clean-recipient rescue, with fact-bootstrap intervals. The underlying cohort is selected by baseline correctness, as preregistered, and varies by model and target.


| Model | Target | Eligible n | Devanagari % [CI] | Same % [CI] | Unrelated % [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B | roman | 50 | 47.8 [35.5, 59.3] | 0.0 [0.0, 0.0] | 11.6 [4.7, 20.2] |
| Qwen3 8B | urdu | 70 | 47.1 [36.8, 57.6] | 0.0 [0.0, 0.0] | 20.0 [12.2, 28.6] |
| Qwen3 8B Base | roman | 61 | 48.6 [37.7, 59.6] | 0.0 [0.0, 0.0] | 9.1 [3.6, 16.4] |
| Qwen3 8B Base | urdu | 72 | 36.7 [27.2, 46.5] | 0.0 [0.0, 0.0] | 19.1 [10.8, 27.6] |
| Llama 3.1 8B | roman | 61 | 32.3 [23.7, 40.5] | 0.0 [0.0, 0.0] | 9.8 [4.2, 16.2] |
| Llama 3.1 8B | urdu | 60 | 26.7 [18.3, 35.5] | 0.0 [0.0, 0.0] | 13.1 [6.7, 20.7] |
| Gemma 2 9B | roman | 56 | 46.4 [35.7, 57.7] | 0.0 [0.0, 0.0] | 7.3 [2.1, 13.8] |
| Gemma 2 9B | urdu | 52 | 35.4 [24.4, 48.1] | 0.0 [0.0, 0.0] | 8.7 [2.9, 15.8] |
| Sarvam 1 | roman | 56 | 33.4 [24.2, 42.9] | 0.0 [0.0, 0.0] | 9.4 [4.8, 15.1] |
| Sarvam 1 | urdu | 121 | 35.1 [28.7, 41.7] | 0.0 [0.0, 0.0] | 7.3 [4.3, 10.7] |


### 3.3 Rendering quality qualifies the causal interpretation

The fully attested Roman subset contains 82 facts; the remaining 168 use at least one fallback word form. The hutrans tool-agreement subset contains only 16 facts, with 234 outside it. Agreement is an automatic proxy, not a correctness certificate. The Roman donor advantage is smaller on fully attested items for Qwen, Qwen Base and Llama, with descriptive difference intervals below zero. Llama's attested-subset point estimate is slightly negative and its interval spans zero. Gemma and Sarvam do not show the same clear attenuation. These observations do not alter the primary decision, but prevent a claim that transliteration quality has been ruled out. The small Urdu agreement subset gives imprecise estimates.


![11_quality_strata](figures/11_quality_strata.png)

Rendering-quality strata are descriptive. Between-stratum contrasts and counts are retained; no equivalence conclusion is inferred from overlapping or similar estimates.


| Model | Target | Attested/agreed n | Gain [CI] | Other n | Gain [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B | roman | 82 | 0.340 [-0.103, 0.828] | 168 | 0.986 [0.572, 1.430] |
| Qwen3 8B | urdu | 16 | 0.803 [-0.089, 1.855] | 234 | 0.834 [0.583, 1.103] |
| Qwen3 8B Base | roman | 82 | 0.261 [0.090, 0.437] | 168 | 0.625 [0.401, 0.854] |
| Qwen3 8B Base | urdu | 16 | 0.365 [0.023, 0.767] | 234 | 0.404 [0.296, 0.517] |
| Llama 3.1 8B | roman | 82 | -0.045 [-0.167, 0.069] | 168 | 0.193 [0.096, 0.289] |
| Llama 3.1 8B | urdu | 16 | 0.121 [-0.140, 0.392] | 234 | 0.042 [-0.029, 0.117] |
| Gemma 2 9B | roman | 82 | 0.208 [0.072, 0.343] | 168 | 0.254 [0.159, 0.357] |
| Gemma 2 9B | urdu | 16 | 0.114 [-0.026, 0.275] | 234 | 0.184 [0.114, 0.258] |
| Sarvam 1 | roman | 82 | 0.391 [0.213, 0.597] | 168 | 0.275 [0.181, 0.377] |
| Sarvam 1 | urdu | 16 | 0.348 [0.051, 0.717] | 234 | 0.360 [0.279, 0.451] |


### 3.4 Direction, donor strength and normalized recovery

The direction analysis compares the same-script-adjusted Devanagari-to-Roman gain with the Roman-to-Devanagari gain. It is secondary and cannot rescue a failed primary test. Relation-adjusted donor-strength regressions are positive for both targets in all five models: larger clean Devanagari margin advantages accompany larger intervention gains. This supports a donor-strength association; it does not identify a unique subject-encoding mechanism. Raw-margin slopes are primary within this descriptive analysis, and net-recovery slopes are retained to expose ratio coupling. The preserved exploratory cohort is analyzed separately and used uroman rather than the fresh word-composed Roman rendering.


![12_donor_strength](figures/12_donor_strength.png)

Relation-adjusted slopes from per-fact raw gains. The complete tables also include unadjusted slopes and denominator-filtered recovery outcomes.


| Model | Direction contrast [CI] | Roman slope [CI] | Urdu slope [CI] |
| --- | --- | --- | --- |
| Qwen3 8B | 1.488 [0.874, 2.136] | 0.355 [0.260, 0.440] | 0.208 [0.151, 0.271] |
| Qwen3 8B Base | 1.045 [0.743, 1.362] | 0.383 [0.287, 0.472] | 0.196 [0.136, 0.261] |
| Llama 3.1 8B | 0.262 [0.102, 0.427] | 0.220 [0.165, 0.273] | 0.206 [0.148, 0.264] |
| Gemma 2 9B | 0.468 [0.307, 0.642] | 0.258 [0.195, 0.322] | 0.160 [0.097, 0.222] |
| Sarvam 1 | 0.748 [0.565, 0.960] | 0.124 [0.047, 0.190] | 0.180 [0.127, 0.237] |


Net recovery divides patched-minus-corrupt margin by clean-minus-corrupt margin, then subtracts unrelated recovery. Eligibility is assessed separately for each target at D>0.5 and D>0.05. These filtered cohorts differ, so raw and normalized results are not interchangeable.

| Model | Target | n, D>0.5 | Net gain [CI] | n, D>0.05 | Net gain [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B | roman | 217 | 0.206 [0.103, 0.332] | 224 | 0.359 [0.099, 0.803] |
| Qwen3 8B | urdu | 214 | 0.190 [0.108, 0.275] | 222 | 0.450 [0.140, 1.101] |
| Qwen3 8B Base | roman | 193 | 0.195 [0.115, 0.293] | 219 | 0.358 [0.174, 0.632] |
| Qwen3 8B Base | urdu | 189 | 0.178 [0.119, 0.243] | 221 | 0.245 [0.176, 0.324] |
| Llama 3.1 8B | roman | 175 | 0.093 [0.033, 0.166] | 213 | 0.287 [0.169, 0.423] |
| Llama 3.1 8B | urdu | 176 | 0.023 [-0.015, 0.067] | 213 | 0.099 [0.012, 0.205] |
| Gemma 2 9B | roman | 186 | 0.157 [0.089, 0.235] | 213 | 0.345 [0.179, 0.587] |
| Gemma 2 9B | urdu | 171 | 0.090 [0.055, 0.127] | 211 | 0.179 [0.075, 0.349] |
| Sarvam 1 | roman | 183 | 0.124 [0.089, 0.161] | 213 | 0.272 [0.163, 0.420] |
| Sarvam 1 | urdu | 33 | 0.396 [0.225, 0.586] | 105 | 0.973 [0.570, 1.450] |


## 4. Unit-selection identity controls (retained nine-language diagnostic)

LAPE assigns units relative to a language panel. A=native target/native background; B=native target/Roman background; C=Roman target/native background; D=Roman target/Roman background. We report A-C (target only), A-B (background only), and A-D (both). Changing the background holds the target's activation probabilities exactly fixed; any selected-set change in that comparison cannot be attributed to a change in the target representation.

We use the nine cached released FLORES development languages, 997 sentences each, with the released ICU ASCII romanizer. English and Spanish are audited controls, not assumed perfectly identical strings: punctuation and accents can change. Exactly 960/997 English strings and 73/997 Spanish strings retain identical text and token sequences. Spanish is therefore not a literal unchanged-text control. A separate strict identity analysis copies native target counts into the Roman column exactly. We retain the original Gemma 2B aggregate counts and separately collect lossless per-sentence positive activation counts, including BOS and excluding padding. Gemma 2B uses float32; the five main models use BF16. Fixed batch-one comparisons quantify numerical changes. The 50 paired sentence bootstraps refit the whole selector at 0.5%, 1%, 2% and 5% selection fractions.

Batch shape changes some activation signs. Across the fixed audit sentences, the largest per-unit positive-token count difference is 1 for float32 Gemma 2B and 6-12 for the BF16 models. These are recorded rather than treated as zero. The bootstrap intervals condition on the saved count tensors and do not include numerical variation across kernel/batch configurations. The strict copied-count background control remains exact by construction; newly counted 2B point values need not be bit-identical to the preserved batch-one released run.


![05_identity_2b](figures/05_identity_2b.png)

The nine-language Gemma 2B decomposition with newly collected per-item counts and bootstrap intervals. The original saved-count point estimates are retained separately.


![05_identity_main](figures/05_identity_main.png)

The same decomposition on all five main models. A low A-D overlap combines two interventions and is not an isolated measure of script change.


### Gemma 2 2B at 1% selection

| Target | Target-only Jaccard [CI] | Background-only [CI] | Both-change [CI] |
| --- | --- | --- | --- |
| Hindi | 0.100 [0.095, 0.104] | 0.184 [0.183, 0.193] | 0.144 [0.138, 0.151] |
| Urdu | 0.191 [0.185, 0.194] | 0.194 [0.186, 0.197] | 0.120 [0.117, 0.124] |
| English | 1.000 [0.992, 1.000] | 0.144 [0.132, 0.150] | 0.144 [0.129, 0.150] |
| Spanish | 0.877 [0.860, 0.891] | 0.202 [0.196, 0.207] | 0.225 [0.222, 0.233] |
| Japanese | 0.050 [0.048, 0.052] | 0.233 [0.229, 0.245] | 0.044 [0.041, 0.049] |
| Korean | 0.031 [0.028, 0.032] | 0.219 [0.210, 0.222] | 0.057 [0.056, 0.059] |


### Qwen3 8B at 1% selection

| Target | Target-only Jaccard [CI] | Background-only [CI] | Both-change [CI] |
| --- | --- | --- | --- |
| Hindi | 0.290 [0.284, 0.295] | 0.286 [0.280, 0.291] | 0.241 [0.237, 0.247] |
| Urdu | 0.258 [0.253, 0.262] | 0.288 [0.284, 0.296] | 0.239 [0.234, 0.244] |
| English | 0.998 [0.991, 1.000] | 0.176 [0.162, 0.185] | 0.176 [0.163, 0.185] |
| Spanish | 0.926 [0.918, 0.933] | 0.326 [0.321, 0.329] | 0.328 [0.324, 0.333] |
| Japanese | 0.057 [0.055, 0.059] | 0.398 [0.390, 0.399] | 0.050 [0.046, 0.051] |
| Korean | 0.056 [0.055, 0.057] | 0.382 [0.374, 0.388] | 0.094 [0.092, 0.095] |


### Qwen3 8B Base at 1% selection

| Target | Target-only Jaccard [CI] | Background-only [CI] | Both-change [CI] |
| --- | --- | --- | --- |
| Hindi | 0.291 [0.284, 0.299] | 0.293 [0.289, 0.299] | 0.235 [0.231, 0.242] |
| Urdu | 0.231 [0.226, 0.236] | 0.294 [0.290, 0.297] | 0.236 [0.231, 0.240] |
| English | 0.998 [0.992, 1.000] | 0.144 [0.131, 0.150] | 0.142 [0.131, 0.149] |
| Spanish | 0.912 [0.907, 0.923] | 0.343 [0.341, 0.349] | 0.352 [0.349, 0.358] |
| Japanese | 0.064 [0.062, 0.065] | 0.382 [0.374, 0.388] | 0.050 [0.048, 0.053] |
| Korean | 0.053 [0.051, 0.054] | 0.381 [0.375, 0.388] | 0.088 [0.087, 0.091] |


### Llama 3.1 8B at 1% selection

| Target | Target-only Jaccard [CI] | Background-only [CI] | Both-change [CI] |
| --- | --- | --- | --- |
| Hindi | 0.308 [0.306, 0.318] | 0.238 [0.233, 0.243] | 0.228 [0.221, 0.231] |
| Urdu | 0.322 [0.315, 0.325] | 0.206 [0.199, 0.207] | 0.187 [0.183, 0.191] |
| English | 1.000 [0.986, 1.000] | 0.110 [0.104, 0.114] | 0.110 [0.104, 0.114] |
| Spanish | 0.856 [0.842, 0.865] | 0.213 [0.208, 0.217] | 0.211 [0.209, 0.216] |
| Japanese | 0.076 [0.074, 0.079] | 0.273 [0.267, 0.276] | 0.092 [0.086, 0.095] |
| Korean | 0.042 [0.040, 0.044] | 0.313 [0.308, 0.323] | 0.071 [0.069, 0.073] |


### Gemma 2 9B at 1% selection

| Target | Target-only Jaccard [CI] | Background-only [CI] | Both-change [CI] |
| --- | --- | --- | --- |
| Hindi | 0.198 [0.191, 0.202] | 0.240 [0.233, 0.246] | 0.212 [0.205, 0.216] |
| Urdu | 0.231 [0.228, 0.234] | 0.277 [0.273, 0.280] | 0.166 [0.163, 0.170] |
| English | 1.000 [0.992, 1.000] | 0.165 [0.157, 0.173] | 0.166 [0.158, 0.176] |
| Spanish | 0.878 [0.868, 0.883] | 0.307 [0.303, 0.313] | 0.341 [0.336, 0.346] |
| Japanese | 0.068 [0.065, 0.072] | 0.259 [0.258, 0.267] | 0.060 [0.058, 0.061] |
| Korean | 0.073 [0.071, 0.074] | 0.265 [0.264, 0.275] | 0.103 [0.100, 0.106] |


### Sarvam 1 at 1% selection

| Target | Target-only Jaccard [CI] | Background-only [CI] | Both-change [CI] |
| --- | --- | --- | --- |
| Hindi | 0.049 [0.047, 0.053] | 0.174 [0.168, 0.174] | 0.007 [0.005, 0.008] |
| Urdu | 0.116 [0.115, 0.122] | 0.112 [0.105, 0.115] | 0.044 [0.041, 0.048] |
| English | 0.996 [0.976, 1.000] | 0.045 [0.042, 0.048] | 0.045 [0.042, 0.048] |
| Spanish | 0.780 [0.773, 0.793] | 0.102 [0.100, 0.105] | 0.113 [0.110, 0.116] |
| Japanese | 0.030 [0.030, 0.031] | 0.134 [0.126, 0.145] | 0.025 [0.024, 0.026] |
| Korean | 0.022 [0.021, 0.023] | 0.117 [0.115, 0.129] | 0.013 [0.012, 0.014] |


For Gemma 2B, the both-change Hindi-minus-English interval includes zero, whereas the Urdu-minus-English interval is below zero. Under target-only change, both languages have much lower overlap than English. Thus the identity-floor observation does not erase all target-script sensitivity. It shows why both factors must be separated. These selected-unit sets are not themselves semantic representations, and the reduced nine-language panel does not reproduce the paper's exact eleven-language setting. Results from the main models and all fractions are retained without choosing the most favorable threshold.


![06_identity_floor](figures/06_identity_floor.png)

Paired Hindi-minus-English and Urdu-minus-English differences under each factorial contrast. Fifty resamples give coarser interval endpoints than the 2,000-draw causal analysis.


## 4a. Full eleven-language released-pipeline reproduction

We now have access to all eleven FLORES+ dev languages. The panel comes from the released shell script, with 997 aligned sentences per language. Marathi and Bulgarian fill the two gaps in the earlier cache. All nine cached text sequences match the fresh pinned download exactly. The original cache revision itself is unknown. FLORES+ text is not redistributed publicly.

Before revision-v5 inference, commit **31ba168** froze the repository, dataset and model revisions, figure digitization, Hindi headline targets, ±0.03 absolute tolerance and the ASCII primary variant. We used the authors' ICU romanizer in both ASCII and diacritics-preserving modes. Figure captions do not identify the variant; choosing ASCII from the released shell scripts is an explicit operational assumption, not a verified property of the published bars. The diacritics result cannot replace the primary after inspection.

An isolated fresh environment still encountered the repository's circular import. An exact saved diff changes only the path import; counting and selection bodies are unchanged. The table therefore says “released code with import-only repair.” Default model loading uses float32, batch size one, default BOS, >0 activation, global 95th-percentile activity assignment and global lowest-entropy 1% unit selection. No layer maximum is selected.

Independent per-sentence counts must equal every released aggregate and token total, and their point selected-unit identities must equal the released selector. Confidence intervals use 50 paired sentence-level refits across all languages and variants, including re-estimation of thresholds and unit sets. These are coarse percentile intervals, not uncertainty intervals for digitizing the published figure. Published bars have no available sampling intervals. The headline decision compares the point estimate to the frozen tolerance.

| Model | Source | Digitized | ASCII result [95% CI] | Difference | ±0.03 |
| --- | --- | --- | --- | --- | --- |
| Gemma 2 2B | Figure 8 | 0.101512 | 0.160858 [0.155, 0.168] | +0.059346 | Fail |
| Llama 3.2 1B | Figure 2 | 0.102941 | 0.168459 [0.161, 0.174] | +0.065518 | Fail |

**The pre-planned diacritics-preserving condition reproduces all 40 digitized raw-neuron bars across both models** (maximum absolute difference below 0.000001). The frozen ASCII-primary Hindi check fails in both models, so its recorded verdict remains **not reproduced in our environment, under the frozen ASCII-primary definition**. The numerical evidence strongly identifies diacritics-preserving ICU as the variant underlying Figures 2 and 8. We do not switch the frozen primary after seeing results. Its stop rule prevents Rows 3–4, matched human-versus-ICU tests, downstream ablations, factorial and SAE extension in this revision. Their absence is not a negative experimental finding.

| Model | Roman variant | Bars within ±0.03 | Maximum absolute difference |
| --- | --- | --- | --- |
| Gemma 2 2B | ascii | 16/20 | 0.05999417 |
| Gemma 2 2B | diacritics | 20/20 | 0.00000055 |
| Llama 3.2 1B | ascii | 17/20 | 0.08552886 |
| Llama 3.2 1B | diacritics | 20/20 | 0.00000060 |

![Frozen reference](figures/v5_01_frozen_reference.png)

Frozen Hindi targets and their acceptance bands. Points and intervals show our full-panel results. The diacritics-preserving result matches the published bars and is reported separately; it does not retroactively substitute for the ASCII primary.

### Four-row comparison

| Model | Row | Setup | Result |
| --- | --- | --- | --- |
| Gemma 2 2B | 1 | Published Hindi raw-neuron bar | 0.101512; CI unavailable |
| Gemma 2 2B | 2 | Released code + import-only repair; FLORES+ full 11 | ASCII: 0.160858 [0.155, 0.168]; diacritics: 0.101512 [0.096, 0.105] |
| Gemma 2 2B | 3 | Released code; Dakshina human Roman | Not run: pre-registered stop rule |
| Gemma 2 2B | 4 | Our adaptation; same Dakshina items | Not run: pre-registered stop rule |
| Llama 3.2 1B | 1 | Published Hindi raw-neuron bar | 0.102941; CI unavailable |
| Llama 3.2 1B | 2 | Released code + import-only repair; FLORES+ full 11 | ASCII: 0.168459 [0.161, 0.174]; diacritics: 0.102941 [0.101, 0.112] |
| Llama 3.2 1B | 3 | Released code; Dakshina human Roman | Not run: pre-registered stop rule |
| Llama 3.2 1B | 4 | Our adaptation; same Dakshina items | Not run: pre-registered stop rule |

### Gemma 2 2B: every language and both romanizers

![Full panel](figures/v5_02_panel_gemma-2-2b.png)

All eleven languages, with 95% sentence-bootstrap intervals. Published points are digitized from raw-neuron bars in Figures 2 or 8; English has no corresponding published bar. No language or variant is omitted for failing to match.


Roman versus same-language native.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.084 | 0.136 [0.127, 0.138] | 0.084 [0.081, 0.089] | +0.052 |
| Bulgarian | 0.096 | 0.096 [0.095, 0.100] | 0.096 [0.094, 0.101] | +0.001 |
| Chinese | 0.119 | 0.123 [0.120, 0.126] | 0.119 [0.114, 0.120] | +0.004 |
| English | Unavailable | 0.172 [0.150, 0.177] | 0.138 [0.125, 0.144] | — |
| Hindi | 0.102 | 0.161 [0.155, 0.168] | 0.102 [0.096, 0.105] | +0.059 |
| Japanese | 0.042 | 0.048 [0.046, 0.052] | 0.042 [0.039, 0.045] | +0.006 |
| Korean | 0.058 | 0.064 [0.060, 0.067] | 0.058 [0.055, 0.061] | +0.006 |
| Marathi | 0.065 | 0.086 [0.082, 0.089] | 0.065 [0.064, 0.068] | +0.021 |
| Russian | 0.155 | 0.154 [0.145, 0.159] | 0.155 [0.147, 0.161] | -0.001 |
| Spanish | 0.193 | 0.239 [0.236, 0.247] | 0.193 [0.186, 0.199] | +0.046 |
| Urdu | 0.072 | 0.132 [0.128, 0.135] | 0.072 [0.068, 0.074] | +0.060 |

Roman versus native English.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.000 | 0.000 [0.000, 0.004] | 0.000 [0.000, 0.002] | +0.000 |
| Bulgarian | 0.013 | 0.014 [0.014, 0.014] | 0.013 [0.010, 0.016] | +0.001 |
| Chinese | 0.001 | 0.002 [0.002, 0.002] | 0.001 [0.001, 0.001] | +0.001 |
| English | Unavailable | 0.172 [0.150, 0.177] | 0.138 [0.125, 0.144] | — |
| Hindi | 0.000 | 0.000 [0.000, 0.003] | 0.000 [0.000, 0.003] | +0.000 |
| Japanese | 0.002 | 0.003 [0.003, 0.003] | 0.002 [0.002, 0.002] | +0.001 |
| Korean | 0.002 | 0.001 [0.001, 0.001] | 0.002 [0.002, 0.002] | -0.000 |
| Marathi | 0.000 | 0.000 [0.000, 0.003] | 0.000 [0.000, 0.002] | +0.000 |
| Russian | 0.013 | 0.014 [0.011, 0.014] | 0.013 [0.009, 0.013] | +0.000 |
| Spanish | 0.021 | 0.024 [0.021, 0.026] | 0.021 [0.017, 0.022] | +0.002 |
| Urdu | 0.003 | 0.003 [0.003, 0.006] | 0.003 [0.003, 0.003] | -0.000 |

### Llama 3.2 1B: every language and both romanizers

![Full panel](figures/v5_02_panel_Llama-3.2-1B.png)

All eleven languages, with 95% sentence-bootstrap intervals. Published points are digitized from raw-neuron bars in Figures 2 or 8; English has no corresponding published bar. No language or variant is omitted for failing to match.


Roman versus same-language native.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.068 | 0.071 [0.066, 0.077] | 0.068 [0.063, 0.072] | +0.002 |
| Bulgarian | 0.107 | 0.126 [0.115, 0.127] | 0.107 [0.103, 0.111] | +0.019 |
| Chinese | 0.052 | 0.055 [0.052, 0.056] | 0.052 [0.049, 0.054] | +0.003 |
| English | Unavailable | 0.117 [0.105, 0.132] | 0.093 [0.088, 0.102] | — |
| Hindi | 0.103 | 0.168 [0.161, 0.174] | 0.103 [0.101, 0.112] | +0.066 |
| Japanese | 0.061 | 0.049 [0.048, 0.054] | 0.061 [0.058, 0.065] | -0.011 |
| Korean | 0.059 | 0.069 [0.068, 0.074] | 0.059 [0.059, 0.076] | +0.010 |
| Marathi | 0.075 | 0.105 [0.102, 0.111] | 0.075 [0.073, 0.081] | +0.030 |
| Russian | 0.168 | 0.158 [0.152, 0.163] | 0.168 [0.162, 0.174] | -0.010 |
| Spanish | 0.139 | 0.146 [0.146, 0.161] | 0.139 [0.137, 0.148] | +0.007 |
| Urdu | 0.055 | 0.141 [0.134, 0.148] | 0.055 [0.054, 0.059] | +0.086 |

Roman versus native English.

| Language | Published | ASCII [95% CI] | Diacritics [95% CI] | ASCII − paper |
| --- | --- | --- | --- | --- |
| Bengali | 0.005 | 0.008 [0.008, 0.008] | 0.005 [0.005, 0.005] | +0.003 |
| Bulgarian | 0.024 | 0.019 [0.015, 0.020] | 0.024 [0.019, 0.025] | -0.005 |
| Chinese | 0.006 | 0.009 [0.007, 0.009] | 0.006 [0.006, 0.006] | +0.003 |
| English | Unavailable | 0.117 [0.105, 0.132] | 0.093 [0.088, 0.102] | — |
| Hindi | 0.006 | 0.009 [0.009, 0.009] | 0.006 [0.006, 0.006] | +0.003 |
| Japanese | 0.012 | 0.013 [0.013, 0.014] | 0.012 [0.011, 0.012] | +0.002 |
| Korean | 0.005 | 0.006 [0.006, 0.006] | 0.005 [0.005, 0.007] | +0.001 |
| Marathi | 0.004 | 0.007 [0.007, 0.007] | 0.004 [0.004, 0.004] | +0.003 |
| Russian | 0.021 | 0.018 [0.014, 0.019] | 0.021 [0.017, 0.021] | -0.003 |
| Spanish | 0.030 | 0.026 [0.021, 0.030] | 0.030 [0.024, 0.035] | -0.004 |
| Urdu | 0.009 | 0.006 [0.006, 0.006] | 0.009 [0.009, 0.009] | -0.003 |

### Interpretation and execution record

A failed ASCII-primary gate is not evidence that the paper's raw-neuron figures cannot be reproduced. The already scheduled diacritics condition matches all 20 raw bars per model, including both Roman-versus-native and Roman-versus-English comparisons, to less than one millionth. Both variants used the same models, eleven-language data, counting and selection settings. Thus preserving versus removing diacritics explains this published-figure mismatch within the reference experiment. This is strong numerical evidence about the figures' variant, not a claim to have obtained the authors' run metadata. No new variant was chosen or run after inspecting results. The prepared but gated ablations cannot explain a Dakshina-versus-FLORES or adaptation gap because those runs were not performed. Earlier nine-language diagnostics are not relabeled as the full eleven-language factorial.

The pristine import failure and all runtime failures are retained. In the first GPU batch, reuse of a fixed temporary directory failed when a worker received its second task, and the driver cancelled four siblings. Llama ASCII completed successfully. Recovery used unique temporary directories and reused only complete 997-sentence language aggregates, recording source paths and hashes. An independent count audit still covered reused data. No selection settings or statistical definitions changed. The complete dated implementation log is in DEVIATIONS.md.

ASCII ICU leaves 960/997 English strings and 73/997 Spanish strings unchanged; the diacritics-preserving variant leaves all 997 unchanged in both languages. This is a text-identity audit, not a human-quality assessment. It explains why a future factorial needs an explicit copied-English identity control rather than assuming that an ASCII romanizer leaves English untouched.

The pre-planned reference runs also expose an identity effect without another model run. In the diacritics condition, English and Spanish sentence-count arrays and bootstrap-probability arrays have exactly the same SHA-256 hashes as their native counterparts. Nevertheless, English's selected-unit Jaccard is 0.1375 [0.1248, 0.1445] for Gemma and 0.0932 [0.0882, 0.1024] for Llama. The target text, tokens and activation counts are unchanged; the other languages in the selection panel change. This observed change in a contrastively selected unit set is therefore caused by the changed background panel. It does not establish that all target-script effects are artifacts, nor substitute for the stopped full factorial.

### Conditional experiments stopped

| Experiment | Status |
| --- | --- |
| Dakshina ICU ASCII versus human Roman | Not run: pre-registered stop rule |
| Dakshina ICU diacritics versus human Roman | Not run: pre-registered stop rule |
| 11 versus 9 languages | Not run: pre-registered stop rule |
| Activity cutoff >0 versus >0.01 | Not run: pre-registered stop rule |
| Activity percentile .95 versus .80 | Not run: pre-registered stop rule |
| Selection 0.5/1/2/5 percent | Not run: pre-registered stop rule |
| Default BOS versus no BOS | Not run: pre-registered stop rule |
| Float32 versus BF16 | Not run: pre-registered stop rule |
| Full-panel target/background factorial | Not run: pre-registered stop rule |
| Hindi/Urdu minus strict English identity | Not run: pre-registered stop rule |
| Dakshina human-Roman factorial | Not run: pre-registered stop rule |
| Released SAE-LAPE track | Not run: pre-registered stop rule |

No new human judgments were obtained, and no model-generated text is labeled human-written. The existing independently preregistered causal result has its own decision rule and is not invalidated or strengthened by this separate reproduction outcome.


## 5. Retrieval after stronger surface destruction

The representation transform centers each condition and removes dimensions with calibration activations beyond the specified six-standard-deviation criterion. It uses only the 200 calibration items. All primary perturbation comparisons retain the intact corrected-calibration-selected layer. The centering/trimming procedure is refitted on each perturbed calibration condition, matching the earlier within-word control; applying the literal intact fitted transform is a separate transfer sensitivity. Raw geometry is also retained.

The new controls independently perturb both sides. Within-word derangement changes every lexical word with at least two distinct grapheme clusters; all-identical clusters cannot change. Whole-sentence shuffle permutes the original grapheme units, including spaces and punctuation. A protected variant preserves digit strings, Latin-containing tokens and non-letter positions. Same-length random replacement draws independently from each script's lexicon, preserving word positions and grapheme lengths while removing intended lexical correspondence. One Hindi Roman word lacks a matching length bin; all other replacement words change. A shuffle of original grapheme units preserves the character inventory, although Unicode grapheme boundaries can re-form after concatenation.


![07_retrieval_five_controls](figures/07_retrieval_five_controls.png)

Five requested controls at one fixed layer per source and model. Candidate count is 800 throughout. The full table includes derangement, the protected variant, raw geometry and intact-transform transfer.


| Model / source | Layer (0-based) | Intact % [CI] | Within-word % [CI] | Sentence % [CI] | Same-length % [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B / HI | 3 | 98.7 [98.1, 99.2] | 57.9 [55.0, 60.8] | 32.1 [29.3, 35.0] | 2.4 [1.5, 3.3] |
| Qwen3 8B / UR | 5 | 98.6 [97.9, 99.2] | 31.4 [28.9, 34.0] | 15.9 [13.8, 18.0] | 1.2 [0.6, 1.9] |
| Qwen3 8B Base / HI | 5 | 99.6 [99.3, 99.9] | 32.9 [30.1, 35.7] | 18.6 [16.5, 20.9] | 1.3 [0.7, 2.0] |
| Qwen3 8B Base / UR | 5 | 98.7 [98.0, 99.2] | 26.4 [24.2, 28.8] | 13.8 [11.9, 15.7] | 1.2 [0.6, 1.8] |
| Llama 3.1 8B / HI | 1 | 99.7 [99.4, 99.9] | 63.9 [60.7, 66.9] | 30.5 [27.9, 33.0] | 3.4 [2.4, 4.5] |
| Llama 3.1 8B / UR | 1 | 97.3 [96.4, 98.1] | 47.1 [44.1, 50.3] | 20.5 [18.1, 22.9] | 2.9 [1.8, 4.1] |
| Gemma 2 9B / HI | 6 | 99.5 [99.1, 99.8] | 37.7 [34.4, 41.1] | 18.6 [16.4, 20.9] | 3.8 [2.7, 5.0] |
| Gemma 2 9B / UR | 7 | 99.2 [98.6, 99.6] | 21.5 [19.0, 24.0] | 10.7 [9.0, 12.5] | 3.7 [2.5, 5.0] |
| Sarvam 1 / HI | 11 | 98.3 [97.4, 99.1] | 30.9 [28.1, 33.7] | 16.8 [14.6, 19.0] | 2.8 [1.8, 3.8] |
| Sarvam 1 / UR | 20 | 64.8 [61.8, 67.8] | 9.4 [7.8, 11.1] | 5.8 [4.5, 7.2] | 1.6 [0.8, 2.4] |


Whole-sentence shuffle remains well above the 0.125% chance reference in every model and source. Thus the proposed pattern of high within-word retrieval but chance-level cross-word retrieval does not occur. A purely per-word grapheme-bag account is insufficient. Random same-length words reduce retrieval substantially, yet their 1.2-3.8% scores also remain above chance. Residual length, position, punctuation or related surface cues have not been eliminated. These controls do not identify which remaining cue causes the residual score.

Qwen3 8B has within-word / sentence-shuffle / random-word / input-embedding retrieval of HI: 57.9%, 32.1%, 2.4%, 7.5%; UR: 31.4%, 15.9%, 1.2%, 7.9%.

Qwen3 8B Base has within-word / sentence-shuffle / random-word / input-embedding retrieval of HI: 32.9%, 18.6%, 1.3%, 8.2%; UR: 26.4%, 13.8%, 1.2%, 8.1%.

Llama 3.1 8B has within-word / sentence-shuffle / random-word / input-embedding retrieval of HI: 63.9%, 30.5%, 3.4%, 57.1%; UR: 47.1%, 20.5%, 2.9%, 35.2%.

Gemma 2 9B has within-word / sentence-shuffle / random-word / input-embedding retrieval of HI: 37.7%, 18.6%, 3.8%, 56.3%; UR: 21.5%, 10.7%, 3.7%, 39.7%.

Sarvam 1 has within-word / sentence-shuffle / random-word / input-embedding retrieval of HI: 30.9%, 16.8%, 2.8%, 9.8%; UR: 9.4%, 5.8%, 1.6%, 2.2%.

Llama and Gemma already retrieve 35-57% of pairs from mean input embeddings, underlining the surface-information contribution. Sarvam is markedly weaker on Urdu-source data. Holding the literal intact transform fixed lowers forced-derangement retrieval to 3.8-30.5%, compared with 10.8-64.3% when the same calibration procedure is refitted to the perturbation. Both choices are reported; the latter is the prespecified comparison to the existing within-word control. None of these patterns independently establishes script-independent semantics.

![08_word_identity_by_layer](figures/08_word_identity_by_layer.png)

Intact minus forced-word-derangement retrieval at every layer. Retrieval plots retain the earlier block-depth convention; causal plots use the separately frozen index/(L-1) convention.


### 5.1 Cross-script paraphrase retrieval

We compare native original to human Roman original, native paraphrase to native original, and native paraphrase to human Roman original against the same complete candidate pool: 4,762 Hindi-source and 4,546 Urdu-source items. The primary paraphrase subset passed the existing automated critic and number-preservation checks. LaBSE/entity-filtered results are a sensitivity. No paraphrases are regenerated to improve a score. The paired same-script and cross-script conditions use identical queries and distractors, allowing a fair comparison of script and rewording. Their absolute percentages should not be directly equated with the 800-candidate shuffle task.


![09_cross_script_paraphrases](figures/09_cross_script_paraphrases.png)

Script-only, rewording-only and combined retrieval share full candidate pools and fixed calibration choices. Paraphrases were generated and automatically checked, not newly human-reviewed.


| Model / source | Queries | Script only % [CI] | Rewording only % [CI] | Both % [CI] |
| --- | --- | --- | --- | --- |
| Qwen3 8B / HI | 197 | 95.4 [92.4, 98.0] | 97.0 [94.4, 99.0] | 70.1 [63.7, 76.0] |
| Qwen3 8B / UR | 196 | 97.4 [95.0, 99.5] | 98.0 [95.8, 99.5] | 84.7 [79.1, 89.8] |
| Qwen3 8B Base / HI | 197 | 99.5 [98.4, 100.0] | 99.0 [97.4, 100.0] | 82.7 [77.2, 87.7] |
| Qwen3 8B Base / UR | 196 | 98.5 [96.5, 100.0] | 98.0 [95.8, 99.5] | 84.2 [78.6, 89.6] |
| Llama 3.1 8B / HI | 197 | 99.5 [98.3, 100.0] | 100.0 [100.0, 100.0] | 85.3 [80.2, 89.8] |
| Llama 3.1 8B / UR | 196 | 92.9 [89.3, 96.3] | 95.4 [92.3, 98.0] | 67.9 [61.4, 73.9] |
| Gemma 2 9B / HI | 197 | 96.4 [93.6, 98.6] | 100.0 [100.0, 100.0] | 93.4 [89.6, 96.6] |
| Gemma 2 9B / UR | 196 | 97.4 [95.1, 99.5] | 99.5 [98.4, 100.0] | 90.8 [86.4, 94.7] |
| Sarvam 1 / HI | 197 | 94.9 [91.6, 97.7] | 99.5 [98.4, 100.0] | 89.8 [85.5, 93.6] |
| Sarvam 1 / UR | 196 | 51.0 [44.4, 57.8] | 90.8 [86.9, 94.5] | 28.6 [21.9, 35.4] |


Combined script change and rewording yields 70.1/84.7% for Qwen (HI/UR), 82.7/84.2% for Qwen Base, 85.3/67.9% for Llama, 93.4/90.8% for Gemma, and 89.8/28.6% for Sarvam. All are well above the full-pool chance references (about 0.02%), while all are lower than their corresponding single-change conditions by point estimate. This demonstrates retrieval beyond exact word identity on these automatically checked paraphrases, without establishing invariance or human-validated paraphrase equivalence.

## 6. Complete source-by-script results and behavioral baselines

The full 2-by-3 retrieval grid is retained in the main results, including the machine-transliterated third script. The native/human-Roman pairs have the strongest provenance. Layer selection uses calibration only; the middle-third averages and separate centering/outlier-removal curves are in the retained tables. This geometry comparison is distinct from the target/background language-panel comparison above.


![retained_v3_01_full_grid](figures/retained_v3_01_full_grid.png)

All three script pairs for both sources, with original calibration choices and article-cluster intervals. These previously completed results are unchanged.


| Model / source | Pair | Selected raw % [CI] | Selected corrected % [CI] | Middle raw % [CI] | Middle corrected % [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B / HI | deva-urdu | 80.6 [78.0, 83.0] | 99.5 [99.2, 99.8] | 67.9 [65.1, 70.6] | 94.8 [93.5, 96.1] |
| Qwen3 8B / HI | deva-roman | 55.1 [53.0, 57.5] | 98.7 [98.1, 99.2] | 27.4 [25.3, 29.6] | 93.3 [91.9, 94.7] |
| Qwen3 8B / HI | urdu-roman | 57.3 [55.2, 59.3] | 99.4 [99.0, 99.8] | 24.4 [22.3, 26.6] | 90.5 [88.9, 92.0] |
| Qwen3 8B / UR | deva-urdu | 87.0 [84.8, 89.2] | 99.4 [99.0, 99.8] | 74.8 [72.1, 77.6] | 96.3 [95.1, 97.4] |
| Qwen3 8B / UR | deva-roman | 50.2 [47.8, 52.6] | 97.8 [96.9, 98.5] | 22.2 [20.1, 24.2] | 92.5 [91.0, 93.9] |
| Qwen3 8B / UR | urdu-roman | 52.5 [50.7, 54.3] | 98.6 [97.9, 99.2] | 36.1 [33.5, 38.5] | 92.0 [90.4, 93.6] |
| Qwen3 8B Base / HI | deva-urdu | 81.7 [78.9, 84.3] | 99.4 [99.1, 99.8] | 68.3 [65.3, 71.4] | 94.2 [92.7, 95.6] |
| Qwen3 8B Base / HI | deva-roman | 52.8 [50.6, 55.2] | 99.6 [99.3, 99.9] | 14.2 [12.6, 15.9] | 95.3 [94.1, 96.5] |
| Qwen3 8B Base / HI | urdu-roman | 56.1 [54.2, 58.1] | 99.6 [99.3, 99.9] | 13.7 [12.1, 15.6] | 92.0 [90.6, 93.5] |
| Qwen3 8B Base / UR | deva-urdu | 89.8 [87.9, 91.6] | 99.6 [99.2, 99.8] | 75.7 [73.0, 78.4] | 96.9 [95.8, 97.8] |
| Qwen3 8B Base / UR | deva-roman | 45.4 [43.2, 47.6] | 98.0 [97.2, 98.7] | 9.7 [8.2, 11.2] | 94.1 [92.6, 95.5] |
| Qwen3 8B Base / UR | urdu-roman | 50.0 [48.1, 51.9] | 98.7 [98.0, 99.2] | 21.3 [19.1, 23.7] | 94.6 [93.2, 95.9] |
| Llama 3.1 8B / HI | deva-urdu | 81.9 [78.9, 84.8] | 99.8 [99.5, 99.9] | 78.1 [75.0, 81.1] | 94.3 [93.1, 95.5] |
| Llama 3.1 8B / HI | deva-roman | 88.2 [86.3, 90.0] | 99.7 [99.4, 99.9] | 86.1 [84.1, 87.9] | 96.4 [95.4, 97.4] |
| Llama 3.1 8B / HI | urdu-roman | 79.6 [77.1, 82.0] | 99.9 [99.7, 100.0] | 73.2 [70.8, 75.6] | 94.4 [93.2, 95.5] |
| Llama 3.1 8B / UR | deva-urdu | 93.1 [91.4, 94.6] | 98.2 [97.4, 99.0] | 90.0 [88.3, 91.7] | 96.7 [95.7, 97.6] |
| Llama 3.1 8B / UR | deva-roman | 87.4 [85.3, 89.4] | 99.2 [98.6, 99.7] | 84.0 [81.9, 86.0] | 95.5 [94.3, 96.4] |
| Llama 3.1 8B / UR | urdu-roman | 84.2 [81.6, 86.5] | 97.3 [96.4, 98.1] | 80.0 [77.2, 82.4] | 94.5 [93.2, 95.7] |
| Gemma 2 9B / HI | deva-urdu | 86.0 [83.3, 88.6] | 99.3 [98.8, 99.8] | 80.5 [77.5, 83.3] | 95.0 [93.7, 96.3] |
| Gemma 2 9B / HI | deva-roman | 91.9 [90.2, 93.5] | 99.5 [99.1, 99.8] | 91.0 [89.1, 92.7] | 97.3 [96.4, 98.3] |
| Gemma 2 9B / HI | urdu-roman | 89.1 [87.1, 91.1] | 99.8 [99.5, 99.9] | 87.0 [85.1, 89.0] | 95.1 [93.9, 96.3] |
| Gemma 2 9B / UR | deva-urdu | 95.3 [94.0, 96.6] | 99.6 [99.3, 99.9] | 91.5 [89.6, 93.1] | 96.3 [95.1, 97.3] |
| Gemma 2 9B / UR | deva-roman | 92.4 [90.6, 94.1] | 98.6 [97.8, 99.2] | 90.8 [88.9, 92.5] | 96.0 [94.8, 97.1] |
| Gemma 2 9B / UR | urdu-roman | 91.2 [89.5, 92.9] | 99.2 [98.6, 99.6] | 86.5 [84.3, 88.6] | 95.6 [94.3, 96.7] |
| Sarvam 1 / HI | deva-urdu | 0.9 [0.4, 1.4] | 24.4 [21.7, 27.1] | 0.5 [0.3, 0.7] | 8.6 [7.4, 9.8] |
| Sarvam 1 / HI | deva-roman | 86.2 [84.2, 88.2] | 98.3 [97.4, 99.1] | 69.8 [67.4, 72.0] | 97.5 [96.6, 98.3] |
| Sarvam 1 / HI | urdu-roman | 1.4 [0.8, 2.0] | 46.9 [43.7, 49.9] | 0.5 [0.3, 0.7] | 18.3 [16.8, 19.9] |
| Sarvam 1 / UR | deva-urdu | 1.4 [0.8, 2.1] | 51.3 [47.8, 54.6] | 0.5 [0.3, 0.8] | 19.2 [17.6, 20.9] |
| Sarvam 1 / UR | deva-roman | 80.9 [78.5, 83.2] | 94.5 [93.2, 95.7] | 69.4 [67.2, 71.7] | 93.9 [92.7, 95.0] |
| Sarvam 1 / UR | urdu-roman | 1.9 [1.2, 2.7] | 64.8 [61.8, 67.8] | 0.5 [0.3, 0.9] | 26.4 [24.9, 28.1] |


Qwen's Roman-to-Urdu block-5 spike and Hindi mid-depth dip survive centering alone and trimming alone. Combining both markedly attenuates them: the Urdu reverse-direction local spike falls from 51.8 to 8.1 percentage points above neighboring blocks, while the Hindi middle-third deficit relative to boundary flanks falls from 10.7 to 1.4 points. These are measurement-sensitivity findings. Strong surface-control retrieval above shows why attenuation does not establish that the corrected geometry isolates meaning.

![retained_v3_07_behavior_grid](figures/retained_v3_07_behavior_grid.png)

All seven original factual conditions, with paired entity intervals. The output candidates and their order are fixed across scripts.


| Model | Source / script | Accuracy % [CI] |
| --- | --- | --- |
| Gemma 2 9B | hi / deva | 79.2 [75.4, 82.9] |
| Gemma 2 9B | hi / urdu | 58.4 [53.7, 63.1] |
| Gemma 2 9B | hi / roman | 49.7 [45.0, 54.4] |
| Gemma 2 9B | ur / deva | 67.2 [62.9, 71.6] |
| Gemma 2 9B | ur / urdu | 75.7 [71.7, 79.5] |
| Gemma 2 9B | ur / roman | 43.6 [39.0, 48.2] |
| Gemma 2 9B | en / english | 95.2 [93.2, 97.0] |
| Llama 3.1 8B | hi / deva | 80.0 [76.3, 83.5] |
| Llama 3.1 8B | hi / urdu | 60.5 [56.1, 65.1] |
| Llama 3.1 8B | hi / roman | 52.1 [47.6, 56.5] |
| Llama 3.1 8B | ur / deva | 67.0 [62.9, 71.0] |
| Llama 3.1 8B | ur / urdu | 79.2 [75.5, 82.7] |
| Llama 3.1 8B | ur / roman | 44.7 [40.1, 49.2] |
| Llama 3.1 8B | en / english | 96.1 [94.2, 97.6] |
| Qwen3 8B | hi / deva | 83.1 [79.7, 86.3] |
| Qwen3 8B | hi / urdu | 67.2 [62.8, 71.4] |
| Qwen3 8B | hi / roman | 50.8 [46.1, 55.3] |
| Qwen3 8B | ur / deva | 69.6 [65.2, 73.6] |
| Qwen3 8B | ur / urdu | 74.8 [70.9, 78.8] |
| Qwen3 8B | ur / roman | 42.7 [38.4, 47.3] |
| Qwen3 8B | en / english | 95.7 [93.8, 97.4] |
| Qwen3 8B Base | hi / deva | 85.9 [82.7, 89.0] |
| Qwen3 8B Base | hi / urdu | 61.2 [56.6, 65.7] |
| Qwen3 8B Base | hi / roman | 52.5 [48.1, 56.9] |
| Qwen3 8B Base | ur / deva | 70.1 [65.7, 74.1] |
| Qwen3 8B Base | ur / urdu | 76.1 [72.1, 80.0] |
| Qwen3 8B Base | ur / roman | 47.5 [43.1, 52.2] |
| Qwen3 8B Base | en / english | 95.9 [94.0, 97.6] |
| Sarvam 1 | hi / deva | 85.2 [82.1, 88.3] |
| Sarvam 1 | hi / urdu | 37.5 [33.3, 42.0] |
| Sarvam 1 | hi / roman | 52.7 [48.2, 57.4] |
| Sarvam 1 | ur / deva | 67.2 [62.9, 71.4] |
| Sarvam 1 | ur / urdu | 40.6 [36.3, 45.2] |
| Sarvam 1 | ur / roman | 43.8 [39.2, 48.4] |
| Sarvam 1 | en / english | 93.7 [91.6, 95.9] |


### 6.1 Confidence is a required prediction baseline

Five outer entity-held-out folds and three inner grouped folds tune regularized logistic regression. Surface covariates include token/word counts, fertility, relation, source/script condition, entity-popularity proxies and option-surface similarity. Confidence adds chosen-option probability, top-two option probability margin and entropy for each side. The cosine block contains mean-pooled representation cosine by layer; it is not answer-readout patching. The table gives baseline, baseline plus confidence, and baseline plus confidence plus mean-pooled cosine. Delta AUC and delta nats are relative to the preceding baseline indicated in the table. Negative delta nats improves held-out log loss. Bootstrap uncertainty conditions on the fitted out-of-fold predictions.


### Agreement prediction

| Model | Feature block | AUC [CI] | Delta AUC [CI] | Delta nats [CI] |
| --- | --- | --- | --- | --- |
| Qwen3 8B | Baseline | 0.642 [0.618, 0.667] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Qwen3 8B | + confidence | 0.757 [0.734, 0.779] | 0.114 [0.091, 0.138] | -0.071 [-0.087, -0.055] |
| Qwen3 8B | + mean-pooled cosine | 0.758 [0.736, 0.780] | 0.002 [-0.004, 0.007] | -0.003 [-0.008, 0.002] |
| Qwen3 8B Base | Baseline | 0.607 [0.581, 0.632] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Qwen3 8B Base | + confidence | 0.727 [0.704, 0.750] | 0.120 [0.096, 0.146] | -0.066 [-0.081, -0.053] |
| Qwen3 8B Base | + mean-pooled cosine | 0.740 [0.717, 0.762] | 0.013 [0.004, 0.022] | -0.010 [-0.016, -0.003] |
| Llama 3.1 8B | Baseline | 0.594 [0.569, 0.619] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Llama 3.1 8B | + confidence | 0.702 [0.676, 0.726] | 0.107 [0.083, 0.131] | -0.054 [-0.067, -0.039] |
| Llama 3.1 8B | + mean-pooled cosine | 0.708 [0.684, 0.731] | 0.007 [-0.002, 0.016] | -0.008 [-0.014, -0.001] |
| Gemma 2 9B | Baseline | 0.597 [0.575, 0.622] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Gemma 2 9B | + confidence | 0.681 [0.657, 0.705] | 0.083 [0.060, 0.107] | -0.042 [-0.054, -0.031] |
| Gemma 2 9B | + mean-pooled cosine | 0.711 [0.687, 0.735] | 0.030 [0.016, 0.045] | -0.021 [-0.031, -0.012] |
| Sarvam 1 | Baseline | 0.580 [0.554, 0.607] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Sarvam 1 | + confidence | 0.661 [0.636, 0.687] | 0.081 [0.058, 0.103] | -0.043 [-0.055, -0.032] |
| Sarvam 1 | + mean-pooled cosine | 0.682 [0.657, 0.707] | 0.021 [0.012, 0.030] | -0.009 [-0.015, -0.003] |


### Joint correct prediction

| Model | Feature block | AUC [CI] | Delta AUC [CI] | Delta nats [CI] |
| --- | --- | --- | --- | --- |
| Qwen3 8B | Baseline | 0.668 [0.643, 0.692] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Qwen3 8B | + confidence | 0.820 [0.798, 0.842] | 0.152 [0.127, 0.178] | -0.132 [-0.157, -0.107] |
| Qwen3 8B | + mean-pooled cosine | 0.818 [0.795, 0.840] | -0.002 [-0.006, 0.002] | 0.002 [-0.003, 0.006] |
| Qwen3 8B Base | Baseline | 0.623 [0.598, 0.649] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Qwen3 8B Base | + confidence | 0.802 [0.779, 0.825] | 0.179 [0.152, 0.207] | -0.139 [-0.163, -0.115] |
| Qwen3 8B Base | + mean-pooled cosine | 0.802 [0.780, 0.825] | 0.000 [-0.004, 0.004] | -0.002 [-0.006, 0.003] |
| Llama 3.1 8B | Baseline | 0.638 [0.611, 0.667] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Llama 3.1 8B | + confidence | 0.779 [0.755, 0.801] | 0.141 [0.113, 0.167] | -0.109 [-0.130, -0.087] |
| Llama 3.1 8B | + mean-pooled cosine | 0.779 [0.755, 0.801] | -0.000 [-0.005, 0.004] | -0.001 [-0.006, 0.003] |
| Gemma 2 9B | Baseline | 0.643 [0.615, 0.670] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Gemma 2 9B | + confidence | 0.789 [0.765, 0.814] | 0.147 [0.119, 0.176] | -0.116 [-0.139, -0.093] |
| Gemma 2 9B | + mean-pooled cosine | 0.797 [0.774, 0.821] | 0.008 [0.001, 0.015] | -0.013 [-0.021, -0.005] |
| Sarvam 1 | Baseline | 0.625 [0.593, 0.659] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| Sarvam 1 | + confidence | 0.728 [0.697, 0.758] | 0.102 [0.073, 0.133] | -0.062 [-0.079, -0.044] |
| Sarvam 1 | + mean-pooled cosine | 0.731 [0.701, 0.762] | 0.004 [-0.003, 0.010] | -0.002 [-0.007, 0.002] |


Confidence supplies substantial predictive information. Cosine adds smaller, model- and outcome-dependent increments; it does not uniformly help once confidence is included, particularly for joint correctness. Agreement alone can mean two scripts share the same wrong answer, so the joint-correctness analysis is essential. These predictive results do not make one representation metric universally trustworthy.

![retained_v3_05_predictive_value](figures/retained_v3_05_predictive_value.png)

Retained nested-validation predictive increments, including both AUC and log loss. Larger feature-block and rendering sensitivities remain in the complete saved tables.


## 7. How much does attested spelling close the Roman gap?

We compare native-script, uroman and corrected word-composed accuracies on the full 461-fact set and the fully attested 152-Hindi/253-Urdu subsets. Native script means Devanagari for Hindi-source and Perso-Arabic for Urdu-source questions. Share closed is (composed-uroman)/(native-uroman), with paired entity resampling. It is not clipped to [0,1]. When the denominator is near zero or changes sign in too many bootstrap draws, the interval is marked unstable. Sarvam's Urdu ratios are unstable; neither a very large positive nor a negative ratio there should be presented as a meaningful percentage of a gap closed.


![10_rendering_gap_closed](figures/10_rendering_gap_closed.png)

Stable shares of the native/uroman gap closed by word composition. Unstable Sarvam Urdu ratios are retained in the table with an explicit label.


### All questions

| Model / source | n | Native % [CI] | uroman % [CI] | Composed % [CI] | Residual gap pp [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B / HI | 461 | 83.1 [79.4, 86.4] | 50.8 [46.2, 55.2] | 59.9 [55.5, 64.3] | 23.2 [18.7, 27.9] |
| Qwen3 8B / UR | 461 | 74.8 [70.8, 78.7] | 42.7 [38.2, 47.2] | 55.7 [51.1, 60.1] | 19.1 [14.2, 24.0] |
| Qwen3 8B Base / HI | 461 | 85.9 [82.5, 88.9] | 52.5 [48.0, 57.0] | 62.3 [57.6, 66.6] | 23.6 [18.7, 28.5] |
| Qwen3 8B Base / UR | 461 | 76.1 [71.9, 80.0] | 47.5 [42.9, 51.9] | 57.9 [53.4, 62.3] | 18.2 [13.5, 23.1] |
| Llama 3.1 8B / HI | 461 | 80.0 [76.3, 83.5] | 52.1 [47.2, 56.8] | 63.3 [58.6, 67.9] | 16.7 [12.2, 21.0] |
| Llama 3.1 8B / UR | 461 | 79.2 [75.3, 82.8] | 44.7 [40.1, 49.3] | 57.7 [53.0, 62.1] | 21.5 [16.2, 26.5] |
| Gemma 2 9B / HI | 461 | 79.2 [75.5, 82.9] | 49.7 [45.4, 54.3] | 61.4 [57.0, 65.7] | 17.8 [13.1, 22.3] |
| Gemma 2 9B / UR | 461 | 75.7 [71.6, 79.7] | 43.6 [39.0, 48.1] | 62.5 [58.1, 66.8] | 13.2 [8.2, 18.0] |
| Sarvam 1 / HI | 461 | 85.2 [81.9, 88.4] | 52.7 [48.0, 57.4] | 63.8 [59.2, 68.1] | 21.5 [17.0, 26.2] |
| Sarvam 1 / UR | 461 | 40.6 [36.1, 45.0] | 43.8 [39.3, 48.3] | 56.6 [51.9, 61.4] | -16.1 [-21.0, -11.2] |


| Model / source | Share closed % [CI] | Denominator stable? |
| --- | --- | --- |
| Qwen3 8B / HI | 28.2 [18.0, 37.9] | yes |
| Qwen3 8B / UR | 40.5 [26.7, 54.1] | yes |
| Qwen3 8B Base / HI | 29.2 [18.1, 39.4] | yes |
| Qwen3 8B Base / UR | 36.4 [21.6, 51.0] | yes |
| Llama 3.1 8B / HI | 40.3 [27.6, 52.7] | yes |
| Llama 3.1 8B / UR | 37.7 [24.5, 50.3] | yes |
| Gemma 2 9B / HI | 39.7 [27.5, 51.2] | yes |
| Gemma 2 9B / UR | 58.8 [46.2, 71.9] | yes |
| Sarvam 1 / HI | 34.0 [23.3, 44.6] | yes |
| Sarvam 1 / UR | -393.3 [-5200.0, -100.0] | NO - uninformative ratio interval |


### Fully attested questions

| Model / source | n | Native % [CI] | uroman % [CI] | Composed % [CI] | Residual gap pp [CI] |
| --- | --- | --- | --- | --- | --- |
| Qwen3 8B / HI | 152 | 88.8 [83.2, 93.5] | 51.3 [43.4, 59.4] | 71.7 [64.5, 78.9] | 17.1 [9.8, 24.3] |
| Qwen3 8B / UR | 253 | 80.6 [75.9, 85.3] | 42.3 [36.2, 48.4] | 68.8 [63.2, 74.5] | 11.9 [6.0, 17.5] |
| Qwen3 8B Base / HI | 152 | 88.8 [83.3, 93.5] | 55.9 [48.0, 63.9] | 77.6 [71.1, 83.8] | 11.2 [4.5, 17.9] |
| Qwen3 8B Base / UR | 253 | 81.4 [76.4, 85.9] | 49.4 [43.2, 55.7] | 72.7 [67.2, 78.2] | 8.7 [2.8, 14.6] |
| Llama 3.1 8B / HI | 152 | 80.9 [74.3, 87.2] | 53.9 [45.4, 61.8] | 78.9 [72.3, 85.2] | 2.0 [-5.8, 9.0] |
| Llama 3.1 8B / UR | 253 | 80.2 [75.4, 84.9] | 47.4 [41.5, 53.6] | 71.1 [65.5, 76.6] | 9.1 [2.8, 15.0] |
| Gemma 2 9B / HI | 152 | 82.2 [75.8, 87.9] | 53.9 [46.1, 61.7] | 75.0 [67.9, 81.9] | 7.2 [0.6, 13.9] |
| Gemma 2 9B / UR | 253 | 81.0 [75.9, 85.7] | 45.8 [39.8, 52.0] | 71.5 [66.0, 77.2] | 9.5 [3.5, 15.4] |
| Sarvam 1 / HI | 152 | 88.2 [83.0, 92.8] | 51.3 [43.0, 59.3] | 77.6 [70.9, 84.1] | 10.5 [5.2, 15.8] |
| Sarvam 1 / UR | 253 | 46.6 [40.5, 53.1] | 43.9 [37.6, 50.4] | 68.4 [62.6, 74.2] | -21.7 [-28.5, -15.0] |


| Model / source | Share closed % [CI] | Denominator stable? |
| --- | --- | --- |
| Qwen3 8B / HI | 54.4 [38.0, 70.8] | yes |
| Qwen3 8B / UR | 69.1 [55.1, 83.3] | yes |
| Qwen3 8B Base / HI | 66.0 [47.6, 85.5] | yes |
| Qwen3 8B Base / UR | 72.8 [56.9, 90.5] | yes |
| Llama 3.1 8B / HI | 92.7 [70.0, 125.7] | yes |
| Llama 3.1 8B / UR | 72.3 [56.7, 90.8] | yes |
| Gemma 2 9B / HI | 74.4 [53.3, 97.7] | yes |
| Gemma 2 9B / UR | 73.0 [58.9, 89.7] | yes |
| Sarvam 1 / HI | 71.4 [57.4, 85.2] | yes |
| Sarvam 1 / UR | 885.7 [261.2, 6500.0] | NO - uninformative ratio interval |


## 8. Discussion, limitations and claims supported

The independently frozen intervention supports a reproducible causal difference between donor scripts in this factual-recognition setting. The all-fact raw-margin design avoids conditioning the primary test on a large clean-corrupt denominator. Same-intervention controls and exact self checks establish that the code and intervention work under the specified setup. The result is qualified by the Llama Urdu non-confirmation, attenuated gains on some fully attested Roman subsets, the small automatically agreed Urdu subset, and the restricted relation mix. A successful result after a failed earlier gate does not erase that earlier failure: the old gate concerned a different metric/window and is preserved unchanged.

The unit factorial demonstrates a selection dependence. A language-associated set can change when its language's own activations do not. This is different from saying that the activations or meanings themselves changed. However, the target-only analysis still shows script sensitivity, so background dependence alone does not explain every difference. The retrieval controls likewise constrain what high alignment establishes. Human-attested originals support the central sentence comparison; generated paraphrases and machine-rendered factual conditions provide useful but weaker provenance for broader claims.

We do not label Hindi versus Urdu corpus membership as a clean register intervention, classify every Latin logit-lens token as English, or treat high answer agreement as accuracy. Model confidence, tokenization, fixed English answer options, calibration article overlap, donor-state norms, prompt context and correlated model families remain practical limitations. Clean rescue is conditional on the model already knowing the fact in Devanagari. These rates are not an unbiased fairness estimate for all real users or a ready intervention for deployment.

The practical methodological contribution is to report the background panel and selector uncertainty, test retrieval against strong surface controls, include model confidence in behavioral prediction, and use a same-intervention positive control for patching. The evidence supports narrower, more testable claims than an unconditional assertion that models either share or do not share meaning across writing systems.

## Appendix A. Every-layer intervention curves and descriptive ceilings

Raw curves retain every donor separately. Net-recovery curves condition on D>0.5; D>0.05 outputs are also saved. Whole-span same-script transfer uses deterministic relative-position nearest-neighbor mapping when original and swapped subjects tokenize differently. The equal-token-count sensitivity is reported. No whole-span cross-script intervention was run. This descriptive ceiling is not a mathematical upper bound.


![02_raw_deva](figures/02_raw_deva.png)

Deva targets: raw margin, every layer and donor; fixed causal window shaded. Self interventions are retained and exact.


![02_raw_roman](figures/02_raw_roman.png)

Roman targets: raw margin, every layer and donor; fixed causal window shaded. Self interventions are retained and exact.


![02_raw_urdu](figures/02_raw_urdu.png)

Urdu targets: raw margin, every layer and donor; fixed causal window shaded. Self interventions are retained and exact.


![03_net_deva](figures/03_net_deva.png)

Deva targets: net recovery, every layer and donor; fixed causal window shaded. Self interventions are retained and exact.


![03_net_roman](figures/03_net_roman.png)

Roman targets: net recovery, every layer and donor; fixed causal window shaded. Self interventions are retained and exact.


![03_net_urdu](figures/03_net_urdu.png)

Urdu targets: net recovery, every layer and donor; fixed causal window shaded. Self interventions are retained and exact.


| Model | Target | Whole-span minus unrelated [CI] |
| --- | --- | --- |
| Qwen3 8B | deva | 8.807 [8.039, 9.596] |
| Qwen3 8B | roman | 3.490 [2.957, 4.061] |
| Qwen3 8B | urdu | 3.249 [2.706, 3.803] |
| Qwen3 8B Base | deva | 4.225 [3.843, 4.632] |
| Qwen3 8B Base | roman | 1.658 [1.404, 1.926] |
| Qwen3 8B Base | urdu | 1.543 [1.295, 1.799] |
| Llama 3.1 8B | deva | 1.574 [1.414, 1.749] |
| Llama 3.1 8B | roman | 0.730 [0.614, 0.856] |
| Llama 3.1 8B | urdu | 0.786 [0.654, 0.923] |
| Gemma 2 9B | deva | 1.754 [1.565, 1.948] |
| Gemma 2 9B | roman | 0.828 [0.697, 0.969] |
| Gemma 2 9B | urdu | 0.781 [0.631, 0.934] |
| Sarvam 1 | deva | 2.732 [2.458, 3.013] |
| Sarvam 1 | roman | 1.437 [1.234, 1.652] |
| Sarvam 1 | urdu | 0.097 [0.046, 0.159] |


| Model | Target | n, D>0.5 | n, D>0.05 | Median D |
| --- | --- | --- | --- | --- |
| Qwen3 8B | deva | 243 | 246 | 12.250 |
| Qwen3 8B | roman | 217 | 224 | 5.625 |
| Qwen3 8B | urdu | 214 | 222 | 4.250 |
| Qwen3 8B Base | deva | 239 | 244 | 5.625 |
| Qwen3 8B Base | roman | 193 | 219 | 2.250 |
| Qwen3 8B Base | urdu | 189 | 221 | 1.812 |
| Llama 3.1 8B | deva | 227 | 242 | 3.438 |
| Llama 3.1 8B | roman | 175 | 213 | 1.500 |
| Llama 3.1 8B | urdu | 176 | 213 | 1.500 |
| Gemma 2 9B | deva | 229 | 240 | 3.216 |
| Gemma 2 9B | roman | 186 | 213 | 1.379 |
| Gemma 2 9B | urdu | 171 | 211 | 1.102 |
| Sarvam 1 | deva | 233 | 244 | 4.250 |
| Sarvam 1 | roman | 183 | 213 | 1.750 |
| Sarvam 1 | urdu | 33 | 105 | 0.000 |


## Appendix B. Stronger-control and identity sensitivities

| Model / source | Intact R@1 % | Deranged R@1 % | Retained fraction [CI] |
| --- | --- | --- | --- |
| Qwen3 8B / HI | 98.7 | 54.4 | 0.552 [0.520, 0.581] |
| Qwen3 8B / UR | 98.6 | 32.2 | 0.327 [0.301, 0.355] |
| Qwen3 8B Base / HI | 99.6 | 30.8 | 0.309 [0.279, 0.336] |
| Qwen3 8B Base / UR | 98.7 | 26.1 | 0.265 [0.237, 0.292] |
| Llama 3.1 8B / HI | 99.7 | 64.2 | 0.645 [0.613, 0.674] |
| Llama 3.1 8B / UR | 97.3 | 48.8 | 0.501 [0.471, 0.533] |
| Gemma 2 9B / HI | 99.5 | 35.8 | 0.359 [0.328, 0.391] |
| Gemma 2 9B / UR | 99.2 | 26.9 | 0.272 [0.244, 0.298] |
| Sarvam 1 / HI | 98.3 | 33.8 | 0.343 [0.312, 0.373] |
| Sarvam 1 / UR | 64.8 | 10.8 | 0.167 [0.139, 0.197] |


| Model / source | Deranged % [CI] | Protected shuffle % [CI] | Input embeddings % [CI] |
| --- | --- | --- | --- |
| Qwen3 8B / HI | 54.4 [51.3, 57.4] | 71.0 [68.3, 73.6] | 7.5 [5.9, 9.1] |
| Qwen3 8B / UR | 32.2 [29.7, 34.9] | 22.9 [20.4, 25.4] | 7.9 [6.3, 9.6] |
| Qwen3 8B Base / HI | 30.8 [27.8, 33.5] | 59.6 [56.9, 62.2] | 8.2 [6.5, 9.9] |
| Qwen3 8B Base / UR | 26.1 [23.4, 28.8] | 22.7 [20.1, 25.3] | 8.1 [6.5, 9.8] |
| Llama 3.1 8B / HI | 64.2 [61.1, 67.2] | 76.3 [73.8, 78.8] | 57.1 [54.0, 60.1] |
| Llama 3.1 8B / UR | 48.8 [45.8, 51.8] | 30.5 [27.8, 33.1] | 35.2 [32.2, 38.6] |
| Gemma 2 9B / HI | 35.8 [32.6, 38.8] | 66.0 [63.0, 68.9] | 56.3 [53.3, 59.1] |
| Gemma 2 9B / UR | 26.9 [24.2, 29.6] | 18.2 [15.8, 20.7] | 39.7 [36.7, 42.7] |
| Sarvam 1 / HI | 33.8 [30.6, 36.6] | 51.1 [47.9, 54.0] | 9.8 [7.6, 12.1] |
| Sarvam 1 / UR | 10.8 [9.0, 12.7] | 9.1 [7.4, 10.8] | 2.2 [1.4, 3.2] |


Full raw, refitted and intact-transform-transfer curves; every 0.5/1/2/5% unit-selection factorial; strict copied-count identity controls; all English/Spanish text and token audits; and all bootstrap replicate values are included in the machine-readable tables and raw result archives. This manuscript displays the primary comparisons and relevant sensitivities without treating hidden best-performing settings as primary.

![06_fraction_hindi](figures/06_fraction_hindi.png)

Hindi overlap across all four selection fractions, with paired sentence-bootstrap intervals and all six checkpoints.


![06_fraction_urdu](figures/06_fraction_urdu.png)

Urdu overlap across all four selection fractions, with paired sentence-bootstrap intervals and all six checkpoints.


![06_fraction_english](figures/06_fraction_english.png)

English overlap across all four selection fractions, with paired sentence-bootstrap intervals and all six checkpoints.


![06_fraction_spanish](figures/06_fraction_spanish.png)

Spanish overlap across all four selection fractions, with paired sentence-bootstrap intervals and all six checkpoints.


### Raw-geometry cross-script paraphrase retrieval

| Model / source | Script only % [CI] | Rewording only % [CI] | Both % [CI] |
| --- | --- | --- | --- |
| Qwen3 8B / HI | 5.1 [2.1, 8.2] | 90.4 [86.1, 94.4] | 3.6 [1.1, 6.2] |
| Qwen3 8B / UR | 15.3 [10.5, 20.8] | 94.4 [91.0, 97.4] | 5.6 [2.5, 8.8] |
| Qwen3 8B Base / HI | 12.7 [8.0, 17.5] | 94.9 [91.4, 97.8] | 9.6 [5.5, 14.0] |
| Qwen3 8B Base / UR | 12.2 [7.9, 17.0] | 92.9 [89.2, 96.3] | 5.6 [2.5, 8.9] |
| Llama 3.1 8B / HI | 51.8 [44.8, 58.2] | 99.0 [97.4, 100.0] | 27.9 [21.5, 33.9] |
| Llama 3.1 8B / UR | 1.5 [0.0, 3.4] | 91.8 [87.8, 95.4] | 1.5 [0.0, 3.3] |
| Gemma 2 9B / HI | 84.8 [79.4, 89.8] | 100.0 [100.0, 100.0] | 64.5 [57.4, 70.8] |
| Gemma 2 9B / UR | 85.7 [80.1, 91.0] | 99.0 [97.4, 100.0] | 68.4 [61.5, 75.0] |
| Sarvam 1 / HI | 74.6 [68.4, 80.6] | 99.0 [97.4, 100.0] | 57.9 [51.1, 64.8] |
| Sarvam 1 / UR | 0.5 [0.0, 1.6] | 87.8 [83.0, 92.3] | 0.5 [0.0, 1.6] |


## Appendix C. Retained lens, paraphrase and lexical evidence

![retained_v3_appendix_05_vocabulary_lens](figures/retained_v3_appendix_05_vocabulary_lens.png)

Final-norm and unembedding lens diagnostics from the retained experiment. Latin-script top tokens are not automatically English-language tokens, and top-1 decoding is not a direct assay of a unique latent language.


![retained_v3_08_paraphrases](figures/retained_v3_08_paraphrases.png)

Retained script-change versus same-script-paraphrase similarity. The new full-pool cross-script paraphrase retrieval is a distinct, stronger condition.


At separately calibration-selected raw and corrected layers, script change has a larger cosine-distance displacement than same-script paraphrase in all ten model/source cells. Corrected differences range from 0.256 to 0.505, with article-bootstrap intervals above zero. The retained LaBSE/entity/number checks select 199 Hindi and 196 Urdu pairs, distinct from the 197/196 critic-accepted subset in the new full-pool analysis. This is a comparison to generated paraphrases, which may preserve surface form more closely than naturally written alternatives.
### Unchanged 145-concept experiment
For each of 145 concepts, we compare average cross-script distance for a fixed word with average distance between its Hindi/Urdu lexical counterparts in a fixed script. The difference is paired by concept. Positive values indicate the former is larger. The following fixed midpoint summaries illustrate that the magnitude depends strongly on model and depth:

| Model | Block | Script − register distance | 95% CI |
| --- | --- | --- | --- |
| Qwen3 8B | 18 | 0.000045 | [0.000034, 0.000056] |
| Qwen3 8B Base | 18 | 0.000180 | [0.000148, 0.000211] |
| Llama 3.1 8B | 16 | 0.001945 | [-0.006470, 0.010162] |
| Gemma 2 9B | 21 | 0.002093 | [0.001475, 0.002657] |
| Sarvam 1 (2B) | 14 | 0.082528 | [0.078430, 0.086497] |


Near-zero distances in some checkpoints reflect saturated cosine geometry and should not be interpreted from sign alone. Llama's midpoint interval includes zero. The result does not justify overturning or universally confirming a claim about all linguistic structure. Definition-choice accuracy and constructed arithmetic provide behavioral checks, but single-word polysemy, generated transliteration quality and the small template family remain confounds.


## Reproducibility and data provenance

The private repository and evidence release contain the final preregistration, all superseded commits, code and cohort hashes, pinned model revisions, seeds, raw logits for 976,500 fresh interventions, count manifests, per-item predictions, bootstrap replicates, tables, figures and execution logs. Per-sentence lossless unit counts and dense representation arrays remain in the named persistent Modal results volume with checksums. Previous v1-v4 artifacts remain unchanged. No credentials or model weights are included in the evidence package.

The exact eleven-language FLORES+ dev panel is now accessible and was run in revision 5. Its scoped outcome appears in Section 4a. No author email was sent. Dataset provenance and unresolved upstream redistribution terms are preserved in the data card. This is a private research release, not a newly human-validated public benchmark.
## References

- Saji et al. (2025). [RomanLens: The Role of Latent Romanization in Multilinguality in LLMs](https://aclanthology.org/2025.findings-acl.1354/). Findings of ACL. [Released code](https://github.com/AI4Bharat/RomanLens).
- Verma, Chatterjee, Gupta and Chakraborty (2026). [Multilingual Language Models Encode Script Over Linguistic Structure](https://arxiv.org/abs/2604.05090). Version 2. [Released code](https://github.com/loadthecode0/multilingual-interpretability).
- Karne (2026). [One Language, Two Scripts: Probing Script-Invariance in LLM Concept Representations](https://arxiv.org/abs/2603.08869).
- Roark et al. (2020). [Processing South Asian Languages Written in the Latin Script: the Dakshina Dataset](https://aclanthology.org/2020.lrec-1.294/). LREC. [Dataset](https://github.com/google-research-datasets/dakshina).
- Kassner, Dufter and Schuetze (2021). [Multilingual LAMA: Investigating Knowledge in Multilingual Pretrained Language Models](https://arxiv.org/abs/2102.00894). [Data and templates](https://github.com/norakassner/mlama).
- Timkey and van Schijndel (2021). [All Bark and No Bite: Rogue Dimensions in Transformer Language Models Obscure Representational Quality](https://aclanthology.org/2021.emnlp-main.372/). EMNLP.
- Ethayarajh (2019). [How Contextual are Contextualized Word Representations? Comparing the Geometry of BERT, ELMo, and GPT-2 Embeddings](https://aclanthology.org/D19-1006/). EMNLP-IJCNLP.
- Sun, Chen, Kolter and Liu (2024). [Massive Activations in Large Language Models](https://arxiv.org/abs/2402.17762). COLM.
- Libovicky, Rosa and Fraser (2020). [On the Language Neutrality of Pre-trained Multilingual Representations](https://arxiv.org/abs/2004.05160). Findings of EMNLP.
- Conneau et al. (2018). [Word Translation Without Parallel Data](https://arxiv.org/abs/1710.04087). ICLR.
- Meng et al. (2022). [Locating and Editing Factual Associations in GPT](https://arxiv.org/abs/2202.05262). NeurIPS.
- Geva et al. (2023). [Dissecting Recall of Factual Associations in Auto-Regressive Language Models](https://aclanthology.org/2023.emnlp-main.751/). EMNLP.
- Wendler et al. (2024). [Do Llamas Work in English? On the Latent Language of Multilingual Transformers](https://arxiv.org/abs/2402.10588). ACL.
- Tang et al. (2024). [Language-Specific Neurons: The Key to Multilingual Capabilities in Large Language Models](https://arxiv.org/abs/2402.16438). ACL.
- Wu et al. (2025). [The Semantic Hub Hypothesis: Language Models Share Semantic Representations Across Languages and Modalities](https://arxiv.org/abs/2411.04986). ICLR.
- Husain et al. (2024). [RomanSetu: Efficiently unlocking multilingual capabilities of Large Language Models via Romanization](https://aclanthology.org/2024.acl-long.833/). ACL.
- Nielsen, Kirov and Roark (2023). [Distinguishing Romanized Hindi from Romanized Urdu](https://aclanthology.org/2023.cawl-1.5/). CAWL.
- Kornblith et al. (2019). [Similarity of Neural Network Representations Revisited](https://arxiv.org/abs/1905.00414). ICML.
- Lieberum et al. (2024). [Gemma Scope: Open Sparse Autoencoders Everywhere All At Once on Gemma 2](https://arxiv.org/abs/2408.05147).
- Zhang and Nanda (2023). [Towards Best Practices of Activation Patching in Language Models](https://arxiv.org/abs/2309.16042).
- Heimersheim and Nanda (2024). [How to use and interpret activation patching](https://arxiv.org/abs/2404.15255).
